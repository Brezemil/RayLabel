"""Pure-NumPy slicing grid computation and polygon clipping for dataset export."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

from raylabel._typed.shapes import clip_ring, repair_ring, ring_area
from raylabel.annotation.sidecar import PolygonShape, ShapeType, TaskType, ring_to_bbox_points

IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
DERIVED_RASTER_STEMS: tuple[str, ...] = (
    "ortho",
    "orthophoto",
    "orthomosaic",
    "dsm",
    "dem",
    "dtm",
)

BoundaryMode = Literal["shiftback", "pad"]


def is_derived_geo_raster(path: Path) -> bool:
    """Return True if path stem identifies an orthophoto, DSM, DEM, or DTM derived raster."""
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


def list_raw_uav_images(images_dir: Path, include_derived: bool = False) -> list[Path]:
    """List sorted raw perspective image paths in ``images_dir`` (excluding derived geo rasters)."""
    if not images_dir.is_dir():
        return []
    return sorted(
        p
        for p in images_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTENSIONS
        and (include_derived or not is_derived_geo_raster(p))
    )


def validate_raw_uav_images(images_dir: Path) -> list[Path]:
    """Return raw UAV images in ``images_dir`` or raise ``ValueError`` if only derived rasters exist."""
    raw = list_raw_uav_images(images_dir, include_derived=False)
    if raw:
        return raw
    all_imgs = list_raw_uav_images(images_dir, include_derived=True)
    if all_imgs:
        raise ValueError(
            f"Export and propagation operate strictly on raw UAV perspective imagery; "
            f"orthophotos and DSM/DEM rasters in '{images_dir}' are prohibited."
        )
    raise ValueError(f"No images found in '{images_dir}'.")


@dataclass(frozen=True, slots=True)
class SliceSpec:
    """Pixel crop/output specification for a single image slice or full-frame view."""

    x0: int
    y0: int
    read_w: int
    read_h: int
    out_w: int
    out_h: int

    @property
    def valid_box(self) -> tuple[int, int, int, int]:
        """``(xmin, ymin, xmax, ymax)`` exclusive crop box inside the source image."""
        return (self.x0, self.y0, self.x0 + self.read_w, self.y0 + self.read_h)

    @property
    def is_padded(self) -> bool:
        """True when black right/bottom padding is required to reach ``(out_w, out_h)``."""
        return self.read_w < self.out_w or self.read_h < self.out_h


def _axis_windows(
    length: int, size: int, stride: int, mode: BoundaryMode
) -> list[tuple[int, int, int]]:
    """Return ``(start, read_len, out_len)`` intervals along one image axis."""
    if mode == "shiftback":
        if length <= size:
            return [(0, length, length)]
        starts: list[int] = []
        pos = 0
        while pos + size < length:
            starts.append(pos)
            pos += stride
        tail = length - size
        if not starts or starts[-1] != tail:
            starts.append(tail)
        return [(s, size, size) for s in starts]

    # boundary_mode == "pad": uniform stride and exact size x size output padded with black edges
    windows: list[tuple[int, int, int]] = []
    pos = 0
    while pos < length:
        read_len = min(size, length - pos)
        windows.append((pos, read_len, size))
        if pos + size >= length:
            break
        pos += stride
    return windows


def compute_slice_grid(
    width: int,
    height: int,
    slice_size: int | None,
    overlap: float = 0.2,
    boundary_mode: BoundaryMode = "shiftback",
) -> list[SliceSpec]:
    """Generate slice windows covering ``width x height``.

    Args:
        width: Source image width in pixels.
        height: Source image height in pixels.
        slice_size: Square tile side length in pixels, or ``None`` for full-frame export.
        overlap: Fractional tile overlap in ``[0.0, 1.0)``.
        boundary_mode: Edge handling strategy: ``"shiftback"`` shifts the final row/column
            inward to keep full real-pixel tiles when possible; ``"pad"`` steps uniformly and
            pads right/bottom remainder tiles with black pixels to exact ``slice_size x slice_size``.

    Returns:
        Ordered list of ``SliceSpec`` items covering the image.
    """
    if width <= 0 or height <= 0:
        raise ValueError(f"Image dimensions must be positive, got ({width}, {height})")
    if not 0.0 <= overlap < 1.0:
        raise ValueError(f"overlap must be in [0.0, 1.0), got {overlap}")

    if slice_size is None:
        return [SliceSpec(x0=0, y0=0, read_w=width, read_h=height, out_w=width, out_h=height)]

    if slice_size <= 0:
        raise ValueError(f"slice_size must be positive, got {slice_size}")

    stride = max(1, round(float(slice_size) * (1.0 - overlap)))
    xs = _axis_windows(width, slice_size, stride, boundary_mode)
    ys = _axis_windows(height, slice_size, stride, boundary_mode)
    return [
        SliceSpec(x0=x0, y0=y0, read_w=rw, read_h=rh, out_w=ow, out_h=oh)
        for (y0, rh, oh) in ys
        for (x0, rw, ow) in xs
    ]


def clip_polygons_to_slice(
    polygons: Sequence[PolygonShape],
    spec: SliceSpec,
    min_area_fraction: float,
    min_area_px: float,
    task_type: TaskType = "segmentation",
) -> tuple[list[PolygonShape], int]:
    """Clip full-frame shapes against ``spec.valid_box`` and translate into slice coordinates."""
    x0, y0, x1, y1 = spec.valid_box
    box = (float(x0), float(y0), float(x1), float(y1))
    offset = np.array([float(x0), float(y0)], dtype=np.float64)
    out: list[PolygonShape] = []
    dropped = 0

    for poly in polygons:
        ring = poly.ring_points()
        original_area = ring_area(ring)
        if original_area <= 0.0:
            continue
        threshold = max(min_area_fraction * original_area, min_area_px)
        for repaired in repair_ring(ring):
            for part in clip_ring(repaired, box):
                if ring_area(part) < threshold:
                    dropped += 1
                    continue
                local_pts = part - offset
                if task_type == "bbox":
                    pts_out = ring_to_bbox_points(local_pts)
                    st_out: ShapeType = "rectangle"
                else:
                    pts_out = local_pts
                    st_out = "polygon"
                out.append(
                    PolygonShape(
                        label=poly.label,
                        points=pts_out,
                        group_id=poly.group_id,
                        description=poly.description,
                        flags=dict(poly.flags),
                        link_id=poly.link_id,
                        source_image=poly.source_image,
                        shape_type=st_out,
                    )
                )

    return out, dropped
