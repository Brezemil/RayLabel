"""Leakage-free 3D slice-direct spatial dataset splitting and multi-format export."""

from __future__ import annotations

from raylabel.export.exporter import ExportConfig, ExportSummary, export_dataset
from raylabel.export.formats import ExportFormat, SingleFormat, resolve_export_formats
from raylabel.export.grid import (
    DERIVED_RASTER_STEMS,
    IMAGE_EXTENSIONS,
    BoundaryMode,
    SliceSpec,
    clip_polygons_to_slice,
    compute_slice_grid,
    is_derived_geo_raster,
    list_raw_uav_images,
    validate_raw_uav_images,
)
from raylabel.export.splitter import (
    ExclusionReason,
    ExportFolder,
    ObjectFootprint3D,
    SliceFootprint3D,
    SpatialSplitResult,
    SplitName,
    compute_slice_spatial_split,
    raycast_polygon_to_utm,
)

__all__ = [
    "DERIVED_RASTER_STEMS",
    "IMAGE_EXTENSIONS",
    "BoundaryMode",
    "ExclusionReason",
    "ExportConfig",
    "ExportFolder",
    "ExportFormat",
    "ExportSummary",
    "ObjectFootprint3D",
    "SingleFormat",
    "SliceFootprint3D",
    "SliceSpec",
    "SpatialSplitResult",
    "SplitName",
    "clip_polygons_to_slice",
    "compute_slice_grid",
    "compute_slice_spatial_split",
    "export_dataset",
    "is_derived_geo_raster",
    "list_raw_uav_images",
    "raycast_polygon_to_utm",
    "resolve_export_formats",
    "validate_raw_uav_images",
]
