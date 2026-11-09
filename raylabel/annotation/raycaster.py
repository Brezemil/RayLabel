"""Raycast-based polygon annotation propagation across calibrated camera views."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol, cast

import numpy as np

from raylabel._typed.odm import ProjectFrame, load_reconstruction, resolve_odm_paths
from raylabel._typed.raster import read_geotransform
from raylabel._typed.shapes import clip_ring, ring_area, simplify_ring, union_area
from raylabel.annotation.sidecar import (
    PolygonShape,
    ShapeType,
    Sidecar,
    TaskType,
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
    ) -> tuple[Points2D, BoolMask, BoolMask]:
        """Project world points into target view and test line-of-sight occlusion.

        Args:
            target: Destination camera view.
            points_3d: (N, 3) world coordinates.
            valid_3d: Optional (N,) mask of valid points to consider.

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
            eps = self.config.resolve_occlusion_eps(self.scene.diagonal)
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

    def _propagate_3d_points_to_views(
        self,
        pts_3d: Points3D,
        polygon: PolygonShape,
        source_image: str,
        skip_view: str | None = None,
    ) -> dict[str, list[PolygonShape]]:
        gid = polygon.group_id
        link_id = polygon.link_id
        results: dict[str, list[PolygonShape]] = {}

        for target_name, target_view in self.views.items():
            if skip_view is not None and target_name == skip_view:
                continue

            uv_all, visible, in_front = self.project_and_test_visibility(target_view, pts_3d)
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

        densified = densify_ring(polygon.ring_points(), self.config.densify_step_px)
        source_view = self.views[source_name]

        points_3d, hit = self.raycast_pixels(source_view, densified)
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
        )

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
