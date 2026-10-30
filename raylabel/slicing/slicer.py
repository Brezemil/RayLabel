"""Offline multi-scale slicing of full-resolution frames (and orthophotos) with polygon clipping.

Why offline? A 50-100 MP drone frame takes hundreds of milliseconds to decode. Cropping
it inside ``Dataset.__getitem__`` re-decodes the full frame for every patch, multiplies
worker RAM by the frame size and starves the GPU. Pre-slicing once turns training input
into small, uniformly sized, cheap-to-decode tiles.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import numpy as np

from raylabel._typed.raster import RasterReader, write_image
from raylabel._typed.sahi_grid import TileBox, slice_grid
from raylabel._typed.shapes import clip_ring, repair_ring, ring_area
from raylabel.annotation.sidecar import (
    PolygonShape,
    ShapeType,
    Sidecar,
    TaskType,
    load_sidecar,
    ring_to_bbox_points,
    sidecar_path,
    write_sidecar,
)

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
DERIVED_RASTER_STEMS: tuple[str, ...] = (
    "ortho",
    "orthophoto",
    "orthomosaic",
    "dsm",
    "dem",
    "dtm",
)


def is_derived_geo_raster(path: Path) -> bool:
    """Return True if path stem matches or starts/ends with a derived raster name."""
    stem = path.stem.lower()
    for s in DERIVED_RASTER_STEMS:
        if stem == s:
            return True
        if stem.startswith(f"{s}_") or stem.startswith(f"{s}-"):
            return True
        if stem.endswith(f"_{s}") or stem.endswith(f"-{s}"):
            return True
        if stem.startswith(s) and (len(stem) == len(s) or not stem[len(s)].isalpha()):
            return True
        if stem.endswith(s) and (len(stem) == len(s) or not stem[-len(s) - 1].isalpha()):
            return True
    return False


@dataclass(frozen=True, slots=True)
class SliceConfig:
    sizes: Sequence[int] = (512, 1024)
    overlap: float = 0.2
    min_area_fraction: float = 0.01
    min_area_px: float = 16.0
    jpeg_quality: int | None = None
    skip_empty_alpha: bool = True
    """Skip tiles that are entirely transparent (orthophoto no-data)."""
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split_name: Literal["train", "val", "test"] | None = None
    split: Literal["train", "val", "test"] | None = None


@dataclass(slots=True)
class SliceStats:
    images: int = 0
    tiles: dict[int, int] = field(default_factory=lambda: dict[int, int]())
    polygons: dict[int, int] = field(default_factory=lambda: dict[int, int]())
    dropped_parts: int = 0


@dataclass(slots=True)
class _Coco:
    images: list[dict[str, Any]] = field(default_factory=lambda: list[dict[str, Any]]())
    annotations: list[dict[str, Any]] = field(default_factory=lambda: list[dict[str, Any]]())
    categories: dict[str, int] = field(default_factory=lambda: dict[str, int]())

    def category_id(self, label: str) -> int:
        if label not in self.categories:
            self.categories[label] = len(self.categories) + 1
        return self.categories[label]

    def to_json(self) -> dict[str, Any]:
        return {
            "images": self.images,
            "annotations": self.annotations,
            "categories": [
                {"id": cid, "name": name, "supercategory": "none"}
                for name, cid in sorted(self.categories.items(), key=lambda kv: kv[1])
            ],
        }


def clip_polygons_to_tile(
    polygons: Iterable[PolygonShape],
    tile: TileBox,
    min_area_fraction: float,
    min_area_px: float,
    task_type: TaskType = "segmentation",
) -> tuple[list[PolygonShape], int]:
    """Clip full-frame polygons to ``tile`` and translate them to tile-local coordinates.

    A clipped part survives if its area is at least
    ``max(min_area_fraction * original_area, min_area_px)``. MultiPolygon results are split
    into separate shapes that keep the label, group id and link metadata.

    Returns:
        ``(tile_shapes, dropped_part_count)``
    """
    x0, y0, x1, y1 = tile
    offset = np.array([x0, y0], dtype=np.float64)
    out: list[PolygonShape] = []
    dropped = 0
    for poly in polygons:
        ring = poly.ring_points()
        original_area = ring_area(ring)
        if original_area <= 0:
            continue
        threshold = max(min_area_fraction * original_area, min_area_px)
        for repaired in repair_ring(ring):
            for part in clip_ring(repaired, (float(x0), float(y0), float(x1), float(y1))):
                if ring_area(part) < threshold:
                    dropped += 1
                    continue
                if task_type == "bbox":
                    pts = ring_to_bbox_points(part - offset)
                    st: ShapeType = "rectangle"
                else:
                    pts = part - offset
                    st = "polygon"
                out.append(
                    PolygonShape(
                        label=poly.label,
                        points=pts,
                        group_id=poly.group_id,
                        description=poly.description,
                        flags=dict(poly.flags),
                        link_id=poly.link_id,
                        source_image=poly.source_image,
                        shape_type=st,
                    )
                )
    return out, dropped


def _bbox_xywh(points: np.ndarray[Any, np.dtype[np.float64]]) -> list[float]:
    mn = points.min(axis=0)
    mx = points.max(axis=0)
    return [float(mn[0]), float(mn[1]), float(mx[0] - mn[0]), float(mx[1] - mn[1])]


def list_images(images_dir: Path, include_derived: bool = False) -> list[Path]:
    return sorted(
        p
        for p in images_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTENSIONS
        and (include_derived or not is_derived_geo_raster(p))
    )


def slice_image(
    image_path: Path,
    annotations: Sidecar | None,
    output_dir: Path,
    config: SliceConfig,
    cocos: dict[int, _Coco],
    stats: SliceStats,
    allow_orthophoto: bool = False,
) -> None:
    """Slice one image into all configured sizes, writing tiles, sidecars and COCO entries."""
    if not allow_orthophoto and is_derived_geo_raster(image_path):
        raise ValueError(
            f"Model training and slicing must use raw UAV input imagery, not orthophoto/DSM rasters: {image_path}"
        )
    with RasterReader(image_path) as reader:
        polygons = annotations.polygons if annotations is not None else []
        for size in config.sizes:
            coco = cocos.setdefault(size, _Coco())
            img_dir = output_dir / str(size) / "images"
            for tile in slice_grid(reader.width, reader.height, size, config.overlap):
                x0, y0, x1, y1 = tile
                w, h = x1 - x0, y1 - y0
                alpha = reader.read_alpha(x0, y0, w, h)
                if config.skip_empty_alpha and alpha is not None and not bool(alpha.any()):
                    continue
                rgb = reader.read_rgb(x0, y0, w, h)
                ext = ".jpg" if config.jpeg_quality is not None else ".png"
                tile_name = f"{image_path.stem}_s{size}_x{x0}_y{y0}{ext}"
                tile_path = img_dir / tile_name
                if alpha is not None and config.jpeg_quality is None:
                    write_image(tile_path, np.dstack([rgb, alpha]))
                else:
                    write_image(tile_path, rgb, config.jpeg_quality)
                stats.tiles[size] = stats.tiles.get(size, 0) + 1

                shapes, dropped = clip_polygons_to_tile(
                    polygons,
                    tile,
                    config.min_area_fraction,
                    config.min_area_px,
                    task_type=config.task_type,
                )
                stats.dropped_parts += dropped
                image_id = len(coco.images) + 1
                coco.images.append(
                    {
                        "id": image_id,
                        "file_name": f"images/{tile_name}",
                        "width": w,
                        "height": h,
                        "source_image": image_path.name,
                        "tile": [x0, y0, x1, y1],
                    }
                )
                if annotations is None:
                    continue
                sc = Sidecar(image_path=tile_name, image_width=w, image_height=h, polygons=shapes)
                write_sidecar(img_dir / f"{Path(tile_name).stem}.json", sc)
                for s in shapes:
                    stats.polygons[size] = stats.polygons.get(size, 0) + 1
                    s_ring = s.ring_points()
                    flat = [float(v) for xy in s_ring for v in xy]
                    coco.annotations.append(
                        {
                            "id": len(coco.annotations) + 1,
                            "image_id": image_id,
                            "category_id": coco.category_id(s.label),
                            "segmentation": [flat],
                            "area": ring_area(s_ring),
                            "bbox": _bbox_xywh(s_ring),
                            "iscrowd": 0,
                        }
                    )
    stats.images += 1


def slice_dataset(
    images: Sequence[Path],
    annotations_dir: Path | None,
    output_dir: Path,
    config: SliceConfig,
    allow_orthophoto: bool = False,
) -> SliceStats:
    """Slice every image (and its Labelme sidecar, if present) into overlapping tiles.

    Output layout::

        output_dir/<size>/images/<stem>_s<size>_x<x0>_y<y0>.png
        output_dir/<size>/images/<stem>_s<size>_x<x0>_y<y0>.json   (Labelme, tile-local)
        output_dir/<size>/coco.json
    """
    manifest = None
    if config.split_file is not None:
        from raylabel.training.spatial_split import load_spatial_split

        manifest = load_spatial_split(config.split_file)
        target_split = config.split_name if config.split_name is not None else config.split
        if target_split is not None:
            allowed = manifest.images_for_split(target_split)
            images = [p for p in images if p.name in allowed]

    stats = SliceStats()
    cocos: dict[int, _Coco] = {}
    for image_path in images:
        if not allow_orthophoto and is_derived_geo_raster(image_path):
            raise ValueError(
                f"Model training and slicing must use raw UAV input imagery, not orthophoto/DSM rasters: {image_path}"
            )
        sc_path = sidecar_path(image_path, annotations_dir)
        img_sc_path = image_path.with_suffix(".json")
        effective_path: Path | None = None
        if sc_path.exists():
            effective_path = sc_path
            if (
                img_sc_path.exists()
                and img_sc_path.resolve() != sc_path.resolve()
                and img_sc_path.stat().st_mtime > sc_path.stat().st_mtime
            ):
                effective_path = img_sc_path
        elif img_sc_path.exists():
            effective_path = img_sc_path
        elif annotations_dir is None and (image_path.parent.parent / "annotations").is_dir():
            alt = image_path.parent.parent / "annotations" / f"{image_path.stem}.json"
            if alt.exists():
                effective_path = alt
        sc = (
            load_sidecar(effective_path)
            if effective_path is not None and effective_path.exists()
            else None
        )
        if (
            sc is not None
            and manifest is not None
            and image_path.name in manifest.excluded_shape_indices
        ):
            excluded = set(manifest.excluded_shape_indices[image_path.name])
            if excluded:
                sc = Sidecar(
                    image_path=sc.image_path,
                    image_width=sc.image_width,
                    image_height=sc.image_height,
                    polygons=[p for idx, p in enumerate(sc.polygons) if idx not in excluded],
                    other_shapes=list(sc.other_shapes),
                    flags=dict(sc.flags),
                    extra=dict(sc.extra),
                )
        slice_image(
            image_path,
            sc,
            output_dir,
            config,
            cocos,
            stats,
            allow_orthophoto=allow_orthophoto,
        )
    for size, coco in cocos.items():
        path = output_dir / str(size) / "coco.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(coco.to_json(), indent=1), encoding="utf-8")
    return stats
