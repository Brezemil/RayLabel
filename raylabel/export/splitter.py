"""Slice-direct 3D raycast spatial dataset splitter with IoMin overlap & 3D object isolation."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

from raylabel._typed.shapes import find_cross_split_overlaps, repair_ring, ring_area
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import PolygonShape, TaskType
from raylabel.camera import View
from raylabel.export.grid import SliceSpec, clip_polygons_to_slice
from raylabel.geometry import densify_ring, points_in_ring
from raylabel.types import Float64Array, Points2D, Points3D, as_points2d, as_points3d

logger = logging.getLogger(__name__)

SplitName = Literal["train", "val", "test"]
ExportFolder = Literal["train", "val", "test", "buffer"]
ExclusionReason = Literal[
    "",
    "buffer_zone",
    "cross_split_overlap",
    "object_3d_leakage",
    "no_mesh_hit",
]


@dataclass(frozen=True, slots=True)
class SliceFootprint3D:
    """3D-raycast ground footprint and partition assignment for one exported slice."""

    tile_stem: str
    tile_filename: str
    source_image: str
    spec: SliceSpec
    centroid_world: tuple[float, float, float]
    polygon_xy: tuple[tuple[float, float], ...]
    bounds_xy: tuple[float, float, float, float]
    area_m2: float
    axis_coord: float
    split: ExportFolder
    exclusion_reason: ExclusionReason
    num_ray_hits: int
    has_ground_footprint: bool
    annotations: tuple[PolygonShape, ...]

    @property
    def geojson_split(self) -> str:
        """Split tag used in QGIS GeoJSON ('train', 'val', 'test', or 'overlap')."""
        return "overlap" if self.split == "buffer" else self.split


@dataclass(frozen=True, slots=True)
class ObjectFootprint3D:
    """Clustered 3D physical object observed across one or more slice tiles."""

    object_id: str
    label: str
    centroid_world: tuple[float, float, float]
    radius_m: float
    split: ExportFolder
    tiles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SpatialSplitResult:
    """Complete result of slice-direct 3D spatial partitioning and overlap isolation."""

    slices: tuple[SliceFootprint3D, ...]
    objects: tuple[ObjectFootprint3D, ...]
    axis_origin: tuple[float, float]
    axis_vector: tuple[float, float]
    u_boundaries: tuple[float, float]
    buffer_m: float
    max_footprint_overlap: float
    leaked_objects_count: int
    cross_split_overlap_violations: int
    crs_wkt: str = ""
    epsg: int | None = None

    def slices_for(self, folder: ExportFolder) -> tuple[SliceFootprint3D, ...]:
        """Return slice footprints assigned to a given folder."""
        return tuple(s for s in self.slices if s.split == folder)


def match_view_for_image(views: Mapping[str, View], img_path: Path) -> View | None:
    """Resolve calibrated ``View`` matching an image file by exact name or case-insensitive stem."""
    if img_path.name in views:
        return views[img_path.name]
    stem = img_path.stem.lower()
    for v_name, v in views.items():
        if Path(v_name).name == img_path.name or Path(v_name).stem.lower() == stem:
            return v
    return None


def raycast_polygon_to_utm(
    engine: RaycastingEngine,
    view: View,
    ring_pts: Points2D,
    fallback_centroid_utm: tuple[float, float, float],
    *,
    image_name: str = "",
    shape_index: int = 0,
) -> tuple[Float64Array, float, Points3D]:
    """Raycast masked interior + perimeter samples with foreground depth filtering into UTM."""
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
        logger.debug(
            "All annotation rays missed mesh for '%s' shape %d; falling back to slice centroid.",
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


def _raycast_slice_ground_footprint(
    engine: RaycastingEngine,
    view: View,
    spec: SliceSpec,
) -> tuple[
    bool, tuple[float, float, float], Points2D, tuple[float, float, float, float], float, int
]:
    """Raycast 16 perimeter + 3x3 interior slice pixels onto the mesh in UTM."""
    u0 = float(spec.x0) + 0.5
    v0 = float(spec.y0) + 0.5
    u1 = max(u0 + 0.5, float(spec.x0 + spec.read_w) - 0.5)
    v1 = max(v0 + 0.5, float(spec.y0 + spec.read_h) - 0.5)
    ts = np.arange(4, dtype=np.float64) / 4.0

    top = np.column_stack([u0 + ts * (u1 - u0), np.full(4, v0, dtype=np.float64)])
    right = np.column_stack([np.full(4, u1, dtype=np.float64), v0 + ts * (v1 - v0)])
    bottom = np.column_stack([u1 - ts * (u1 - u0), np.full(4, v1, dtype=np.float64)])
    left = np.column_stack([np.full(4, u0, dtype=np.float64), v1 - ts * (v1 - v0)])

    ixs = np.linspace(u0 + 0.15 * (u1 - u0), u1 - 0.15 * (u1 - u0), 3, dtype=np.float64)
    iys = np.linspace(v0 + 0.15 * (v1 - v0), v1 - 0.15 * (v1 - v0), 3, dtype=np.float64)
    gxx, gyy = np.meshgrid(ixs, iys)
    interior = np.column_stack([gxx.ravel(), gyy.ravel()])

    samples = as_points2d(np.vstack([top, right, bottom, left, interior]))
    pts_3d, hit = engine.raycast_pixels(view, samples)
    hit_mask = np.asarray(hit, dtype=np.bool_)
    num_hits = int(np.count_nonzero(hit_mask))

    if num_hits < 3:
        c_utm = engine.project_frame.to_utm_vec3(
            (float(view.center[0]), float(view.center[1]), float(view.center[2]))
        )
        return (
            False,
            c_utm,
            np.empty((0, 2), dtype=np.float64),
            (c_utm[0], c_utm[1], c_utm[0], c_utm[1]),
            0.0,
            num_hits,
        )

    all_utm = engine.project_frame.to_utm_xyz(pts_3d[hit_mask])
    center_xyz = np.mean(all_utm, axis=0)
    centroid_utm = (float(center_xyz[0]), float(center_xyz[1]), float(center_xyz[2]))

    perim_hits = hit_mask[:16]
    poly_ring = np.empty((0, 2), dtype=np.float64)
    if int(np.count_nonzero(perim_hits)) >= 3:
        perim_utm = engine.project_frame.to_utm_xy(pts_3d[:16][perim_hits, :2])
        parts = repair_ring(perim_utm)
        if parts:
            poly_ring = max(parts, key=ring_area)

    xmin = float(np.min(all_utm[:, 0]))
    ymin = float(np.min(all_utm[:, 1]))
    xmax = float(np.max(all_utm[:, 0]))
    ymax = float(np.max(all_utm[:, 1]))
    if len(poly_ring) < 3 or ring_area(poly_ring) <= 0.0:
        poly_ring = as_points2d(
            np.array([[xmin, ymin], [xmax, ymin], [xmax, ymax], [xmin, ymax]], dtype=np.float64)
        )

    b_x0 = float(np.min(poly_ring[:, 0]))
    b_y0 = float(np.min(poly_ring[:, 1]))
    b_x1 = float(np.max(poly_ring[:, 0]))
    b_y1 = float(np.max(poly_ring[:, 1]))
    area_m2 = ring_area(poly_ring)
    return True, centroid_utm, poly_ring, (b_x0, b_y0, b_x1, b_y1), area_m2, num_hits


@dataclass(slots=True)
class _SliceRecord:
    tile_stem: str
    tile_filename: str
    source_image: str
    image_path: Path
    view: View
    spec: SliceSpec
    has_ground_footprint: bool
    centroid_world: tuple[float, float, float]
    poly_ring: Points2D
    bounds_xy: tuple[float, float, float, float]
    area_m2: float
    num_ray_hits: int
    axis_coord: float
    split: ExportFolder
    exclusion_reason: ExclusionReason
    annotations: list[PolygonShape]


@dataclass(slots=True)
class _ObsRecord:
    slice_idx: int
    tile_filename: str
    label: str
    link_id: str | None
    centroid_3d: Float64Array
    radius_m: float


def compute_slice_spatial_split(
    *,
    engine: RaycastingEngine,
    slice_inputs: Sequence[tuple[Path, View, SliceSpec, list[PolygonShape], str]],
    slice_size: int | None = None,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    buffer_m: float = 2.0,
    max_footprint_overlap: float = 0.0,
    object_cluster_eps_m: float = 1.5,
    task_type: TaskType = "segmentation",
    min_area_fraction: float = 0.01,
    min_area_px: float = 16.0,
    crs_wkt: str = "",
    epsg: int | None = None,
) -> SpatialSplitResult:
    """Partition image slices directly in 3D UTM ground space with zero leakage.

    Args:
        engine: Initialized RaycastingEngine.
        slice_inputs: Sequence of ``(image_path, view, spec, source_polygons, ext)`` tuples.
        slice_size: Target tile size in pixels, or ``None`` for full-frame mode.
        train_ratio: Fraction of valid slices initially allocated to train.
        val_ratio: Fraction of valid slices initially allocated to val.
        test_ratio: Fraction of valid slices initially allocated to test.
        buffer_m: Safety margin (m) along PCA partition boundaries where slices move to ``buffer``.
        max_footprint_overlap: Maximum allowed cross-split Intersection-over-Minimum-Area (``IoMin``).
        object_cluster_eps_m: 3D centroid distance threshold (m) for same-object clustering.
        task_type: Clip annotations as ``"segmentation"`` polygons or ``"bbox"`` rectangles.
        min_area_fraction: Minimum surviving area fraction after slice border clipping.
        min_area_px: Minimum surviving area in pixels after slice border clipping.
        crs_wkt: Optional CRS WKT metadata for GeoJSON/summary.
        epsg: Optional EPSG code for GeoJSON/summary.

    Returns:
        ``SpatialSplitResult`` with slice assignments, GeoJSON/map PCA frame, and zero leakage.
    """
    records: list[_SliceRecord] = []
    for img_path, view, spec, src_polys, out_ext in slice_inputs:
        tile_stem = (
            f"{img_path.stem}_s{slice_size}_x{spec.x0}_y{spec.y0}"
            if slice_size is not None
            else img_path.stem
        )
        tile_filename = f"{tile_stem}{out_ext}"
        clipped, _ = clip_polygons_to_slice(
            src_polys,
            spec,
            min_area_fraction=min_area_fraction,
            min_area_px=min_area_px,
            task_type=task_type,
        )
        has_fp, centroid_w, poly_ring, bounds_xy, area_m2, num_hits = (
            _raycast_slice_ground_footprint(engine, view, spec)
        )
        records.append(
            _SliceRecord(
                tile_stem=tile_stem,
                tile_filename=tile_filename,
                source_image=img_path.name,
                image_path=img_path,
                view=view,
                spec=spec,
                has_ground_footprint=has_fp,
                centroid_world=centroid_w,
                poly_ring=poly_ring,
                bounds_xy=bounds_xy,
                area_m2=area_m2,
                num_ray_hits=num_hits,
                axis_coord=0.0,
                split="buffer",
                exclusion_reason="no_mesh_hit" if not has_fp else "",
                annotations=clipped,
            )
        )

    valid_indices = [idx for idx, r in enumerate(records) if r.has_ground_footprint]
    n_valid = len(valid_indices)

    if n_valid == 0:
        return SpatialSplitResult(
            slices=tuple(
                SliceFootprint3D(
                    tile_stem=r.tile_stem,
                    tile_filename=r.tile_filename,
                    source_image=r.source_image,
                    spec=r.spec,
                    centroid_world=r.centroid_world,
                    polygon_xy=tuple((float(p[0]), float(p[1])) for p in r.poly_ring),
                    bounds_xy=r.bounds_xy,
                    area_m2=r.area_m2,
                    axis_coord=r.axis_coord,
                    split=r.split,
                    exclusion_reason=r.exclusion_reason,
                    num_ray_hits=r.num_ray_hits,
                    has_ground_footprint=r.has_ground_footprint,
                    annotations=tuple(r.annotations),
                )
                for r in records
            ),
            objects=(),
            axis_origin=(0.0, 0.0),
            axis_vector=(1.0, 0.0),
            u_boundaries=(float("inf"), float("inf")),
            buffer_m=buffer_m,
            max_footprint_overlap=max_footprint_overlap,
            leaked_objects_count=0,
            cross_split_overlap_violations=0,
            crs_wkt=crs_wkt,
            epsg=epsg,
        )

    # 2. Compute 2D PCA over valid slice ground centroids and retain exact PCA mean mu
    pts_2d: Float64Array = np.array(
        [[records[idx].centroid_world[0], records[idx].centroid_world[1]] for idx in valid_indices],
        dtype=np.float64,
    )
    mu: Float64Array = np.asarray(np.mean(pts_2d, axis=0), dtype=np.float64)
    axis_vec: Float64Array = np.array([1.0, 0.0], dtype=np.float64)
    if n_valid >= 2:
        diff: Float64Array = pts_2d - mu[None, :]
        cov: Float64Array = (diff.T @ diff) / float(n_valid)
        eigvals, eigvecs = np.linalg.eigh(cov)
        if float(eigvals[1] - eigvals[0]) > 1e-5 and float(eigvals[1]) > 1e-8:
            v_cand: Float64Array = eigvecs[:, 1].copy()
            v_norm = float(np.linalg.norm(v_cand))
            if v_norm > 1e-9:
                axis_vec = v_cand / v_norm
                if axis_vec[0] < -1e-6 or (abs(axis_vec[0]) <= 1e-6 and axis_vec[1] < 0):
                    axis_vec = -axis_vec

    for idx in valid_indices:
        c_xy = np.array(
            [records[idx].centroid_world[0], records[idx].centroid_world[1]], dtype=np.float64
        )
        records[idx].axis_coord = float(np.dot(c_xy - mu, axis_vec))

    sorted_valid = sorted(valid_indices, key=lambda idx: records[idx].axis_coord)

    # Initial ratio-based assignment
    r_tr = max(0.0, train_ratio)
    r_va = max(0.0, val_ratio)
    r_te = max(0.0, test_ratio)
    r_tot = r_tr + r_va + r_te
    if r_tot <= 0.0:
        r_tr, r_va, r_te = 1.0, 0.0, 0.0
    else:
        r_tr /= r_tot
        r_va /= r_tot
        r_te /= r_tot

    if n_valid == 1:
        n_tr, n_va, n_te = 1, 0, 0
    elif n_valid == 2:
        n_tr = 1
        n_va = 1 if (r_va > 0.0 or r_te <= 0.0) else 0
        n_te = n_valid - n_tr - n_va
    else:
        n_tr = round(n_valid * r_tr)
        n_va = round(n_valid * r_va)
        n_te = n_valid - n_tr - n_va
        min_tr = 1 if r_tr > 0.0 else 0
        min_va = 1 if r_va > 0.0 else 0
        min_te = 1 if r_te > 0.0 else 0
        n_tr = max(min_tr, n_tr)
        n_va = max(min_va, n_va)
        n_te = max(min_te, n_te)

        while n_tr + n_va + n_te > n_valid:
            cands: list[tuple[str, int]] = []
            if n_tr > min_tr:
                cands.append(("train", n_tr))
            if n_va > min_va:
                cands.append(("val", n_va))
            if n_te > min_te:
                cands.append(("test", n_te))
            if not cands:
                if n_te > 0:
                    cands.append(("test", n_te))
                elif n_va > 0:
                    cands.append(("val", n_va))
                else:
                    cands.append(("train", n_tr))
            best = max(cands, key=lambda x: x[1])[0]
            if best == "train":
                n_tr -= 1
            elif best == "val":
                n_va -= 1
            else:
                n_te -= 1

        while n_tr + n_va + n_te < n_valid:
            n_tr += 1

    for pos, idx in enumerate(sorted_valid):
        if pos < n_tr:
            records[idx].split = "train"
        elif pos < n_tr + n_va:
            records[idx].split = "val"
        else:
            records[idx].split = "test"

    u_tv = (
        float(
            0.5
            * (records[sorted_valid[n_tr - 1]].axis_coord + records[sorted_valid[n_tr]].axis_coord)
        )
        if n_tr > 0 and (n_va > 0 or n_te > 0)
        else float("inf")
    )
    u_vt = (
        float(
            0.5
            * (
                records[sorted_valid[n_tr + n_va - 1]].axis_coord
                + records[sorted_valid[n_tr + n_va]].axis_coord
            )
        )
        if n_va > 0 and n_te > 0
        else float("inf")
    )

    def _dist_to_boundary(rec: _SliceRecord) -> float:
        d1 = abs(rec.axis_coord - u_tv) if u_tv != float("inf") else float("inf")
        d2 = abs(rec.axis_coord - u_vt) if u_vt != float("inf") else float("inf")
        return min(d1, d2)

    def _active_counts() -> dict[str, int]:
        return {
            "train": sum(1 for r in records if r.split == "train"),
            "val": sum(1 for r in records if r.split == "val"),
            "test": sum(1 for r in records if r.split == "test"),
        }

    # 3. Buffer-zone diversion
    if buffer_m > 0.0 and n_valid >= 3:
        min_req = {
            "train": 1 if n_tr > 0 else 0,
            "val": 1 if n_va > 0 else 0,
            "test": 1 if n_te > 0 else 0,
        }
        counts = _active_counts()
        buf_cands = [
            (_dist_to_boundary(records[idx]), idx)
            for idx in sorted_valid
            if _dist_to_boundary(records[idx]) <= buffer_m
        ]
        buf_cands.sort(key=lambda item: item[0])
        for _, idx in buf_cands:
            sp = records[idx].split
            if counts[sp] > min_req.get(sp, 0):
                records[idx].split = "buffer"
                records[idx].exclusion_reason = "buffer_zone"
                counts[sp] -= 1

    # 4. Cross-split ground footprint overlap elimination via IoMin
    rings_xy = [r.poly_ring for r in records]
    while True:
        splits_now = [r.split for r in records]
        violations = find_cross_split_overlaps(
            rings_xy, splits_now, max_iomin=max_footprint_overlap
        )
        if not violations:
            break
        deg: dict[int, int] = {}
        for i, j, _ in violations:
            deg[i] = deg.get(i, 0) + 1
            deg[j] = deg.get(j, 0) + 1
        counts = _active_counts()

        def _victim_score(
            idx: int,
            _counts: dict[str, int] = counts,
            _deg: dict[int, int] = deg,
        ) -> tuple[int, int, float, float]:
            rec = records[idx]
            non_last = 1 if _counts.get(rec.split, 0) > 1 else 0
            return (_deg[idx], non_last, rec.area_m2, -_dist_to_boundary(rec))

        victim = max(deg.keys(), key=_victim_score)
        records[victim].split = "buffer"
        records[victim].exclusion_reason = "cross_split_overlap"

    remaining_overlaps = len(
        find_cross_split_overlaps(
            rings_xy, [r.split for r in records], max_iomin=max_footprint_overlap
        )
    )

    # 5. Raycast slice annotations to 3D, cluster physical objects, and eliminate cross-split 3D leakage
    obs_list: list[_ObsRecord] = []
    for s_idx, rec in enumerate(records):
        if not rec.has_ground_footprint or not rec.annotations:
            continue
        offset = np.array([float(rec.spec.x0), float(rec.spec.y0)], dtype=np.float64)
        for ann_idx, poly in enumerate(rec.annotations):
            ring_full = poly.ring_points() + offset
            if len(ring_full) < 3:
                continue
            c3d, rad, _ = raycast_polygon_to_utm(
                engine,
                rec.view,
                ring_full,
                rec.centroid_world,
                image_name=rec.source_image,
                shape_index=ann_idx,
            )
            obs_list.append(
                _ObsRecord(
                    slice_idx=s_idx,
                    tile_filename=rec.tile_filename,
                    label=poly.label,
                    link_id=poly.link_id,
                    centroid_3d=c3d,
                    radius_m=max(rad, 0.5),
                )
            )

    m_obs = len(obs_list)
    parent = list(range(m_obs))

    def _find(i: int) -> int:
        root = i
        while parent[root] != root:
            root = parent[root]
        curr = i
        while curr != root:
            nxt = parent[curr]
            parent[curr] = root
            curr = nxt
        return root

    def _union(i: int, j: int) -> None:
        ri, rj = _find(i), _find(j)
        if ri != rj:
            parent[ri] = rj

    by_link: dict[str, list[int]] = {}
    for i, o in enumerate(obs_list):
        if o.link_id:
            by_link.setdefault(o.link_id, []).append(i)
    for idxs in by_link.values():
        for k in range(1, len(idxs)):
            _union(idxs[0], idxs[k])

    for i in range(m_obs):
        for j in range(i + 1, m_obs):
            oi, oj = obs_list[i], obs_list[j]
            if oi.label != oj.label:
                continue
            if oi.link_id and oj.link_id and oi.link_id != oj.link_id:
                continue
            if float(np.linalg.norm(oi.centroid_3d - oj.centroid_3d)) <= object_cluster_eps_m:
                _union(i, j)

    clusters_raw: dict[int, list[_ObsRecord]] = {}
    for i, o in enumerate(obs_list):
        clusters_raw.setdefault(_find(i), []).append(o)

    # Prune cross-split 3D object sharing until 0 physical objects span multiple active splits
    while True:
        obj_conflict_deg: dict[int, int] = {}
        for cluster in clusters_raw.values():
            active_splits = {
                records[o.slice_idx].split
                for o in cluster
                if records[o.slice_idx].split != "buffer"
            }
            if len(active_splits) > 1:
                for o in cluster:
                    if records[o.slice_idx].split != "buffer":
                        obj_conflict_deg[o.slice_idx] = obj_conflict_deg.get(o.slice_idx, 0) + 1
        if not obj_conflict_deg:
            break
        counts = _active_counts()

        def _obj_victim_score(
            idx: int,
            _counts: dict[str, int] = counts,
            _deg: dict[int, int] = obj_conflict_deg,
        ) -> tuple[int, int, float, float]:
            rec = records[idx]
            non_last = 1 if _counts.get(rec.split, 0) > 1 else 0
            return (non_last, _deg[idx], rec.area_m2, -_dist_to_boundary(rec))

        victim = max(obj_conflict_deg.keys(), key=_obj_victim_score)
        records[victim].split = "buffer"
        records[victim].exclusion_reason = "object_3d_leakage"

    object_footprints: list[ObjectFootprint3D] = []
    leaked_objects = 0
    for _, cluster in sorted(clusters_raw.items()):
        explicit_link = next((o.link_id for o in cluster if o.link_id), None)
        obj_id = explicit_link if explicit_link else f"obj_{len(object_footprints):04d}"
        pts_arr = np.array([o.centroid_3d for o in cluster], dtype=np.float64)
        c_obj = np.mean(pts_arr, axis=0)
        rad = max(float(np.linalg.norm(o.centroid_3d - c_obj) + o.radius_m) for o in cluster)
        active_splits: set[ExportFolder] = {
            records[o.slice_idx].split for o in cluster if records[o.slice_idx].split != "buffer"
        }
        if len(active_splits) > 1:
            leaked_objects += 1
        obj_split: ExportFolder = next(iter(active_splits)) if len(active_splits) == 1 else "buffer"
        object_footprints.append(
            ObjectFootprint3D(
                object_id=obj_id,
                label=cluster[0].label,
                centroid_world=(float(c_obj[0]), float(c_obj[1]), float(c_obj[2])),
                radius_m=round(rad, 3),
                split=obj_split,
                tiles=tuple(sorted({o.tile_filename for o in cluster})),
            )
        )

    final_slices = tuple(
        SliceFootprint3D(
            tile_stem=r.tile_stem,
            tile_filename=r.tile_filename,
            source_image=r.source_image,
            spec=r.spec,
            centroid_world=r.centroid_world,
            polygon_xy=tuple((float(p[0]), float(p[1])) for p in r.poly_ring),
            bounds_xy=r.bounds_xy,
            area_m2=r.area_m2,
            axis_coord=r.axis_coord,
            split=r.split,
            exclusion_reason=r.exclusion_reason,
            num_ray_hits=r.num_ray_hits,
            has_ground_footprint=r.has_ground_footprint,
            annotations=tuple(r.annotations),
        )
        for r in records
    )

    return SpatialSplitResult(
        slices=final_slices,
        objects=tuple(object_footprints),
        axis_origin=(float(mu[0]), float(mu[1])),
        axis_vector=(float(axis_vec[0]), float(axis_vec[1])),
        u_boundaries=(u_tv, u_vt),
        buffer_m=buffer_m,
        max_footprint_overlap=max_footprint_overlap,
        leaked_objects_count=leaked_objects,
        cross_split_overlap_violations=remaining_overlaps,
        crs_wkt=crs_wkt,
        epsg=epsg,
    )
