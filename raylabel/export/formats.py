"""Annotation format writers (COCO, YOLO, Labelme) and QGIS-ready GeoJSON footprint export."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

import numpy as np

from raylabel._typed.raster import read_raster_crs
from raylabel._typed.shapes import ring_area
from raylabel.annotation.sidecar import PolygonShape, TaskType
from raylabel.export.splitter import ExportFolder, SliceFootprint3D, SpatialSplitResult

ExportFormat = Literal["coco", "yolo", "labelme", "all"]
SingleFormat = Literal["coco", "yolo", "labelme"]


def resolve_export_formats(formats: Sequence[ExportFormat]) -> tuple[SingleFormat, ...]:
    """Expand and deduplicate ``ExportFormat`` selections into concrete format names."""
    if not formats or "all" in formats:
        return ("coco", "yolo", "labelme") if "all" in formats else ("coco",)
    ordered: list[SingleFormat] = []
    for fmt in formats:
        if fmt == "all":
            continue
        if fmt not in ordered:
            ordered.append(fmt)
    return tuple(ordered)


def bbox_xywh(points: np.ndarray[Any, np.dtype[np.float64]]) -> list[float]:
    """Return COCO-style ``[x, y, w, h]`` from 2D vertices."""
    mn = points.min(axis=0)
    mx = points.max(axis=0)
    return [float(mn[0]), float(mn[1]), float(mx[0] - mn[0]), float(mx[1] - mn[1])]


def build_coco_split_payload(
    slices: Sequence[SliceFootprint3D],
    split_name: ExportFolder,
    class_names: Sequence[str],
    task_type: TaskType,
) -> dict[str, Any]:
    """Build a COCO ``instances_<split>.json`` dictionary for one partition folder."""
    cat_map = {name: idx + 1 for idx, name in enumerate(class_names)}
    images_out: list[dict[str, Any]] = []
    annotations_out: list[dict[str, Any]] = []

    for img_idx, sf in enumerate(slices, start=1):
        images_out.append(
            {
                "id": img_idx,
                "file_name": sf.tile_filename,
                "rel_path": f"images/{split_name}/{sf.tile_filename}",
                "width": sf.spec.out_w,
                "height": sf.spec.out_h,
                "source_image": sf.source_image,
                "tile": list(sf.spec.valid_box),
                "split": sf.geojson_split,
            }
        )
        for poly in sf.annotations:
            cid = cat_map.get(poly.label)
            if cid is None:
                continue
            ring = poly.ring_points()
            if len(ring) < 3:
                continue
            area = ring_area(ring)
            if area <= 0.0:
                continue
            bx, by, bw, bh = bbox_xywh(ring)
            if task_type == "bbox":
                seg: list[list[float]] = []
                area_out = bw * bh
            else:
                seg = [[float(v) for xy in ring for v in xy]]
                area_out = area
            annotations_out.append(
                {
                    "id": len(annotations_out) + 1,
                    "image_id": img_idx,
                    "category_id": cid,
                    "segmentation": seg,
                    "area": float(area_out),
                    "bbox": [bx, by, bw, bh],
                    "iscrowd": 0,
                }
            )

    return {
        "images": images_out,
        "annotations": annotations_out,
        "categories": [
            {"id": cid, "name": name, "supercategory": "none"} for name, cid in cat_map.items()
        ],
    }


def write_yolo_label_file(
    label_path: Path,
    shapes: Sequence[PolygonShape],
    img_w: int,
    img_h: int,
    class_to_idx: dict[str, int],
    task_type: TaskType,
) -> None:
    """Write normalized Ultralytics YOLO detection or segmentation annotations to ``.txt``."""
    label_path.parent.mkdir(parents=True, exist_ok=True)
    w_f = float(max(img_w, 1))
    h_f = float(max(img_h, 1))
    lines: list[str] = []

    for shape in shapes:
        cls_id = class_to_idx.get(shape.label)
        if cls_id is None:
            continue
        ring = shape.ring_points()
        if len(ring) < 3:
            continue
        if task_type == "bbox":
            bx, by, bw, bh = bbox_xywh(ring)
            if bw <= 0.0 or bh <= 0.0:
                continue
            cx = min(1.0, max(0.0, (bx + 0.5 * bw) / w_f))
            cy = min(1.0, max(0.0, (by + 0.5 * bh) / h_f))
            nw = min(1.0, max(0.0, bw / w_f))
            nh = min(1.0, max(0.0, bh / h_f))
            lines.append(f"{cls_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
        else:
            coords: list[str] = []
            for pt in ring:
                nx = min(1.0, max(0.0, float(pt[0]) / w_f))
                ny = min(1.0, max(0.0, float(pt[1]) / h_f))
                coords.append(f"{nx:.6f} {ny:.6f}")
            lines.append(f"{cls_id} " + " ".join(coords))

    label_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def write_yolo_data_yaml(
    output_dir: Path,
    class_names: Sequence[str],
    has_val: bool,
    has_test: bool,
) -> Path:
    """Write an Ultralytics YOLO ``data.yaml`` referencing ``images/<split>`` folders."""
    yaml_path = output_dir / "data.yaml"
    lines = [
        f"path: {output_dir.resolve().as_posix()}",
        "train: images/train",
        "val: images/val" if has_val else "val: images/train",
    ]
    if has_test:
        lines.append("test: images/test")
    lines.append(f"nc: {len(class_names)}")
    if class_names:
        lines.append("names:")
        for idx, name in enumerate(class_names):
            escaped = name.replace("'", "''")
            lines.append(f"  {idx}: '{escaped}'")
    else:
        lines.append("names: {}")
    yaml_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return yaml_path


def export_footprints_geojson(
    result: SpatialSplitResult,
    output_path: Path,
    ortho_path: Path | None = None,
) -> Path:
    """Export slice footprints, split zones, and 3D objects as RFC 7946 QGIS-ready GeoJSON."""
    epsg = result.epsg
    if epsg is None and ortho_path is not None and ortho_path.exists():
        try:
            _, epsg = read_raster_crs(ortho_path)
        except Exception:
            epsg = None

    if epsg is None and result.crs_wkt:
        m = re.search(r'AUTHORITY\["EPSG",\s*"(\d+)"\]', result.crs_wkt)
        if m:
            epsg = int(m.group(1))
        else:
            try:
                import pyproj

                epsg = pyproj.CRS.from_wkt(result.crs_wkt).to_epsg()
            except Exception:
                epsg = None

    features: list[dict[str, Any]] = []
    zone_style = {
        "train": {"fill_color": "#10b981", "stroke_color": "#059669", "fill_opacity": 0.22},
        "val": {"fill_color": "#3b82f6", "stroke_color": "#2563eb", "fill_opacity": 0.22},
        "test": {"fill_color": "#a855f7", "stroke_color": "#9333ea", "fill_opacity": 0.22},
        "overlap": {"fill_color": "#f59e0b", "stroke_color": "#d97706", "fill_opacity": 0.35},
    }

    # 1. Partition strip polygons anchored at exact PCA origin mu
    xs: list[float] = []
    ys: list[float] = []
    for sf in result.slices:
        if sf.has_ground_footprint:
            xs.extend([sf.bounds_xy[0], sf.bounds_xy[2], sf.centroid_world[0]])
            ys.extend([sf.bounds_xy[1], sf.bounds_xy[3], sf.centroid_world[1]])
    for of in result.objects:
        xs.append(of.centroid_world[0])
        ys.append(of.centroid_world[1])
    if not xs:
        xs, ys = [0.0, 100.0], [0.0, 100.0]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    pad = max(5.0, 0.10 * max(max_x - min_x, max_y - min_y, 10.0))

    mu_x, mu_y = result.axis_origin
    ax_x, ax_y = result.axis_vector
    norm_ax = float(np.hypot(ax_x, ax_y))
    unit_ax = (ax_x / norm_ax, ax_y / norm_ax) if norm_ax > 1e-9 else (1.0, 0.0)
    px, py = -unit_ax[1], unit_ax[0]

    all_u = [sf.axis_coord for sf in result.slices if sf.has_ground_footprint]
    u_min = min(all_u) if all_u else -50.0
    u_max = max(all_u) if all_u else 50.0
    all_v = [(x - mu_x) * px + (y - mu_y) * py for x, y in zip(xs, ys, strict=False)]
    v_min = (min(all_v) - pad) if all_v else -50.0
    v_max = (max(all_v) + pad) if all_v else 50.0

    def _strip_ring(u_start: float, u_end: float) -> list[list[float]]:
        uvs = [(u_start, v_min), (u_end, v_min), (u_end, v_max), (u_start, v_max), (u_start, v_min)]
        return [
            [
                round(float(mu_x + u * unit_ax[0] + v * px), 4),
                round(float(mu_y + u * unit_ax[1] + v * py), 4),
            ]
            for u, v in uvs
        ]

    u_tv, u_vt = result.u_boundaries
    buf_m = result.buffer_m

    def _add_zone(tag: str, u1: float, u2: float) -> None:
        style = zone_style[tag]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [_strip_ring(u1, u2)]},
                "properties": {
                    "feature_type": "split_zone",
                    "split": tag,
                    "fill_color": style["fill_color"],
                    "stroke_color": style["stroke_color"],
                    "fill_opacity": style["fill_opacity"],
                },
            }
        )

    if u_tv != float("inf"):
        u_tr_end = (u_tv - buf_m) if buf_m > 0 else u_tv
        _add_zone("train", u_min - pad, u_tr_end)
        if buf_m > 0:
            _add_zone("overlap", u_tv - buf_m, u_tv + buf_m)
        u_va_start = (u_tv + buf_m) if buf_m > 0 else u_tv
        if u_vt != float("inf"):
            u_va_end = (u_vt - buf_m) if buf_m > 0 else u_vt
            _add_zone("val", u_va_start, u_va_end)
            if buf_m > 0:
                _add_zone("overlap", u_vt - buf_m, u_vt + buf_m)
            _add_zone("test", u_vt + buf_m if buf_m > 0 else u_vt, u_max + pad)
        else:
            _add_zone("val", u_va_start, u_max + pad)
    else:
        _add_zone("train", u_min - pad, u_max + pad)

    # 2. Slice Ground Footprints & Centroids
    for sf in result.slices:
        if not sf.has_ground_footprint:
            continue
        tag = sf.geojson_split
        style = zone_style[tag]
        if len(sf.polygon_xy) >= 3:
            ring = [[round(pt[0], 4), round(pt[1], 4)] for pt in sf.polygon_xy]
            ring.append(ring[0])
        else:
            bx0, by0, bx1, by1 = sf.bounds_xy
            ring = [
                [round(bx0, 4), round(by0, 4)],
                [round(bx1, 4), round(by0, 4)],
                [round(bx1, 4), round(by1, 4)],
                [round(bx0, 4), round(by1, 4)],
                [round(bx0, 4), round(by0, 4)],
            ]

        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": {
                    "feature_type": "slice_footprint",
                    "split": tag,
                    "folder": sf.split,
                    "exclusion_reason": sf.exclusion_reason,
                    "tile_filename": sf.tile_filename,
                    "source_image": sf.source_image,
                    "area_m2": round(sf.area_m2, 3),
                    "axis_coord": round(sf.axis_coord, 3),
                    "num_ray_hits": sf.num_ray_hits,
                    "num_annotations": len(sf.annotations),
                    "fill_color": style["fill_color"],
                    "stroke_color": style["stroke_color"],
                    "fill_opacity": style["fill_opacity"],
                    "stroke_width": 1.5,
                },
            }
        )
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(sf.centroid_world[0], 4), round(sf.centroid_world[1], 4)],
                },
                "properties": {
                    "feature_type": "slice_centroid",
                    "split": tag,
                    "folder": sf.split,
                    "tile_filename": sf.tile_filename,
                    "source_image": sf.source_image,
                    "centroid_z": round(sf.centroid_world[2], 3),
                },
            }
        )

    # 3. 3D Annotated Objects
    for of in result.objects:
        ox, oy, _ = of.centroid_world
        rad = max(of.radius_m, 0.5)
        thetas = np.linspace(0.0, 2.0 * np.pi, 9)
        oct_ring = [
            [round(float(ox + rad * np.cos(th)), 4), round(float(oy + rad * np.sin(th)), 4)]
            for th in thetas
        ]
        obj_tag = "overlap" if of.split == "buffer" else of.split
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [oct_ring]},
                "properties": {
                    "feature_type": "object_3d",
                    "object_id": of.object_id,
                    "label": of.label,
                    "split": obj_tag,
                    "radius_m": round(of.radius_m, 3),
                    "tiles": list(of.tiles),
                    "fill_color": "#ef4444",
                    "stroke_color": "#b91c1c",
                    "fill_opacity": 0.40,
                },
            }
        )

    payload: dict[str, Any] = {"type": "FeatureCollection"}
    if epsg is not None:
        payload["crs"] = {"type": "name", "properties": {"name": f"urn:ogc:def:crs:EPSG::{epsg}"}}
    payload["features"] = features

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path
