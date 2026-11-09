"""Raycast-based polygon annotation propagation across calibrated camera views."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol, cast

import numpy as np
from PIL import Image

from raylabel._typed.odm import ProjectFrame, load_reconstruction, resolve_odm_paths
from raylabel._typed.raster import read_geotransform
from raylabel._typed.shapes import clip_ring, ring_area, simplify_ring, union_area
from raylabel.annotation.sidecar import (
    PolygonShape,
    ShapeType,
    Sidecar,
    TaskType,
    bbox_to_ring_points,
    discover_sidecar_paths,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    new_link_id,
    resolve_sidecar_path,
    resolve_view_key,
    ring_to_bbox_points,
    sidecar_path,
    sync_save_sidecar,
)
from raylabel.camera import View
from raylabel.geometry import cyclic_runs, densify_ring, take_cyclic
from raylabel.types import (
    BoolMask,
    Float64Array,
    Points2D,
    Points3D,
    as_points2d,
    as_points3d,
)

logger = logging.getLogger(__name__)


class RaycasterSceneProtocol(Protocol):
    """Protocol for raycasting against a triangular 3D surface mesh."""

    @property
    def diagonal(self) -> float: ...

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array: ...


SplitName = Literal["train", "val", "test"]
RectifyMode = Literal["none", "depth", "depth+patch"]


@dataclass(slots=True)
class PropagationConfig:
    """Configuration parameters for 3D polygon propagation and occlusion culling."""

    densify_step_px: float = 10.0
    simplify_tol_px: float = 1.0
    min_visible_ratio: float = 0.30
    occlusion_eps_scale: float = 1e-3
    occlusion_eps: float | None = None
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: SplitName | None = None
    rectify_mode: RectifyMode = "none"
    rectify_search_radius_px: int = 48
    rectify_min_corr: float = 0.25
    images_dir: Path | None = None

    def resolve_occlusion_eps(self, scene_diagonal: float) -> float:
        """Return explicit occlusion margin or scale relative to scene bounding diagonal."""
        if self.occlusion_eps is not None:
            return self.occlusion_eps
        return max(1e-3, float(scene_diagonal) * self.occlusion_eps_scale)


class RaycastingEngine:
    """Propagate 2D polygon annotations between camera views via surface raycasting."""

    def __init__(
        self,
        scene: RaycasterSceneProtocol,
        views: Mapping[str, View],
        config: PropagationConfig | None = None,
        project_frame: ProjectFrame | None = None,
    ) -> None:
        self.scene = scene
        self.views = views
        self.config = config if config is not None else PropagationConfig()
        self.project_frame: ProjectFrame = (
            project_frame if project_frame is not None else ProjectFrame()
        )
        self._image_gray_cache: dict[Path, Float64Array] = {}

    @classmethod
    def from_files(
        cls,
        mesh_path: Path,
        colmap_dir: Path | None = None,
        config: PropagationConfig | None = None,
        *,
        reconstruction_path: Path | None = None,
    ) -> RaycastingEngine:
        """Instantiate RaycastingEngine from mesh and reconstruction directories."""
        import importlib

        o3d_mod = importlib.import_module("raylabel._typed.o3d")
        mesh_scene_cls: Any = o3d_mod.MeshScene

        if hasattr(mesh_scene_cls, "from_file") and callable(mesh_scene_cls.from_file):
            scene: RaycasterSceneProtocol = cast(
                RaycasterSceneProtocol, mesh_scene_cls.from_file(mesh_path)
            )
        else:
            scene = cast(RaycasterSceneProtocol, mesh_scene_cls(mesh_path))

        rec_target = reconstruction_path if reconstruction_path is not None else colmap_dir
        if rec_target is None:
            raise ValueError("Either 'reconstruction_path' or 'colmap_dir' must be provided.")

        recon = load_reconstruction(rec_target)
        views: Mapping[str, View] = recon.views
        return cls(scene=scene, views=views, config=config, project_frame=recon.project_frame)

    @classmethod
    def from_odm(
        cls,
        odm_dir: Path,
        config: PropagationConfig | None = None,
        *,
        mesh_path: Path | None = None,
        reconstruction_path: Path | None = None,
    ) -> RaycastingEngine:
        """Instantiate RaycastingEngine from an ODM project directory."""
        paths = resolve_odm_paths(
            odm_dir,
            mesh_path=mesh_path,
            reconstruction_path=reconstruction_path,
        )
        return cls.from_files(paths.mesh_path, paths.reconstruction_path, config=config)

    def raycast_pixels(self, view: View, uv: Points2D) -> tuple[Points3D, BoolMask]:
        """Cast world-space rays through pixel coordinates and intersect against mesh.

        Args:
            view: Camera view originating the rays.
            uv: (N, 2) continuous pixel coordinates.

        Returns:
            (points_3d, hit) where points_3d is (N, 3) world intersection coordinates
            (NaN for misses) and hit is (N,) boolean mask.
        """
        pts_uv = as_points2d(uv)
        if len(pts_uv) == 0:
            return np.empty((0, 3), dtype=np.float64), np.empty(0, dtype=np.bool_)

        origins, directions = view.pixel_rays(pts_uv)
        t_hit = self.scene.cast_rays(origins, directions)
        t_flat = np.asarray(t_hit, dtype=np.float64).reshape(-1)
        hit: BoolMask = np.asarray(np.isfinite(t_flat) & (t_flat > 0.0), dtype=np.bool_)

        points_3d = np.full((len(pts_uv), 3), np.nan, dtype=np.float64)
        if bool(hit.any()):
            points_3d[hit] = origins[hit] + t_flat[hit, None] * directions[hit]
        return points_3d, hit

    def project_and_test_visibility(
        self,
        target: View,
        points_3d: Points3D,
        valid_3d: BoolMask | None = None,
        extra_occlusion_tol: float = 0.0,
    ) -> tuple[Points2D, BoolMask, BoolMask]:
        """Project world points into target view and test line-of-sight occlusion.

        Args:
            target: Destination camera view.
            points_3d: (N, 3) world coordinates.
            valid_3d: Optional (N,) mask of valid points to consider.
            extra_occlusion_tol: Optional extra tolerance added to occlusion eps.

        Returns:
            (uv, visible, in_front) where uv is (N, 2) pixel coordinates,
            visible is (N,) mask of points that are in-front, inside image bounds, and
            unoccluded along reverse line-of-sight rays, and in_front is (N,) mask.
        """
        pts_3d = as_points3d(points_3d)
        n = len(pts_3d)
        if n == 0:
            return (
                np.empty((0, 2), dtype=np.float64),
                np.empty(0, dtype=np.bool_),
                np.empty(0, dtype=np.bool_),
            )

        uv, in_front = target.project(pts_3d)
        if valid_3d is not None:
            in_front = in_front & valid_3d

        in_bounds: BoolMask = in_front & target.in_image(uv)

        visible: BoolMask = np.zeros(n, dtype=np.bool_)
        if bool(in_front.any()):
            cand_pts = pts_3d[in_front]
            o_target = target.center
            vec = cand_pts - o_target[None, :]
            dist = np.asarray(np.linalg.norm(vec, axis=1), dtype=np.float64)
            direction = vec / np.maximum(dist[:, None], 1e-12)
            origins = np.broadcast_to(o_target, cand_pts.shape).copy()
            t_rev = np.asarray(
                self.scene.cast_rays(origins, direction),
                dtype=np.float64,
            ).reshape(-1)
            base_eps = self.config.resolve_occlusion_eps(self.scene.diagonal)
            eps = max(base_eps, extra_occlusion_tol)
            unoccluded_cand: BoolMask = np.asarray(
                ~np.isfinite(t_rev) | (t_rev >= dist - eps),
                dtype=np.bool_,
            )
            unoccluded: BoolMask = np.zeros(n, dtype=np.bool_)
            unoccluded[in_front] = unoccluded_cand
            visible = in_bounds & unoccluded

        return uv, visible, in_front

    def _resolve_scene_z_max(self) -> float:
        """Determine highest elevation (z_max) from scene bounds or camera positions."""
        bounds_attr: Any = getattr(self.scene, "bounds", None)
        if bounds_attr is not None:
            try:
                _, max_b = bounds_attr
                return float(max_b[2])
            except Exception:
                pass
        plane_z_attr: Any = getattr(self.scene, "plane_z", None)
        if plane_z_attr is not None:
            try:
                return float(plane_z_attr)
            except Exception:
                pass
        verts_attr: Any = getattr(self.scene, "vertices", None)
        if verts_attr is not None:
            try:
                verts: Any = np.asarray(verts_attr)
                if len(verts) > 0:
                    return float(np.max(verts[:, 2]))
            except Exception:
                pass
        cam_zs = [float(v.center[2]) for v in self.views.values()]
        return max(cam_zs) if cam_zs else 100.0

    def _raycast_polygon_depth_core(
        self,
        source_view: View,
        ring_uv: Points2D,
        densified_uv: Points2D,
    ) -> tuple[Points3D, BoolMask, Float64Array | None]:
        """Cast perimeter rays with interior depth-core and local tangent-plane clamping."""
        points_3d, hit = self.raycast_pixels(source_view, densified_uv)
        if self.config.rectify_mode == "none" or len(densified_uv) == 0:
            return points_3d, hit, None

        if len(ring_uv) == 0:
            return points_3d, hit, None

        u_min = float(np.min(ring_uv[:, 0]))
        v_min = float(np.min(ring_uv[:, 1]))
        u_max = float(np.max(ring_uv[:, 0]))
        v_max = float(np.max(ring_uv[:, 1]))

        u_core: Float64Array = np.linspace(
            u_min + 0.15 * (u_max - u_min), u_max - 0.15 * (u_max - u_min), 7, dtype=np.float64
        )
        v_core: Float64Array = np.linspace(
            v_min + 0.15 * (v_max - v_min), v_max - 0.15 * (v_max - v_min), 7, dtype=np.float64
        )
        uu, vv = np.meshgrid(u_core, v_core)
        uu_flat: Float64Array = np.asarray(uu, dtype=np.float64).reshape(-1)
        vv_flat: Float64Array = np.asarray(vv, dtype=np.float64).reshape(-1)
        core_uv: Points2D = np.ascontiguousarray(
            np.column_stack([uu_flat, vv_flat]), dtype=np.float64
        )

        origins_c, dirs_c = source_view.pixel_rays(core_uv)
        t_c_raw = self.scene.cast_rays(origins_c, dirs_c)
        t_c = np.asarray(t_c_raw, dtype=np.float64).reshape(-1)
        valid_c: BoolMask = np.asarray(np.isfinite(t_c) & (t_c > 0.0), dtype=np.bool_)

        origins_p, dirs_p = source_view.pixel_rays(densified_uv)
        t_p = np.full(len(densified_uv), np.inf, dtype=np.float64)
        if bool(hit.any()):
            t_p[hit] = np.linalg.norm(points_3d[hit] - origins_p[hit], axis=1)

        if int(np.count_nonzero(valid_c)) >= 3:
            t_valid = t_c[valid_c]
            pts_valid = origins_c[valid_c] + t_c[valid_c, None] * dirs_c[valid_c]
        else:
            valid_p = np.isfinite(t_p) & (t_p > 0.0)
            if int(np.count_nonzero(valid_p)) < 3:
                return points_3d, hit, None
            t_valid = t_p[valid_p]
            pts_valid = points_3d[valid_p]

        if len(t_valid) < 3:
            return points_3d, hit, None

        t_fg = float(np.percentile(t_valid, 25.0))
        p60 = float(np.percentile(t_valid, 60.0))
        mask_fg = t_valid <= p60
        if not np.any(mask_fg):
            mask_fg = np.ones(len(t_valid), dtype=np.bool_)

        pts_fg = pts_valid[mask_fg]
        pts_fg_t = t_valid[mask_fg]

        fg_anchor = np.asarray(np.median(pts_fg, axis=0), dtype=np.float64)
        mad = float(np.median(np.abs(pts_fg_t - np.median(pts_fg_t))))
        sigma_t = max(0.25, 1.4826 * mad, 0.02 * t_fg)

        d_center_unnorm = fg_anchor - source_view.center
        norm_c = float(np.linalg.norm(d_center_unnorm))
        d_center = d_center_unnorm / (norm_c if norm_c > 1e-12 else 1.0)
        n_reg = -d_center
        n_plane = n_reg

        if len(pts_fg) >= 3:
            centered = pts_fg - fg_anchor[None, :]
            _, _, vh_raw = np.linalg.svd(centered, full_matrices=False)
            vh: Float64Array = np.asarray(vh_raw, dtype=np.float64)
            n_svd: Float64Array = np.asarray(vh[-1], dtype=np.float64)
            norm_svd = float(np.linalg.norm(n_svd))
            if norm_svd > 1e-12:
                n_svd = n_svd / norm_svd
            if float(np.dot(n_svd, d_center)) > 0.0:
                n_svd = -n_svd
            dot_val = float(np.dot(n_svd, d_center))
            if abs(dot_val) >= 0.35:
                blend: Float64Array = np.asarray(0.5 * n_svd + 0.5 * n_reg, dtype=np.float64)
                blend_norm = float(np.linalg.norm(blend))
                if blend_norm > 1e-12:
                    n_plane = blend / blend_norm

        for i in range(len(densified_uv)):
            if not hit[i] or t_p[i] > t_fg + 2.0 * sigma_t or t_p[i] < t_fg - 3.0 * sigma_t:
                denom = float(np.dot(dirs_p[i], n_plane))
                if abs(denom) > 1e-6:
                    t_plane = float(np.dot(fg_anchor - origins_p[i], n_plane) / denom)
                    t_clamped = float(np.clip(t_plane, 0.5 * t_fg, 1.5 * t_fg))
                else:
                    t_clamped = t_fg
                points_3d[i] = origins_p[i] + t_clamped * dirs_p[i]
                hit[i] = True

        return points_3d, hit, fg_anchor

    def _load_gray_image(self, image_path: Path) -> Float64Array | None:
        """Load an image file as 2D float64 grayscale array in range [0, 1] with LRU-16 cache."""
        if image_path in self._image_gray_cache:
            return self._image_gray_cache[image_path]
        if not image_path.is_file():
            return None
        try:
            with Image.open(image_path) as im:
                gray = im.convert("L")
                arr: Float64Array = np.asarray(gray, dtype=np.float64) / 255.0
            if len(self._image_gray_cache) >= 16:
                first_key = next(iter(self._image_gray_cache))
                del self._image_gray_cache[first_key]
            self._image_gray_cache[image_path] = arr
            return arr
        except Exception:
            return None

    def _refine_points_with_patch_matching(
        self,
        source_image_name: str,
        source_ring_uv: Points2D,
        target_image_name: str,
        target_points: Points2D,
        target_width: int,
        target_height: int,
    ) -> tuple[Points2D, tuple[float, float]]:
        """Refine target points via normalized cross-correlation visual patch alignment."""
        if self.config.images_dir is None or len(target_points) < 2 or len(source_ring_uv) < 2:
            return target_points, (0.0, 0.0)

        src_path = self.config.images_dir / Path(source_image_name).name
        tgt_path = self.config.images_dir / Path(target_image_name).name

        if not src_path.is_file():
            for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
                cand = src_path.with_suffix(ext)
                if cand.is_file():
                    src_path = cand
                    break
        if not tgt_path.is_file():
            for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
                cand = tgt_path.with_suffix(ext)
                if cand.is_file():
                    tgt_path = cand
                    break

        img_s = self._load_gray_image(src_path)
        img_t = self._load_gray_image(tgt_path)
        if img_s is None or img_t is None:
            return target_points, (0.0, 0.0)

        sh, sw = img_s.shape
        su_min, sv_min = np.min(source_ring_uv, axis=0)
        su_max, sv_max = np.max(source_ring_uv, axis=0)
        sx0 = int(np.clip(int(np.floor(su_min)), 0, sw - 1))
        sy0 = int(np.clip(int(np.floor(sv_min)), 0, sh - 1))
        sx1 = int(np.clip(int(np.ceil(su_max)), sx0 + 1, sw))
        sy1 = int(np.clip(int(np.ceil(sv_max)), sy0 + 1, sh))

        th_img, tw_img = img_t.shape
        tu_min, tv_min = np.min(target_points, axis=0)
        tu_max, tv_max = np.max(target_points, axis=0)
        tx0 = int(np.clip(int(np.floor(tu_min)), 0, tw_img - 1))
        ty0 = int(np.clip(int(np.floor(tv_min)), 0, th_img - 1))
        tx1 = int(np.clip(int(np.ceil(tu_max)), tx0 + 1, tw_img))
        ty1 = int(np.clip(int(np.ceil(tv_max)), ty0 + 1, th_img))

        if sx1 - sx0 < 4 or sy1 - sy0 < 4 or tx1 - tx0 < 4 or ty1 - ty0 < 4:
            return target_points, (0.0, 0.0)

        src_patch = img_s[sy0:sy1, sx0:sx1]
        tw = tx1 - tx0
        th = ty1 - ty0

        if float(np.var(src_patch)) < 1e-6:
            return target_points, (0.0, 0.0)

        if max(tw, th) > 48:
            scale = 48.0 / float(max(tw, th))
            tw_s = max(4, round(tw * scale))
            th_s = max(4, round(th * scale))
        else:
            scale = 1.0
            tw_s = tw
            th_s = th

        src_patch_u8 = (np.clip(src_patch, 0.0, 1.0) * 255.0).astype(np.uint8)
        tmpl_pil = Image.fromarray(src_patch_u8).resize(
            (tw_s, th_s), resample=Image.Resampling.BILINEAR
        )
        tmpl = np.asarray(tmpl_pil, dtype=np.float64) / 255.0

        if float(np.var(tmpl)) < 1e-6:
            return target_points, (0.0, 0.0)

        gy_s = np.zeros_like(tmpl)
        gx_s = np.zeros_like(tmpl)
        if tmpl.shape[0] > 1:
            gy_s[1:-1, :] = 0.5 * (tmpl[2:, :] - tmpl[:-2, :])
        if tmpl.shape[1] > 1:
            gx_s[:, 1:-1] = 0.5 * (tmpl[:, 2:] - tmpl[:, :-2])
        tmpl_g = np.hypot(gx_s, gy_s)

        std_ti = float(np.std(tmpl))
        std_tg = float(np.std(tmpl_g))
        has_ti = std_ti > 1e-6
        has_tg = std_tg > 1e-6
        if not has_ti and not has_tg:
            return target_points, (0.0, 0.0)

        norm_ti = (tmpl - np.mean(tmpl)) / (std_ti if has_ti else 1.0)
        norm_tg = (tmpl_g - np.mean(tmpl_g)) / (std_tg if has_tg else 1.0)

        radius = min(self.config.rectify_search_radius_px, max(16, int(max(tw, th) * 0.75)))
        radius_s = max(4, round(radius * scale)) if scale < 1.0 else radius

        crop_x0 = max(0, tx0 - radius - 2)
        crop_y0 = max(0, ty0 - radius - 2)
        crop_x1 = min(tw_img, tx1 + radius + 2)
        crop_y1 = min(th_img, ty1 + radius + 2)
        crop = img_t[crop_y0:crop_y1, crop_x0:crop_x1]

        if scale < 1.0:
            crop_w = max(4, round(crop.shape[1] * scale))
            crop_h = max(4, round(crop.shape[0] * scale))
            crop_pil = Image.fromarray((np.clip(crop, 0.0, 1.0) * 255.0).astype(np.uint8))
            search_img = (
                np.asarray(
                    crop_pil.resize((crop_w, crop_h), resample=Image.Resampling.BILINEAR),
                    dtype=np.float64,
                )
                / 255.0
            )
            base_x = float(tx0 - crop_x0) * scale
            base_y = float(ty0 - crop_y0) * scale
        else:
            search_img = crop
            base_x = float(tx0 - crop_x0)
            base_y = float(ty0 - crop_y0)

        gy_c = np.zeros_like(search_img)
        gx_c = np.zeros_like(search_img)
        if search_img.shape[0] > 1:
            gy_c[1:-1, :] = 0.5 * (search_img[2:, :] - search_img[:-2, :])
        if search_img.shape[1] > 1:
            gx_c[:, 1:-1] = 0.5 * (search_img[:, 2:] - search_img[:, :-2])
        grad_search = np.hypot(gx_c, gy_c)

        zero_shift_score = -1.0
        x0_0 = round(base_x)
        y0_0 = round(base_y)
        if (
            x0_0 >= 0
            and y0_0 >= 0
            and x0_0 + tw_s <= search_img.shape[1]
            and y0_0 + th_s <= search_img.shape[0]
        ):
            cand_i0 = search_img[y0_0 : y0_0 + th_s, x0_0 : x0_0 + tw_s]
            cand_g0 = grad_search[y0_0 : y0_0 + th_s, x0_0 : x0_0 + tw_s]
            std_ci0 = float(np.std(cand_i0))
            std_cg0 = float(np.std(cand_g0))
            has_ci0 = std_ci0 > 1e-6
            has_cg0 = std_cg0 > 1e-6
            c_i0 = (
                float(np.mean(norm_ti * ((cand_i0 - np.mean(cand_i0)) / std_ci0)))
                if (has_ti and has_ci0)
                else 0.0
            )
            c_g0 = (
                float(np.mean(norm_tg * ((cand_g0 - np.mean(cand_g0)) / std_cg0)))
                if (has_tg and has_cg0)
                else 0.0
            )
            if has_ti and has_tg and has_ci0 and has_cg0:
                zero_shift_score = 0.5 * c_i0 + 0.5 * c_g0
            elif has_ti and has_ci0:
                zero_shift_score = c_i0
            elif has_tg and has_cg0:
                zero_shift_score = c_g0

        best_score = -1.0
        best_du = 0.0
        best_dv = 0.0

        for dv_s in range(-radius_s, radius_s + 1):
            for du_s in range(-radius_s, radius_s + 1):
                cx = round(base_x + du_s)
                cy = round(base_y + dv_s)
                if (
                    cx < 0
                    or cy < 0
                    or cx + tw_s > search_img.shape[1]
                    or cy + th_s > search_img.shape[0]
                ):
                    continue
                cand_i = search_img[cy : cy + th_s, cx : cx + tw_s]
                cand_g = grad_search[cy : cy + th_s, cx : cx + tw_s]
                std_ci = float(np.std(cand_i))
                std_cg = float(np.std(cand_g))
                has_ci = std_ci > 1e-6
                has_cg = std_cg > 1e-6
                if not has_ci and not has_cg:
                    continue
                c_i = (
                    float(np.mean(norm_ti * ((cand_i - np.mean(cand_i)) / std_ci)))
                    if (has_ti and has_ci)
                    else 0.0
                )
                c_g = (
                    float(np.mean(norm_tg * ((cand_g - np.mean(cand_g)) / std_cg)))
                    if (has_tg and has_cg)
                    else 0.0
                )
                if has_ti and has_tg and has_ci and has_cg:
                    raw_corr = 0.5 * c_i + 0.5 * c_g
                elif has_ti and has_ci:
                    raw_corr = c_i
                elif has_tg and has_cg:
                    raw_corr = c_g
                else:
                    continue

                du_orig = float(du_s / scale)
                dv_orig = float(dv_s / scale)
                dist_sq = du_orig**2 + dv_orig**2
                prior = float(np.exp(-0.15 * dist_sq / max(1.0, float(radius**2))))
                score = raw_corr * prior
                if score > best_score:
                    best_score = score
                    best_du = du_orig
                    best_dv = dv_orig

        if best_score >= self.config.rectify_min_corr and best_score > zero_shift_score + 0.02:
            best_du_round = float(round(best_du))
            best_dv_round = float(round(best_dv))
            shifted = target_points + np.array([best_du_round, best_dv_round], dtype=np.float64)
            shifted[:, 0] = np.clip(shifted[:, 0], 0.0, float(target_width))
            shifted[:, 1] = np.clip(shifted[:, 1], 0.0, float(target_height))
            if self.config.task_type == "bbox" and len(target_points) == 2:
                shifted = ring_to_bbox_points(shifted)
            return shifted, (best_du_round, best_dv_round)

        return target_points, (0.0, 0.0)

    def _propagate_3d_points_to_views(
        self,
        pts_3d: Points3D,
        polygon: PolygonShape,
        source_image: str,
        skip_view: str | None = None,
        fg_anchor_3d: Float64Array | None = None,
        source_view: View | None = None,
        source_ring_uv: Points2D | None = None,
    ) -> dict[str, list[PolygonShape]]:
        gid = polygon.group_id
        link_id = polygon.link_id
        results: dict[str, list[PolygonShape]] = {}

        extra_tol = 0.0
        if (
            self.config.rectify_mode in ("depth", "depth+patch")
            and fg_anchor_3d is not None
            and len(pts_3d) > 0
        ):
            r_obj = float(
                np.percentile(np.linalg.norm(pts_3d - fg_anchor_3d[None, :], axis=1), 75.0)
            )
            extra_tol = 1.5 * r_obj

        for target_name, target_view in self.views.items():
            if skip_view is not None and target_name == skip_view:
                continue

            uv_all, visible, in_front = self.project_and_test_visibility(
                target_view, pts_3d, extra_occlusion_tol=extra_tol
            )
            if int(np.count_nonzero(visible)) < 3:
                continue

            if int(np.count_nonzero(in_front)) < 3:
                continue
            ref_area = ring_area(uv_all[in_front])
            if ref_area <= 0.0:
                continue

            uv_vis = uv_all[visible]
            bbox = (0.0, 0.0, float(target_view.width), float(target_view.height))
            runs = cyclic_runs(visible)

            clipped_rings: list[Points2D] = []
            if bool(visible.all()):
                clipped_rings = clip_ring(uv_vis, bbox, min_area=1.0)
            elif len(runs) == 1:
                ring_cand = take_cyclic(uv_all, runs[0])
                clipped_rings = clip_ring(ring_cand, bbox, min_area=1.0)
            else:
                runs_ge3 = [r for r in runs if (r[1] - r[0]) >= 3]
                if runs_ge3:
                    for run in runs_ge3:
                        ring_cand = take_cyclic(uv_all, run)
                        parts = clip_ring(ring_cand, bbox, min_area=1.0)
                        clipped_rings.extend(parts)
                else:
                    if len(uv_vis) >= 3:
                        clipped_rings = clip_ring(uv_vis, bbox, min_area=1.0)

            if not clipped_rings:
                continue

            vis_area = union_area(clipped_rings)
            if (vis_area / ref_area) < self.config.min_visible_ratio:
                continue

            target_polys: list[PolygonShape] = []
            for r in clipped_rings:
                simplified = simplify_ring(r, self.config.simplify_tol_px)
                if len(simplified) < 3:
                    continue
                new_flags = dict(polygon.flags)
                new_flags["propagated"] = True
                if self.config.task_type == "bbox":
                    pts_out = ring_to_bbox_points(simplified)
                    st_out: ShapeType = "rectangle"
                else:
                    pts_out = simplified
                    st_out = "polygon"

                if (
                    self.config.rectify_mode == "depth+patch"
                    and self.config.images_dir is not None
                    and source_ring_uv is not None
                ):
                    pts_out, _ = self._refine_points_with_patch_matching(
                        source_image_name=source_image,
                        source_ring_uv=source_ring_uv,
                        target_image_name=target_name,
                        target_points=pts_out,
                        target_width=target_view.width,
                        target_height=target_view.height,
                    )

                target_polys.append(
                    PolygonShape(
                        label=polygon.label,
                        points=pts_out,
                        group_id=gid,
                        description=polygon.description,
                        flags=new_flags,
                        link_id=link_id,
                        source_image=source_image,
                        shape_type=st_out,
                    )
                )

            if target_polys:
                results[target_name] = target_polys

        return results

    def propagate_polygon(
        self,
        source_name: str,
        polygon: PolygonShape,
    ) -> dict[str, list[PolygonShape]]:
        """Propagate a polygon from source view onto all other views via mesh raycasting."""
        if source_name not in self.views:
            raise KeyError(f"Source view {source_name!r} not found in engine views.")

        ring_uv = polygon.ring_points()
        densified = densify_ring(ring_uv, self.config.densify_step_px)
        source_view = self.views[source_name]

        points_3d, hit, fg_anchor = self._raycast_polygon_depth_core(
            source_view, ring_uv, densified
        )
        if int(np.count_nonzero(hit)) < 3:
            return {}

        pts_3d = points_3d[hit]

        link_id = polygon.link_id if polygon.link_id else new_link_id()
        gid = polygon.group_id if polygon.group_id is not None else group_id_for_link(link_id)
        polygon.link_id = link_id
        polygon.group_id = gid

        return self._propagate_3d_points_to_views(
            pts_3d=pts_3d,
            polygon=polygon,
            source_image=source_name,
            skip_view=source_name,
            fg_anchor_3d=fg_anchor,
            source_view=source_view,
            source_ring_uv=ring_uv,
        )

    def rectify_shape_on_target(
        self,
        target_name: str,
        target_poly: PolygonShape,
        source_name: str | None = None,
        source_poly: PolygonShape | None = None,
        images_dir: Path | None = None,
    ) -> tuple[PolygonShape, tuple[float, float]]:
        """Rectify a single bounding box or polygon annotation on a target view.

        Uses interior depth-core raycasting and local visual patch alignment
        against the source view (if provided) or snaps to local image gradients.

        Returns:
            (rectified_shape, (dx, dy)) where (dx, dy) is the pixel displacement vector.
        """
        eff_images_dir = images_dir if images_dir is not None else self.config.images_dir
        eff_mode: RectifyMode = "depth+patch" if eff_images_dir is not None else "depth"

        orig_pts = target_poly.ring_points()
        orig_c = np.mean(orig_pts, axis=0) if len(orig_pts) > 0 else np.zeros(2, dtype=np.float64)

        old_mode = self.config.rectify_mode
        old_dir = self.config.images_dir
        self.config.rectify_mode = eff_mode
        self.config.images_dir = eff_images_dir

        try:
            if source_name is not None and source_name in self.views and source_poly is not None:
                res = self.propagate_polygon(source_name, source_poly)
                if target_name in res and len(res[target_name]) > 0:
                    new_poly = res[target_name][0]
                    new_poly.link_id = target_poly.link_id
                    new_poly.group_id = target_poly.group_id
                    new_poly.flags = dict(target_poly.flags)
                    new_poly.description = target_poly.description
                    new_poly.extra = dict(target_poly.extra)
                    new_c = np.mean(new_poly.ring_points(), axis=0)
                    dx = float(new_c[0] - orig_c[0])
                    dy = float(new_c[1] - orig_c[1])
                    return new_poly, (dx, dy)

            # Fallback (when source_poly is not available or did not project to target_name):
            if target_name in self.views:
                target_view = self.views[target_name]
                ring_uv = target_poly.ring_points()
                densified = densify_ring(ring_uv, self.config.densify_step_px)
                points_3d, hit, _ = self._raycast_polygon_depth_core(
                    target_view, ring_uv, densified
                )
                if int(np.count_nonzero(hit)) >= 3:
                    pts_3d = points_3d[hit]
                    uv_proj, in_front = target_view.project(pts_3d)
                    if int(np.count_nonzero(in_front)) >= 3:
                        if self.config.task_type == "bbox":
                            new_pts = ring_to_bbox_points(uv_proj[in_front])
                            st_out: ShapeType = "rectangle"
                        else:
                            new_pts = simplify_ring(uv_proj[in_front], self.config.simplify_tol_px)
                            st_out = "polygon"

                        if eff_images_dir is not None and self.config.rectify_mode == "depth+patch":
                            tgt_path = eff_images_dir / Path(target_name).name
                            img_t = self._load_gray_image(tgt_path)
                            if img_t is not None:
                                snap_pts = (
                                    bbox_to_ring_points(new_pts)
                                    if st_out == "rectangle"
                                    else new_pts
                                )
                                best_snap_du = 0.0
                                best_snap_dv = 0.0
                                best_grad_score = -1.0
                                gy_t = np.zeros_like(img_t)
                                gx_t = np.zeros_like(img_t)
                                if img_t.shape[0] > 1:
                                    gy_t[1:-1, :] = 0.5 * (img_t[2:, :] - img_t[:-2, :])
                                if img_t.shape[1] > 1:
                                    gx_t[:, 1:-1] = 0.5 * (img_t[:, 2:] - img_t[:, :-2])
                                grad_t = np.hypot(gx_t, gy_t)

                                h_t, w_t = img_t.shape
                                for dv in range(-8, 9):
                                    for du in range(-8, 9):
                                        sp = snap_pts + np.array([du, dv], dtype=np.float64)
                                        if np.any(sp[:, 0] < 0) or np.any(sp[:, 0] >= w_t):
                                            continue
                                        if np.any(sp[:, 1] < 0) or np.any(sp[:, 1] >= h_t):
                                            continue
                                        coords_x = np.clip(
                                            np.round(sp[:, 0]).astype(int), 0, w_t - 1
                                        )
                                        coords_y = np.clip(
                                            np.round(sp[:, 1]).astype(int), 0, h_t - 1
                                        )
                                        mean_g = float(np.mean(grad_t[coords_y, coords_x]))
                                        prior = float(np.exp(-0.15 * (du**2 + dv**2) / 64.0))
                                        score = mean_g * prior
                                        if score > best_grad_score:
                                            best_grad_score = score
                                            best_snap_du = float(du)
                                            best_snap_dv = float(dv)

                                if best_snap_du != 0.0 or best_snap_dv != 0.0:
                                    new_pts = new_pts + np.array(
                                        [best_snap_du, best_snap_dv], dtype=np.float64
                                    )
                                    new_pts[:, 0] = np.clip(
                                        new_pts[:, 0], 0.0, float(target_view.width)
                                    )
                                    new_pts[:, 1] = np.clip(
                                        new_pts[:, 1], 0.0, float(target_view.height)
                                    )
                                    if st_out == "rectangle":
                                        new_pts = ring_to_bbox_points(new_pts)

                        new_poly = PolygonShape(
                            label=target_poly.label,
                            points=new_pts,
                            group_id=target_poly.group_id,
                            description=target_poly.description,
                            flags=dict(target_poly.flags),
                            link_id=target_poly.link_id,
                            source_image=target_poly.source_image,
                            extra=dict(target_poly.extra),
                            shape_type=st_out,
                        )
                        new_c = np.mean(new_poly.ring_points(), axis=0)
                        dx = float(new_c[0] - orig_c[0])
                        dy = float(new_c[1] - orig_c[1])
                        return new_poly, (dx, dy)

            return target_poly, (0.0, 0.0)
        finally:
            self.config.rectify_mode = old_mode
            self.config.images_dir = old_dir

    def propagate_ortho_polygon(
        self,
        ortho_tif: Path,
        polygon: PolygonShape,
    ) -> dict[str, list[PolygonShape]]:
        """Propagate a polygon annotated on an orthophoto onto raw UAV camera views via vertical raycasting.

        1. Reads geotransform (x0, res_x, rot_x, y0, rot_y, res_y).
        2. Densifies the polygon ring in ortho pixel coordinates.
        3. Converts ortho pixels (u, v) to world (X, Y) coordinates.
        4. Casts vertical downward rays (direction [0, 0, -1]) from z_max + 10.0 to find surface hits.
        5. Projects 3D surface points into each raw UAV view with reverse line-of-sight occlusion culling.
        """
        if not ortho_tif.exists():
            raise FileNotFoundError(f"Orthophoto raster not found at {ortho_tif}")

        x0, res_x, rot_x, y0, rot_y, res_y = read_geotransform(ortho_tif)

        densified = densify_ring(polygon.ring_points(), self.config.densify_step_px)
        if len(densified) < 3:
            return {}

        u = densified[:, 0]
        v = densified[:, 1]
        x_world = x0 + u * res_x + v * rot_x
        y_world = y0 + u * rot_y + v * res_y

        if self.project_frame.has_offset():
            x_world = x_world - self.project_frame.offset_xyz[0]
            y_world = y_world - self.project_frame.offset_xyz[1]

        z_max = self._resolve_scene_z_max()
        z_start = z_max + 10.0

        origins: Points3D = np.ascontiguousarray(
            np.column_stack([x_world, y_world, np.full_like(x_world, z_start)]),
            dtype=np.float64,
        )
        directions: Points3D = np.ascontiguousarray(
            np.tile(np.array([0.0, 0.0, -1.0], dtype=np.float64), (len(x_world), 1)),
            dtype=np.float64,
        )

        t_hit = self.scene.cast_rays(origins, directions)
        t_flat = np.asarray(t_hit, dtype=np.float64).reshape(-1)
        hit: BoolMask = np.asarray(np.isfinite(t_flat) & (t_flat > 0.0), dtype=np.bool_)

        if int(np.count_nonzero(hit)) < 3:
            return {}

        pts_3d: Points3D = np.ascontiguousarray(
            origins[hit] + t_flat[hit, None] * directions[hit],
            dtype=np.float64,
        )

        link_id = polygon.link_id if polygon.link_id else new_link_id()
        gid = polygon.group_id if polygon.group_id is not None else group_id_for_link(link_id)
        polygon.link_id = link_id
        polygon.group_id = gid

        return self._propagate_3d_points_to_views(
            pts_3d=pts_3d,
            polygon=polygon,
            source_image=ortho_tif.name,
            skip_view=None,
            source_ring_uv=polygon.ring_points(),
        )


def _resolve_view_key(views: Mapping[str, Any], json_path: Path, sc: Sidecar) -> str | None:
    """Match a sidecar JSON document to a view key in ``views``."""
    return resolve_view_key(views, json_path, sidecar=sc)


def propagate_dataset(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None = None,
    ortho_path: Path | None = None,
    task_type: TaskType | None = None,
    rectify_mode: RectifyMode | None = None,
) -> dict[str, int]:
    """Propagate manual polygon annotations across all views in a dataset.

    Iterates over all existing sidecar .json files (and optionally an orthophoto
    sidecar), propagates all manual (`not poly.propagated`) polygons across all target
    views, merges them into target sidecar JSONs via load_or_create_sidecar,
    merge_propagated, and write_sidecar (and updates the source sidecar with
    link_id / group_id).

    Returns:
        Summary counts `{"source_polygons": ..., "propagated_shapes": ..., "updated_sidecars": ...}`.
    """
    if task_type is not None:
        engine.config.task_type = task_type
    if rectify_mode is not None:
        engine.config.rectify_mode = rectify_mode
    if engine.config.images_dir is None:
        engine.config.images_dir = images_dir

    json_paths = discover_sidecar_paths(images_dir, annotations_dir=annotations_dir)

    manifest: Any | None = None
    allowed_images: set[str] | None = None
    if engine.config.split_file is not None:
        from raylabel.training.spatial_split import load_spatial_split

        manifest = load_spatial_split(engine.config.split_file)
        allowed_images = manifest.active_images(engine.config.split)

    loaded_sidecars: dict[Path, Sidecar] = {}
    modified_paths: set[Path] = set()
    total_source_polygons = 0
    total_propagated_shapes = 0

    # First pass: load sidecars corresponding to images
    sidecars_by_view: list[tuple[str, Path, Sidecar]] = []
    for jp in json_paths:
        try:
            sc = load_sidecar(jp)
        except Exception as exc:
            logger.warning("Skipping unparseable sidecar %s: %s", jp.name, exc)
            continue
        v_key = _resolve_view_key(engine.views, jp, sc)
        if v_key is not None:
            loaded_sidecars[jp] = sc
            sidecars_by_view.append((v_key, jp, sc))

    # Second pass: check for orthophoto annotation if provided or present
    ortho_tif: Path | None = None
    ortho_json: Path | None = None
    if ortho_path is not None:
        if not ortho_path.exists():
            raise FileNotFoundError(f"Orthophoto file not found at {ortho_path}")
        if ortho_path.suffix.lower() == ".json":
            ortho_json = ortho_path
            for ext in (".tif", ".tiff"):
                cand = ortho_path.with_suffix(ext)
                if cand.exists():
                    ortho_tif = cand
                    break
            if ortho_tif is None:
                ortho_tif = ortho_path.with_suffix(".tif")
        else:
            ortho_tif = ortho_path
            sc_p = sidecar_path(ortho_tif, annotations_dir=annotations_dir)
            if sc_p.exists():
                ortho_json = sc_p
            elif ortho_tif.with_suffix(".json").exists():
                ortho_json = ortho_tif.with_suffix(".json")
            else:
                ortho_json = sc_p
    else:
        # Auto-detect ortho.tif / orthophoto.tif if present
        for stem in ("ortho", "orthophoto", "orthomosaic"):
            for ext in (".tif", ".tiff"):
                cand_tif = images_dir / f"{stem}{ext}"
                cand_sc = sidecar_path(cand_tif, annotations_dir=annotations_dir)
                cand_json = cand_sc if cand_sc.exists() else images_dir / f"{stem}.json"
                if cand_tif.exists() and cand_json.exists():
                    ortho_tif = cand_tif
                    ortho_json = cand_json
                    break
            if ortho_tif is not None:
                break

    # Propagate from orthophoto if available
    if (
        ortho_tif is not None
        and ortho_tif.exists()
        and ortho_json is not None
        and ortho_json.exists()
    ):
        sc_path = ortho_json
        try:
            ortho_sc = load_sidecar(sc_path)
            loaded_sidecars[sc_path] = ortho_sc
            ortho_dirty = False
            for poly in list(ortho_sc.polygons):
                if poly.propagated:
                    continue
                total_source_polygons += 1
                propagated_by_target = engine.propagate_ortho_polygon(ortho_tif, poly)
                ortho_dirty = True

                for target_name, target_shapes in propagated_by_target.items():
                    if not target_shapes:
                        continue
                    if manifest is not None:
                        tgt_split = manifest.split_for_image(target_name)
                        if tgt_split is None or tgt_split == "buffer":
                            continue
                        if engine.config.split is not None and tgt_split != engine.config.split:
                            continue
                    total_propagated_shapes += len(target_shapes)
                    target_view = engine.views[target_name]
                    target_img_p = images_dir / target_name
                    target_sc_p = resolve_sidecar_path(
                        target_name, images_dir=images_dir, annotations_dir=annotations_dir
                    )

                    if target_sc_p not in loaded_sidecars:
                        target_sc = load_or_create_sidecar(
                            target_sc_p,
                            target_img_p,
                            width=target_view.width,
                            height=target_view.height,
                        )
                        loaded_sidecars[target_sc_p] = target_sc
                    else:
                        target_sc = loaded_sidecars[target_sc_p]

                    assert poly.link_id is not None
                    merge_propagated(target_sc, poly.link_id, target_shapes)
                    modified_paths.add(target_sc_p)

            if ortho_dirty:
                modified_paths.add(sc_path)
        except Exception as exc:
            logger.warning("Orthophoto propagation failed for %s: %s", sc_path.name, exc)

    for source_name, source_jp, source_sc in sidecars_by_view:
        if manifest is not None and allowed_images is not None:
            if source_name in manifest.buffer_excluded_images or source_name not in allowed_images:
                continue
            src_split = manifest.split_for_image(source_name)
            if src_split is None or src_split == "buffer":
                continue
        else:
            src_split = None

        excluded_indices: set[int] = set()
        if manifest is not None and hasattr(manifest, "excluded_shape_indices"):
            ex_map = manifest.excluded_shape_indices
            for k in (source_name, Path(source_name).name, source_jp.stem, source_jp.name):
                if k in ex_map:
                    excluded_indices.update(ex_map[k])

        source_dirty = False
        for s_idx, poly in enumerate(source_sc.polygons):
            if poly.propagated:
                continue
            if s_idx in excluded_indices:
                continue

            total_source_polygons += 1
            propagated_by_target = engine.propagate_polygon(source_name, poly)
            # Propagate updated link_id and group_id on source poly
            source_dirty = True

            for target_name, target_shapes in propagated_by_target.items():
                if not target_shapes:
                    continue
                if manifest is not None and src_split is not None:
                    tgt_split = manifest.split_for_image(target_name)
                    if tgt_split != src_split:
                        continue
                total_propagated_shapes += len(target_shapes)
                target_view = engine.views[target_name]
                target_img_p = images_dir / target_name
                target_sc_p = resolve_sidecar_path(
                    target_name, images_dir=images_dir, annotations_dir=annotations_dir
                )

                if target_sc_p not in loaded_sidecars:
                    target_sc = load_or_create_sidecar(
                        target_sc_p,
                        target_img_p,
                        width=target_view.width,
                        height=target_view.height,
                    )
                    loaded_sidecars[target_sc_p] = target_sc
                else:
                    target_sc = loaded_sidecars[target_sc_p]

                assert poly.link_id is not None
                merge_propagated(target_sc, poly.link_id, target_shapes)
                modified_paths.add(target_sc_p)

        if source_dirty:
            modified_paths.add(source_jp)

    for p in modified_paths:
        sync_save_sidecar(
            loaded_sidecars[p],
            p,
            images_dir=images_dir,
            annotations_dir=annotations_dir,
        )

    return {
        "source_polygons": total_source_polygons,
        "propagated_shapes": total_propagated_shapes,
        "updated_sidecars": len(modified_paths),
    }
