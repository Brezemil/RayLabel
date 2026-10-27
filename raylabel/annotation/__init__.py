"""Annotation management, raycast propagation and Labelme GUI integration."""

from __future__ import annotations

from raylabel.annotation.app import RayLabelMainWindow, launch_app
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycasterSceneProtocol,
    RaycastingEngine,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    new_link_id,
    points_equal,
    sidecar_path,
    write_sidecar,
)

__all__ = [
    "PolygonShape",
    "PropagationConfig",
    "RayLabelMainWindow",
    "RaycasterSceneProtocol",
    "RaycastingEngine",
    "Sidecar",
    "group_id_for_link",
    "launch_app",
    "load_or_create_sidecar",
    "load_sidecar",
    "merge_propagated",
    "new_link_id",
    "points_equal",
    "propagate_dataset",
    "sidecar_path",
    "write_sidecar",
]
