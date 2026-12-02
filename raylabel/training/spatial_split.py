"""3D raycast spatial dataset splitter for multi-view UAV aerial photogrammetry.

Eliminates cross-split spatial data leakage between train, val, and test partitions by:
1. Raycasting camera viewports onto the 3D surface mesh to compute ground footprint
   centroids and bounding boxes.
2. Partitioning the survey along the dominant horizontal principal axis (via 2D PCA on
   view ground centroids, or X-axis when variance is isotropic) into contiguous spatial zones.
3. Raycasting sidecar annotations to 3D and clustering into unique 3D ground objects.
4. Enforcing strict buffer distances and excluding any annotated shapes that observe
   cross-split 3D objects, guaranteeing zero 3D object leakage across splits.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np

from raylabel._typed.raster import read_raster_crs
from raylabel._typed.split_viz import plot_spatial_split_map
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    load_sidecar,
    sidecar_path,
)
from raylabel.camera import View
from raylabel.geometry import densify_ring, points_in_ring
from raylabel.training.active_learning import validate_raw_uav_images
from raylabel.types import Float64Array, Points2D, Points3D, as_points2d, as_points3d

logger = logging.getLogger(__name__)

SplitName = Literal["train", "val", "test"]
PartitionZone = Literal["train", "val", "test", "buffer"]


@dataclass(frozen=True, slots=True)
class ViewFootprint3D:
    image_name: str
    centroid_world: tuple[float, float, float]
    bounds_xy: tuple[float, float, float, float]
    axis_coord: float
    split: PartitionZone
    num_ray_hits: int

    def to_json(self) -> dict[str, Any]:
        return {
            "image_name": self.image_name,
            "centroid_world": list(self.centroid_world),
            "bounds_xy": list(self.bounds_xy),
            "axis_coord": self.axis_coord,
            "split": self.split,
            "num_ray_hits": self.num_ray_hits,
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> ViewFootprint3D:
        cw = cast(Sequence[float], data["centroid_world"])
        bxy = cast(Sequence[float], data["bounds_xy"])
        return cls(
            image_name=str(data["image_name"]),
            centroid_world=(float(cw[0]), float(cw[1]), float(cw[2])),
            bounds_xy=(float(bxy[0]), float(bxy[1]), float(bxy[2]), float(bxy[3])),
            axis_coord=float(data["axis_coord"]),
            split=cast(PartitionZone, data["split"]),
            num_ray_hits=int(data["num_ray_hits"]),
        )


@dataclass(frozen=True, slots=True)
class ObjectFootprint3D:
    object_id: str
    label: str
    centroid_world: tuple[float, float, float]
    radius_m: float
    split: PartitionZone
    views: tuple[str, ...]

    def to_json(self) -> dict[str, Any]:
        return {
            "object_id": self.object_id,
            "label": self.label,
            "centroid_world": list(self.centroid_world),
            "radius_m": self.radius_m,
            "split": self.split,
            "views": list(self.views),
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> ObjectFootprint3D:
        cw = cast(Sequence[float], data["centroid_world"])
        views = cast(Sequence[str], data.get("views", []))
        return cls(
            object_id=str(data["object_id"]),
            label=str(data["label"]),
            centroid_world=(float(cw[0]), float(cw[1]), float(cw[2])),
            radius_m=float(data["radius_m"]),
            split=cast(PartitionZone, data["split"]),
            views=tuple(str(v) for v in views),
        )


@dataclass(slots=True)
class SpatialSplitConfig:
    images_dir: Path = Path("images")
    mesh_path: Path = Path("mesh.ply")
    colmap_dir: Path = Path("opensfm")
    annotations_dir: Path | None = None
    output_path: Path = Path("data/spatial_split.json")
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    buffer_m: float = 2.0
    object_cluster_eps_m: float = 1.5
    grid_samples_per_side: int = 5
    engine: RaycastingEngine | None = None
    ortho_path: Path | None = None
    map_output_path: Path | None = None
    geojson_output_path: Path | None = None
    odm_dir: Path | None = None
    reconstruction_path: Path | None = None

    def __post_init__(self) -> None:
        if self.odm_dir is not None:
            from raylabel._typed.odm import resolve_odm_paths

            paths = resolve_odm_paths(
                self.odm_dir,
                images_dir=self.images_dir if self.images_dir != Path("images") else None,
                mesh_path=self.mesh_path if self.mesh_path != Path("mesh.ply") else None,
                reconstruction_path=(
                    self.reconstruction_path
                    if self.reconstruction_path is not None
                    else (self.colmap_dir if self.colmap_dir != Path("opensfm") else None)
                ),
                ortho_path=self.ortho_path,
                annotations_dir=self.annotations_dir,
            )
            self.images_dir = paths.images_dir
            self.mesh_path = paths.mesh_path
            self.colmap_dir = paths.reconstruction_path
            if self.ortho_path is None:
                self.ortho_path = paths.ortho_path
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                self.annotations_dir = paths.annotations_dir
        if self.reconstruction_path is not None:
            self.colmap_dir = self.reconstruction_path


@dataclass(frozen=True, slots=True)
class SpatialSplitManifest:
    train_images: tuple[str, ...]
    val_images: tuple[str, ...]
    test_images: tuple[str, ...]
    view_footprints: tuple[ViewFootprint3D, ...]
    object_footprints: tuple[ObjectFootprint3D, ...]
    excluded_shape_indices: dict[str, tuple[int, ...]]
    buffer_m: float
    leaked_objects_count: int
    output_path: Path
    leaked_3d_objects_before_filter: int = 0
    spatial_axis_vector: tuple[float, float] = (1.0, 0.0)
    buffer_excluded_images: tuple[str, ...] = ()
    map_path: Path | None = None
    geojson_path: Path | None = None
    crs_wkt: str = ""
    u_boundaries: tuple[float, float] = (float("inf"), float("inf"))

    def images_for_split(self, split: SplitName) -> set[str]:
        if split == "train":
            return set(self.train_images)
        if split == "val":
            return set(self.val_images)
        if split == "test":
            return set(self.test_images)
        return set()

    def active_images(self, split: SplitName | None = None) -> set[str]:
        if split is not None:
            return self.images_for_split(split)
        return set(self.train_images) | set(self.val_images) | set(self.test_images)

    def split_for_image(self, image_name: str) -> PartitionZone | None:
        if image_name in self.train_images:
            return "train"
        if image_name in self.val_images:
            return "val"
        if image_name in self.test_images:
            return "test"
        if image_name in self.buffer_excluded_images:
            return "buffer"
        return None

    def to_json(self) -> dict[str, Any]:
        return {
            "train_images": list(self.train_images),
            "val_images": list(self.val_images),
            "test_images": list(self.test_images),
            "buffer_excluded_images": list(self.buffer_excluded_images),
            "buffer_m": self.buffer_m,
            "leaked_objects_count": self.leaked_objects_count,
            "leaked_3d_objects_before_filter": self.leaked_3d_objects_before_filter,
            "spatial_axis_vector": list(self.spatial_axis_vector),
            "u_boundaries": list(self.u_boundaries),
            "output_path": str(self.output_path),
            "map_path": str(self.map_path) if self.map_path is not None else None,
            "geojson_path": str(self.geojson_path) if self.geojson_path is not None else None,
            "crs_wkt": self.crs_wkt,
            "view_footprints": [vf.to_json() for vf in self.view_footprints],
            "object_footprints": [of.to_json() for of in self.object_footprints],
            "excluded_shape_indices": {k: list(v) for k, v in self.excluded_shape_indices.items()},
        }

    @classmethod
    def from_json(
        cls, payload: Mapping[str, Any], path: Path | None = None
    ) -> SpatialSplitManifest:
        resolved_path = (
            path
            if path is not None
            else Path(str(payload.get("output_path", "data/spatial_split.json")))
        )
        raw_vf = cast(list[dict[str, Any]], payload.get("view_footprints", []))
        raw_of = cast(list[dict[str, Any]], payload.get("object_footprints", []))
        raw_ex = cast(dict[str, list[int]], payload.get("excluded_shape_indices", {}))
        axis_raw = cast(Sequence[float], payload.get("spatial_axis_vector", [1.0, 0.0]))
        axis_vec = (float(axis_raw[0]), float(axis_raw[1])) if len(axis_raw) >= 2 else (1.0, 0.0)

        ub_raw = cast(Sequence[float], payload.get("u_boundaries", [float("inf"), float("inf")]))
        u_bounds = (
            (float(ub_raw[0]), float(ub_raw[1]))
            if len(ub_raw) >= 2
            else (float("inf"), float("inf"))
        )

        map_p_raw = payload.get("map_path")
        map_p = Path(str(map_p_raw)) if map_p_raw is not None else None

        geo_p_raw = payload.get("geojson_path")
        geo_p = Path(str(geo_p_raw)) if geo_p_raw is not None else None

        return cls(
            train_images=tuple(str(x) for x in payload.get("train_images", [])),
            val_images=tuple(str(x) for x in payload.get("val_images", [])),
            test_images=tuple(str(x) for x in payload.get("test_images", [])),
            buffer_excluded_images=tuple(str(x) for x in payload.get("buffer_excluded_images", ())),
            view_footprints=tuple(ViewFootprint3D.from_json(item) for item in raw_vf),
            object_footprints=tuple(ObjectFootprint3D.from_json(item) for item in raw_of),
            excluded_shape_indices={k: tuple(int(i) for i in v) for k, v in raw_ex.items()},
            buffer_m=float(payload.get("buffer_m", 0.0)),
            leaked_objects_count=int(payload.get("leaked_objects_count", 0)),
            output_path=resolved_path,
            map_path=map_p,
            geojson_path=geo_p,
            crs_wkt=str(payload.get("crs_wkt", "")),
            u_boundaries=u_bounds,
            leaked_3d_objects_before_filter=int(payload.get("leaked_3d_objects_before_filter", 0)),
            spatial_axis_vector=axis_vec,
        )


def _match_view(views: Mapping[str, View], img_path: Path) -> View | None:
    if img_path.name in views:
        return views[img_path.name]
    stem = img_path.stem.lower()
    for v_name, v in views.items():
        if Path(v_name).name == img_path.name or Path(v_name).stem.lower() == stem:
            return v
    return None


@dataclass(slots=True)
class _AnnotationObs:
    image_name: str
    shape_index: int
    label: str
    link_id: str | None
    group_id: int | None
    centroid_3d: Float64Array
    radius_m: float
    points_3d: Points3D


def _raycast_polygon_to_utm(
    engine: RaycastingEngine,
    view: View,
    ring_pts: Points2D,
    fallback_centroid_utm: tuple[float, float, float],
    image_name: str,
    shape_index: int,
) -> tuple[Float64Array, float, Points3D]:
    """Raycast interior and perimeter samples of a polygon with foreground depth filtering."""
    densified = densify_ring(ring_pts, step_px=10.0)
    min_u, min_v = np.min(ring_pts, axis=0)
    max_u, max_v = np.max(ring_pts, axis=0)
    us = np.linspace(float(min_u), float(max_u), 5, dtype=np.float64)
    vs = np.linspace(float(min_v), float(max_v), 5, dtype=np.float64)
    gxx, gyy = np.meshgrid(us, vs)
    grid_uv = as_points2d(np.column_stack([gxx.ravel(), gyy.ravel()]))
    inside_mask = points_in_ring(grid_uv, ring_pts)
    c_uv = as_points2d(np.mean(ring_pts, axis=0, keepdims=True))
    interior_uv = as_points2d(np.vstack([grid_uv[inside_mask], c_uv]))

    n_int = len(interior_uv)
    all_uv = as_points2d(np.vstack([interior_uv, densified]))
    all_pts_3d, all_hit = engine.raycast_pixels(view, all_uv)
    all_hit_mask = np.asarray(all_hit, dtype=np.bool_)

    int_pts_3d = all_pts_3d[:n_int]
    int_hit = all_hit_mask[:n_int]
    perim_pts_3d = all_pts_3d[n_int:]
    perim_hit = all_hit_mask[n_int:]

    if int(np.count_nonzero(int_hit)) >= 3:
        int_pts = int_pts_3d[int_hit]
        t_int = np.linalg.norm(int_pts - view.center[None, :], axis=1)
        t_fg = float(np.percentile(t_int, 25.0))
        p60 = float(np.percentile(t_int, 60.0))
        t_low = t_int[t_int <= p60]
        mad = float(np.median(np.abs(t_low - np.median(t_low))))
        sigma_t = max(0.25, 1.4826 * mad, 0.02 * t_fg)
        cutoff = p60 + 2.5 * sigma_t

        all_valid = all_pts_3d[all_hit_mask]
        t_all = np.linalg.norm(all_valid - view.center[None, :], axis=1)
        fg_mask = t_all <= cutoff
        inlier_pts = all_valid[fg_mask] if bool(fg_mask.any()) else int_pts
        c3d: Float64Array = np.asarray(np.median(inlier_pts, axis=0), dtype=np.float64)
        rad = float(np.max(np.linalg.norm(inlier_pts - c3d[None, :], axis=1)))
        pts_stored: Points3D = as_points3d(inlier_pts)
    elif bool(perim_hit.any()):
        hit_pts = perim_pts_3d[perim_hit]
        c3d = np.asarray(np.median(hit_pts, axis=0), dtype=np.float64)
        rad = float(np.max(np.linalg.norm(hit_pts - c3d[None, :], axis=1)))
        pts_stored = as_points3d(hit_pts)
    elif bool(int_hit.any()):
        hit_pts = int_pts_3d[int_hit]
        c3d = np.asarray(np.median(hit_pts, axis=0), dtype=np.float64)
        rad = (
            float(np.max(np.linalg.norm(hit_pts - c3d[None, :], axis=1)))
            if len(hit_pts) > 1
            else 1.0
        )
        pts_stored = as_points3d(hit_pts)
    else:
        logger.warning(
            "All annotation rays missed mesh for '%s' shape %d; falling back to view ground footprint centroid.",
            image_name,
            shape_index,
        )
        c3d_utm = np.array(fallback_centroid_utm, dtype=np.float64)
        return c3d_utm, 1.0, as_points3d(c3d_utm[None, :])

    c3d_utm = np.asarray(
        engine.project_frame.to_utm_vec3((float(c3d[0]), float(c3d[1]), float(c3d[2]))),
        dtype=np.float64,
    )
    pts_utm = engine.project_frame.to_utm_xyz(pts_stored)
    return c3d_utm, rad, pts_utm


def _verify_post_exclusion_leakage(
    object_footprints: tuple[ObjectFootprint3D, ...],
    shape_to_obj: Mapping[tuple[str, int], ObjectFootprint3D],
    view_split_map: Mapping[str, PartitionZone],
    excluded_shape_indices: Mapping[str, tuple[int, ...]],
    buffer_m: float,
) -> int:
    """Count 3D objects violating cross-split isolation or buffer distance after exclusion."""
    obj_active_splits: dict[int, set[PartitionZone]] = {}
    for (img_name, s_idx), obj in shape_to_obj.items():
        img_split = view_split_map[img_name]
        if img_split == "buffer":
            continue
        if s_idx in excluded_shape_indices.get(img_name, ()):
            continue
        obj_active_splits.setdefault(id(obj), set()).add(img_split)

    active_val_test_pts_list = [
        o.centroid_world
        for o in object_footprints
        if o.split in ("val", "test") and len(obj_active_splits.get(id(o), set())) > 0
    ]
    active_val_test_pts = (
        np.array(active_val_test_pts_list, dtype=np.float64)
        if active_val_test_pts_list
        else np.empty((0, 3), dtype=np.float64)
    )
    active_test_pts_list = [
        o.centroid_world
        for o in object_footprints
        if o.split == "test" and len(obj_active_splits.get(id(o), set())) > 0
    ]
    active_test_pts = (
        np.array(active_test_pts_list, dtype=np.float64)
        if active_test_pts_list
        else np.empty((0, 3), dtype=np.float64)
    )

    leaked_count = 0
    for obj in object_footprints:
        active_splits = obj_active_splits.get(id(obj), set())
        if not active_splits:
            continue
        violates = len(active_splits) > 1 or obj.split not in active_splits
        if not violates and obj.split == "train" and len(active_val_test_pts) > 0:
            c_world = np.array(obj.centroid_world, dtype=np.float64)
            min_dist = float(np.min(np.linalg.norm(active_val_test_pts - c_world[None, :], axis=1)))
            if min_dist <= buffer_m:
                violates = True
        elif not violates and obj.split == "val" and len(active_test_pts) > 0:
            c_world = np.array(obj.centroid_world, dtype=np.float64)
            min_dist = float(np.min(np.linalg.norm(active_test_pts - c_world[None, :], axis=1)))
            if min_dist <= buffer_m:
                violates = True
        if violates:
            leaked_count += 1
    return leaked_count


def _warn_cross_split_footprint_overlaps(view_footprints: tuple[ViewFootprint3D, ...]) -> None:
    """Log a warning if active view ground footprints from different splits overlap in XY."""
    by_split: dict[SplitName, list[ViewFootprint3D]] = {"train": [], "val": [], "test": []}
    for vf in view_footprints:
        if vf.split != "buffer":
            by_split[vf.split].append(vf)

    split_pairs: tuple[tuple[SplitName, SplitName], ...] = (
        ("train", "val"),
        ("val", "test"),
        ("train", "test"),
    )
    for split_a, split_b in split_pairs:
        fps_a = by_split[split_a]
        fps_b = by_split[split_b]
        overlap_count = 0
        for va in fps_a:
            ax0, ay0, ax1, ay1 = va.bounds_xy
            for vb in fps_b:
                bx0, by0, bx1, by1 = vb.bounds_xy
                if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                    overlap_count += 1
        if overlap_count > 0:
            logger.warning(
                "Detected %d XY ground-footprint overlap(s) between '%s' and '%s' views "
                "(buffer_m may not fully separate camera frusta; cross-split 3D object "
                "exclusion remains active).",
                overlap_count,
                split_a,
                split_b,
            )


def export_spatial_split_geojson(
    manifest: SpatialSplitManifest,
    output_path: Path,
    ortho_path: Path | None = None,
) -> Path:
    """Export camera footprints, split zones, and 3D objects as RFC 7946 QGIS-compatible GeoJSON."""
    epsg: int | None = None
    if ortho_path is not None and ortho_path.exists():
        try:
            _, epsg = read_raster_crs(ortho_path)
        except Exception:
            epsg = None

    if epsg is None and manifest.crs_wkt:
        import re

        m = re.search(r'AUTHORITY\["EPSG",\s*"(\d+)"\]', manifest.crs_wkt)
        if m:
            epsg = int(m.group(1))
        else:
            try:
                import pyproj

                crs = pyproj.CRS.from_wkt(manifest.crs_wkt)
                epsg = crs.to_epsg()
            except Exception:
                epsg = None

    features: list[dict[str, Any]] = []

    # 1. Zone Strip Bounding Polygons
    u_tv, u_vt = manifest.u_boundaries
    ax_vec = manifest.spatial_axis_vector
    norm_ax = float(np.hypot(ax_vec[0], ax_vec[1]))
    unit_ax = (ax_vec[0] / norm_ax, ax_vec[1] / norm_ax) if norm_ax > 1e-9 else (1.0, 0.0)
    px, py = -unit_ax[1], unit_ax[0]

    xs: list[float] = []
    ys: list[float] = []
    for vf in manifest.view_footprints:
        xs.extend([vf.bounds_xy[0], vf.bounds_xy[2], vf.centroid_world[0]])
        ys.extend([vf.bounds_xy[1], vf.bounds_xy[3], vf.centroid_world[1]])
    for of in manifest.object_footprints:
        xs.append(of.centroid_world[0])
        ys.append(of.centroid_world[1])

    if not xs:
        xs, ys = [0.0, 100.0], [0.0, 100.0]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    pad = max(5.0, 0.10 * max(max_x - min_x, max_y - min_y, 10.0))
    mu_x, mu_y = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)

    all_u = [vf.axis_coord for vf in manifest.view_footprints]
    u_min = min(all_u) if all_u else -50.0
    u_max = max(all_u) if all_u else 50.0

    all_v: list[float] = []
    for x, y in zip(xs, ys, strict=False):
        v = (x - mu_x) * px + (y - mu_y) * py
        all_v.append(v)
    v_min = (min(all_v) - pad) if all_v else -50.0
    v_max = (max(all_v) + pad) if all_v else 50.0

    def make_strip_ring(u_start: float, u_end: float) -> list[list[float]]:
        uvs = [(u_start, v_min), (u_end, v_min), (u_end, v_max), (u_start, v_max), (u_start, v_min)]
        ring: list[list[float]] = []
        for u, v in uvs:
            x = mu_x + u * unit_ax[0] + v * px
            y = mu_y + u * unit_ax[1] + v * py
            ring.append([round(float(x), 4), round(float(y), 4)])
        return ring

    buf_m = manifest.buffer_m
    zone_style = {
        "train": {"fill_color": "#10b981", "stroke_color": "#059669", "fill_opacity": 0.20},
        "val": {"fill_color": "#3b82f6", "stroke_color": "#2563eb", "fill_opacity": 0.20},
        "test": {"fill_color": "#a855f7", "stroke_color": "#9333ea", "fill_opacity": 0.20},
        "buffer": {"fill_color": "#f59e0b", "stroke_color": "#d97706", "fill_opacity": 0.35},
    }

    def add_zone(zone_name: str, u1: float, u2: float) -> None:
        style = zone_style.get(zone_name, zone_style["train"])
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [make_strip_ring(u1, u2)]},
                "properties": {
                    "feature_type": "split_zone",
                    "zone": zone_name,
                    "fill_color": style["fill_color"],
                    "stroke_color": style["stroke_color"],
                    "fill_opacity": style["fill_opacity"],
                    "stroke_width": 2,
                },
            }
        )

    if u_tv != float("inf"):
        u_tr_end = (u_tv - buf_m) if buf_m > 0 else u_tv
        add_zone("train", u_min - pad, u_tr_end)
        if buf_m > 0:
            add_zone("buffer", u_tv - buf_m, u_tv + buf_m)
        if u_vt != float("inf"):
            u_va_start = (u_tv + buf_m) if buf_m > 0 else u_tv
            u_va_end = (u_vt - buf_m) if buf_m > 0 else u_vt
            add_zone("val", u_va_start, u_va_end)
            if buf_m > 0:
                add_zone("buffer", u_vt - buf_m, u_vt + buf_m)
            add_zone("test", u_vt + buf_m, u_max + pad)
        else:
            u_va_start = (u_tv + buf_m) if buf_m > 0 else u_tv
            add_zone("val", u_va_start, u_max + pad)
    else:
        add_zone("train", u_min - pad, u_max + pad)

    # 2. Camera View Footprint Polygons
    for vf in manifest.view_footprints:
        bx0, by0, bx1, by1 = vf.bounds_xy
        ring = [
            [round(bx0, 4), round(by0, 4)],
            [round(bx1, 4), round(by0, 4)],
            [round(bx1, 4), round(by1, 4)],
            [round(bx0, 4), round(by1, 4)],
            [round(bx0, 4), round(by0, 4)],
        ]
        style = zone_style.get(vf.split, zone_style["train"])
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": {
                    "feature_type": "camera_footprint",
                    "image_name": vf.image_name,
                    "split": vf.split,
                    "is_buffer_excluded": vf.split == "buffer",
                    "axis_coord": round(vf.axis_coord, 3),
                    "num_ray_hits": vf.num_ray_hits,
                    "centroid_z": round(vf.centroid_world[2], 3),
                    "fill_color": style["fill_color"],
                    "stroke_color": style["stroke_color"],
                    "fill_opacity": 0.25 if vf.split != "buffer" else 0.35,
                    "stroke_width": 1.5,
                },
            }
        )

    # 3. Camera Optical Center Points
    for vf in manifest.view_footprints:
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(vf.centroid_world[0], 4), round(vf.centroid_world[1], 4)],
                },
                "properties": {
                    "feature_type": "camera_centroid",
                    "image_name": vf.image_name,
                    "split": vf.split,
                    "axis_coord": round(vf.axis_coord, 3),
                    "centroid_z": round(vf.centroid_world[2], 3),
                },
            }
        )

    # 4. 3D Annotated Object Footprints
    for of in manifest.object_footprints:
        ox, oy, _ = of.centroid_world
        rad = max(of.radius_m, 0.5)
        thetas = np.linspace(0, 2.0 * np.pi, 9)
        oct_ring = [
            [round(float(ox + rad * np.cos(th)), 4), round(float(oy + rad * np.sin(th)), 4)]
            for th in thetas
        ]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [oct_ring]},
                "properties": {
                    "feature_type": "object_3d",
                    "object_id": of.object_id,
                    "label": of.label,
                    "split": of.split,
                    "radius_m": round(of.radius_m, 3),
                    "views": list(of.views),
                    "fill_color": "#ef4444",
                    "stroke_color": "#b91c1c",
                    "fill_opacity": 0.40,
                    "stroke_width": 2,
                },
            }
        )

    geojson_dict: dict[str, Any] = {
        "type": "FeatureCollection",
    }
    if epsg is not None:
        geojson_dict["crs"] = {
            "type": "name",
            "properties": {
                "name": f"urn:ogc:def:crs:EPSG::{epsg}",
            },
        }
    geojson_dict["features"] = features

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(geojson_dict, indent=2), encoding="utf-8")
    return output_path


def compute_spatial_split(config: SpatialSplitConfig) -> SpatialSplitManifest:
    r"""Compute a leakage-free 3D raycast spatial dataset split for multi-view UAV imagery.

    Partitions aerial surveys into contiguous spatial zones by raycasting camera viewports
    onto the 3D surface mesh, projecting ground centroids along the dominant horizontal
    principal axis via 2D Principal Component Analysis (PCA):

    $$
    \boldsymbol{\mu} = \frac{1}{N} \sum_{i=1}^N \mathbf{p}_i
    $$

    $$
    \mathbf{C} = \frac{1}{N} \sum_{i=1}^N (\mathbf{p}_i - \boldsymbol{\mu})(\mathbf{p}_i - \boldsymbol{\mu})^\top
    $$

    $$
    u_i = (\mathbf{p}_i - \boldsymbol{\mu}) \cdot \mathbf{v}_1
    $$

    where $\mathbf{v}_1$ is the principal eigenvector of $\mathbf{C}$. 2D annotations are raycast
    to 3D map space and clustered into unique physical objects using transitive closure / Union-Find:

    $$
    \|\mathbf{c}_i - \mathbf{c}_j\|_2 \le \varepsilon_{\text{cluster}}
    $$

    A 3D safety buffer $\delta_{\text{buffer}}$ is enforced along partition boundaries:

    $$
    |u_i - u_{\text{boundary}}| \le \delta_{\text{buffer}}
    $$

    Views within the buffer zone are moved to `buffer_excluded_images` (`split: "buffer"`),
    guaranteeing zero 3D ground object leakage across `train`, `val`, and `test`.

    Args:
        config: Configuration containing images_dir, mesh_path, colmap_dir, split ratios,
            buffer distance, and output paths.

    Returns:
        SpatialSplitManifest containing partitioned image names, view/object footprints,
        and excluded shape indices for zero cross-split 3D leakage.

    Raises:
        ValueError: If no valid raw UAV images are found or if COLMAP views are missing.
    """
    raw_image_paths = validate_raw_uav_images(config.images_dir)
    if not raw_image_paths:
        raise ValueError(f"No valid raw UAV images found in '{config.images_dir}'.")

    engine = (
        config.engine
        if config.engine is not None
        else RaycastingEngine.from_files(config.mesh_path, config.colmap_dir)
    )

    grid_k = max(2, config.grid_samples_per_side)
    view_records: list[dict[str, Any]] = []
    centroids_2d: list[tuple[float, float]] = []

    for img_p in raw_image_paths:
        view_opt = _match_view(engine.views, img_p)
        if view_opt is None:
            raise ValueError(f"Image '{img_p.name}' not found in COLMAP reconstruction views.")
        view: View = view_opt

        w, h = float(view.width), float(view.height)
        xs = np.linspace(0.5, w - 0.5, grid_k, dtype=np.float64)
        ys = np.linspace(0.5, h - 0.5, grid_k, dtype=np.float64)
        xx, yy = np.meshgrid(xs, ys)
        uv: Points2D = as_points2d(np.column_stack([xx.ravel(), yy.ravel()]))
        pts_3d, hit = engine.raycast_pixels(view, uv)
        num_hits = int(np.count_nonzero(hit))
        if num_hits > 0:
            hit_pts = pts_3d[hit]
            c_world = np.mean(hit_pts, axis=0)
            xmin = float(np.min(hit_pts[:, 0]))
            ymin = float(np.min(hit_pts[:, 1]))
            xmax = float(np.max(hit_pts[:, 0]))
            ymax = float(np.max(hit_pts[:, 1]))
        else:
            c_cam = view.center
            c_world = c_cam
            xmin = float(c_cam[0])
            ymin = float(c_cam[1])
            xmax = float(c_cam[0])
            ymax = float(c_cam[1])

        cw_raw = (float(c_world[0]), float(c_world[1]), float(c_world[2]))
        cw_tuple = engine.project_frame.to_utm_vec3(cw_raw)
        bounds_tuple = engine.project_frame.to_utm_bounds_xy((xmin, ymin, xmax, ymax))
        centroids_2d.append((cw_tuple[0], cw_tuple[1]))
        view_records.append(
            {
                "image_name": img_p.name,
                "image_path": img_p,
                "view": view,
                "centroid_world": cw_tuple,
                "bounds_xy": bounds_tuple,
                "num_ray_hits": num_hits,
            }
        )

    # 2D PCA on view ground centroids
    pts_2d_arr: Float64Array = np.array(centroids_2d, dtype=np.float64)
    n_views = len(pts_2d_arr)
    mu: Float64Array = np.mean(pts_2d_arr, axis=0) if n_views > 0 else np.zeros(2, dtype=np.float64)
    axis_vec: Float64Array = np.array([1.0, 0.0], dtype=np.float64)

    if n_views >= 2:
        diff: Float64Array = pts_2d_arr - mu[None, :]
        cov: Float64Array = (diff.T @ diff) / float(n_views)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        lambda_max = float(eigenvalues[1])
        lambda_min = float(eigenvalues[0])
        if (lambda_max - lambda_min) > 1e-5 and lambda_max > 1e-8:
            v_cand: Float64Array = eigenvectors[:, 1].copy()
            v_norm = float(np.linalg.norm(v_cand))
            if v_norm > 1e-9:
                axis_vec = v_cand / v_norm
                if axis_vec[0] < -1e-6 or (abs(axis_vec[0]) <= 1e-6 and axis_vec[1] < 0):
                    axis_vec = -axis_vec

    for rec in view_records:
        c_xy = np.array([rec["centroid_world"][0], rec["centroid_world"][1]], dtype=np.float64)
        rec["axis_coord"] = float(np.dot(c_xy - mu, axis_vec))

    # Sort views along axis
    view_records.sort(key=lambda r: float(r["axis_coord"]))

    r_train, r_val, r_test = config.train_ratio, config.val_ratio, config.test_ratio
    total_r = r_train + r_val + r_test
    if total_r > 0:
        r_train /= total_r
        r_val /= total_r
        r_test /= total_r

    if n_views == 1:
        n_tr, n_va, n_te = 1, 0, 0
    elif n_views == 2:
        n_tr, n_va, n_te = 1, 1, 0
    else:
        n_tr = round(n_views * r_train)
        n_va = round(n_views * r_val)
        n_te = n_views - n_tr - n_va

        min_tr = 1
        min_va = 1
        min_te = 1 if r_test > 0 else 0

        n_tr = max(min_tr, n_tr)
        n_va = max(min_va, n_va)
        n_te = max(min_te, n_te)

        while n_tr + n_va + n_te > n_views:
            cands: list[tuple[str, int]] = []
            if n_tr > min_tr:
                cands.append(("train", n_tr))
            if n_va > min_va:
                cands.append(("val", n_va))
            if n_te > min_te:
                cands.append(("test", n_te))
            if not cands:
                break
            best_name = max(cands, key=lambda x: x[1])[0]
            if best_name == "train":
                n_tr -= 1
            elif best_name == "val":
                n_va -= 1
            else:
                n_te -= 1

        while n_tr + n_va + n_te < n_views:
            n_tr += 1

    for idx, rec in enumerate(view_records):
        if idx < n_tr:
            rec["split"] = "train"
        elif idx < n_tr + n_va:
            rec["split"] = "val"
        else:
            rec["split"] = "test"

    u_train_val = (
        float(0.5 * (view_records[n_tr - 1]["axis_coord"] + view_records[n_tr]["axis_coord"]))
        if n_va > 0
        else float("inf")
    )
    u_val_test = (
        float(
            0.5
            * (
                view_records[n_tr + n_va - 1]["axis_coord"]
                + view_records[n_tr + n_va]["axis_coord"]
            )
        )
        if n_te > 0
        else float("inf")
    )

    if config.buffer_m > 0 and n_views >= 4:
        current_counts = {
            "train": sum(1 for r in view_records if r["split"] == "train"),
            "val": sum(1 for r in view_records if r["split"] == "val"),
            "test": sum(1 for r in view_records if r["split"] == "test"),
        }
        min_required = {
            "train": 1,
            "val": 1 if n_va > 0 else 0,
            "test": 1 if n_te > 0 else 0,
        }

        candidates: list[tuple[float, dict[str, Any]]] = []
        for rec in view_records:
            u_i = float(rec["axis_coord"])
            d_tv = abs(u_i - u_train_val) if u_train_val != float("inf") else float("inf")
            d_vt = abs(u_i - u_val_test) if u_val_test != float("inf") else float("inf")
            min_dist = min(d_tv, d_vt)
            if min_dist <= config.buffer_m:
                candidates.append((min_dist, rec))

        candidates.sort(key=lambda item: item[0])
        for _, rec in candidates:
            s = rec["split"]
            if current_counts[s] > min_required[s]:
                rec["split"] = "buffer"
                current_counts[s] -= 1

    view_footprints = tuple(
        ViewFootprint3D(
            image_name=rec["image_name"],
            centroid_world=rec["centroid_world"],
            bounds_xy=rec["bounds_xy"],
            axis_coord=rec["axis_coord"],
            split=rec["split"],
            num_ray_hits=rec["num_ray_hits"],
        )
        for rec in view_records
    )
    train_images = tuple(rec["image_name"] for rec in view_records if rec["split"] == "train")
    val_images = tuple(rec["image_name"] for rec in view_records if rec["split"] == "val")
    test_images = tuple(rec["image_name"] for rec in view_records if rec["split"] == "test")
    buffer_excluded_images = tuple(
        rec["image_name"] for rec in view_records if rec["split"] == "buffer"
    )
    view_split_map: dict[str, PartitionZone] = {
        rec["image_name"]: rec["split"] for rec in view_records
    }

    # Raycast annotations from sidecars
    observations: list[_AnnotationObs] = []
    for rec in view_records:
        img_p: Path = rec["image_path"]
        view: View = rec["view"]
        sc_p = sidecar_path(img_p, annotations_dir=config.annotations_dir)
        if not sc_p.exists():
            continue
        sc = load_sidecar(sc_p)
        for s_idx, poly in enumerate(sc.polygons):
            ring_pts: Points2D = poly.ring_points()
            if len(ring_pts) == 0:
                continue
            c3d, rad, pts_stored = _raycast_polygon_to_utm(
                engine=engine,
                view=view,
                ring_pts=ring_pts,
                fallback_centroid_utm=rec["centroid_world"],
                image_name=img_p.name,
                shape_index=s_idx,
            )

            observations.append(
                _AnnotationObs(
                    image_name=img_p.name,
                    shape_index=s_idx,
                    label=poly.label,
                    link_id=poly.link_id,
                    group_id=poly.group_id,
                    centroid_3d=c3d,
                    radius_m=max(rad, 0.5),
                    points_3d=pts_stored,
                )
            )

    # Cluster annotations into unique 3D objects using Union-Find
    m_obs = len(observations)
    parent = list(range(m_obs))

    def find(i: int) -> int:
        root = i
        while parent[root] != root:
            root = parent[root]
        curr = i
        while curr != root:
            nxt = parent[curr]
            parent[curr] = root
            curr = nxt
        return root

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj

    # 1. Cluster by link_id
    link_to_indices: dict[str, list[int]] = {}
    for idx, obs in enumerate(observations):
        if obs.link_id:
            link_to_indices.setdefault(obs.link_id, []).append(idx)
    for indices in link_to_indices.values():
        for k in range(1, len(indices)):
            union(indices[0], indices[k])

    # 2. Cluster by 3D centroid proximity <= object_cluster_eps_m
    for i in range(m_obs):
        for j in range(i + 1, m_obs):
            if observations[i].label == observations[j].label:
                if (
                    observations[i].link_id
                    and observations[j].link_id
                    and observations[i].link_id != observations[j].link_id
                ):
                    continue
                dist_ij = float(
                    np.linalg.norm(observations[i].centroid_3d - observations[j].centroid_3d)
                )
                if dist_ij <= config.object_cluster_eps_m:
                    union(i, j)

    clusters: dict[int, list[_AnnotationObs]] = {}
    for i in range(m_obs):
        r = find(i)
        clusters.setdefault(r, []).append(observations[i])

    object_footprints_list: list[ObjectFootprint3D] = []
    shape_to_obj: dict[tuple[str, int], ObjectFootprint3D] = {}

    for _cluster_root, obs_list in sorted(clusters.items()):
        explicit_link = next((o.link_id for o in obs_list if o.link_id), None)
        obj_id = explicit_link if explicit_link else f"obj_{len(object_footprints_list):04d}"
        label = obs_list[0].label
        all_pts_list: list[Float64Array] = [o.centroid_3d for o in obs_list]
        c_obj: Float64Array = np.mean(np.array(all_pts_list, dtype=np.float64), axis=0)
        cw_tuple = (float(c_obj[0]), float(c_obj[1]), float(c_obj[2]))

        rad = max(float(np.linalg.norm(o.centroid_3d - c_obj) + o.radius_m) for o in obs_list)
        views_tuple = tuple(sorted(set(o.image_name for o in obs_list)))
        obj_axis = float(np.dot(c_obj[:2] - mu, axis_vec))

        if u_val_test != float("inf") and obj_axis >= u_val_test:
            obj_split: PartitionZone = "test"
        elif u_train_val != float("inf") and obj_axis >= u_train_val:
            obj_split = "val"
        else:
            obj_split = "train"

        obj_fp = ObjectFootprint3D(
            object_id=obj_id,
            label=label,
            centroid_world=cw_tuple,
            radius_m=round(rad, 3),
            split=obj_split,
            views=views_tuple,
        )
        object_footprints_list.append(obj_fp)
        for o in obs_list:
            shape_to_obj[(o.image_name, o.shape_index)] = obj_fp

    object_footprints = tuple(object_footprints_list)

    # Check cross-split proximity between objects
    near_different_split: set[str] = set()
    for i, o1 in enumerate(object_footprints):
        p1 = np.array(o1.centroid_world, dtype=np.float64)
        for j in range(i + 1, len(object_footprints)):
            o2 = object_footprints[j]
            if o1.split != o2.split:
                p2 = np.array(o2.centroid_world, dtype=np.float64)
                dist_12 = float(np.linalg.norm(p1 - p2))
                if dist_12 <= config.buffer_m:
                    near_different_split.add(o1.object_id)
                    near_different_split.add(o2.object_id)

    # Count leaked objects before filter
    leaked_before_count = 0
    for obj in object_footprints:
        view_splits = {view_split_map[v] for v in obj.views}
        has_cross_split_views = len(view_splits) > 1 or (
            obj.split not in view_splits if view_splits else False
        )
        is_near_cross_split = obj.object_id in near_different_split
        if has_cross_split_views or is_near_cross_split:
            leaked_before_count += 1

    # Populate excluded_shape_indices to enforce 0 leakage
    excluded_map: dict[str, list[int]] = {}
    val_test_objs = [o for o in object_footprints if o.split in ("val", "test")]
    val_test_pts = (
        np.array([o.centroid_world for o in val_test_objs], dtype=np.float64)
        if val_test_objs
        else np.empty((0, 3), dtype=np.float64)
    )

    test_objs = [o for o in object_footprints if o.split == "test"]
    test_pts = (
        np.array([o.centroid_world for o in test_objs], dtype=np.float64)
        if test_objs
        else np.empty((0, 3), dtype=np.float64)
    )

    for (img_name, s_idx), obj in shape_to_obj.items():
        img_split = view_split_map[img_name]
        exclude = False

        if obj.split != img_split:
            exclude = True
        elif img_split == "train" and len(val_test_pts) > 0:
            c_world = np.array(obj.centroid_world, dtype=np.float64)
            min_dist = float(np.min(np.linalg.norm(val_test_pts - c_world[None, :], axis=1)))
            if min_dist <= config.buffer_m:
                exclude = True
        elif img_split == "val" and len(test_pts) > 0:
            c_world = np.array(obj.centroid_world, dtype=np.float64)
            min_dist = float(np.min(np.linalg.norm(test_pts - c_world[None, :], axis=1)))
            if min_dist <= config.buffer_m:
                exclude = True

        if exclude:
            excluded_map.setdefault(img_name, []).append(s_idx)

    excluded_shape_indices = {
        img_name: tuple(sorted(set(indices))) for img_name, indices in sorted(excluded_map.items())
    }

    leaked_after_count = _verify_post_exclusion_leakage(
        object_footprints=object_footprints,
        shape_to_obj=shape_to_obj,
        view_split_map=view_split_map,
        excluded_shape_indices=excluded_shape_indices,
        buffer_m=config.buffer_m,
    )
    _warn_cross_split_footprint_overlaps(view_footprints)

    map_output_p = (
        config.map_output_path
        if config.map_output_path is not None
        else config.output_path.with_name(f"{config.output_path.stem}_map.png")
    )
    geojson_output_p = (
        config.geojson_output_path
        if config.geojson_output_path is not None
        else config.output_path.with_name(f"{config.output_path.stem}_qgis.geojson")
    )

    crs_wkt_val = ""
    if config.ortho_path is not None and config.ortho_path.exists():
        try:
            crs_wkt_val, _ = read_raster_crs(config.ortho_path)
        except Exception:
            crs_wkt_val = ""
    if not crs_wkt_val and engine.project_frame.crs_wkt:
        crs_wkt_val = engine.project_frame.crs_wkt

    manifest = SpatialSplitManifest(
        train_images=train_images,
        val_images=val_images,
        test_images=test_images,
        buffer_excluded_images=buffer_excluded_images,
        view_footprints=view_footprints,
        object_footprints=object_footprints,
        excluded_shape_indices=excluded_shape_indices,
        buffer_m=config.buffer_m,
        leaked_objects_count=leaked_after_count,
        output_path=config.output_path,
        map_path=map_output_p,
        geojson_path=geojson_output_p,
        crs_wkt=crs_wkt_val,
        u_boundaries=(u_train_val, u_val_test),
        leaked_3d_objects_before_filter=leaked_before_count,
        spatial_axis_vector=(float(axis_vec[0]), float(axis_vec[1])),
    )

    export_spatial_split_geojson(
        manifest=manifest,
        output_path=geojson_output_p,
        ortho_path=config.ortho_path,
    )
    plot_spatial_split_map(
        manifest=manifest,
        output_path=map_output_p,
        ortho_path=config.ortho_path,
    )

    config.output_path.parent.mkdir(parents=True, exist_ok=True)
    config.output_path.write_text(json.dumps(manifest.to_json(), indent=2), encoding="utf-8")
    logger.info(
        "Spatial split computed: %d train, %d val, %d test views, %d buffer views (%d leaked 3D objects). Saved to %s",
        len(train_images),
        len(val_images),
        len(test_images),
        len(buffer_excluded_images),
        leaked_after_count,
        config.output_path,
    )
    return manifest


def load_spatial_split(path: Path) -> SpatialSplitManifest:
    """Load a SpatialSplitManifest from a JSON file.

    Args:
        path: Path to the `spatial_split.json` manifest file.

    Returns:
        The deserialized SpatialSplitManifest instance.

    Raises:
        FileNotFoundError: If the manifest file does not exist.
        ValueError: If the JSON payload cannot be parsed as a valid SpatialSplitManifest.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Spatial split manifest not found at '{path}'")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return SpatialSplitManifest.from_json(payload, path=path)
