"""3D DBSCAN multi-view consensus evaluation and hyperparameter grid search.

Evaluates 2D raw detections against 3D raycast multi-view consensus clusters across the
F1-Confidence curve, fitting hyperparameters (eps, confidence, IoU) on labeled data,
evaluating min_samples in {1, 2, 3}, and outputting publication-grade visual reports.
All input imagery is strictly raw UAV imagery; orthophotos and DSMs are prohibited.
"""

from __future__ import annotations

import csv
import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import numpy as np

from raylabel._typed.eval_viz import (
    compute_ap_score,
    compute_convex_hull_2d,
    plot_3d_spatial_clusters,
    plot_f1_confidence_curves,
    plot_grid_search_heatmap,
    plot_map_predictions_only,
    plot_map_predictions_vs_gt,
    plot_minpts_comparison_summary,
    plot_precision_recall_curve,
    run_dbscan_3d,
)
from raylabel._typed.masks import polygon_iou
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    TaskType,
    load_sidecar,
)
from raylabel.camera import View
from raylabel.geometry import densify_ring, points_in_ring
from raylabel.tiers import GpuTier, resolve_profile
from raylabel.training.active_learning import (
    load_seg_model,
    predict_raw_image,
    validate_raw_uav_images,
)
from raylabel.types import Float64Array, Points2D, Points3D, Vec3, as_points2d, as_points3d

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Public Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ConsensusEvalConfig:
    """Configuration for 3D DBSCAN consensus model evaluation and grid search."""

    images_dir: Path = Path("images")
    mesh_path: Path = Path("mesh.ply")
    colmap_dir: Path = Path("opensfm")
    model_path: Path | None = None
    annotations_dir: Path | None = None
    predictions_dir: Path | None = None
    output_dir: Path = Path("eval_3d")
    split_file: Path | None = None
    min_samples_list: tuple[int, ...] = (1, 2, 3)
    eps_grid: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0, 3.0, 5.0)
    iou_grid: tuple[float, ...] = (0.25, 0.50, 0.75)
    num_conf_steps: int = 19
    slice_size: int = 512
    overlap: float = 0.2
    task_type: TaskType = "segmentation"
    gpu_tier: GpuTier | None = None
    ortho_path: Path | None = None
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
            object.__setattr__(self, "images_dir", paths.images_dir)
            object.__setattr__(self, "mesh_path", paths.mesh_path)
            object.__setattr__(self, "colmap_dir", paths.reconstruction_path)
            if self.ortho_path is None:
                object.__setattr__(self, "ortho_path", paths.ortho_path)
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                object.__setattr__(self, "annotations_dir", paths.annotations_dir)
        if self.reconstruction_path is not None:
            object.__setattr__(self, "colmap_dir", self.reconstruction_path)


@dataclass(frozen=True, slots=True)
class MinPtsEvalResult:
    """Evaluation metrics and artifacts for a single min_samples setting."""

    min_samples: int
    best_eps: float
    best_conf_threshold: float
    best_iou_threshold: float
    precision_3d: float
    recall_3d: float
    f1_3d: float
    mean_iou_3d: float
    ap_3d: float
    precision_2d_consensus: float
    recall_2d_consensus: float
    f1_2d_consensus: float
    num_clusters: int
    num_noise_filtered: int
    subfolder: Path
    plots: tuple[Path, ...]
    map_space_precision: float = 0.0
    map_space_recall: float = 0.0
    map_space_f1: float = 0.0
    map_space_mean_iou: float = 0.0
    map_predictions_vs_gt_png: Path | None = None
    map_predictions_only_png: Path | None = None
    predictions_vs_gt_geojson: Path | None = None
    predictions_only_geojson: Path | None = None


@dataclass(frozen=True, slots=True)
class ConsensusEvalSummary:
    """Consolidated summary of 3D DBSCAN multi-view consensus evaluation."""

    output_dir: Path
    report_path: Path
    summary_plot_path: Path
    baseline_2d_precision: float
    baseline_2d_recall: float
    baseline_2d_f1: float
    overall_best_min_samples: int
    overall_best_eps: float
    overall_best_conf: float
    overall_best_iou: float
    overall_best_f1_3d: float
    results_by_minpts: dict[int, MinPtsEvalResult]
    map_predictions_vs_gt_path: Path | None = None
    map_predictions_only_path: Path | None = None
    geojson_predictions_vs_gt_path: Path | None = None
    geojson_predictions_only_path: Path | None = None
    map_space_precision: float = 0.0
    map_space_recall: float = 0.0
    map_space_f1: float = 0.0
    map_space_mean_iou: float = 0.0


@dataclass(frozen=True, slots=True)
class ExportMapConfig:
    """Configuration for standalone or integrated map creation."""

    images_dir: Path = Path("images")
    mesh_path: Path = Path("mesh.ply")
    colmap_dir: Path = Path("opensfm")
    output_dir: Path = Path("eval_3d/map")
    model_path: Path | None = None
    predictions_dir: Path | None = None
    annotations_dir: Path | None = None
    ortho_path: Path | None = None
    split_file: Path | None = None
    split: Literal["train", "val", "test"] | None = None
    min_samples: int = 2
    eps: float = 1.5
    confidence_threshold: float = 0.45
    iou_threshold: float = 0.25
    predictions_only: bool = False
    slice_size: int = 512
    overlap: float = 0.2
    task_type: TaskType = "segmentation"
    gpu_tier: GpuTier | None = None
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
            object.__setattr__(self, "images_dir", paths.images_dir)
            object.__setattr__(self, "mesh_path", paths.mesh_path)
            object.__setattr__(self, "colmap_dir", paths.reconstruction_path)
            if self.ortho_path is None:
                object.__setattr__(self, "ortho_path", paths.ortho_path)
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                object.__setattr__(self, "annotations_dir", paths.annotations_dir)
        if self.reconstruction_path is not None:
            object.__setattr__(self, "colmap_dir", self.reconstruction_path)


@dataclass(frozen=True, slots=True)
class ExportMapSummary:
    """Output summary of map creation and spatial overlays."""

    output_dir: Path
    num_consensus_predictions: int
    num_gt_objects: int
    map_predictions_only_png: Path
    predictions_only_geojson: Path
    map_predictions_vs_gt_png: Path | None
    predictions_vs_gt_geojson: Path | None
    precision_map: float | None
    recall_map: float | None
    f1_map: float | None
    mean_iou_map: float | None


# ---------------------------------------------------------------------------
# Internal Data Structures
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _RaycastDetection:
    view_name: str
    label: str
    confidence: float
    centroid_3d: Vec3
    footprint_xy: Points2D
    pts_3d: Points3D
    polygon: PolygonShape
    has_valid_3d: bool
    source_index: int


@dataclass(slots=True)
class _GroundTruth3DObject:
    object_id: int
    label: str
    centroid_3d: Vec3
    footprint_xy: Points2D
    pts_3d: Points3D
    bounds_xy: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    member_views: list[str] = field(default_factory=lambda: list[str]())
    member_shapes: list[tuple[str, PolygonShape]] = field(
        default_factory=lambda: list[tuple[str, PolygonShape]]()
    )


@dataclass(slots=True)
class _ConsensusCluster:
    cluster_id: int
    label: str
    centroid_3d: Vec3
    footprint_xy: Points2D
    confidence: float
    num_views: int
    members: list[_RaycastDetection]
    bounds_xy: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)


def _compute_bounds_xy(
    footprint_xy: Points2D, centroid_3d: Vec3
) -> tuple[float, float, float, float]:
    if len(footprint_xy) >= 3:
        return (
            float(np.min(footprint_xy[:, 0])),
            float(np.min(footprint_xy[:, 1])),
            float(np.max(footprint_xy[:, 0])),
            float(np.max(footprint_xy[:, 1])),
        )
    cx, cy = float(centroid_3d[0]), float(centroid_3d[1])
    return (cx, cy, cx, cy)


@dataclass(slots=True)
class _SettingPrecomputation:
    clusters: list[_ConsensusCluster]
    class_clusters_and_scores: list[
        tuple[list[_ConsensusCluster], list[list[float]], list[_GroundTruth3DObject]]
    ]
    accepted_consensus_indices: set[int]
    p_2d_raw: float
    r_2d_raw: float
    f1_2d_raw: float
    p_2d_cons: float
    r_2d_cons: float
    f1_2d_cons: float
    num_noise: int


def _ring_to_coords(ring: Points2D) -> list[list[float]]:
    pts = as_points2d(ring)
    if len(pts) < 3:
        pts = compute_convex_hull_2d(pts, buffer_radius=0.5)
    coords: list[list[float]] = [[round(float(p[0]), 3), round(float(p[1]), 3)] for p in pts]
    if len(coords) > 0 and coords[0] != coords[-1]:
        coords.append(coords[0])
    return coords


def _export_predictions_vs_gt_geojson(
    gt_objects: list[_GroundTruth3DObject],
    gt_matched_ids: set[int],
    clusters: list[_ConsensusCluster],
    cluster_is_tp: dict[int, bool],
    out_path: Path,
    epsg: int | None = None,
) -> Path:
    features: list[dict[str, Any]] = []

    # 1. Ground Truth features
    for gt in gt_objects:
        is_matched = gt.object_id in gt_matched_ids
        coords = _ring_to_coords(gt.footprint_xy)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [coords],
                },
                "properties": {
                    "feature_type": "ground_truth",
                    "status": "matched_tp" if is_matched else "missed_fn",
                    "object_id": gt.object_id,
                    "label": gt.label,
                    "member_views": list(gt.member_views),
                    "centroid_3d": [round(float(c), 3) for c in gt.centroid_3d],
                },
            }
        )

    # 2. Consensus prediction features
    for c in clusters:
        is_tp = cluster_is_tp.get(c.cluster_id, False)
        coords = _ring_to_coords(c.footprint_xy)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [coords],
                },
                "properties": {
                    "feature_type": "consensus_prediction",
                    "status": "true_positive" if is_tp else "false_positive",
                    "cluster_id": c.cluster_id,
                    "label": c.label,
                    "confidence": round(float(c.confidence), 4),
                    "num_supporting_views": c.num_views,
                    "supporting_views": sorted({m.view_name for m in c.members}),
                    "centroid_3d": [round(float(pt), 3) for pt in c.centroid_3d],
                },
            }
        )

    feature_collection: dict[str, Any] = {
        "type": "FeatureCollection",
        "name": "predictions_vs_gt",
        "features": features,
    }
    if epsg is not None:
        feature_collection["crs"] = {
            "type": "name",
            "properties": {"name": f"urn:ogc:def:crs:EPSG::{epsg}"},
        }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(feature_collection, indent=2), encoding="utf-8")
    return out_path


