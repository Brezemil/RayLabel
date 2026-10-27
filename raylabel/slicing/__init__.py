"""Offline image and orthophoto slicing with polygon annotation clipping."""

from __future__ import annotations

from raylabel.slicing.slicer import (
    DERIVED_RASTER_STEMS,
    SliceConfig,
    SliceStats,
    clip_polygons_to_tile,
    is_derived_geo_raster,
    list_images,
    slice_dataset,
    slice_image,
)

__all__ = [
    "DERIVED_RASTER_STEMS",
    "SliceConfig",
    "SliceStats",
    "clip_polygons_to_tile",
    "is_derived_geo_raster",
    "list_images",
    "slice_dataset",
    "slice_image",
]
