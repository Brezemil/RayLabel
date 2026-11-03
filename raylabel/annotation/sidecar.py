"""Read/merge/write Labelme JSON sidecars.

Coordinate convention: Labelme stores continuous pixel coordinates whose origin is the
top-left *corner* of the top-left pixel. COLMAP uses the same convention (the centre of
the top-left pixel is ``(0.5, 0.5)``), so no offset is applied anywhere in RayLabel.

Propagated shapes carry:

* ``flags["propagated"] = True`` (a boolean, so Labelme's flag UI keeps working),
* ``group_id`` - an int shared by the source shape and all of its propagated copies,
* ``raylabel`` - extra metadata (``link_id``, ``source_image``); Labelme preserves unknown
  shape keys through its ``other_data`` mechanism.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np

from raylabel.types import Points2D, as_points2d

LABELME_VERSION = "5.5.0"
JSONDict = dict[str, Any]
TaskType = Literal["segmentation", "bbox"]
ShapeType = Literal["polygon", "rectangle"]


def ring_to_bbox_points(ring: Points2D) -> Points2D:
    """Compute 2-point bounding box corners [[xmin, ymin], [xmax, ymax]] from a ring."""
    if len(ring) == 0:
        return np.empty((0, 2), dtype=np.float64)
    xmin, ymin = ring.min(axis=0)
    xmax, ymax = ring.max(axis=0)
    return np.array([[float(xmin), float(ymin)], [float(xmax), float(ymax)]], dtype=np.float64)


def bbox_to_ring_points(pts: Points2D) -> Points2D:
    """Convert 2-point bounding box [[x0, y0], [x1, y1]] to 4-point rectangle ring."""
    if len(pts) == 0:
        return np.empty((0, 2), dtype=np.float64)
    xmin, ymin = pts.min(axis=0)
    xmax, ymax = pts.max(axis=0)
    return np.array(
        [
            [float(xmin), float(ymin)],
            [float(xmax), float(ymin)],
            [float(xmax), float(ymax)],
            [float(xmin), float(ymax)],
        ],
        dtype=np.float64,
    )


@dataclass(slots=True)
class PolygonShape:
    """A polygon or rectangle annotation in image pixel coordinates."""

    label: str
    points: Points2D
    group_id: int | None = None
    description: str = ""
    flags: dict[str, bool] = field(default_factory=lambda: dict[str, bool]())
    link_id: str | None = None
    source_image: str | None = None
    extra: JSONDict = field(default_factory=lambda: dict[str, Any]())
    shape_type: ShapeType = "polygon"

    @property
    def propagated(self) -> bool:
        return bool(self.flags.get("propagated", False))

    def ring_points(self) -> Points2D:
        if self.shape_type == "rectangle" or len(self.points) == 2:
            return bbox_to_ring_points(self.points)
        return self.points

    def as_task_type(self, task_type: TaskType) -> PolygonShape:
        if task_type == "bbox":
            return PolygonShape(
                label=self.label,
                points=ring_to_bbox_points(self.ring_points()),
                group_id=self.group_id,
                description=self.description,
                flags=dict(self.flags),
                link_id=self.link_id,
                source_image=self.source_image,
                extra=dict(self.extra),
                shape_type="rectangle",
            )
        return PolygonShape(
            label=self.label,
            points=self.ring_points(),
            group_id=self.group_id,
            description=self.description,
            flags=dict(self.flags),
            link_id=self.link_id,
            source_image=self.source_image,
            extra=dict(self.extra),
            shape_type="polygon",
        )

    def to_json(self) -> JSONDict:
        data: JSONDict = dict(self.extra)
        pts = (
            ring_to_bbox_points(self.points)
            if self.shape_type == "rectangle" and len(self.points) > 2
            else self.points
        )
        data.update(
            {
                "label": self.label,
                "points": [[float(x), float(y)] for x, y in pts],
                "group_id": self.group_id,
                "description": self.description,
                "shape_type": self.shape_type,
                "flags": dict(self.flags),
                "mask": None,
            }
        )
        if self.link_id is not None:
            meta: JSONDict = {"link_id": self.link_id}
            if self.source_image is not None:
                meta["source_image"] = self.source_image
            data["raylabel"] = meta
        return data

    @staticmethod
    def from_json(data: JSONDict) -> PolygonShape | None:
        """Parse a Labelme shape dict. Returns ``None`` for non-polygon/rectangle shapes."""
        shape_type_raw = data.get("shape_type", "polygon")
        if shape_type_raw not in ("polygon", "rectangle"):
            return None
        pts_raw = data.get("points", [])
        if not isinstance(pts_raw, list):
            return None
        pts_list = cast(list[Any], pts_raw)
        if shape_type_raw == "rectangle":
            if len(pts_list) < 2:
                return None
            points = ring_to_bbox_points(as_points2d(pts_list))
            shape_type: ShapeType = "rectangle"
        else:
            if len(pts_list) < 3:
                return None
            points = as_points2d(pts_list)
            shape_type = "polygon"

        known = {
            "label",
            "points",
            "group_id",
            "description",
            "shape_type",
            "flags",
            "mask",
            "raylabel",
        }
        meta = cast(JSONDict, data.get("raylabel") or {})
        flags_raw = cast(dict[str, Any], data.get("flags") or {})
        group_raw = data.get("group_id")
        return PolygonShape(
            label=str(data.get("label", "")),
            points=points,
            group_id=int(group_raw) if group_raw is not None else None,
            description=str(data.get("description") or ""),
            flags={str(k): bool(v) for k, v in flags_raw.items()},
            link_id=cast(str | None, meta.get("link_id")),
            source_image=cast(str | None, meta.get("source_image")),
            extra={k: v for k, v in data.items() if k not in known},
            shape_type=shape_type,
        )


@dataclass(slots=True)
class Sidecar:
    """In-memory Labelme document. Non-polygon shapes are kept verbatim."""

    image_path: str
    image_width: int
    image_height: int
    polygons: list[PolygonShape] = field(default_factory=lambda: list[PolygonShape]())
    other_shapes: list[JSONDict] = field(default_factory=lambda: list[JSONDict]())
    flags: dict[str, bool] = field(default_factory=lambda: dict[str, bool]())
    extra: JSONDict = field(default_factory=lambda: dict[str, Any]())

    def to_json(self) -> JSONDict:
        data: JSONDict = dict(self.extra)
        data.update(
            {
                "version": data.get("version", LABELME_VERSION),
                "flags": dict(self.flags),
                "shapes": [p.to_json() for p in self.polygons] + list(self.other_shapes),
                "imagePath": self.image_path,
                "imageData": None,
                "imageHeight": self.image_height,
                "imageWidth": self.image_width,
            }
        )
        return data


def sidecar_path(image_path: Path, annotations_dir: Path | None = None) -> Path:
    """``<annotations_dir or image dir>/<image stem>.json``."""
    folder = annotations_dir if annotations_dir is not None else image_path.parent
    return folder / f"{image_path.stem}.json"


def load_sidecar(path: Path) -> Sidecar:
    raw = cast(JSONDict, json.loads(path.read_text(encoding="utf-8")))
    polygons: list[PolygonShape] = []
    others: list[JSONDict] = []
    for s in cast(list[JSONDict], raw.get("shapes", [])):
        poly = PolygonShape.from_json(s)
        if poly is None:
            others.append(s)
        else:
            polygons.append(poly)
    known = {"version", "flags", "shapes", "imagePath", "imageData", "imageHeight", "imageWidth"}
    flags_raw = cast(dict[str, Any], raw.get("flags") or {})
    return Sidecar(
        image_path=str(raw.get("imagePath", "")),
        image_width=int(raw.get("imageWidth", 0)),
        image_height=int(raw.get("imageHeight", 0)),
        polygons=polygons,
        other_shapes=others,
        flags={str(k): bool(v) for k, v in flags_raw.items()},
        extra={k: v for k, v in raw.items() if k not in known}
        | {"version": raw.get("version", LABELME_VERSION)},
    )


def load_or_create_sidecar(json_path: Path, image_path: Path, width: int, height: int) -> Sidecar:
    if json_path.exists():
        sc = load_sidecar(json_path)
        if sc.image_width <= 0 or sc.image_height <= 0:
            sc.image_width, sc.image_height = width, height
        return sc
    rel = os.path.relpath(image_path, json_path.parent)
    return Sidecar(image_path=rel.replace("\\", "/"), image_width=width, image_height=height)


def write_sidecar(path: Path, sidecar: Sidecar) -> None:
    """Atomically write ``sidecar`` to ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.stem}.", suffix=".json.tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(sidecar.to_json(), fh, indent=2, ensure_ascii=False)
        try:
            Path(tmp).replace(path)
        except OSError:
            shutil.copyfile(tmp, path)
            Path(tmp).unlink(missing_ok=True)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def new_link_id() -> str:
    return uuid.uuid4().hex


def group_id_for_link(link_id: str) -> int:
    """Stable positive 31-bit Labelme ``group_id`` derived from a link id."""
    return int(link_id[:8], 16) & 0x7FFFFFFF


def merge_propagated(sidecar: Sidecar, link_id: str, shapes: list[PolygonShape]) -> int:
    """Replace previously propagated shapes of ``link_id`` with ``shapes``.

    Manual (non-propagated) shapes are never touched, even if they share the link id.

    Returns:
        Number of shapes removed.
    """
    keep: list[PolygonShape] = []
    removed = 0
    for p in sidecar.polygons:
        if p.propagated and p.link_id == link_id:
            removed += 1
        else:
            keep.append(p)
    sidecar.polygons = keep + shapes
    return removed


def points_equal(a: Points2D, b: Points2D, tol: float = 1e-6) -> bool:
    return a.shape == b.shape and bool(np.allclose(a, b, atol=tol))