def _export_predictions_only_geojson(
    clusters: list[_ConsensusCluster],
    out_path: Path,
    epsg: int | None = None,
) -> Path:
    features: list[dict[str, Any]] = []

    for c in clusters:
        coords = _ring_to_coords(c.footprint_xy)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [coords],
                },
                "properties": {
                    "cluster_id": c.cluster_id,
                    "label": c.label,
                    "confidence": round(float(c.confidence), 4),
                    "num_supporting_views": c.num_views,
                    "supporting_views": sorted({m.view_name for m in c.members}),
                    "centroid_3d": [round(float(pt), 3) for pt in c.centroid_3d],
                },
            }
        )

    feature_collection: dict[str, Any] = {
        "type": "FeatureCollection",
        "name": "predictions_only",
        "features": features,
    }
    if epsg is not None:
        feature_collection["crs"] = {
            "type": "name",
            "properties": {"name": f"urn:ogc:def:crs:EPSG::{epsg}"},
        }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(feature_collection, indent=2), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Helper Utilities: Sidecar View Resolution & 3D Raycasting
# ---------------------------------------------------------------------------


def _resolve_view_key(views: Mapping[str, View], json_path: Path, sc: Sidecar) -> str | None:
    """Match a sidecar JSON document to a view key in views."""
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


def _raycast_shape_to_3d(
    engine: RaycastingEngine,
    view: View,
    shape: PolygonShape,
) -> tuple[Vec3, Points2D, Points3D, bool]:
    """Sample interior and perimeter of a 2D shape, filter foreground rays, and compute 3D centroid."""
    ring = shape.ring_points()
    if len(ring) < 3:
        nan_centroid = np.full(3, np.nan, dtype=np.float64)
        empty_footprint = np.empty((0, 2), dtype=np.float64)
        empty_pts = np.empty((0, 3), dtype=np.float64)
        return nan_centroid, empty_footprint, empty_pts, False

    densified = densify_ring(ring, step_px=10.0)
    min_u, min_v = np.min(ring, axis=0)
    max_u, max_v = np.max(ring, axis=0)
    us = np.linspace(float(min_u), float(max_u), 5, dtype=np.float64)
    vs = np.linspace(float(min_v), float(max_v), 5, dtype=np.float64)
    gxx, gyy = np.meshgrid(us, vs)
    grid_uv = as_points2d(np.column_stack([gxx.ravel(), gyy.ravel()]))
    inside_mask = points_in_ring(grid_uv, ring)
    c_uv = as_points2d(np.mean(ring, axis=0, keepdims=True))
    interior_uv = as_points2d(np.vstack([grid_uv[inside_mask], c_uv]))

    n_int = len(interior_uv)
    all_uv = as_points2d(np.vstack([interior_uv, densified]))
    pts_all, hit = engine.raycast_pixels(view, all_uv)
    hit_mask = np.asarray(hit, dtype=np.bool_)

    if not bool(hit_mask.any()):
        nan_centroid = np.full(3, np.nan, dtype=np.float64)
        empty_footprint = np.empty((0, 2), dtype=np.float64)
        empty_pts = np.empty((0, 3), dtype=np.float64)
        return nan_centroid, empty_footprint, empty_pts, False

    int_hit = hit_mask[:n_int]
    if int(np.count_nonzero(int_hit)) >= 3:
        int_pts = pts_all[:n_int][int_hit]
        t_int = np.linalg.norm(int_pts - view.center[None, :], axis=1)
        t_fg = float(np.percentile(t_int, 25.0))
        p60 = float(np.percentile(t_int, 60.0))
        t_low = t_int[t_int <= p60]
        mad = float(np.median(np.abs(t_low - np.median(t_low))))
        sigma_t = max(0.25, 1.4826 * mad, 0.02 * t_fg)
        cutoff = p60 + 2.5 * sigma_t

        int_fg_pts = as_points3d(int_pts[t_int <= cutoff])
        all_valid = pts_all[hit_mask]
        t_all = np.linalg.norm(all_valid - view.center[None, :], axis=1)
        fg_mask = t_all <= cutoff
        pts_valid = as_points3d(all_valid[fg_mask] if bool(fg_mask.any()) else int_pts)
        centroid_src = int_fg_pts if len(int_fg_pts) >= 1 else pts_valid
    else:
        pts_valid = as_points3d(pts_all[hit_mask])
        centroid_src = pts_valid

    if engine.project_frame.has_offset():
        pts_valid = engine.project_frame.to_utm_xyz(pts_valid)
        centroid_src = engine.project_frame.to_utm_xyz(centroid_src)
    centroid: Vec3 = np.asarray(np.median(centroid_src, axis=0), dtype=np.float64)
    footprint = compute_convex_hull_2d(pts_valid[:, :2], buffer_radius=0.5)
    return centroid, footprint, pts_valid, True


# ---------------------------------------------------------------------------
# Ground-Truth 3D Object Grouping
# ---------------------------------------------------------------------------


def _build_ground_truth_3d_objects(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None,
    merge_eps_m: float = 2.0,
) -> tuple[list[_GroundTruth3DObject], dict[str, list[PolygonShape]]]:
    """Group 2D ground truth annotations into canonical unique 3D reference objects."""
    search_dir = annotations_dir if annotations_dir is not None else images_dir
    json_map: dict[str, Path] = {p.stem: p for p in sorted(search_dir.glob("*.json"))}
    alt_dir: Path | None = None
    if annotations_dir is None and (images_dir.parent / "annotations").is_dir():
        alt_dir = images_dir.parent / "annotations"
    elif (
        annotations_dir is not None
        and images_dir.is_dir()
        and annotations_dir.resolve() != images_dir.resolve()
    ):
        alt_dir = images_dir

    if alt_dir is not None:
        for alt_p in sorted(alt_dir.glob("*.json")):
            stem = alt_p.stem
            if stem not in json_map or alt_p.stat().st_mtime > json_map[stem].stat().st_mtime:
                json_map[stem] = alt_p
    json_paths = sorted(json_map.values())

    raw_gt_items: list[
        tuple[str, PolygonShape, Vec3, Points2D, Points3D, bool, str | None, int | None]
    ] = []
    gt_2d_by_view: dict[str, list[PolygonShape]] = {}

    for jp in json_paths:
        try:
            sc = load_sidecar(jp)
        except Exception:
            continue
        v_key = _resolve_view_key(engine.views, jp, sc)
        if v_key is None or v_key not in engine.views:
            continue
        view = engine.views[v_key]

        view_gt_shapes: list[PolygonShape] = []
        for poly in sc.polygons:
            if poly.propagated or poly.flags.get("prelabeled", False):
                continue
            view_gt_shapes.append(poly)
            centroid, footprint, pts_3d, ok = _raycast_shape_to_3d(engine, view, poly)
            raw_gt_items.append(
                (
                    v_key,
                    poly,
                    centroid,
                    footprint,
                    pts_3d,
                    ok,
                    poly.link_id,
                    poly.group_id,
                )
            )

        if view_gt_shapes:
            gt_2d_by_view[v_key] = view_gt_shapes

    # Group items by link_id if present, otherwise group via 3D DBSCAN (min_samples=1)
    gt_objects: list[_GroundTruth3DObject] = []
    labels_set = {item[1].label for item in raw_gt_items}

    obj_id_counter = 0
    for label in sorted(labels_set):
        items_for_label = [item for item in raw_gt_items if item[1].label == label]

        linked_groups: dict[str, list[int]] = {}
        unlinked_indices: list[int] = []

        for idx, item in enumerate(items_for_label):
            link = item[6]
            if link:
                linked_groups.setdefault(link, []).append(idx)
            else:
                unlinked_indices.append(idx)

        # 1. Process explicit link_id groups
        for _link_id, idx_list in linked_groups.items():
            valid_pts = [items_for_label[i][4] for i in idx_list if items_for_label[i][5]]
            if valid_pts:
                all_pts = np.vstack(valid_pts)
                centroid = np.mean(all_pts, axis=0)
                footprint = compute_convex_hull_2d(all_pts[:, :2], buffer_radius=0.5)
            else:
                centroid = items_for_label[idx_list[0]][2]
                footprint = items_for_label[idx_list[0]][3]
                all_pts = np.empty((0, 3), dtype=np.float64)

            gt_obj = _GroundTruth3DObject(
                object_id=obj_id_counter,
                label=label,
                centroid_3d=centroid,
                footprint_xy=footprint,
                pts_3d=all_pts,
                bounds_xy=_compute_bounds_xy(footprint, centroid),
                member_views=[items_for_label[i][0] for i in idx_list],
                member_shapes=[(items_for_label[i][0], items_for_label[i][1]) for i in idx_list],
            )
            gt_objects.append(gt_obj)
            obj_id_counter += 1

        # 2. Process unlinked shapes using 3D DBSCAN (min_samples=1)
        if unlinked_indices:
            valid_unlinked = [i for i in unlinked_indices if items_for_label[i][5]]
            invalid_unlinked = [i for i in unlinked_indices if not items_for_label[i][5]]

            if valid_unlinked:
                pts_3d_arr = np.array(
                    [items_for_label[i][2] for i in valid_unlinked], dtype=np.float64
                )
                cluster_lbls = run_dbscan_3d(pts_3d_arr, eps=merge_eps_m, min_samples=1)
                num_clusters = int(np.max(cluster_lbls)) + 1 if len(cluster_lbls) > 0 else 0

                for c_id in range(num_clusters):
                    c_member_indices = [
                        valid_unlinked[k] for k, lbl in enumerate(cluster_lbls) if int(lbl) == c_id
                    ]
                    c_pts = [items_for_label[i][4] for i in c_member_indices]
                    all_pts = np.vstack(c_pts)
                    centroid = np.mean(all_pts, axis=0)
                    footprint = compute_convex_hull_2d(all_pts[:, :2], buffer_radius=0.5)

                    gt_obj = _GroundTruth3DObject(
                        object_id=obj_id_counter,
                        label=label,
                        centroid_3d=centroid,
                        footprint_xy=footprint,
                        pts_3d=all_pts,
                        bounds_xy=_compute_bounds_xy(footprint, centroid),
                        member_views=[items_for_label[i][0] for i in c_member_indices],
                        member_shapes=[
                            (items_for_label[i][0], items_for_label[i][1]) for i in c_member_indices
                        ],
                    )
                    gt_objects.append(gt_obj)
                    obj_id_counter += 1

            for i in invalid_unlinked:
                inv_c = items_for_label[i][2]
                inv_f = items_for_label[i][3]
                gt_obj = _GroundTruth3DObject(
                    object_id=obj_id_counter,
                    label=label,
                    centroid_3d=inv_c,
                    footprint_xy=inv_f,
                    pts_3d=np.empty((0, 3), dtype=np.float64),
                    bounds_xy=_compute_bounds_xy(inv_f, inv_c),
                    member_views=[items_for_label[i][0]],
                    member_shapes=[(items_for_label[i][0], items_for_label[i][1])],
                )
                gt_objects.append(gt_obj)
                obj_id_counter += 1

    return gt_objects, gt_2d_by_view


