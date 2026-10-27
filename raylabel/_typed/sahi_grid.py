"""SAHI adapter: tile grid generation."""

from __future__ import annotations

from typing import Any

from sahi.slicing import get_slice_bboxes  # type: ignore[import-untyped]

TileBox = tuple[int, int, int, int]
"""``(xmin, ymin, xmax, ymax)`` in integer pixels, exclusive max."""


def slice_grid(width: int, height: int, size: int, overlap: float) -> list[TileBox]:
    """Overlapping ``size`` x ``size`` tile boxes covering a ``width`` x ``height`` image.

    SAHI shifts the last row/column inwards so that every tile is full-size whenever the
    image is at least ``size`` pixels in that direction; smaller images yield one tile
    clamped to the image.
    """
    if not 0.0 <= overlap < 1.0:
        raise ValueError("overlap must be in [0, 1)")
    raw: Any = get_slice_bboxes(
        image_height=height,
        image_width=width,
        slice_height=size,
        slice_width=size,
        auto_slice_resolution=False,
        overlap_height_ratio=overlap,
        overlap_width_ratio=overlap,
    )
    boxes: list[TileBox] = []
    seen: set[TileBox] = set()
    for b in raw:
        x0, y0, x1, y1 = (int(v) for v in b)
        tb: TileBox = (max(0, x0), max(0, y0), min(width, x1), min(height, y1))
        if tb not in seen and tb[2] > tb[0] and tb[3] > tb[1]:
            seen.add(tb)
            boxes.append(tb)
    return boxes
