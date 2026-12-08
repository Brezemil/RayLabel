"""Annotation management, raycast propagation and Labelme GUI integration."""

from __future__ import annotations

from raylabel.annotation.app import AnnotateConfig, RayLabelMainWindow, launch_annotator, launch_app
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycasterSceneProtocol,
    RaycastingEngine,
    RectifyMode,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    PolygonShape,
    ShapeType,
    Sidecar,
    TaskMode,
    TaskType,
    bbox_to_ring_points,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    new_link_id,
    points_equal,
    resolve_annotations_dir,
    ring_to_bbox_points,
    sidecar_path,
    write_sidecar,
)

__all__ = [
    "AnnotateConfig",
    "PolygonShape",
    "PropagationConfig",
    "RayLabelMainWindow",
    "RaycasterSceneProtocol",
    "RaycastingEngine",
    "RectifyMode",
    "ShapeType",
    "Sidecar",
    "TaskMode",
    "TaskType",
    "bbox_to_ring_points",
    "group_id_for_link",
    "launch_annotator",
    "launch_app",
    "load_or_create_sidecar",
    "load_sidecar",
    "merge_propagated",
    "new_link_id",
    "points_equal",
    "propagate_dataset",
    "resolve_annotations_dir",
    "ring_to_bbox_points",
    "sidecar_path",
    "write_sidecar",
]
