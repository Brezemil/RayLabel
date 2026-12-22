"""Raycast-based polygon annotation propagation across calibrated camera views."""

from __future__ import annotations

import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol, cast

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

from raylabel._typed.odm import ProjectFrame, load_reconstruction, resolve_odm_paths
from raylabel._typed.raster import read_geotransform
from raylabel._typed.shapes import consolidate_clipped_ring, ring_area, simplify_ring
from raylabel.annotation.sidecar import (
    PolygonShape,
    ShapeType,
    Sidecar,
    TaskMode,
    discover_sidecar_paths,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    mask_dict_to_polygon_shape,
    merge_propagated,
    new_link_id,
    resolve_annotations_dir,
    resolve_sidecar_path,
    resolve_view_key,
    ring_to_bbox_points,
    write_sidecar,
)
from raylabel.camera import View
from raylabel.geometry import (
    clip_polygon_3d_near_plane,
    cyclic_runs,
    densify_ring,
    points_in_ring,
    take_cyclic,
)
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


RectifyMode = Literal["none", "depth", "depth+patch"]


@dataclass(slots=True)
class PropagationConfig:
    """Configuration parameters for 3D polygon propagation and occlusion culling."""

    densify_step_px: float = 10.0
    simplify_tol_px: float = 1.0
    min_visible_ratio: float = 0.30
    occlusion_eps_scale: float = 1e-3
    occlusion_eps: float | None = None
    task_type: TaskMode = "auto"
    rectify_mode: RectifyMode = "none"
    rectify_search_radius_px: int = 48
    rectify_min_corr: float = 0.25
    images_dir: Path | None = None

    def resolve_occlusion_eps(self, scene_diagonal: float, ray_dist: float | None = None) -> float:
        """Return explicit occlusion margin or bounded margin relative to scene and ray depth."""
        if self.occlusion_eps is not None:
            return self.occlusion_eps
        diag_eps = min(0.15, float(scene_diagonal) * self.occlusion_eps_scale)
        if ray_dist is not None:
            return max(1e-3, diag_eps, 2e-3 * float(ray_dist))
        return max(1e-3, diag_eps)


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
        ortho_path: Path | None = None,
        images_dir: Path | None = None,
        crs: str | None = None,
        mesh_offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> RaycastingEngine:
        """Instantiate RaycastingEngine from mesh and ODM/Metashape reconstruction paths."""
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

        recon = load_reconstruction(
            rec_target,
            ortho_path=ortho_path,
            images_dir=images_dir,
            crs=crs,
            mesh_offset_xyz=mesh_offset_xyz,
        )
        return cls(
            scene=scene,
            views=recon.views,
            config=config,
            project_frame=recon.project_frame,
        )

    @classmethod
    def from_odm(
        cls,
        odm_dir: Path,
        config: PropagationConfig | None = None,
        *,
        mesh_path: Path | None = None,
        reconstruction_path: Path | None = None,
        ortho_path: Path | None = None,
        images_dir: Path | None = None,
        crs: str | None = None,
        mesh_offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> RaycastingEngine:
        """Instantiate RaycastingEngine from an ODM or Agisoft Metashape project directory."""
        paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh_path,
            reconstruction_path=reconstruction_path,
            ortho_path=ortho_path,
        )
        return cls.from_files(
            paths.mesh_path,
            paths.reconstruction_path,
            config=config,
            ortho_path=paths.ortho_path,
            images_dir=paths.images_dir,
            crs=crs,
            mesh_offset_xyz=mesh_offset_xyz,
        )

    def raycast_pixels(self, view: View, uv: Points2D) -> tuple[Points3D, BoolMask]:
        """Cast world-space rays through pixel coordinates and intersect against mesh."""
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
        """Project world points into target view and test line-of-sight occlusion."""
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
            unoccluded = self._test_reverse_occlusion(
                target,
                pts_3d,
                in_front,
                extra_occlusion_tol=extra_occlusion_tol,
            )
            visible = in_bounds & unoccluded

        return uv, visible, in_front

    def _test_reverse_occlusion(
        self,
        target: View,
        pts_3d: Points3D,
        in_front: BoolMask,
        *,
        clamped_mask: BoolMask | None = None,
        fg_anchor_3d: Float64Array | None = None,
        self_occ_radius: float = 0.0,
        extra_occlusion_tol: float = 0.0,
    ) -> BoolMask:
        """Test reverse line-of-sight occlusion with object-aware clamped-ray self-occlusion."""
        n = len(pts_3d)
        unoccluded: BoolMask = np.zeros(n, dtype=np.bool_)
        if not bool(in_front.any()):
            return unoccluded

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

        if self.config.occlusion_eps is not None:
            eps_arr: Float64Array = np.full(
                len(dist),
                max(self.config.occlusion_eps, extra_occlusion_tol),
                dtype=np.float64,
            )
        else:
            base_eps = max(
                self.config.resolve_occlusion_eps(self.scene.diagonal),
                extra_occlusion_tol,
            )
            eps_arr = np.asarray(np.maximum(base_eps, 2e-3 * dist), dtype=np.float64)

        unocc: BoolMask = np.asarray(
            ~np.isfinite(t_rev) | (t_rev <= 0.0) | (t_rev >= dist - eps_arr),
            dtype=np.bool_,
        )

        if fg_anchor_3d is not None and self_occ_radius > 0.0 and clamped_mask is not None:
            clamped_cand = clamped_mask[in_front]
            check_idx = np.flatnonzero(clamped_cand & (~unocc))
            if len(check_idx) > 0:
                hit_pts = origins[check_idx] + t_rev[check_idx, None] * direction[check_idx]
                dist_to_anchor = np.asarray(
                    np.linalg.norm(hit_pts - fg_anchor_3d[None, :], axis=1),
                    dtype=np.float64,
                )
                self_occ = (dist_to_anchor <= self_occ_radius) & (
                    t_rev[check_idx] >= dist[check_idx] - 1.5 * self_occ_radius
                )
                unocc[check_idx[self_occ]] = True

        unoccluded[in_front] = unocc
        return unoccluded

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
        points_3d, hit, fg_anchor, _, _ = self._raycast_polygon_depth_core_detailed(
            source_view, ring_uv, densified_uv
        )
        return points_3d, hit, fg_anchor

    def _raycast_polygon_depth_core_detailed(
        self,
        source_view: View,
        ring_uv: Points2D,
        densified_uv: Points2D,
        *,
        rectify_mode: RectifyMode | None = None,
    ) -> tuple[Points3D, BoolMask, Float64Array | None, BoolMask, Float64Array | None]:
        """Cast perimeter rays with interior depth-core, tangent-plane clamping, and clamp mask."""
        eff_mode = rectify_mode if rectify_mode is not None else self.config.rectify_mode
        pts_uv = as_points2d(densified_uv)
        n_pts = len(pts_uv)
        if n_pts == 0:
            return (
                np.empty((0, 3), dtype=np.float64),
                np.empty(0, dtype=np.bool_),
                None,
                np.empty(0, dtype=np.bool_),
                None,
            )

        origins_p, dirs_p = source_view.pixel_rays(pts_uv)
        t_p_raw = self.scene.cast_rays(origins_p, dirs_p)
        t_p_flat = np.asarray(t_p_raw, dtype=np.float64).reshape(-1)
        hit: BoolMask = np.asarray(np.isfinite(t_p_flat) & (t_p_flat > 0.0), dtype=np.bool_)

        points_3d = np.full((n_pts, 3), np.nan, dtype=np.float64)
        if bool(hit.any()):
            points_3d[hit] = origins_p[hit] + t_p_flat[hit, None] * dirs_p[hit]

        clamped_mask: BoolMask = np.zeros(n_pts, dtype=np.bool_)
        if eff_mode == "none" or len(ring_uv) == 0:
            return points_3d, hit, None, clamped_mask, None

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
        core_uv: Points2D = as_points2d(np.column_stack([uu.ravel(), vv.ravel()]))

        in_ring = points_in_ring(core_uv, ring_uv)
        if int(np.count_nonzero(in_ring)) >= 3:
            core_uv = core_uv[in_ring]
        else:
            centroid: Points2D = np.asarray(
                np.mean(ring_uv, axis=0, keepdims=True), dtype=np.float64
            )
            core_uv = as_points2d(np.vstack([centroid, core_uv]))

        origins_c, dirs_c = source_view.pixel_rays(core_uv)
        t_c_raw = self.scene.cast_rays(origins_c, dirs_c)
        t_c = np.asarray(t_c_raw, dtype=np.float64).reshape(-1)
        valid_c: BoolMask = np.asarray(np.isfinite(t_c) & (t_c > 0.0), dtype=np.bool_)
        t_p = np.where(hit, t_p_flat, np.inf)

        if int(np.count_nonzero(valid_c)) >= 3:
            t_valid = t_c[valid_c]
            origins_valid = origins_c[valid_c]
            dirs_valid = dirs_c[valid_c]
            pts_valid = origins_valid + t_valid[:, None] * dirs_valid
        elif int(np.count_nonzero(hit)) >= 3:
            t_valid = t_p_flat[hit]
            origins_valid = origins_p[hit]
            dirs_valid = dirs_p[hit]
            pts_valid = points_3d[hit]
        else:
            return points_3d, hit, None, clamped_mask, None

        t_fg = float(np.percentile(t_valid, 25.0))
        p60 = float(np.percentile(t_valid, 60.0))
        mask_fg = t_valid <= p60
        if not np.any(mask_fg):
            mask_fg = np.ones(len(t_valid), dtype=np.bool_)

        pts_fg = pts_valid[mask_fg]
        origins_fg = origins_valid[mask_fg]
        dirs_fg = dirs_valid[mask_fg]
        t_fg_pts = t_valid[mask_fg]

        pts_fg_mean = np.asarray(np.mean(pts_fg, axis=0), dtype=np.float64)
        fg_anchor = np.asarray(np.median(pts_fg, axis=0), dtype=np.float64)

        d_center_unnorm = fg_anchor - source_view.center
        norm_c = float(np.linalg.norm(d_center_unnorm))
        d_center = d_center_unnorm / (norm_c if norm_c > 1e-12 else 1.0)
        n_reg = -d_center
        n_plane = n_reg

        if len(pts_fg) >= 3:
            centered = pts_fg - pts_fg_mean[None, :]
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
                blend: Float64Array = np.asarray(0.85 * n_svd + 0.15 * n_reg, dtype=np.float64)
                blend_norm = float(np.linalg.norm(blend))
                if blend_norm > 1e-12:
                    n_plane = blend / blend_norm

        denom_fg = np.asarray(dirs_fg @ n_plane, dtype=np.float64)
        valid_denom = np.abs(denom_fg) > 1e-6
        if bool(np.any(valid_denom)):
            num_fg = np.asarray(
                (pts_fg_mean[None, :] - origins_fg[valid_denom]) @ n_plane, dtype=np.float64
            )
            t_plane_fg = num_fg / denom_fg[valid_denom]
            mad_res = float(np.median(np.abs(t_fg_pts[valid_denom] - t_plane_fg)))
        else:
            mad_res = 0.0
        sigma_plane = max(0.25, 1.4826 * mad_res, 0.02 * t_fg)

        for i in range(n_pts):
            denom = float(np.dot(dirs_p[i], n_plane))
            if abs(denom) > 1e-6:
                t_plane_i = float(np.dot(pts_fg_mean - origins_p[i], n_plane) / denom)
                should_clamp = (
                    (not hit[i])
                    or (t_p[i] > t_plane_i + 2.0 * sigma_plane)
                    or (t_p[i] < t_plane_i - 3.0 * sigma_plane)
                )
                t_clamped = float(np.clip(t_plane_i, 0.5 * t_fg, 1.5 * t_fg))
            else:
                should_clamp = (
                    (not hit[i])
                    or (t_p[i] > t_fg + 2.0 * sigma_plane)
                    or (t_p[i] < t_fg - 3.0 * sigma_plane)
                )
                t_clamped = t_fg

            if should_clamp:
                points_3d[i] = origins_p[i] + t_clamped * dirs_p[i]
                hit[i] = True
                clamped_mask[i] = True

        return points_3d, hit, fg_anchor, clamped_mask, n_plane

    def _sample_polygon_interior_3d(
        self,
        source_view: View,
        ring_uv: Points2D,
        *,
        fg_anchor_3d: Float64Array | None = None,
        plane_normal: Float64Array | None = None,
        rectify_mode: RectifyMode = "none",
    ) -> Points3D:
        """Sample masked interior 3D points on the source polygon for central-occlusion tests."""
        if len(ring_uv) < 3:
            return np.empty((0, 3), dtype=np.float64)

        u_min, v_min = np.min(ring_uv, axis=0)
        u_max, v_max = np.max(ring_uv, axis=0)
        us = np.linspace(float(u_min), float(u_max), 5, dtype=np.float64)
        vs = np.linspace(float(v_min), float(v_max), 5, dtype=np.float64)
        gxx, gyy = np.meshgrid(us, vs)
        grid_uv = as_points2d(np.column_stack([gxx.ravel(), gyy.ravel()]))
        in_mask = points_in_ring(grid_uv, ring_uv)
        interior_uv = grid_uv[in_mask]
        if len(interior_uv) < 3:
            c_uv = as_points2d(np.mean(ring_uv, axis=0, keepdims=True))
            interior_uv = as_points2d(np.vstack([interior_uv, c_uv]))
        if len(interior_uv) == 0:
            return np.empty((0, 3), dtype=np.float64)

        origins, dirs = source_view.pixel_rays(interior_uv)
        t_raw = np.asarray(self.scene.cast_rays(origins, dirs), dtype=np.float64).reshape(-1)
        hit: BoolMask = np.asarray(np.isfinite(t_raw) & (t_raw > 0.0), dtype=np.bool_)

        if rectify_mode != "none" and fg_anchor_3d is not None and plane_normal is not None:
            t_fg = float(np.linalg.norm(fg_anchor_3d - source_view.center))
            sigma = max(0.25, 0.02 * t_fg)
            pts_out = np.full((len(interior_uv), 3), np.nan, dtype=np.float64)
            valid_out = np.zeros(len(interior_uv), dtype=np.bool_)
            for i in range(len(interior_uv)):
                denom = float(np.dot(dirs[i], plane_normal))
                if abs(denom) > 1e-6:
                    t_plane_i = float(np.dot(fg_anchor_3d - origins[i], plane_normal) / denom)
                    should_clamp = (not hit[i]) or (
                        t_raw[i] > t_plane_i + 2.0 * sigma or t_raw[i] < t_plane_i - 3.0 * sigma
                    )
                    t_eff = (
                        float(np.clip(t_plane_i, 0.5 * t_fg, 1.5 * t_fg))
                        if should_clamp
                        else float(t_raw[i])
                    )
                elif hit[i]:
                    t_eff = float(t_raw[i])
                else:
                    continue
                if t_eff > 0.0:
                    pts_out[i] = origins[i] + t_eff * dirs[i]
                    valid_out[i] = True
            return as_points3d(pts_out[valid_out])

        if not bool(hit.any()):
            return np.empty((0, 3), dtype=np.float64)
        return as_points3d(origins[hit] + t_raw[hit, None] * dirs[hit])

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

    def _warp_template_tangent_plane(
        self,
        *,
        img_s: Float64Array,
        source_view: View,
        target_view: View,
        fg_anchor_3d: Float64Array,
        plane_normal: Float64Array | None,
        tw: int,
        th: int,
        tx0: int,
        ty0: int,
        tw_s: int,
        th_s: int,
        scale: float,
    ) -> Float64Array | None:
        """Build an orientation-aligned source template via tangent-plane affine warp."""
        if plane_normal is not None and float(np.linalg.norm(plane_normal)) > 1e-9:
            n = np.asarray(plane_normal / float(np.linalg.norm(plane_normal)), dtype=np.float64)
        else:
            v_ray = fg_anchor_3d - source_view.center
            nv = float(np.linalg.norm(v_ray))
            if nv <= 1e-12:
                return None
            n = np.asarray(-v_ray / nv, dtype=np.float64)

        aux = (
            np.array([1.0, 0.0, 0.0], dtype=np.float64)
            if abs(float(n[0])) < 0.9
            else np.array([0.0, 1.0, 0.0], dtype=np.float64)
        )
        e1: Float64Array = np.asarray(np.cross(n, aux), dtype=np.float64)
        norm_e1 = float(np.linalg.norm(e1))
        if norm_e1 <= 1e-12:
            return None
        e1 = e1 / norm_e1
        e2: Float64Array = np.asarray(np.cross(n, e1), dtype=np.float64)
        norm_e2 = float(np.linalg.norm(e2))
        if norm_e2 <= 1e-12:
            return None
        e2 = e2 / norm_e2

        dist_s = float(np.linalg.norm(fg_anchor_3d - source_view.center))
        fx_raw: Any = getattr(source_view.intrinsics, "fx", None)
        fx_est = float(fx_raw) if isinstance(fx_raw, (int, float)) else float(source_view.width)
        delta = max(1e-3, 0.5 * dist_s / max(1.0, fx_est) * float(max(tw, th)))

        pts_basis: Points3D = np.ascontiguousarray(
            np.stack(
                [fg_anchor_3d, fg_anchor_3d + delta * e1, fg_anchor_3d + delta * e2],
                axis=0,
            ),
            dtype=np.float64,
        )
        uv_s, ok_s = source_view.project(pts_basis)
        uv_t, ok_t = target_view.project(pts_basis)
        if not (bool(ok_s.all()) and bool(ok_t.all())):
            return None

        qx = (uv_t[:, 0] - float(tx0)) * scale
        qy = (uv_t[:, 1] - float(ty0)) * scale
        mat: Float64Array = np.asarray(
            np.column_stack([qx, qy, np.ones(3, dtype=np.float64)]),
            dtype=np.float64,
        )
        if abs(float(np.linalg.det(mat))) <= 1e-6 or float(np.linalg.cond(mat)) > 1e4:
            return None

        abc: Float64Array = np.asarray(np.linalg.solve(mat, uv_s[:, 0]), dtype=np.float64)
        def_: Float64Array = np.asarray(np.linalg.solve(mat, uv_s[:, 1]), dtype=np.float64)
        data = (
            float(abc[0]),
            float(abc[1]),
            float(abc[2]),
            float(def_[0]),
            float(def_[1]),
            float(def_[2]),
        )
        img_s_u8 = (np.clip(img_s, 0.0, 1.0) * 255.0).astype(np.uint8)
        warped_pil = Image.fromarray(img_s_u8).transform(
            (tw_s, th_s),
            Image.Transform.AFFINE,
            data=data,
            resample=Image.Resampling.BILINEAR,
        )
        tmpl: Float64Array = np.asarray(warped_pil, dtype=np.float64) / 255.0
        if float(np.var(tmpl)) < 1e-6:
            return None
        return tmpl

    def _refine_points_with_patch_matching(
        self,
        source_image_name: str,
        source_ring_uv: Points2D,
        target_image_name: str,
        target_points: Points2D,
        target_width: int,
        target_height: int,
        *,
        source_view: View | None = None,
        target_view: View | None = None,
        fg_anchor_3d: Float64Array | None = None,
        plane_normal: Float64Array | None = None,
        images_dir: Path | None = None,
    ) -> tuple[Points2D, tuple[float, float]]:
        """Refine target points via tangent-plane aligned, vectorized ZNCC patch matching."""
        eff_images_dir = images_dir if images_dir is not None else self.config.images_dir
        if eff_images_dir is None or len(target_points) < 2 or len(source_ring_uv) < 2:
            return target_points, (0.0, 0.0)

        src_path = eff_images_dir / Path(source_image_name).name
        tgt_path = eff_images_dir / Path(target_image_name).name

        for candidate_base, setter in ((src_path, "src"), (tgt_path, "tgt")):
            if not candidate_base.is_file():
                for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
                    cand = candidate_base.with_suffix(ext)
                    if cand.is_file():
                        if setter == "src":
                            src_path = cand
                        else:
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

        tmpl: Float64Array | None = None
        if source_view is not None and target_view is not None and fg_anchor_3d is not None:
            tmpl = self._warp_template_tangent_plane(
                img_s=img_s,
                source_view=source_view,
                target_view=target_view,
                fg_anchor_3d=fg_anchor_3d,
                plane_normal=plane_normal,
                tw=tw,
                th=th,
                tx0=tx0,
                ty0=ty0,
                tw_s=tw_s,
                th_s=th_s,
                scale=scale,
            )

        if tmpl is None:
            src_patch_u8 = (np.clip(src_patch, 0.0, 1.0) * 255.0).astype(np.uint8)
            tmpl_pil = Image.fromarray(src_patch_u8).resize(
                (tw_s, th_s), resample=Image.Resampling.BILINEAR
            )
            tmpl = np.asarray(tmpl_pil, dtype=np.float64) / 255.0

        if float(np.var(tmpl)) < 1e-6:
            return target_points, (0.0, 0.0)

        tmpl_g = self._grad_mag(tmpl)
        std_ti = float(np.std(tmpl))
        std_tg = float(np.std(tmpl_g))
        has_ti = std_ti > 1e-6
        has_tg = std_tg > 1e-6
        if not has_ti and not has_tg:
            return target_points, (0.0, 0.0)

        norm_ti: Float64Array = np.asarray(
            (tmpl - float(np.mean(tmpl))) / (std_ti if has_ti else 1.0), dtype=np.float64
        )
        norm_tg: Float64Array = np.asarray(
            (tmpl_g - float(np.mean(tmpl_g))) / (std_tg if has_tg else 1.0), dtype=np.float64
        )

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
            search_img: Float64Array = (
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

        if search_img.shape[0] < th_s or search_img.shape[1] < tw_s:
            return target_points, (0.0, 0.0)

        grad_search = self._grad_mag(search_img)
        win_i: Float64Array = np.asarray(
            sliding_window_view(search_img, (th_s, tw_s)), dtype=np.float64
        )
        win_g: Float64Array = np.asarray(
            sliding_window_view(grad_search, (th_s, tw_s)), dtype=np.float64
        )
        h_win, w_win = win_i.shape[0], win_i.shape[1]
        n_pix = float(th_s * tw_s)

        mean_ci: Float64Array = np.asarray(np.mean(win_i, axis=(2, 3)), dtype=np.float64)
        std_ci: Float64Array = np.asarray(np.std(win_i, axis=(2, 3)), dtype=np.float64)
        mean_cg: Float64Array = np.asarray(np.mean(win_g, axis=(2, 3)), dtype=np.float64)
        std_cg: Float64Array = np.asarray(np.std(win_g, axis=(2, 3)), dtype=np.float64)

        has_ci: BoolMask = np.asarray(std_ci > 1e-6, dtype=np.bool_)
        has_cg: BoolMask = np.asarray(std_cg > 1e-6, dtype=np.bool_)

        dot_i: Float64Array = np.asarray(
            np.einsum("ijkl,kl->ij", win_i, norm_ti) / n_pix, dtype=np.float64
        )
        dot_g: Float64Array = np.asarray(
            np.einsum("ijkl,kl->ij", win_g, norm_tg) / n_pix, dtype=np.float64
        )
        mean_norm_ti = float(np.mean(norm_ti))
        mean_norm_tg = float(np.mean(norm_tg))

        c_i: Float64Array = np.asarray(
            np.where(
                has_ci,
                (dot_i - mean_ci * mean_norm_ti) / np.where(has_ci, std_ci, 1.0),
                0.0,
            ),
            dtype=np.float64,
        )
        c_g: Float64Array = np.asarray(
            np.where(
                has_cg,
                (dot_g - mean_cg * mean_norm_tg) / np.where(has_cg, std_cg, 1.0),
                0.0,
            ),
            dtype=np.float64,
        )

        both = has_ti & has_tg & has_ci & has_cg
        only_i = has_ti & has_ci & (~both)
        only_g = has_tg & has_cg & (~both)
        valid_win = both | only_i | only_g

        raw_corr: Float64Array = np.full((h_win, w_win), -1.0, dtype=np.float64)
        raw_corr = np.asarray(np.where(both, 0.5 * c_i + 0.5 * c_g, raw_corr), dtype=np.float64)
        raw_corr = np.asarray(np.where(only_i, c_i, raw_corr), dtype=np.float64)
        raw_corr = np.asarray(np.where(only_g, c_g, raw_corr), dtype=np.float64)

        zero_shift_score = -1.0
        x0_0 = round(base_x)
        y0_0 = round(base_y)
        if 0 <= x0_0 < w_win and 0 <= y0_0 < h_win and bool(valid_win[y0_0, x0_0]):
            zero_shift_score = float(raw_corr[y0_0, x0_0])

        cx_idx: Float64Array = np.arange(w_win, dtype=np.float64)[None, :]
        cy_idx: Float64Array = np.arange(h_win, dtype=np.float64)[:, None]
        du_s_grid: Float64Array = np.asarray(cx_idx - base_x, dtype=np.float64)
        dv_s_grid: Float64Array = np.asarray(cy_idx - base_y, dtype=np.float64)
        du_orig_grid: Float64Array = np.asarray(du_s_grid / scale, dtype=np.float64)
        dv_orig_grid: Float64Array = np.asarray(dv_s_grid / scale, dtype=np.float64)

        dist_sq: Float64Array = np.asarray(du_orig_grid**2 + dv_orig_grid**2, dtype=np.float64)
        if source_view is not None and target_view is not None and fg_anchor_3d is not None:
            d_src_vec = fg_anchor_3d - source_view.center
            d_src_norm = float(np.linalg.norm(d_src_vec))
            if d_src_norm > 1e-12:
                d_src = d_src_vec / d_src_norm
                epi_pts: Points3D = np.ascontiguousarray(
                    np.stack([fg_anchor_3d, fg_anchor_3d + 0.1 * d_src], axis=0),
                    dtype=np.float64,
                )
                uv_epi, ok_epi = target_view.project(epi_pts)
                if bool(ok_epi.all()):
                    epi_diff: Float64Array = np.asarray(uv_epi[1] - uv_epi[0], dtype=np.float64)
                    epi_len = math.hypot(float(epi_diff[0]), float(epi_diff[1]))
                    if epi_len > 1e-6:
                        e_epi = epi_diff / epi_len
                        d_par = du_orig_grid * float(e_epi[0]) + dv_orig_grid * float(e_epi[1])
                        d_perp = -du_orig_grid * float(e_epi[1]) + dv_orig_grid * float(e_epi[0])
                        dist_sq = np.asarray(d_par**2 + 1.5 * (d_perp**2), dtype=np.float64)

        prior_grid: Float64Array = np.asarray(
            np.exp(-0.15 * dist_sq / max(1.0, float(radius**2))), dtype=np.float64
        )
        in_rad = (np.abs(du_s_grid) <= float(radius_s) + 0.5) & (
            np.abs(dv_s_grid) <= float(radius_s) + 0.5
        )
        score_grid: Float64Array = np.asarray(
            np.where(valid_win & in_rad, raw_corr * prior_grid, -2.0),
            dtype=np.float64,
        )

        flat_best = int(np.argmax(score_grid))
        by, bx = divmod(flat_best, w_win)
        best_score = float(score_grid[by, bx])

        if best_score >= self.config.rectify_min_corr and best_score > zero_shift_score + 0.02:
            dx_sub = 0.0
            dy_sub = 0.0
            if (
                0 < bx < w_win - 1
                and float(score_grid[by, bx - 1]) > -1.5
                and float(score_grid[by, bx + 1]) > -1.5
            ):
                s_minus = float(score_grid[by, bx - 1])
                s_plus = float(score_grid[by, bx + 1])
                denom_x = s_minus - 2.0 * best_score + s_plus
                if denom_x < -1e-9:
                    dx_sub = float(np.clip(0.5 * (s_minus - s_plus) / denom_x, -0.5, 0.5))
            if (
                0 < by < h_win - 1
                and float(score_grid[by - 1, bx]) > -1.5
                and float(score_grid[by + 1, bx]) > -1.5
            ):
                s_minus = float(score_grid[by - 1, bx])
                s_plus = float(score_grid[by + 1, bx])
                denom_y = s_minus - 2.0 * best_score + s_plus
                if denom_y < -1e-9:
                    dy_sub = float(np.clip(0.5 * (s_minus - s_plus) / denom_y, -0.5, 0.5))

            best_du = (float(bx) - base_x + dx_sub) / scale
            best_dv = (float(by) - base_y + dy_sub) / scale
            shifted = target_points + np.array([best_du, best_dv], dtype=np.float64)
            shifted[:, 0] = np.clip(shifted[:, 0], 0.0, float(target_width))
            shifted[:, 1] = np.clip(shifted[:, 1], 0.0, float(target_height))
            if len(target_points) == 2:
                shifted = ring_to_bbox_points(shifted)
            return shifted, (best_du, best_dv)

        return target_points, (0.0, 0.0)

    @staticmethod
    def _grad_mag(arr: Float64Array) -> Float64Array:
        """Compute central-difference gradient magnitude of a 2D grayscale image."""
        gy = np.zeros_like(arr)
        gx = np.zeros_like(arr)
        if arr.shape[0] > 1:
            gy[1:-1, :] = 0.5 * (arr[2:, :] - arr[:-2, :])
        if arr.shape[1] > 1:
            gx[:, 1:-1] = 0.5 * (arr[:, 2:] - arr[:, :-2])
        return np.asarray(np.hypot(gx, gy), dtype=np.float64)

    def _propagate_3d_points_to_views(
        self,
        pts_3d: Points3D,
        polygon: PolygonShape,
        source_image: str,
        skip_view: str | None = None,
        fg_anchor_3d: Float64Array | None = None,
        source_view: View | None = None,
        source_ring_uv: Points2D | None = None,
        clamped_mask: BoolMask | None = None,
        plane_normal: Float64Array | None = None,
        target_views: set[str] | None = None,
        interior_pts_3d: Points3D | None = None,
        rectify_mode: RectifyMode | None = None,
        images_dir: Path | None = None,
    ) -> dict[str, list[PolygonShape]]:
        gid = polygon.group_id
        link_id = polygon.link_id
        results: dict[str, list[PolygonShape]] = {}
        eff_mode = rectify_mode if rectify_mode is not None else self.config.rectify_mode
        eff_images_dir = images_dir if images_dir is not None else self.config.images_dir

        task_mode = self.config.task_type
        if task_mode == "bbox":
            is_bbox = True
        elif task_mode == "segmentation":
            is_bbox = False
        else:
            is_bbox = bool(polygon.shape_type == "rectangle" or len(polygon.points) == 2)

        self_occ_radius = 0.0
        if eff_mode in ("depth", "depth+patch") and fg_anchor_3d is not None and len(pts_3d) > 0:
            self_occ_radius = float(
                np.percentile(np.linalg.norm(pts_3d - fg_anchor_3d[None, :], axis=1), 75.0)
            )

        for target_name, target_view in self.views.items():
            if skip_view is not None and target_name == skip_view:
                continue
            if target_views is not None and target_name not in target_views:
                continue

            pts_cam = target_view.cam_from_world(pts_3d)
            straddled = False
            if bool(np.any(pts_cam[:, 2] <= 1e-3)):
                if bool(np.all(pts_cam[:, 2] <= 1e-3)):
                    continue
                pts_cam_clipped = clip_polygon_3d_near_plane(pts_cam, z_near=1e-3)
                if len(pts_cam_clipped) < 3:
                    continue
                pts_eff = target_view.world_from_cam(pts_cam_clipped)
                clamped_eff: BoolMask | None = None
                straddled = True
            else:
                pts_eff = pts_3d
                clamped_eff = clamped_mask

            # Project using full distortion-monotonic domain so off-frame corners preserve ref_area
            uv_all, in_front = target_view.project(pts_eff, enforce_fov_domain=False)
            if int(np.count_nonzero(in_front)) < 3:
                continue

            uv_front = uv_all[in_front]
            if (
                float(np.max(uv_front[:, 0])) < 0.0
                or float(np.min(uv_front[:, 0])) > float(target_view.width)
                or float(np.max(uv_front[:, 1])) < 0.0
                or float(np.min(uv_front[:, 1])) > float(target_view.height)
            ):
                continue

            unoccluded = self._test_reverse_occlusion(
                target_view,
                pts_eff,
                in_front,
                clamped_mask=clamped_eff,
                fg_anchor_3d=fg_anchor_3d,
                self_occ_radius=self_occ_radius,
            )
            if int(np.count_nonzero(unoccluded)) < 3:
                continue

            if straddled:
                # Near-plane clipping to z_near=1e-3 projects horizon vertices to ~1/z_near (~50k px);
                # compute ref_area over FOV-domain vertices to avoid artificial area blow-up.
                uv_fov, ok_fov = target_view.project(pts_eff, enforce_fov_domain=True)
                ref_area = ring_area(uv_fov[ok_fov]) if int(np.count_nonzero(ok_fov)) >= 3 else 0.0
            else:
                ref_area = ring_area(uv_front)
                if ref_area <= 0.0:
                    continue

            # Test interior 3D visibility to detect central occluders
            int_occ_ratio = 0.0
            occ_int_uv = np.empty((0, 2), dtype=np.float64)
            n_int_in_frame = 0
            if interior_pts_3d is not None and len(interior_pts_3d) > 0:
                uv_int, int_front = target_view.project(interior_pts_3d, enforce_fov_domain=False)
                int_in_frame = int_front & target_view.in_image(uv_int)
                n_int_in_frame = int(np.count_nonzero(int_in_frame))
                if n_int_in_frame >= 3:
                    int_unocc = self._test_reverse_occlusion(
                        target_view,
                        interior_pts_3d,
                        int_in_frame,
                        fg_anchor_3d=fg_anchor_3d,
                        self_occ_radius=self_occ_radius,
                    )
                    occ_mask_int = int_in_frame & (~int_unocc)
                    occ_int_uv = uv_int[occ_mask_int]
                    int_occ_ratio = float(len(occ_int_uv)) / float(n_int_in_frame)

            bbox = (0.0, 0.0, float(target_view.width), float(target_view.height))
            runs = cyclic_runs(unoccluded)
            consolidated_ring: Points2D | None = None
            vis_area = 0.0

            if len(runs) >= 2 and int_occ_ratio >= 0.5:
                # Occluder carved a large interior gap between disconnected arcs:
                # avoid chord-bridging across the occluder by choosing the largest visible arc.
                for run in runs:
                    if run[1] - run[0] < 3:
                        continue
                    arc_pts = take_cyclic(uv_all, run)
                    cand_ring, cand_area = consolidate_clipped_ring(arc_pts, bbox, min_area=1.0)
                    if cand_ring is not None and cand_area > vis_area:
                        consolidated_ring = cand_ring
                        vis_area = cand_area
            else:
                uv_unocc = uv_all[unoccluded]
                consolidated_ring, vis_area = consolidate_clipped_ring(uv_unocc, bbox, min_area=1.0)

            if consolidated_ring is None:
                continue

            if len(occ_int_uv) > 0 and n_int_in_frame >= 3:
                n_occ_inside = int(np.count_nonzero(points_in_ring(occ_int_uv, consolidated_ring)))
                vis_area *= max(0.0, 1.0 - float(n_occ_inside) / float(n_int_in_frame))

            if ref_area > 0.0 and (vis_area / ref_area) < self.config.min_visible_ratio:
                continue

            new_flags = dict(polygon.flags)
            new_flags["propagated"] = True
            if is_bbox:
                pts_out = ring_to_bbox_points(consolidated_ring)
                st_out: ShapeType = "rectangle"
            else:
                simplified = simplify_ring(consolidated_ring, self.config.simplify_tol_px)
                if len(simplified) < 3:
                    continue
                pts_out = simplified
                st_out = "polygon"

            if (
                eff_mode == "depth+patch"
                and eff_images_dir is not None
                and source_ring_uv is not None
            ):
                pts_out, _ = self._refine_points_with_patch_matching(
                    source_image_name=source_image,
                    source_ring_uv=source_ring_uv,
                    target_image_name=target_name,
                    target_points=pts_out,
                    target_width=target_view.width,
                    target_height=target_view.height,
                    source_view=source_view,
                    target_view=target_view,
                    fg_anchor_3d=fg_anchor_3d,
                    plane_normal=plane_normal,
                    images_dir=eff_images_dir,
                )

            results[target_name] = [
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
            ]

        return results

    def propagate_polygon(
        self,
        source_name: str,
        polygon: PolygonShape,
        target_views: set[str] | None = None,
        *,
        rectify_mode: RectifyMode | None = None,
        images_dir: Path | None = None,
    ) -> dict[str, list[PolygonShape]]:
        """Propagate a polygon or rectangle from source view onto target views via mesh raycasting."""
        if source_name not in self.views:
            raise KeyError(f"Source view {source_name!r} not found in engine views.")

        eff_mode = rectify_mode if rectify_mode is not None else self.config.rectify_mode
        ring_uv = polygon.ring_points()
        densified = densify_ring(ring_uv, self.config.densify_step_px)
        source_view = self.views[source_name]

        points_3d, hit, fg_anchor, clamped_mask, plane_normal = (
            self._raycast_polygon_depth_core_detailed(
                source_view, ring_uv, densified, rectify_mode=eff_mode
            )
        )
        if int(np.count_nonzero(hit)) < 3:
            return {}

        pts_3d = points_3d[hit]
        clamped_3d = clamped_mask[hit]
        interior_pts_3d = self._sample_polygon_interior_3d(
            source_view,
            ring_uv,
            fg_anchor_3d=fg_anchor,
            plane_normal=plane_normal,
            rectify_mode=eff_mode,
        )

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
            clamped_mask=clamped_3d,
            plane_normal=plane_normal,
            target_views=target_views,
            interior_pts_3d=interior_pts_3d,
            rectify_mode=eff_mode,
            images_dir=images_dir,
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

        Uses interior depth-core raycasting and local visual patch alignment against
        the source view (if provided), or snaps edges to local image gradients without
        mutating ``self.config``.
        """
        eff_images_dir = images_dir if images_dir is not None else self.config.images_dir
        if self.config.rectify_mode == "depth":
            eff_mode: RectifyMode = "depth"
        elif eff_images_dir is not None:
            eff_mode = "depth+patch"
        else:
            eff_mode = "depth"

        orig_pts = target_poly.ring_points()
        orig_c = np.mean(orig_pts, axis=0) if len(orig_pts) > 0 else np.zeros(2, dtype=np.float64)

        if source_name is not None and source_name in self.views and source_poly is not None:
            res = self.propagate_polygon(
                source_name,
                source_poly,
                target_views={target_name},
                rectify_mode=eff_mode,
                images_dir=eff_images_dir,
            )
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

        # Fallback: edge-densified vectorized local gradient snap
        if target_name in self.views and eff_images_dir is not None and eff_mode == "depth+patch":
            target_view = self.views[target_name]
            tgt_path = eff_images_dir / Path(target_name).name
            if not tgt_path.is_file():
                for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
                    cand = tgt_path.with_suffix(ext)
                    if cand.is_file():
                        tgt_path = cand
                        break
            img_t = self._load_gray_image(tgt_path)
            if img_t is not None:
                is_bbox = bool(
                    target_poly.shape_type == "rectangle" or len(target_poly.points) == 2
                )
                st_out: ShapeType = "rectangle" if is_bbox else "polygon"
                ring_base = target_poly.ring_points()
                if len(ring_base) == 0:
                    return target_poly, (0.0, 0.0)
                snap_pts = densify_ring(ring_base, step_px=4.0)
                grad_t = self._grad_mag(img_t)
                h_t, w_t = img_t.shape

                shifts = np.arange(-8, 9, dtype=np.int64)
                d_u, d_v = np.meshgrid(shifts, shifts)
                du_flat = d_u.ravel()
                dv_flat = d_v.ravel()
                # Shift shape: (K, M, 2) where K=289 shifts, M=len(snap_pts)
                shifted_x = np.round(snap_pts[None, :, 0] + du_flat[:, None]).astype(np.int64)
                shifted_y = np.round(snap_pts[None, :, 1] + dv_flat[:, None]).astype(np.int64)
                in_bounds = (
                    (shifted_x >= 0) & (shifted_x < w_t) & (shifted_y >= 0) & (shifted_y < h_t)
                ).all(axis=1)

                best_snap_du = 0.0
                best_snap_dv = 0.0
                best_grad_score = -1.0
                if bool(np.any(in_bounds)):
                    valid_k = np.flatnonzero(in_bounds)
                    sx = shifted_x[valid_k]
                    sy = shifted_y[valid_k]
                    mean_grads = np.mean(grad_t[sy, sx], axis=1)
                    du_v = du_flat[valid_k].astype(np.float64)
                    dv_v = dv_flat[valid_k].astype(np.float64)
                    priors = np.exp(-0.15 * (du_v**2 + dv_v**2) / 64.0)
                    scores = mean_grads * priors
                    best_local = int(np.argmax(scores))
                    best_grad_score = float(scores[best_local])
                    if best_grad_score > 0.0:
                        best_snap_du = float(du_v[best_local])
                        best_snap_dv = float(dv_v[best_local])

                if best_snap_du != 0.0 or best_snap_dv != 0.0:
                    new_pts = target_poly.points.copy() + np.array(
                        [best_snap_du, best_snap_dv], dtype=np.float64
                    )
                    new_pts[:, 0] = np.clip(new_pts[:, 0], 0.0, float(target_view.width))
                    new_pts[:, 1] = np.clip(new_pts[:, 1], 0.0, float(target_view.height))
                    if is_bbox:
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

    def propagate_ortho_polygon(
        self,
        ortho_tif: Path,
        polygon: PolygonShape,
    ) -> dict[str, list[PolygonShape]]:
        """Propagate an orthophoto annotation onto raw UAV camera views via vertical raycasting."""
        if not ortho_tif.exists():
            raise FileNotFoundError(f"Orthophoto raster not found at {ortho_tif}")

        x0, res_x, rot_x, y0, rot_y, res_y = read_geotransform(ortho_tif)

        ring_uv = polygon.ring_points()
        densified = densify_ring(ring_uv, self.config.densify_step_px)
        if len(densified) < 3:
            return {}

        def _ortho_px_to_local(px: Points2D) -> tuple[Float64Array, Float64Array]:
            u = px[:, 0]
            v = px[:, 1]
            xw = x0 + u * res_x + v * rot_x
            yw = y0 + u * rot_y + v * res_y
            if self.project_frame.has_offset():
                xw = xw - self.project_frame.offset_xyz[0]
                yw = yw - self.project_frame.offset_xyz[1]
            return np.asarray(xw, dtype=np.float64), np.asarray(yw, dtype=np.float64)

        x_world, y_world = _ortho_px_to_local(densified)
        z_start = self._resolve_scene_z_max() + 10.0
        down = np.array([0.0, 0.0, -1.0], dtype=np.float64)

        origins = as_points3d(np.column_stack([x_world, y_world, np.full_like(x_world, z_start)]))
        directions = as_points3d(np.tile(down, (len(x_world), 1)))
        t_flat = np.asarray(self.scene.cast_rays(origins, directions), dtype=np.float64).reshape(-1)
        hit: BoolMask = np.asarray(np.isfinite(t_flat) & (t_flat > 0.0), dtype=np.bool_)
        if int(np.count_nonzero(hit)) < 3:
            return {}
        pts_3d = as_points3d(origins[hit] + t_flat[hit, None] * directions[hit])

        # Interior samples for central occlusion detection
        u_min, v_min = np.min(ring_uv, axis=0)
        u_max, v_max = np.max(ring_uv, axis=0)
        us = np.linspace(float(u_min), float(u_max), 5, dtype=np.float64)
        vs = np.linspace(float(v_min), float(v_max), 5, dtype=np.float64)
        gxx, gyy = np.meshgrid(us, vs)
        grid_uv = as_points2d(np.column_stack([gxx.ravel(), gyy.ravel()]))
        int_uv = grid_uv[points_in_ring(grid_uv, ring_uv)]
        interior_pts_3d = np.empty((0, 3), dtype=np.float64)
        if len(int_uv) >= 3:
            ix, iy = _ortho_px_to_local(int_uv)
            iorig = as_points3d(np.column_stack([ix, iy, np.full_like(ix, z_start)]))
            idirs = as_points3d(np.tile(down, (len(ix), 1)))
            it_flat = np.asarray(self.scene.cast_rays(iorig, idirs), dtype=np.float64).reshape(-1)
            ihit = np.isfinite(it_flat) & (it_flat > 0.0)
            if bool(np.any(ihit)):
                interior_pts_3d = as_points3d(iorig[ihit] + it_flat[ihit, None] * idirs[ihit])

        link_id = polygon.link_id if polygon.link_id else new_link_id()
        gid = polygon.group_id if polygon.group_id is not None else group_id_for_link(link_id)
        polygon.link_id = link_id
        polygon.group_id = gid

        return self._propagate_3d_points_to_views(
            pts_3d=pts_3d,
            polygon=polygon,
            source_image=ortho_tif.name,
            skip_view=None,
            source_ring_uv=None,
            interior_pts_3d=interior_pts_3d,
        )


def _resolve_view_key(views: Mapping[str, Any], json_path: Path, sc: Sidecar) -> str | None:
    """Match a sidecar JSON document to a view key in ``views``."""
    return resolve_view_key(views, json_path, sidecar=sc)


def propagate_dataset(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None = None,
    ortho_path: Path | None = None,
    task_type: TaskMode | None = None,
    rectify_mode: RectifyMode | None = None,
) -> dict[str, int]:
    """Propagate manual annotations (polygons, rectangles, and AI-Masks) across all views.

    Propagates only manual/origin shapes (``not poly.propagated``), including accepted
    orthophoto annotations, and writes strictly to the canonical sidecar directory without
    duplicating files across folders.
    """
    if task_type is not None:
        engine.config.task_type = task_type
    if rectify_mode is not None:
        engine.config.rectify_mode = rectify_mode
    if engine.config.images_dir is None:
        engine.config.images_dir = images_dir

    canonical_ann_dir = resolve_annotations_dir(images_dir, annotations_dir)
    json_paths = discover_sidecar_paths(images_dir, annotations_dir=canonical_ann_dir)

    loaded_sidecars: dict[Path, Sidecar] = {}
    modified_paths: set[Path] = set()
    total_source_polygons = 0
    total_propagated_shapes = 0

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

    # Resolve orthophoto sidecar if present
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
            cand_sc = canonical_ann_dir / f"{ortho_tif.stem}.json"
            if cand_sc.exists():
                ortho_json = cand_sc
            elif ortho_tif.with_suffix(".json").exists():
                ortho_json = ortho_tif.with_suffix(".json")
            else:
                ortho_json = cand_sc
    else:
        for stem in ("ortho", "orthophoto", "orthomosaic"):
            for ext in (".tif", ".tiff"):
                cand_tif = images_dir / f"{stem}{ext}"
                cand_sc = canonical_ann_dir / f"{stem}.json"
                cand_json = cand_sc if cand_sc.exists() else images_dir / f"{stem}.json"
                if cand_tif.exists() and cand_json.exists():
                    ortho_tif = cand_tif
                    ortho_json = cand_json
                    break
            if ortho_tif is not None:
                break

    def _merge_targets(
        link_id: str,
        propagated_by_target: dict[str, list[PolygonShape]],
    ) -> int:
        added = 0
        for target_name, target_shapes in propagated_by_target.items():
            if not target_shapes:
                continue
            added += len(target_shapes)
            target_view = engine.views[target_name]
            target_img_p = images_dir / target_name
            target_sc_p = resolve_sidecar_path(
                target_name, images_dir=images_dir, annotations_dir=canonical_ann_dir
            )
            if target_sc_p not in loaded_sidecars:
                loaded_sidecars[target_sc_p] = load_or_create_sidecar(
                    target_sc_p,
                    target_img_p,
                    width=target_view.width,
                    height=target_view.height,
                )
            merge_propagated(loaded_sidecars[target_sc_p], link_id, target_shapes)
            modified_paths.add(target_sc_p)
        return added

    if (
        ortho_tif is not None
        and ortho_tif.exists()
        and ortho_json is not None
        and ortho_json.exists()
    ):
        try:
            ortho_sc = load_sidecar(ortho_json)
            loaded_sidecars[ortho_json] = ortho_sc
            ortho_dirty = False
            for poly in list(ortho_sc.polygons):
                if poly.propagated:
                    continue
                total_source_polygons += 1
                prop_map = engine.propagate_ortho_polygon(ortho_tif, poly)
                ortho_dirty = True
                assert poly.link_id is not None
                total_propagated_shapes += _merge_targets(poly.link_id, prop_map)
            if ortho_dirty:
                modified_paths.add(ortho_json)
        except Exception as exc:
            logger.warning("Orthophoto propagation failed for %s: %s", ortho_json.name, exc)

    for source_name, source_jp, source_sc in sidecars_by_view:
        source_dirty = False
        for poly in source_sc.polygons:
            if poly.propagated:
                continue
            total_source_polygons += 1
            prop_map = engine.propagate_polygon(source_name, poly)
            source_dirty = True
            if poly.link_id is not None:
                total_propagated_shapes += _merge_targets(poly.link_id, prop_map)

        # Also propagate manual Labelme 'mask' shapes (e.g. from Create AI-Mask)
        for raw_mask in source_sc.other_shapes:
            raw_flags = cast(dict[str, Any], raw_mask.get("flags") or {})
            if bool(raw_flags.get("propagated", False)):
                continue
            mask_poly = mask_dict_to_polygon_shape(raw_mask)
            if mask_poly is None:
                continue
            total_source_polygons += 1
            prop_map = engine.propagate_polygon(source_name, mask_poly)
            if mask_poly.link_id is not None:
                raw_mask["group_id"] = mask_poly.group_id
                raw_meta = cast(dict[str, Any], raw_mask.setdefault("raylabel", {}))
                raw_meta["link_id"] = mask_poly.link_id
                source_dirty = True
                total_propagated_shapes += _merge_targets(mask_poly.link_id, prop_map)

        if source_dirty:
            modified_paths.add(source_jp)

    for p in modified_paths:
        write_sidecar(p, loaded_sidecars[p])

    return {
        "source_polygons": total_source_polygons,
        "propagated_shapes": total_propagated_shapes,
        "updated_sidecars": len(modified_paths),
    }
