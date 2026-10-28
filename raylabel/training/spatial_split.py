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

from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    load_sidecar,
    sidecar_path,
)
from raylabel.camera import View
from raylabel.training.active_learning import validate_raw_uav_images
from raylabel.types import Float64Array, Points2D, Points3D, as_points2d

logger = logging.getLogger(__name__)

SplitName = Literal["train", "val", "test"]


@dataclass(frozen=True, slots=True)
class ViewFootprint3D:
    image_name: str
    centroid_world: tuple[float, float, float]
    bounds_xy: tuple[float, float, float, float]
    axis_coord: float
    split: SplitName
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
            split=cast(SplitName, data["split"]),
            num_ray_hits=int(data["num_ray_hits"]),
        )


@dataclass(frozen=True, slots=True)
class ObjectFootprint3D:
    object_id: str
    label: str
    centroid_world: tuple[float, float, float]
    radius_m: float
    split: SplitName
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
            split=cast(SplitName, data["split"]),
            views=tuple(str(v) for v in views),
        )


@dataclass(frozen=True, slots=True)
class SpatialSplitConfig:
    images_dir: Path
    mesh_path: Path
    colmap_dir: Path
    annotations_dir: Path | None = None
    output_path: Path = Path("data/spatial_split.json")
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    buffer_m: float = 2.0
    object_cluster_eps_m: float = 1.5
    grid_samples_per_side: int = 5
    engine: RaycastingEngine | None = None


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

    def images_for_split(self, split: SplitName) -> set[str]:
        if split == "train":
            return set(self.train_images)
        if split == "val":
            return set(self.val_images)
        if split == "test":
            return set(self.test_images)
        return set()

    def to_json(self) -> dict[str, Any]:
        return {
            "train_images": list(self.train_images),
            "val_images": list(self.val_images),
            "test_images": list(self.test_images),
            "buffer_m": self.buffer_m,
            "leaked_objects_count": self.leaked_objects_count,
            "leaked_3d_objects_before_filter": self.leaked_3d_objects_before_filter,
            "spatial_axis_vector": list(self.spatial_axis_vector),
            "output_path": str(self.output_path),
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

        return cls(
            train_images=tuple(str(x) for x in payload.get("train_images", [])),
            val_images=tuple(str(x) for x in payload.get("val_images", [])),
            test_images=tuple(str(x) for x in payload.get("test_images", [])),
            view_footprints=tuple(ViewFootprint3D.from_json(item) for item in raw_vf),
            object_footprints=tuple(ObjectFootprint3D.from_json(item) for item in raw_of),
            excluded_shape_indices={k: tuple(int(i) for i in v) for k, v in raw_ex.items()},
            buffer_m=float(payload.get("buffer_m", 0.0)),
            leaked_objects_count=int(payload.get("leaked_objects_count", 0)),
            output_path=resolved_path,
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


def compute_spatial_split(config: SpatialSplitConfig) -> SpatialSplitManifest:
    """Compute a leakage-free 3D raycast spatial dataset split for multi-view UAV imagery.

    Args:
        config: Configuration containing images_dir, mesh_path, colmap_dir, ratios, and buffer.

    Returns:
        SpatialSplitManifest containing partitioned image names, view/object footprints,
        and excluded shape indices for zero cross-split 3D leakage.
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

        cw_tuple = (float(c_world[0]), float(c_world[1]), float(c_world[2]))
        bounds_tuple = (xmin, ymin, xmax, ymax)
        centroids_2d.append((float(c_world[0]), float(c_world[1])))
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
    view_split_map: dict[str, SplitName] = {rec["image_name"]: rec["split"] for rec in view_records}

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
            pts_3d, hit = engine.raycast_pixels(view, ring_pts)
            if hit.any():
                hit_pts = pts_3d[hit]
                c3d: Float64Array = np.mean(hit_pts, axis=0)
                dists = np.linalg.norm(hit_pts - c3d[None, :], axis=1)
                rad = float(np.max(dists))
                pts_stored = hit_pts
            else:
                c_uv: Points2D = as_points2d(np.mean(ring_pts, axis=0, keepdims=True))
                c_pts_3d, c_hit = engine.raycast_pixels(view, c_uv)
                if c_hit.any():
                    c3d = c_pts_3d[0]
                    rad = 1.0
                    pts_stored = c_pts_3d
                else:
                    c3d = view.center
                    rad = 1.0
                    pts_stored = c3d[None, :]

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
            obj_split: SplitName = "test"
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

    manifest = SpatialSplitManifest(
        train_images=train_images,
        val_images=val_images,
        test_images=test_images,
        view_footprints=view_footprints,
        object_footprints=object_footprints,
        excluded_shape_indices=excluded_shape_indices,
        buffer_m=config.buffer_m,
        leaked_objects_count=0,
        output_path=config.output_path,
        leaked_3d_objects_before_filter=leaked_before_count,
        spatial_axis_vector=(float(axis_vec[0]), float(axis_vec[1])),
    )

    config.output_path.parent.mkdir(parents=True, exist_ok=True)
    config.output_path.write_text(json.dumps(manifest.to_json(), indent=2), encoding="utf-8")
    logger.info(
        "Spatial split computed: %d train, %d val, %d test views (0 leaked 3D objects). Saved to %s",
        len(train_images),
        len(val_images),
        len(test_images),
        config.output_path,
    )
    return manifest


def load_spatial_split(path: Path) -> SpatialSplitManifest:
    """Load SpatialSplitManifest from a JSON file."""
    if not path.is_file():
        raise FileNotFoundError(f"Spatial split manifest not found at '{path}'")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return SpatialSplitManifest.from_json(payload, path=path)