# ---------------------------------------------------------------------------
# Candidate Predictions Gathering
# ---------------------------------------------------------------------------


def _gather_candidate_predictions(
    config: ConsensusEvalConfig,
    engine: RaycastingEngine,
    raw_images: list[Path],
) -> list[_RaycastDetection]:
    """Collect candidate 2D predictions (from predictions_dir, model_path, or sidecars) and raycast to 3D."""
    detections: list[_RaycastDetection] = []
    det_idx = 0

    # 1. Predictions from dedicated predictions_dir
    if config.predictions_dir is not None and config.predictions_dir.is_dir():
        pred_json_paths = sorted(config.predictions_dir.glob("*.json"))
        for jp in pred_json_paths:
            try:
                sc = load_sidecar(jp)
            except Exception:
                continue
            v_key = _resolve_view_key(engine.views, jp, sc)
            if v_key is None or v_key not in engine.views:
                continue
            view = engine.views[v_key]
            for poly in sc.polygons:
                conf = float(poly.extra.get("confidence", poly.extra.get("score", 1.0)))
                centroid, footprint, pts_3d, ok = _raycast_shape_to_3d(engine, view, poly)
                detections.append(
                    _RaycastDetection(
                        view_name=v_key,
                        label=poly.label,
                        confidence=conf,
                        centroid_3d=centroid,
                        footprint_xy=footprint,
                        pts_3d=pts_3d,
                        polygon=poly,
                        has_valid_3d=ok,
                        source_index=det_idx,
                    )
                )
                det_idx += 1
        return detections

    # 2. Predictions from trained model inference
    if config.model_path is not None and config.model_path.is_file():
        import torch

        _profile, dev_info = resolve_profile(config.gpu_tier)
        device = torch.device("cuda:0" if dev_info.cuda else "cpu")
        model, classes, _ = load_seg_model(config.model_path, device)

        for img_p in raw_images:
            if img_p.name not in engine.views:
                continue
            view = engine.views[img_p.name]
            pred_shapes, _ = predict_raw_image(
                model=model,
                image_path=img_p,
                classes=classes,
                device=device,
                tile_size=config.slice_size,
                overlap=config.overlap,
                confidence_threshold=0.05,  # Low floor to capture full F1-Confidence sweep
                min_area_px=16.0,
                task_type=config.task_type,
            )
            for poly in pred_shapes:
                conf = float(poly.extra.get("confidence", 0.5))
                centroid, footprint, pts_3d, ok = _raycast_shape_to_3d(engine, view, poly)
                detections.append(
                    _RaycastDetection(
                        view_name=img_p.name,
                        label=poly.label,
                        confidence=conf,
                        centroid_3d=centroid,
                        footprint_xy=footprint,
                        pts_3d=pts_3d,
                        polygon=poly,
                        has_valid_3d=ok,
                        source_index=det_idx,
                    )
                )
                det_idx += 1

    # 3. Incorporate candidate shapes from sidecars (propagated / prelabeled)
    search_dir = config.annotations_dir if config.annotations_dir is not None else config.images_dir
    json_map: dict[str, Path] = {p.stem: p for p in sorted(search_dir.glob("*.json"))}
    alt_dir: Path | None = None
    if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
        alt_dir = config.images_dir.parent / "annotations"
    elif (
        config.annotations_dir is not None
        and config.images_dir.is_dir()
        and config.annotations_dir.resolve() != config.images_dir.resolve()
    ):
        alt_dir = config.images_dir

    if alt_dir is not None:
        for alt_p in sorted(alt_dir.glob("*.json")):
            stem = alt_p.stem
            if stem not in json_map or alt_p.stat().st_mtime > json_map[stem].stat().st_mtime:
                json_map[stem] = alt_p
    json_paths = sorted(json_map.values())

    has_prelabeled = False
    all_sidecar_shapes: list[tuple[str, PolygonShape]] = []

    for jp in json_paths:
        try:
            sc = load_sidecar(jp)
        except Exception:
            continue
        v_key = _resolve_view_key(engine.views, jp, sc)
        if v_key is None or v_key not in engine.views:
            continue
        for poly in sc.polygons:
            if poly.flags.get("prelabeled", False) or poly.propagated:
                has_prelabeled = True
            all_sidecar_shapes.append((v_key, poly))

    # Existing detections index by view for fast IoU matching
    view_dets: dict[str, list[_RaycastDetection]] = {}
    for d in detections:
        view_dets.setdefault(d.view_name, []).append(d)

    for v_key, poly in all_sidecar_shapes:
        if has_prelabeled and not (poly.flags.get("prelabeled", False) or poly.propagated):
            continue
        # If model detections already exist, check if this candidate shape is already covered
        if v_key in view_dets:
            poly_ring = poly.ring_points()
            if len(poly_ring) < 3:
                continue
            p_minx, p_miny = np.min(poly_ring, axis=0)
            p_maxx, p_maxy = np.max(poly_ring, axis=0)
            is_covered = False
            for d in view_dets[v_key]:
                if d.label != poly.label:
                    continue
                d_ring = d.polygon.ring_points()
                if len(d_ring) < 3:
                    continue
                d_minx, d_miny = np.min(d_ring, axis=0)
                d_maxx, d_maxy = np.max(d_ring, axis=0)
                if p_minx > d_maxx or p_maxx < d_minx or p_miny > d_maxy or p_maxy < d_miny:
                    continue
                if polygon_iou(poly_ring, d_ring) >= 0.40:
                    is_covered = True
                    break
            if is_covered:
                continue

        view = engine.views[v_key]
        conf = float(poly.extra.get("confidence", poly.extra.get("score", 0.85)))
        centroid, footprint, pts_3d, ok = _raycast_shape_to_3d(engine, view, poly)
        det_obj = _RaycastDetection(
            view_name=v_key,
            label=poly.label,
            confidence=conf,
            centroid_3d=centroid,
            footprint_xy=footprint,
            pts_3d=pts_3d,
            polygon=poly,
            has_valid_3d=ok,
            source_index=det_idx,
        )
        detections.append(det_obj)
        view_dets.setdefault(v_key, []).append(det_obj)
        det_idx += 1

    return detections


# ---------------------------------------------------------------------------
# Core 3D DBSCAN Clustering & Matching Engine
# ---------------------------------------------------------------------------


def _compute_footprint_match_score(
    footprint_a: Points2D,
    centroid_a: Vec3,
    footprint_b: Points2D,
    centroid_b: Vec3,
    eps: float,
) -> float:
    """Compute IoU between 2D footprints, or continuous Euclidean proximity score when degenerate."""
    if len(footprint_a) >= 3 and len(footprint_b) >= 3:
        min_ax, min_ay = np.min(footprint_a, axis=0)
        max_ax, max_ay = np.max(footprint_a, axis=0)
        min_bx, min_by = np.min(footprint_b, axis=0)
        max_bx, max_by = np.max(footprint_b, axis=0)
        if not (min_ax > max_bx or max_ax < min_bx or min_ay > max_by or max_ay < min_by):
            iou = polygon_iou(footprint_a, footprint_b)
            if iou > 0.0:
                return float(iou)
    dx = abs(float(centroid_a[0] - centroid_b[0]))
    dy = abs(float(centroid_a[1] - centroid_b[1]))
    if dx <= eps and dy <= eps:
        dist = float(np.linalg.norm(centroid_a - centroid_b))
        if dist <= eps:
            return max(0.0, 1.0 - dist / max(eps, 1e-6))
    return 0.0


def _precompute_2d_ious(
    detections: list[_RaycastDetection],
    gt_2d_by_view: dict[str, list[PolygonShape]],
) -> tuple[dict[tuple[int, str, int], float], dict[int, list[int]]]:
    """Precompute pairwise 2D IoUs and high-confidence matches (IoU >= 0.50)."""
    iou_cache: dict[tuple[int, str, int], float] = {}
    matches_gte_50: dict[int, list[int]] = {}
    for d in detections:
        gt_shapes = gt_2d_by_view.get(d.view_name, [])
        if not gt_shapes:
            continue
        d_ring = d.polygon.ring_points()
        if len(d_ring) < 3:
            continue
        min_dx, min_dy = np.min(d_ring, axis=0)
        max_dx, max_dy = np.max(d_ring, axis=0)

        for g_i, g_poly in enumerate(gt_shapes):
            if g_poly.label != d.label:
                continue
            g_ring = g_poly.ring_points()
            if len(g_ring) < 3:
                continue
            min_gx, min_gy = np.min(g_ring, axis=0)
            max_gx, max_gy = np.max(g_ring, axis=0)
            if min_dx > max_gx or max_dx < min_gx or min_dy > max_gy or max_dy < min_gy:
                continue
            iou = float(polygon_iou(d_ring, g_ring))
            if iou > 0.0:
                iou_cache[(d.source_index, d.view_name, g_i)] = iou
                if iou >= 0.50:
                    matches_gte_50.setdefault(d.source_index, []).append(g_i)
    return iou_cache, matches_gte_50


