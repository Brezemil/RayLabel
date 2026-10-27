"""Raycast-based polygon annotation propagation across calibrated camera views."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, cast

import numpy as np

from raylabel._typed.shapes import clip_ring, ring_area, simplify_ring, union_area
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    new_link_id,
    sidecar_path,
    write_sidecar,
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


class RaycasterSceneProtocol(Protocol):
    """Protocol for raycasting against a triangular 3D surface mesh."""

    @property
    def diagonal(self) -> float: ...

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array: ...


@dataclass(slots=True)
class PropagationConfig:
    """Configuration parameters for 3D polygon propagation and occlusion culling."""

    densify_step_px: float = 10.0
    simplify_tol_px: float = 1.0
    min_visible_ratio: float = 0.30
    occlusion_eps_scale: float = 1e-3
    occlusion_eps: float | None = None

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
    ) -> None:
        self.scene = scene
        self.views = views
        self.config = config if config is not None else PropagationConfig()

    @classmethod
    def from_files(
        cls,
        mesh_path: Path,
        colmap_dir: Path,
        config: PropagationConfig | None = None,
    ) -> RaycastingEngine:
        """Instantiate RaycastingEngine from mesh and COLMAP reconstruction directories."""
        import importlib

        colmap_mod = importlib.import_module("raylabel._typed.colmap")
        o3d_mod = importlib.import_module("raylabel._typed.o3d")

        load_recon_fn: Any = colmap_mod.load_reconstruction
        mesh_scene_cls: Any = o3d_mod.MeshScene

        if hasattr(mesh_scene_cls, "from_file") and callable(mesh_scene_cls.from_file):
            scene: RaycasterSceneProtocol = cast(
                RaycasterSceneProtocol, mesh_scene_cls.from_file(mesh_path)
            )
        else:
            scene = cast(RaycasterSceneProtocol, mesh_scene_cls(mesh_path))
        recon: Any = load_recon_fn(colmap_dir)
        views: Mapping[str, View] = recon.views
        return cls(scene=scene, views=views, config=config)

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

    def propagate_polygon(
        self,
        source_name: str,
        polygon: PolygonShape,
    ) -> dict[str, list[PolygonShape]]:
        """Propagate a polygon from source view onto all other views via mesh raycasting."""
        if source_name not in self.views:
            raise KeyError(f"Source view {source_name!r} not found in engine views.")

        densified = densify_ring(polygon.points, self.config.densify_step_px)
        source_view = self.views[source_name]

        points_3d, hit = self.raycast_pixels(source_view, densified)
        if int(np.count_nonzero(hit)) < 3:
            return {}

        pts_3d = points_3d[hit]

        link_id = polygon.link_id if polygon.link_id else new_link_id()
        gid = polygon.group_id if polygon.group_id is not None else group_id_for_link(link_id)
        polygon.link_id = link_id
        polygon.group_id = gid

        results: dict[str, list[PolygonShape]] = {}

        for target_name, target_view in self.views.items():
            if target_name == source_name:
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
                target_polys.append(
                    PolygonShape(
                        label=polygon.label,
                        points=simplified,
                        group_id=gid,
                        description=polygon.description,
                        flags=new_flags,
                        link_id=link_id,
                        source_image=source_name,
                    )
                )

            if target_polys:
                results[target_name] = target_polys

        return results


def _resolve_view_key(views: Mapping[str, View], json_path: Path, sc: Sidecar) -> str | None:
    """Match a sidecar JSON document to a view key in ``views``."""
    if sc.image_path and sc.image_path in views:
        return sc.image_path
    if sc.image_path:
        name_only = Path(sc.image_path).name
        if name_only in views:
            return name_only
    if json_path.stem in views:
        return json_path.stem
    if json_path.name in views:
        return json_path.name
    stem_lower = json_path.stem.lower()
    for v_key in views:
        if Path(v_key).stem.lower() == stem_lower:
            return v_key
    return None


def propagate_dataset(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None = None,
) -> dict[str, int]:
    """Propagate manual polygon annotations across all views in a dataset.

    Iterates over all existing sidecar .json files, propagates all manual
    (`not poly.propagated`) polygons across all target views, merges them into
    target sidecar JSONs via load_or_create_sidecar, merge_propagated, and
    write_sidecar (and updates the source sidecar with link_id / group_id).

    Returns:
        Summary counts `{"source_polygons": ..., "propagated_shapes": ..., "updated_sidecars": ...}`.
    """
    search_dir = annotations_dir if annotations_dir is not None else images_dir
    json_paths = sorted(search_dir.glob("*.json"))

    loaded_sidecars: dict[Path, Sidecar] = {}
    modified_paths: set[Path] = set()
    total_source_polygons = 0
    total_propagated_shapes = 0

    # First pass: load sidecars corresponding to images
    sidecars_by_view: list[tuple[str, Path, Sidecar]] = []
    for jp in json_paths:
        try:
            sc = load_sidecar(jp)
        except Exception:
            continue
        v_key = _resolve_view_key(engine.views, jp, sc)
        if v_key is not None:
            loaded_sidecars[jp] = sc
            sidecars_by_view.append((v_key, jp, sc))

    for source_name, source_jp, source_sc in sidecars_by_view:
        source_dirty = False
        for poly in list(source_sc.polygons):
            if poly.propagated:
                continue

            total_source_polygons += 1
            propagated_by_target = engine.propagate_polygon(source_name, poly)
            # Propagate updated link_id and group_id on source poly
            source_dirty = True

            for target_name, target_shapes in propagated_by_target.items():
                if not target_shapes:
                    continue
                total_propagated_shapes += len(target_shapes)
                target_view = engine.views[target_name]
                target_img_p = images_dir / target_name
                target_sc_p = sidecar_path(target_img_p, annotations_dir=annotations_dir)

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
        write_sidecar(p, loaded_sidecars[p])

    return {
        "source_polygons": total_source_polygons,
        "propagated_shapes": total_propagated_shapes,
        "updated_sidecars": len(modified_paths),
    }
