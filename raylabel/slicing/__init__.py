"""Offline image and orthophoto slicing with polygon annotation clipping."""

from __future__ import annotations

from raylabel.slicing.slicer import (
    SliceConfig,
    SliceStats,
    clip_polygons_to_tile,
    list_images,
    slice_dataset,
    slice_image,
)

__all__ = [
    "SliceConfig",
    "SliceStats",
    "clip_polygons_to_tile",
    "list_images",
    "slice_dataset",
    "slice_image",
]