def _evaluate_candidate_setting(
    detections: list[_RaycastDetection],
    gt_objects: list[_GroundTruth3DObject],
    gt_2d_by_view: dict[str, list[PolygonShape]],
    min_samples: int,
    eps: float,
    conf_thresh: float,
    iou_thresh: float,
    cache: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate 3D consensus and 2D reprojection metrics for a single hyperparameter tuple."""
    filtered_dets = [d for d in detections if d.confidence >= conf_thresh]

    # Check cache for precomputed 3D clustering and 2D metrics (invariant to iou_thresh)
    setting_key = (
        id(detections),
        id(gt_objects),
        min_samples,
        round(eps, 4),
        round(conf_thresh, 4),
    )
    precomp: _SettingPrecomputation | None = None
    if cache is not None:
        settings_dict: dict[tuple[int, int, int, float, float], _SettingPrecomputation] = (
            cache.setdefault("settings", {})
        )
        precomp = settings_dict.get(setting_key)

    if precomp is None:
        accepted_consensus_indices: set[int] = set()
        clusters: list[_ConsensusCluster] = []
        distinct_labels = {d.label for d in filtered_dets} | {g.label for g in gt_objects}
        cluster_id_counter = 0

        class_clusters_and_scores: list[
            tuple[list[_ConsensusCluster], list[list[float]], list[_GroundTruth3DObject]]
        ] = []

        for label in sorted(distinct_labels):
            class_dets = [d for d in filtered_dets if d.label == label]
            class_gts = [g for g in gt_objects if g.label == label]
            valid_dets = [d for d in class_dets if d.has_valid_3d]
            class_clusters: list[_ConsensusCluster] = []

            if len(valid_dets) > 0:
                pts_3d_arr = np.array([d.centroid_3d for d in valid_dets], dtype=np.float64)
                labels = run_dbscan_3d(pts_3d_arr, eps=eps, min_samples=min_samples)
                cluster_members_map: dict[int, list[int]] = {}
                for i, lbl in enumerate(labels):
                    lbl_int = int(lbl)
                    if lbl_int >= 0:
                        cluster_members_map.setdefault(lbl_int, []).append(i)

                for k in sorted(cluster_members_map.keys()):
                    member_idx = cluster_members_map[k]
                    members = [valid_dets[i] for i in member_idx]
                    for m in members:
                        accepted_consensus_indices.add(m.source_index)

                    weights = np.array([m.confidence for m in members], dtype=np.float64)
                    w_sum = float(np.sum(weights))
                    c_pts = np.array([m.centroid_3d for m in members], dtype=np.float64)
                    cluster_centroid: Vec3 = (
                        np.sum(c_pts * weights[:, None], axis=0) / max(w_sum, 1e-12)
                    ).astype(np.float64)

                    all_surface_pts_list = [m.pts_3d for m in members if len(m.pts_3d) > 0]
                    if all_surface_pts_list:
                        all_surface_pts = np.vstack(all_surface_pts_list)
                        cluster_footprint = compute_convex_hull_2d(
                            all_surface_pts[:, :2], buffer_radius=0.5
                        )
                    else:
                        cluster_footprint = compute_convex_hull_2d(
                            cluster_centroid[:2].reshape(1, 2), buffer_radius=0.5
                        )

                    cluster_conf = float(np.max(weights))
                    num_views = len({m.view_name for m in members})

                    c_obj = _ConsensusCluster(
                        cluster_id=cluster_id_counter,
                        label=label,
                        centroid_3d=cluster_centroid,
                        footprint_xy=cluster_footprint,
                        confidence=cluster_conf,
                        num_views=num_views,
                        members=members,
                        bounds_xy=_compute_bounds_xy(cluster_footprint, cluster_centroid),
                    )
                    class_clusters.append(c_obj)
                    clusters.append(c_obj)
                    cluster_id_counter += 1

            # Sort clusters descending by confidence
            class_clusters.sort(key=lambda c: c.confidence, reverse=True)

            # Precompute pairwise match scores between candidate clusters and class_gts
            scores_matrix: list[list[float]] = []
            for c_obj in class_clusters:
                c_minx, c_miny, c_maxx, c_maxy = c_obj.bounds_xy
                cx = float(c_obj.centroid_3d[0])
                cy = float(c_obj.centroid_3d[1])
                c_lo_x = min(c_minx, cx) - eps
                c_hi_x = max(c_maxx, cx) + eps
                c_lo_y = min(c_miny, cy) - eps
                c_hi_y = max(c_maxy, cy) + eps

                c_scores: list[float] = [0.0] * len(class_gts)
                for g_idx, g_obj in enumerate(class_gts):
                    g_minx, g_miny, g_maxx, g_maxy = g_obj.bounds_xy
                    gx = float(g_obj.centroid_3d[0])
                    gy = float(g_obj.centroid_3d[1])
                    if g_maxx < c_lo_x and gx < c_lo_x:
                        continue
                    if g_minx > c_hi_x and gx > c_hi_x:
                        continue
                    if g_maxy < c_lo_y and gy < c_lo_y:
                        continue
                    if g_miny > c_hi_y and gy > c_hi_y:
                        continue

                    score = _compute_footprint_match_score(
                        c_obj.footprint_xy,
                        c_obj.centroid_3d,
                        g_obj.footprint_xy,
                        g_obj.centroid_3d,
                        eps=eps,
                    )
                    c_scores[g_idx] = score
                scores_matrix.append(c_scores)

            class_clusters_and_scores.append((class_clusters, scores_matrix, class_gts))

        # 2D Metrics: Raw Baseline vs 3D Consensus Filtered
        iou_2d_cache: dict[tuple[int, str, int], float] = (
            cache.setdefault("iou_2d", {}) if cache is not None else {}
        )
        matches_gte_50: dict[int, list[int]] = (
            cache.get("matches_gte_50", {}) if cache is not None else {}
        )
        all_views = set(gt_2d_by_view.keys()) | {d.view_name for d in filtered_dets}

        # Check raw 2D cache by (id(detections), id(gt_2d_by_view), round(conf_thresh, 4))
        raw_conf_key = (id(detections), id(gt_2d_by_view), round(conf_thresh, 4))
        raw_2d_dict: dict[tuple[int, int, float], tuple[float, float, float]] = (
            cache.setdefault("raw_2d", {}) if cache is not None else {}
        )
        if raw_conf_key in raw_2d_dict:
            p_2d_raw, r_2d_raw, f1_2d_raw = raw_2d_dict[raw_conf_key]
        else:
            tp_2d_raw, fp_2d_raw, fn_2d_raw = 0, 0, 0
            for v_key in all_views:
                gt_shapes = gt_2d_by_view.get(v_key, [])
                v_dets = [d for d in filtered_dets if d.view_name == v_key]
                v_dets_sorted = sorted(v_dets, key=lambda d: d.confidence, reverse=True)
                matched_gt_raw: set[int] = set()
                for d in v_dets_sorted:
                    matched = False
                    for g_i in matches_gte_50.get(d.source_index, []):
                        if g_i not in matched_gt_raw:
                            matched_gt_raw.add(g_i)
                            matched = True
                            break
                    if not matched and not matches_gte_50:
                        for g_i, g_poly in enumerate(gt_shapes):
                            if g_i in matched_gt_raw or g_poly.label != d.label:
                                continue
                            pair_k = (d.source_index, v_key, g_i)
                            iou_2d = iou_2d_cache.get(pair_k, 0.0)
                            if iou_2d >= 0.50:
                                matched_gt_raw.add(g_i)
                                matched = True
                                break
                    if matched:
                        tp_2d_raw += 1
                    else:
                        fp_2d_raw += 1
                fn_2d_raw += len(gt_shapes) - len(matched_gt_raw)

            p_2d_raw = (
                float(tp_2d_raw / (tp_2d_raw + fp_2d_raw)) if (tp_2d_raw + fp_2d_raw) > 0 else 0.0
            )
            r_2d_raw = (
                float(tp_2d_raw / (tp_2d_raw + fn_2d_raw)) if (tp_2d_raw + fn_2d_raw) > 0 else 0.0
            )
            f1_2d_raw = (
                float(2.0 * p_2d_raw * r_2d_raw / (p_2d_raw + r_2d_raw))
                if (p_2d_raw + r_2d_raw) > 0.0
                else 0.0
            )
            if cache is not None:
                raw_2d_dict[raw_conf_key] = (p_2d_raw, r_2d_raw, f1_2d_raw)

        # 2D Consensus Filtered
        tp_2d_cons, fp_2d_cons, fn_2d_cons = 0, 0, 0
        for v_key in all_views:
            gt_shapes = gt_2d_by_view.get(v_key, [])
            v_dets = [d for d in filtered_dets if d.view_name == v_key]
            v_cons_dets = [d for d in v_dets if d.source_index in accepted_consensus_indices]
            v_cons_sorted = sorted(v_cons_dets, key=lambda d: d.confidence, reverse=True)
            matched_gt_cons: set[int] = set()
            for d in v_cons_sorted:
                matched = False
                for g_i in matches_gte_50.get(d.source_index, []):
                    if g_i not in matched_gt_cons:
                        matched_gt_cons.add(g_i)
                        matched = True
                        break
                if not matched and not matches_gte_50:
                    for g_i, g_poly in enumerate(gt_shapes):
                        if g_i in matched_gt_cons or g_poly.label != d.label:
                            continue
                        pair_k = (d.source_index, v_key, g_i)
                        iou_2d = iou_2d_cache.get(pair_k, 0.0)
                        if iou_2d >= 0.50:
                            matched_gt_cons.add(g_i)
                            matched = True
                            break
                if matched:
                    tp_2d_cons += 1
                else:
                    fp_2d_cons += 1
            fn_2d_cons += len(gt_shapes) - len(matched_gt_cons)

        p_2d_cons = (
            float(tp_2d_cons / (tp_2d_cons + fp_2d_cons)) if (tp_2d_cons + fp_2d_cons) > 0 else 0.0
        )
        r_2d_cons = (
            float(tp_2d_cons / (tp_2d_cons + fn_2d_cons)) if (tp_2d_cons + fn_2d_cons) > 0 else 0.0
        )
        f1_2d_cons = (
            float(2.0 * p_2d_cons * r_2d_cons / (p_2d_cons + r_2d_cons))
            if (p_2d_cons + r_2d_cons) > 0.0
            else 0.0
        )
        num_noise = len(filtered_dets) - len(accepted_consensus_indices)

        precomp = _SettingPrecomputation(
            clusters=clusters,
            class_clusters_and_scores=class_clusters_and_scores,
            accepted_consensus_indices=accepted_consensus_indices,
            p_2d_raw=p_2d_raw,
            r_2d_raw=r_2d_raw,
            f1_2d_raw=f1_2d_raw,
            p_2d_cons=p_2d_cons,
            r_2d_cons=r_2d_cons,
            f1_2d_cons=f1_2d_cons,
            num_noise=num_noise,
        )
        if cache is not None:
            cache.setdefault("settings", {})[setting_key] = precomp

    # Greedy 3D matching using precomputed scores
    total_tp_3d = 0
    total_fp_3d = 0
    total_fn_3d = 0
    all_matched_ious: list[float] = []
    matched_gt_obj_ids: set[int] = set()
    cluster_is_tp: dict[int, bool] = {}

    for class_clusters, scores_matrix, class_gts in precomp.class_clusters_and_scores:
        matched_gt_indices: set[int] = set()
        for c_idx, c_obj in enumerate(class_clusters):
            best_gt_idx: int | None = None
            best_match_score = 0.0
            row_scores = scores_matrix[c_idx]

            for g_idx in range(len(class_gts)):
                if g_idx in matched_gt_indices:
                    continue
                score = row_scores[g_idx]
                if score > best_match_score:
                    best_match_score = score
                    best_gt_idx = g_idx

            if best_gt_idx is not None and best_match_score >= iou_thresh:
                total_tp_3d += 1
                matched_gt_indices.add(best_gt_idx)
                matched_gt_obj_ids.add(class_gts[best_gt_idx].object_id)
                cluster_is_tp[c_obj.cluster_id] = True
                all_matched_ious.append(best_match_score)
            else:
                total_fp_3d += 1
                cluster_is_tp[c_obj.cluster_id] = False

        total_fn_3d += len(class_gts) - len(matched_gt_indices)

    precision_3d = (
        float(total_tp_3d / (total_tp_3d + total_fp_3d)) if (total_tp_3d + total_fp_3d) > 0 else 0.0
    )
    recall_3d = (
        float(total_tp_3d / (total_tp_3d + total_fn_3d)) if (total_tp_3d + total_fn_3d) > 0 else 0.0
    )
    denom_f1 = precision_3d + recall_3d
    f1_3d = float(2.0 * precision_3d * recall_3d / denom_f1) if denom_f1 > 0.0 else 0.0
    mean_iou_3d = float(np.mean(all_matched_ious)) if all_matched_ious else 0.0

    return {
        "min_samples": min_samples,
        "eps": eps,
        "conf_threshold": conf_thresh,
        "iou_threshold": iou_thresh,
        "tp_3d": total_tp_3d,
        "fp_3d": total_fp_3d,
        "fn_3d": total_fn_3d,
        "precision_3d": precision_3d,
        "recall_3d": recall_3d,
        "f1_3d": f1_3d,
        "mean_iou_3d": mean_iou_3d,
        "precision_2d_raw": precomp.p_2d_raw,
        "recall_2d_raw": precomp.r_2d_raw,
        "f1_2d_raw": precomp.f1_2d_raw,
        "precision_2d_consensus": precomp.p_2d_cons,
        "recall_2d_consensus": precomp.r_2d_cons,
        "f1_2d_consensus": precomp.f1_2d_cons,
        "num_clusters": len(precomp.clusters),
        "num_noise_filtered": precomp.num_noise,
        "clusters": precomp.clusters,
        "accepted_indices": precomp.accepted_consensus_indices,
        "cluster_is_tp": cluster_is_tp,
        "gt_matched_ids": matched_gt_obj_ids,
        "map_space_precision": precision_3d,
        "map_space_recall": recall_3d,
        "map_space_f1": f1_3d,
        "map_space_mean_iou": mean_iou_3d,
    }


# ---------------------------------------------------------------------------
# High-Level Evaluation Orchestrator
# ---------------------------------------------------------------------------


def evaluate_3d_consensus(config: ConsensusEvalConfig) -> ConsensusEvalSummary:
    r"""Run complete 2D and 3D DBSCAN consensus evaluation across minpts in {1, 2, 3}.

    Performs full hyperparameter grid search over clustering radius $\varepsilon$, confidence
    threshold $\tau_{\text{conf}}$, and 2D/3D IoU threshold $\tau_{\text{IoU}}$:

    $$
    N_\varepsilon(\mathbf{p}) = \{\mathbf{q} \in D \mid \|\mathbf{p} - \mathbf{q}\|_2 \le \varepsilon\}
    $$

    Evaluates 2D raw detections against multi-view 3D consensus clusters across the F1-Confidence
    curve:

    $$
    \text{F1} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall} + \varepsilon_{\text{num}}}
    $$

    Spatial Split Partitioning:
        If `config.split_file` is provided, views are partitioned via `SpatialSplitManifest`:
        * `train_images` define the training/fitting views on which candidate detections and
          ground truth annotations are fitted to discover optimal hyperparameters $(\varepsilon^*, \tau_{\text{conf}}^*, \tau_{\text{IoU}}^*)$.
        * `val_images` and `test_images` populate `eval_views` to evaluate unbiased validation metrics
          on held-out spatial areas isolated by 3D buffer zones.

    Args:
        config: Evaluation configuration specifying images, mesh, COLMAP reconstruction,
            model, predictions, output directory, and grid sweep parameters.

    Returns:
        ConsensusEvalSummary containing optimal hyperparameters, evaluation metrics across
        all min_samples settings, and paths to exported charts and reports.

    Raises:
        FileNotFoundError: If the mesh file or COLMAP sparse directory does not exist.
        ValueError: If no valid raw UAV images are found in `images_dir`.
    """
    # 1. Input guard: validate raw UAV images
    raw_images = validate_raw_uav_images(config.images_dir)

    if not config.mesh_path.exists():
        raise FileNotFoundError(f"Mesh file not found at '{config.mesh_path}'.")
    if not config.colmap_dir.exists():
        raise FileNotFoundError(f"COLMAP directory not found at '{config.colmap_dir}'.")

    # 2. Instantiate RaycastingEngine
    engine = RaycastingEngine.from_files(config.mesh_path, config.colmap_dir)
    engine.config.task_type = config.task_type

    export_epsg = engine.project_frame.epsg
    if export_epsg is None and config.ortho_path is not None and config.ortho_path.exists():
        from raylabel._typed.raster import read_raster_crs

        try:
            _, export_epsg = read_raster_crs(config.ortho_path)
        except Exception:
            export_epsg = None

    # 3. Ground truth 3D reference objects
    gt_objects, gt_2d_by_view = _build_ground_truth_3d_objects(
        engine=engine,
        images_dir=config.images_dir,
        annotations_dir=config.annotations_dir,
        merge_eps_m=2.0,
    )

    # 4. Candidate predictions
    candidate_dets = _gather_candidate_predictions(config, engine, raw_images)

    # 5. Handle split file if provided
    train_views: set[str] | None = None
    eval_views: set[str] | None = None
    if config.split_file is not None and config.split_file.is_file():
        try:
            try:
                from raylabel.training.spatial_split import load_spatial_split

                manifest = load_spatial_split(config.split_file)
                train_stems = set(manifest.train_images)
                val_stems = set(manifest.val_images)
                test_stems = set(manifest.test_images)
            except Exception:
                split_dict = json.loads(config.split_file.read_text(encoding="utf-8"))
                train_stems = set(split_dict.get("train_images", split_dict.get("train", [])))
                val_stems = set(split_dict.get("val_images", split_dict.get("val", [])))
                test_stems = set(split_dict.get("test_images", split_dict.get("test", [])))

            eval_stems = val_stems | test_stems
            if train_stems:
                train_views = {Path(p).name for p in train_stems} | {
                    Path(p).stem for p in train_stems
                }
            if eval_stems:
                eval_views = {Path(p).name for p in eval_stems} | {Path(p).stem for p in eval_stems}
        except Exception as e:
            logger.warning("Failed to parse split file %s: %s", config.split_file, e)

    fit_dets = candidate_dets
    fit_gt_objects = gt_objects
    fit_gt_2d = gt_2d_by_view
    if train_views is not None:
        fit_dets = [
            d
            for d in candidate_dets
            if d.view_name in train_views or Path(d.view_name).stem in train_views
        ]
        fit_gt_objects = [
            g
            for g in gt_objects
            if any(v in train_views or Path(v).stem in train_views for v in g.member_views)
        ]
        fit_gt_2d = {
            k: v
            for k, v in gt_2d_by_view.items()
            if k in train_views or Path(k).stem in train_views
        }

    # Precompute pairwise 2D IoUs for all candidate detections against ground truth
    iou_cache, matches_gte_50 = _precompute_2d_ious(candidate_dets, gt_2d_by_view)
    eval_cache: dict[str, Any] = {
        "iou_2d": iou_cache,
        "matches_gte_50": matches_gte_50,
    }

    # 6. Grid definitions
    conf_steps = max(5, int(config.num_conf_steps))
    conf_grid: Float64Array = np.linspace(0.05, 0.95, conf_steps, dtype=np.float64)
    eps_grid: Float64Array = np.asarray(config.eps_grid, dtype=np.float64)
    iou_grid: Float64Array = np.asarray(config.iou_grid, dtype=np.float64)

    config.output_dir.mkdir(parents=True, exist_ok=True)

    results_by_minpts: dict[int, MinPtsEvalResult] = {}
    f1_curves_by_minpts: dict[int, Float64Array] = {}
    minpts_metrics_for_summary: dict[int, dict[str, float]] = {}

    baseline_2d_p = 0.0
    baseline_2d_r = 0.0
    baseline_2d_f1 = 0.0
    f1_2d_baseline_curve = np.zeros(len(conf_grid), dtype=np.float64)

    # 7. Sweep min_samples in config.min_samples_list
    for minpts in sorted(config.min_samples_list):
        minpts_folder = config.output_dir / f"minpts_{minpts}"
        minpts_folder.mkdir(parents=True, exist_ok=True)

        grid_records: list[dict[str, Any]] = []
        best_record: dict[str, Any] | None = None
        best_f1_score = -1.0

        # Run grid search
        for eps in eps_grid:
            eps_val = float(eps)
            for iou in iou_grid:
                iou_val = float(iou)
                for conf in conf_grid:
                    conf_val = float(conf)
                    res = _evaluate_candidate_setting(
                        detections=fit_dets,
                        gt_objects=fit_gt_objects,
                        gt_2d_by_view=fit_gt_2d,
                        min_samples=minpts,
                        eps=eps_val,
                        conf_thresh=conf_val,
                        iou_thresh=iou_val,
                        cache=eval_cache,
                    )
                    grid_records.append(res)
                    score = float(res["f1_3d"])
                    if score > best_f1_score or best_record is None:
                        best_f1_score = score
                        best_record = res

        if best_record is None:
            # Fallback if grid was empty
            best_record = {
                "eps": float(eps_grid[0]),
                "conf_threshold": float(conf_grid[len(conf_grid) // 2]),
                "iou_threshold": float(iou_grid[0]),
                "precision_3d": 0.0,
                "recall_3d": 0.0,
                "f1_3d": 0.0,
                "mean_iou_3d": 0.0,
                "precision_2d_raw": 0.0,
                "recall_2d_raw": 0.0,
                "f1_2d_raw": 0.0,
                "precision_2d_consensus": 0.0,
                "recall_2d_consensus": 0.0,
                "f1_2d_consensus": 0.0,
                "num_clusters": 0,
                "num_noise_filtered": 0,
                "clusters": [],
            }

        opt_eps = float(best_record["eps"])
        opt_conf = float(best_record["conf_threshold"])
        opt_iou = float(best_record["iou_threshold"])

        # If eval split exists, evaluate the fitted hyperparameters on held-out split
        final_eval_record = best_record
        if eval_views is not None and train_views is not None:
            eval_dets_subset = [
                d
                for d in candidate_dets
                if d.view_name in eval_views or Path(d.view_name).stem in eval_views
            ]
            eval_gt_objs = [
                g
                for g in gt_objects
                if any(v in eval_views or Path(v).stem in eval_views for v in g.member_views)
            ]
            eval_gt_2d_subset = {
                k: v
                for k, v in gt_2d_by_view.items()
                if k in eval_views or Path(k).stem in eval_views
            }
            final_eval_record = _evaluate_candidate_setting(
                detections=eval_dets_subset,
                gt_objects=eval_gt_objs,
                gt_2d_by_view=eval_gt_2d_subset,
                min_samples=minpts,
                eps=opt_eps,
                conf_thresh=opt_conf,
                iou_thresh=opt_iou,
                cache=eval_cache,
            )

        # Compute full F1-Confidence curve at (opt_eps, opt_iou)
        f1_3d_curve = np.zeros(len(conf_grid), dtype=np.float64)
        prec_3d_curve = np.zeros(len(conf_grid), dtype=np.float64)
        rec_3d_curve = np.zeros(len(conf_grid), dtype=np.float64)
        f1_2d_curve = np.zeros(len(conf_grid), dtype=np.float64)

        for c_idx, c_val in enumerate(conf_grid):
            c_res = _evaluate_candidate_setting(
                detections=candidate_dets,
                gt_objects=gt_objects,
                gt_2d_by_view=gt_2d_by_view,
                min_samples=minpts,
                eps=opt_eps,
                conf_thresh=float(c_val),
                iou_thresh=opt_iou,
                cache=eval_cache,
            )
            f1_3d_curve[c_idx] = float(c_res["f1_3d"])
            prec_3d_curve[c_idx] = float(c_res["precision_3d"])
            rec_3d_curve[c_idx] = float(c_res["recall_3d"])
            f1_2d_curve[c_idx] = float(c_res["f1_2d_raw"])

        f1_curves_by_minpts[minpts] = f1_3d_curve
        f1_2d_baseline_curve = f1_2d_curve

        # Compute PR curve and Average Precision (AP)
        ap_score = compute_ap_score(rec_3d_curve, prec_3d_curve)

        # Compute 2D heatmap matrix of F1 across eps x iou
        f1_matrix = np.zeros((len(eps_grid), len(iou_grid)), dtype=np.float64)
        for r_i, e_val in enumerate(eps_grid):
            for c_j, i_val in enumerate(iou_grid):
                cell_f1s = [
                    float(rec["f1_3d"])
                    for rec in grid_records
                    if np.isclose(rec["eps"], float(e_val), atol=1e-3)
                    and np.isclose(rec["iou_threshold"], float(i_val), atol=1e-3)
                ]
                f1_matrix[r_i, c_j] = max(cell_f1s) if cell_f1s else 0.0

        # 3D spatial points for cluster plot
        best_eval_res = _evaluate_candidate_setting(
            detections=candidate_dets,
            gt_objects=gt_objects,
            gt_2d_by_view=gt_2d_by_view,
            min_samples=minpts,
            eps=opt_eps,
            conf_thresh=opt_conf,
            iou_thresh=opt_iou,
            cache=eval_cache,
        )
        gt_pts = (
            np.array([g.centroid_3d for g in gt_objects], dtype=np.float64)
            if gt_objects
            else np.empty((0, 3), dtype=np.float64)
        )
        accepted_clusters = best_eval_res["clusters"]
        cluster_pts = (
            np.array([c.centroid_3d for c in accepted_clusters], dtype=np.float64)
            if accepted_clusters
            else np.empty((0, 3), dtype=np.float64)
        )
        cluster_confs = (
            np.array([c.confidence for c in accepted_clusters], dtype=np.float64)
            if accepted_clusters
            else np.empty(0, dtype=np.float64)
        )

        acc_indices = best_eval_res["accepted_indices"]
        filtered_for_plot = [
            d for d in candidate_dets if d.confidence >= opt_conf and d.has_valid_3d
        ]
        noise_dets = [d for d in filtered_for_plot if d.source_index not in acc_indices]
        noise_pts = (
            np.array([d.centroid_3d for d in noise_dets], dtype=np.float64)
            if noise_dets
            else np.empty((0, 3), dtype=np.float64)
        )

        # Save Plots
        p1 = plot_f1_confidence_curves(
            conf_grid=conf_grid,
            f1_3d=f1_3d_curve,
            precision_3d=prec_3d_curve,
            recall_3d=rec_3d_curve,
            f1_2d=f1_2d_curve,
            best_conf=opt_conf,
            best_f1=float(best_record["f1_3d"]),
            min_samples=minpts,
            out_path=minpts_folder / "f1_confidence_curve.png",
        )
        p2 = plot_precision_recall_curve(
            recall_curve=rec_3d_curve,
            precision_curve=prec_3d_curve,
            ap_score=ap_score,
            min_samples=minpts,
            out_path=minpts_folder / "precision_recall_curve.png",
        )
        p3 = plot_grid_search_heatmap(
            eps_values=eps_grid,
            iou_values=iou_grid,
            f1_matrix=f1_matrix,
            best_eps=opt_eps,
            best_iou=opt_iou,
            min_samples=minpts,
            out_path=minpts_folder / "dbscan_grid_heatmap.png",
        )
        p4 = plot_3d_spatial_clusters(
            gt_points=as_points3d(gt_pts),
            cluster_points=as_points3d(cluster_pts),
            cluster_confidences=cluster_confs,
            noise_points=as_points3d(noise_pts),
            min_samples=minpts,
            eps=opt_eps,
            out_path=minpts_folder / "spatial_clusters_3d.png",
        )

        # 5. Map-space overlays & GeoJSON exports
        best_gt_matched_ids = best_eval_res.get("gt_matched_ids", set())
        best_cluster_is_tp = best_eval_res.get("cluster_is_tp", {})

        gt_footprints = [g.footprint_xy for g in gt_objects]
        gt_labels = [g.label for g in gt_objects]
        gt_matched = [g.object_id in best_gt_matched_ids for g in gt_objects]

        pred_footprints = [c.footprint_xy for c in accepted_clusters]
        pred_labels = [c.label for c in accepted_clusters]
        pred_confs = [c.confidence for c in accepted_clusters]
        pred_views = [c.num_views for c in accepted_clusters]
        pred_is_tp = [best_cluster_is_tp.get(c.cluster_id, False) for c in accepted_clusters]

        p5 = plot_map_predictions_vs_gt(
            gt_footprints=gt_footprints,
            gt_labels=gt_labels,
            gt_matched=gt_matched,
            pred_footprints=pred_footprints,
            pred_labels=pred_labels,
            pred_confidences=pred_confs,
            pred_support_views=pred_views,
            pred_is_tp=pred_is_tp,
            out_path=minpts_folder / "map_predictions_vs_gt.png",
            ortho_path=config.ortho_path,
        )
        p6 = plot_map_predictions_only(
            pred_footprints=pred_footprints,
            pred_labels=pred_labels,
            pred_confidences=pred_confs,
            pred_support_views=pred_views,
            out_path=minpts_folder / "map_predictions_only.png",
            ortho_path=config.ortho_path,
        )
        geojson_vs_gt = _export_predictions_vs_gt_geojson(
            gt_objects=gt_objects,
            gt_matched_ids=best_gt_matched_ids,
            clusters=accepted_clusters,
            cluster_is_tp=best_cluster_is_tp,
            out_path=minpts_folder / "predictions_vs_gt.geojson",
            epsg=export_epsg,
        )
        geojson_only = _export_predictions_only_geojson(
            clusters=accepted_clusters,
            out_path=minpts_folder / "predictions_only.geojson",
            epsg=export_epsg,
        )

        # Save Metrics JSON
        metrics_dict: dict[str, Any] = {
            "min_samples": minpts,
            "best_eps": round(opt_eps, 3),
            "best_conf_threshold": round(opt_conf, 3),
            "best_iou_threshold": round(opt_iou, 3),
            "precision_3d": round(float(final_eval_record["precision_3d"]), 4),
            "recall_3d": round(float(final_eval_record["recall_3d"]), 4),
            "f1_3d": round(float(final_eval_record["f1_3d"]), 4),
            "mean_iou_3d": round(float(final_eval_record["mean_iou_3d"]), 4),
            "map_space_precision": round(float(final_eval_record["precision_3d"]), 4),
            "map_space_recall": round(float(final_eval_record["recall_3d"]), 4),
            "map_space_f1": round(float(final_eval_record["f1_3d"]), 4),
            "map_space_mean_iou": round(float(final_eval_record["mean_iou_3d"]), 4),
            "ap_3d": round(ap_score, 4),
            "precision_2d_consensus": round(float(final_eval_record["precision_2d_consensus"]), 4),
            "recall_2d_consensus": round(float(final_eval_record["recall_2d_consensus"]), 4),
            "f1_2d_consensus": round(float(final_eval_record["f1_2d_consensus"]), 4),
            "num_clusters": int(final_eval_record["num_clusters"]),
            "num_noise_filtered": int(final_eval_record["num_noise_filtered"]),
        }
        if eval_views is not None and train_views is not None:
            metrics_dict["train_f1_3d"] = round(float(best_record["f1_3d"]), 4)

        metrics_json_path = minpts_folder / f"metrics_minpts_{minpts}.json"
        metrics_json_path.write_text(json.dumps(metrics_dict, indent=2), encoding="utf-8")

        # Save Grid Search CSV
        csv_path = minpts_folder / f"grid_search_minpts_{minpts}.csv"
        csv_headers = [
            "min_samples",
            "eps",
            "iou_threshold",
            "conf_threshold",
            "precision_3d",
            "recall_3d",
            "f1_3d",
            "mean_iou_3d",
            "precision_2d_raw",
            "recall_2d_raw",
            "f1_2d_raw",
            "precision_2d_consensus",
            "recall_2d_consensus",
            "f1_2d_consensus",
            "num_clusters",
            "num_noise_filtered",
        ]
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=csv_headers)
            writer.writeheader()
            for r in grid_records:
                row = {k: r[k] for k in csv_headers}
                writer.writerow(row)

        res_obj = MinPtsEvalResult(
            min_samples=minpts,
            best_eps=opt_eps,
            best_conf_threshold=opt_conf,
            best_iou_threshold=opt_iou,
            precision_3d=float(final_eval_record["precision_3d"]),
            recall_3d=float(final_eval_record["recall_3d"]),
            f1_3d=float(final_eval_record["f1_3d"]),
            mean_iou_3d=float(final_eval_record["mean_iou_3d"]),
            ap_3d=ap_score,
            precision_2d_consensus=float(final_eval_record["precision_2d_consensus"]),
            recall_2d_consensus=float(final_eval_record["recall_2d_consensus"]),
            f1_2d_consensus=float(final_eval_record["f1_2d_consensus"]),
            num_clusters=int(final_eval_record["num_clusters"]),
            num_noise_filtered=int(final_eval_record["num_noise_filtered"]),
            subfolder=minpts_folder,
            plots=(p1, p2, p3, p4, p5, p6),
            map_space_precision=float(final_eval_record["precision_3d"]),
            map_space_recall=float(final_eval_record["recall_3d"]),
            map_space_f1=float(final_eval_record["f1_3d"]),
            map_space_mean_iou=float(final_eval_record["mean_iou_3d"]),
            map_predictions_vs_gt_png=p5,
            map_predictions_only_png=p6,
            predictions_vs_gt_geojson=geojson_vs_gt,
            predictions_only_geojson=geojson_only,
        )
        results_by_minpts[minpts] = res_obj

        # Store metrics for summary comparison
        baseline_2d_p = float(final_eval_record["precision_2d_raw"])
        baseline_2d_r = float(final_eval_record["recall_2d_raw"])
        baseline_2d_f1 = float(final_eval_record["f1_2d_raw"])

        minpts_metrics_for_summary[minpts] = {
            "baseline_2d_precision": baseline_2d_p,
            "baseline_2d_recall": baseline_2d_r,
            "baseline_2d_f1": baseline_2d_f1,
            "precision_3d": float(final_eval_record["precision_3d"]),
            "recall_3d": float(final_eval_record["recall_3d"]),
            "f1_3d": float(final_eval_record["f1_3d"]),
            "mean_iou_3d": float(final_eval_record["mean_iou_3d"]),
        }

    # 8. Summary Comparison across minpts in {1, 2, 3}
    summary_folder = config.output_dir / "summary"
    summary_folder.mkdir(parents=True, exist_ok=True)
    summary_plot_path = summary_folder / "minpts_1_2_3_comparison.png"

    plot_minpts_comparison_summary(
        minpts_metrics=minpts_metrics_for_summary,
        conf_grid=conf_grid,
        f1_curves_by_minpts=f1_curves_by_minpts,
        f1_2d_curve=f1_2d_baseline_curve,
        out_path=summary_plot_path,
    )

    # Determine overall best setting
    overall_best_minpts = max(results_by_minpts.keys(), key=lambda m: results_by_minpts[m].f1_3d)
    overall_best_res = results_by_minpts[overall_best_minpts]

    # Save summary CSV
    summary_csv_path = summary_folder / "eval_3d_summary.csv"
    with summary_csv_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "min_samples",
            "best_eps",
            "best_conf",
            "best_iou",
            "precision_3d",
            "recall_3d",
            "f1_3d",
            "mean_iou_3d",
            "ap_3d",
            "precision_2d_consensus",
            "recall_2d_consensus",
            "f1_2d_consensus",
            "num_clusters",
            "num_noise_filtered",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for m, res_item in sorted(results_by_minpts.items()):
            writer.writerow(
                {
                    "min_samples": m,
                    "best_eps": res_item.best_eps,
                    "best_conf": res_item.best_conf_threshold,
                    "best_iou": res_item.best_iou_threshold,
                    "precision_3d": res_item.precision_3d,
                    "recall_3d": res_item.recall_3d,
                    "f1_3d": res_item.f1_3d,
                    "mean_iou_3d": res_item.mean_iou_3d,
                    "ap_3d": res_item.ap_3d,
                    "precision_2d_consensus": res_item.precision_2d_consensus,
                    "recall_2d_consensus": res_item.recall_2d_consensus,
                    "f1_2d_consensus": res_item.f1_2d_consensus,
                    "num_clusters": res_item.num_clusters,
                    "num_noise_filtered": res_item.num_noise_filtered,
                }
            )

    # Save overall report JSON
    summary_map_vs_gt = summary_folder / "map_predictions_vs_gt.png"
    summary_map_only = summary_folder / "map_predictions_only.png"
    summary_geojson_vs_gt = summary_folder / "predictions_vs_gt.geojson"
    summary_geojson_only = summary_folder / "predictions_only.geojson"

    if overall_best_res.map_predictions_vs_gt_png is not None:
        summary_map_vs_gt.write_bytes(overall_best_res.map_predictions_vs_gt_png.read_bytes())
    if overall_best_res.map_predictions_only_png is not None:
        summary_map_only.write_bytes(overall_best_res.map_predictions_only_png.read_bytes())
    if overall_best_res.predictions_vs_gt_geojson is not None:
        summary_geojson_vs_gt.write_text(
            overall_best_res.predictions_vs_gt_geojson.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    if overall_best_res.predictions_only_geojson is not None:
        summary_geojson_only.write_text(
            overall_best_res.predictions_only_geojson.read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    report_json_path = summary_folder / "eval_3d_report.json"
    report_dict: dict[str, Any] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "baseline_2d": {
            "precision": round(baseline_2d_p, 4),
            "recall": round(baseline_2d_r, 4),
            "f1": round(baseline_2d_f1, 4),
        },
        "overall_best": {
            "min_samples": overall_best_res.min_samples,
            "eps": round(overall_best_res.best_eps, 3),
            "conf_threshold": round(overall_best_res.best_conf_threshold, 3),
            "iou_threshold": round(overall_best_res.best_iou_threshold, 3),
            "f1_3d": round(overall_best_res.f1_3d, 4),
        },
        "map_space_consensus": {
            "map_precision": round(overall_best_res.map_space_precision, 4),
            "map_recall": round(overall_best_res.map_space_recall, 4),
            "map_f1": round(overall_best_res.map_space_f1, 4),
            "map_mean_iou": round(overall_best_res.map_space_mean_iou, 4),
            "map_ap": round(overall_best_res.ap_3d, 4),
            "map_predictions_vs_gt_png": str(summary_map_vs_gt.name),
            "map_predictions_only_png": str(summary_map_only.name),
            "predictions_vs_gt_geojson": str(summary_geojson_vs_gt.name),
            "predictions_only_geojson": str(summary_geojson_only.name),
        },
        "results_by_minpts": {
            str(m): {
                "best_eps": round(res_item.best_eps, 3),
                "best_conf_threshold": round(res_item.best_conf_threshold, 3),
                "best_iou_threshold": round(res_item.best_iou_threshold, 3),
                "precision_3d": round(res_item.precision_3d, 4),
                "recall_3d": round(res_item.recall_3d, 4),
                "f1_3d": round(res_item.f1_3d, 4),
                "mean_iou_3d": round(res_item.mean_iou_3d, 4),
                "ap_3d": round(res_item.ap_3d, 4),
                "precision_2d_consensus": round(res_item.precision_2d_consensus, 4),
                "recall_2d_consensus": round(res_item.recall_2d_consensus, 4),
                "f1_2d_consensus": round(res_item.f1_2d_consensus, 4),
                "num_clusters": res_item.num_clusters,
                "num_noise_filtered": res_item.num_noise_filtered,
            }
            for m, res_item in sorted(results_by_minpts.items())
        },
    }
    report_json_path.write_text(json.dumps(report_dict, indent=2), encoding="utf-8")

    return ConsensusEvalSummary(
        output_dir=config.output_dir,
        report_path=report_json_path,
        summary_plot_path=summary_plot_path,
        baseline_2d_precision=baseline_2d_p,
        baseline_2d_recall=baseline_2d_r,
        baseline_2d_f1=baseline_2d_f1,
        overall_best_min_samples=overall_best_res.min_samples,
        overall_best_eps=overall_best_res.best_eps,
        overall_best_conf=overall_best_res.best_conf_threshold,
        overall_best_iou=overall_best_res.best_iou_threshold,
        overall_best_f1_3d=overall_best_res.f1_3d,
        results_by_minpts=results_by_minpts,
        map_predictions_vs_gt_path=summary_map_vs_gt,
        map_predictions_only_path=summary_map_only,
        geojson_predictions_vs_gt_path=summary_geojson_vs_gt,
        geojson_predictions_only_path=summary_geojson_only,
        map_space_precision=overall_best_res.map_space_precision,
        map_space_recall=overall_best_res.map_space_recall,
        map_space_f1=overall_best_res.map_space_f1,
        map_space_mean_iou=overall_best_res.map_space_mean_iou,
    )


# ---------------------------------------------------------------------------
# Standalone & Integrated Map Creation
# ---------------------------------------------------------------------------


def export_prediction_map(config: ExportMapConfig) -> ExportMapSummary:
    r"""Export publication-grade PNG map overlays and standard QGIS GeoJSON layers.

    Raycasts overlapping raw UAV image predictions onto the 3D surface mesh into map coordinates
    $(X, Y, Z)$, clusters them via 3D DBSCAN $(\text{min\_samples}, \varepsilon)$, computes
    their map-space convex hull footprint polygons:

    $$
    \mathcal{H} = \text{ConvexHull}(\{\mathbf{P}_i \in \mathbb{R}^2\})
    $$

    and exports high-resolution PNG map overlays and GeoJSON files with CRS projection.

    Spatial Split Partitioning:
        If `config.split_file` and `config.split` are specified, only views belonging to the
        target split (`manifest.images_for_split(config.split)`) are included in candidate
        detections and map rendering.

    Args:
        config: ExportMapConfig containing scene paths, model or predictions, clustering
            hyperparameters, and output file destinations.

    Returns:
        ExportMapSummary with cluster counts, exported file paths, and evaluation status.

    Raises:
        FileNotFoundError: If the mesh file or COLMAP directory is missing.
        ValueError: If no valid raw UAV images are located.
    """
    raw_images = validate_raw_uav_images(config.images_dir)

    if not config.mesh_path.exists():
        raise FileNotFoundError(f"Mesh file not found at '{config.mesh_path}'.")
    if not config.colmap_dir.exists():
        raise FileNotFoundError(f"COLMAP directory not found at '{config.colmap_dir}'.")

    engine = RaycastingEngine.from_files(config.mesh_path, config.colmap_dir)
    engine.config.task_type = config.task_type

    export_epsg = engine.project_frame.epsg
    if export_epsg is None and config.ortho_path is not None and config.ortho_path.exists():
        from raylabel._typed.raster import read_raster_crs

        try:
            _, export_epsg = read_raster_crs(config.ortho_path)
        except Exception:
            export_epsg = None

    # Handle split filter if provided
    selected_views: set[str] | None = None
    if config.split_file is not None and config.split_file.is_file() and config.split is not None:
        try:
            try:
                from raylabel.training.spatial_split import load_spatial_split

                manifest = load_spatial_split(config.split_file)
                view_names = manifest.images_for_split(config.split)
            except Exception:
                split_dict = json.loads(config.split_file.read_text(encoding="utf-8"))
                key = f"{config.split}_images"
                view_list = split_dict.get(key, split_dict.get(config.split, []))
                view_names = set(view_list)

            if view_names:
                selected_views = {Path(p).name for p in view_names} | {
                    Path(p).stem for p in view_names
                }
                raw_images = [
                    img
                    for img in raw_images
                    if img.name in selected_views or img.stem in selected_views
                ]
        except Exception as e:
            logger.warning("Failed to filter by split %s: %s", config.split, e)

    # Gather candidate predictions
    eval_cfg = ConsensusEvalConfig(
        images_dir=config.images_dir,
        mesh_path=config.mesh_path,
        colmap_dir=config.colmap_dir,
        model_path=config.model_path,
        predictions_dir=config.predictions_dir,
        annotations_dir=config.annotations_dir,
        slice_size=config.slice_size,
        overlap=config.overlap,
        task_type=config.task_type,
        gpu_tier=config.gpu_tier,
    )
    candidate_dets = _gather_candidate_predictions(eval_cfg, engine, raw_images)
    if selected_views is not None:
        candidate_dets = [d for d in candidate_dets if d.view_name in selected_views]

    # Gather Ground Truth if not predictions_only and annotations exist
    gt_objects: list[_GroundTruth3DObject] = []
    gt_2d_by_view: dict[str, list[PolygonShape]] = {}
    has_gt = False

    if not config.predictions_only:
        ann_dir = (
            config.annotations_dir if config.annotations_dir is not None else config.images_dir
        )
        if ann_dir.is_dir() and any(ann_dir.glob("*.json")):
            gt_objects, gt_2d_by_view = _build_ground_truth_3d_objects(
                engine=engine,
                images_dir=config.images_dir,
                annotations_dir=config.annotations_dir,
                merge_eps_m=2.0,
            )
            if selected_views is not None:
                gt_objects = [
                    g for g in gt_objects if any(v in selected_views for v in g.member_views)
                ]
                gt_2d_by_view = {k: v for k, v in gt_2d_by_view.items() if k in selected_views}
            if len(gt_objects) > 0:
                has_gt = True

    eval_res = _evaluate_candidate_setting(
        detections=candidate_dets,
        gt_objects=gt_objects,
        gt_2d_by_view=gt_2d_by_view,
        min_samples=config.min_samples,
        eps=config.eps,
        conf_thresh=config.confidence_threshold,
        iou_thresh=config.iou_threshold,
    )

    clusters: list[_ConsensusCluster] = eval_res["clusters"]
    cluster_is_tp: dict[int, bool] = eval_res.get("cluster_is_tp", {})
    gt_matched_ids: set[int] = eval_res.get("gt_matched_ids", set())

    config.output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Predictions-Only Map & GeoJSON
    pred_only_png = config.output_dir / "map_predictions_only.png"
    pred_only_geojson = config.output_dir / "predictions_only.geojson"

    pred_footprints = [c.footprint_xy for c in clusters]
    pred_labels = [c.label for c in clusters]
    pred_confs = [c.confidence for c in clusters]
    pred_views = [c.num_views for c in clusters]

    plot_map_predictions_only(
        pred_footprints=pred_footprints,
        pred_labels=pred_labels,
        pred_confidences=pred_confs,
        pred_support_views=pred_views,
        out_path=pred_only_png,
        ortho_path=config.ortho_path,
        title="Map-Space Multi-View Consensus Predictions",
    )
    _export_predictions_only_geojson(clusters, pred_only_geojson, epsg=export_epsg)

    # 2. Predictions vs. GT Map & GeoJSON (if GT is present and not predictions_only)
    map_vs_gt_png: Path | None = None
    vs_gt_geojson: Path | None = None
    prec_map: float | None = None
    rec_map: float | None = None
    f1_map: float | None = None
    iou_map: float | None = None

    if has_gt:
        map_vs_gt_png = config.output_dir / "map_predictions_vs_gt.png"
        vs_gt_geojson = config.output_dir / "predictions_vs_gt.geojson"

        gt_footprints = [g.footprint_xy for g in gt_objects]
        gt_labels = [g.label for g in gt_objects]
        gt_matched = [g.object_id in gt_matched_ids for g in gt_objects]
        pred_is_tp_list = [cluster_is_tp.get(c.cluster_id, False) for c in clusters]

        plot_map_predictions_vs_gt(
            gt_footprints=gt_footprints,
            gt_labels=gt_labels,
            gt_matched=gt_matched,
            pred_footprints=pred_footprints,
            pred_labels=pred_labels,
            pred_confidences=pred_confs,
            pred_support_views=pred_views,
            pred_is_tp=pred_is_tp_list,
            out_path=map_vs_gt_png,
            ortho_path=config.ortho_path,
            title="Map-Space Consensus Predictions vs. Ground Truth",
        )
        _export_predictions_vs_gt_geojson(
            gt_objects=gt_objects,
            gt_matched_ids=gt_matched_ids,
            clusters=clusters,
            cluster_is_tp=cluster_is_tp,
            out_path=vs_gt_geojson,
            epsg=export_epsg,
        )

        prec_map = float(eval_res["precision_3d"])
        rec_map = float(eval_res["recall_3d"])
        f1_map = float(eval_res["f1_3d"])
        iou_map = float(eval_res["mean_iou_3d"])

    return ExportMapSummary(
        output_dir=config.output_dir,
        num_consensus_predictions=len(clusters),
        num_gt_objects=len(gt_objects),
        map_predictions_only_png=pred_only_png,
        predictions_only_geojson=pred_only_geojson,
        map_predictions_vs_gt_png=map_vs_gt_png,
        predictions_vs_gt_geojson=vs_gt_geojson,
        precision_map=prec_map,
        recall_map=rec_map,
        f1_map=f1_map,
        mean_iou_map=iou_map,
    )
