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
from collections.abc import Mapping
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

    @property
    def edited(self) -> bool:
        return bool(self.flags.get("edited", False))

    @property
    def accepted(self) -> bool:
        return bool(self.flags.get("accepted", False))

    @property
    def prelabeled(self) -> bool:
        return bool(self.flags.get("prelabeled", False))

    @property
    def is_candidate(self) -> bool:
        return (
            bool(
                self.propagated
                or self.flags.get("prelabeled", False)
                or self.flags.get("audit_fn_candidate", False)
            )
            and not self.accepted
        )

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


LabelmeSidecar = Sidecar
LabelmeShape = PolygonShape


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

    Manual, edited, or user-accepted shapes are never touched, even if they share the link id.

    Returns:
        Number of shapes removed.
    """
    keep: list[PolygonShape] = []
    removed = 0
    for p in sidecar.polygons:
        if p.propagated and not p.accepted and not p.edited and p.link_id == link_id:
            removed += 1
        else:
            keep.append(p)
    sidecar.polygons = keep + shapes
    return removed


def points_equal(a: Points2D, b: Points2D, tol: float = 1e-6) -> bool:
    return a.shape == b.shape and bool(np.allclose(a, b, atol=tol))


COMMON_IMAGE_EXTENSIONS: tuple[str, ...] = (
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".JPG",
    ".JPEG",
    ".PNG",
    ".TIF",
    ".TIFF",
)

EXCLUDED_JSON_PREFIXES: tuple[str, ...] = (
    "coco_",
    "spatial_split",
    "audit_",
    "metrics",
    "eval_",
    "manifest",
    "summary",
)


def resolve_view_key(
    views: Mapping[str, Any],
    json_path: Path,
    sidecar: LabelmeSidecar | None = None,
) -> str | None:
    """Match a sidecar JSON file to a view key in ``views``.

    Checks ``sidecar.image_path``, ``Path(sidecar.image_path).name``,
    ``json_path.stem`` with common image extensions, case-insensitive stem match
    against ``views`` keys, and normalized stem match (stripping ``_tile_`` or
    ``_slice_`` or ``_s<size>_`` tokens).

    Args:
        views: Mapping of camera view names to View objects.
        json_path: Path to the sidecar JSON file.
        sidecar: Optional in-memory LabelmeSidecar object.

    Returns:
        Matched view key in ``views`` or ``None`` if not found.
    """
    if sidecar is not None and sidecar.image_path:
        if sidecar.image_path in views:
            return sidecar.image_path
        name_only = Path(sidecar.image_path).name
        if name_only in views:
            return name_only

    if json_path.stem in views:
        return json_path.stem
    if json_path.name in views:
        return json_path.name

    for ext in COMMON_IMAGE_EXTENSIONS:
        cand = f"{json_path.stem}{ext}"
        if cand in views:
            return cand

    stem_lower = json_path.stem.lower()
    for v_key in views:
        if Path(v_key).stem.lower() == stem_lower:
            return v_key

    # Check normalized stem (stripping tile/slice suffixes)
    norm_stem = stem_lower
    if "_tile_" in stem_lower:
        norm_stem = stem_lower.split("_tile_")[0]
    elif "_slice_" in stem_lower:
        norm_stem = stem_lower.split("_slice_")[0]
    elif "_s" in stem_lower and ("_x" in stem_lower or "_y" in stem_lower):
        norm_stem = stem_lower.split("_s")[0]

    if norm_stem != stem_lower:
        if norm_stem in views:
            return norm_stem
        for v_key in views:
            if Path(v_key).stem.lower() == norm_stem:
                return v_key
            for ext in COMMON_IMAGE_EXTENSIONS:
                if f"{norm_stem}{ext}".lower() == v_key.lower():
                    return v_key

    return None


def resolve_sidecar_path(
    image_name: str,
    images_dir: Path,
    annotations_dir: Path | None = None,
) -> Path:
    """Find the sidecar path for ``image_name`` across ``annotations_dir`` and ``images_dir``.

    Prefers the file with the newer ``st_mtime`` if both exist, or whichever exists,
    defaulting to ``annotations_dir / f"{stem}.json"`` when ``annotations_dir`` is provided,
    else ``images_dir / f"{stem}.json"``.

    Args:
        image_name: Image filename or relative path.
        images_dir: Directory containing imagery.
        annotations_dir: Optional separate annotations directory.

    Returns:
        Path to the resolved sidecar JSON file.
    """
    stem = Path(image_name).stem
    json_filename = f"{stem}.json"

    if annotations_dir is not None:
        ann_path = annotations_dir / json_filename
        img_path = images_dir / json_filename
        ann_exists = ann_path.is_file()
        img_exists = img_path.is_file()
        if ann_exists and img_exists:
            try:
                if img_path.stat().st_mtime > ann_path.stat().st_mtime:
                    return img_path
                return ann_path
            except OSError:
                return ann_path
        if ann_exists:
            return ann_path
        if img_exists:
            return img_path
        return ann_path

    # annotations_dir is None
    img_path = images_dir / json_filename
    sibling_ann_dir = images_dir.parent / "annotations"
    if sibling_ann_dir.is_dir():
        sib_path = sibling_ann_dir / json_filename
        sib_exists = sib_path.is_file()
        img_exists = img_path.is_file()
        if sib_exists and img_exists:
            try:
                if sib_path.stat().st_mtime >= img_path.stat().st_mtime:
                    return sib_path
                return img_path
            except OSError:
                return sib_path
        if sib_exists:
            return sib_path
        if img_exists:
            return img_path

    return img_path


def discover_sidecar_paths(
    images_dir: Path,
    annotations_dir: Path | None = None,
) -> list[Path]:
    """Discover all Labelme sidecar JSON files across images_dir and annotations_dir.

    Excludes non-sidecar metadata JSONs (starting with coco_, spatial_split,
    audit_, metrics, eval_, manifest, summary, or named coco.json), deduplicating
    by filename stem and picking the file with newer modification time when present in both.

    Args:
        images_dir: Imagery folder path.
        annotations_dir: Optional annotations folder path.

    Returns:
        Sorted list of resolved sidecar Paths.
    """
    search_dirs: list[Path] = []
    primary = annotations_dir if annotations_dir is not None else images_dir
    if primary.is_dir():
        search_dirs.append(primary)

    if annotations_dir is not None and images_dir.is_dir():
        if images_dir.resolve() != annotations_dir.resolve():
            search_dirs.append(images_dir)
    elif annotations_dir is None:
        sibling_ann = images_dir.parent / "annotations"
        if sibling_ann.is_dir() and sibling_ann.resolve() != images_dir.resolve():
            search_dirs.append(sibling_ann)

    stem_map: dict[str, Path] = {}
    for sdir in search_dirs:
        for p in sorted(sdir.glob("*.json")):
            if not p.is_file():
                continue
            if p.name == "coco.json":
                continue
            if any(p.name.startswith(pref) for pref in EXCLUDED_JSON_PREFIXES):
                continue
            stem = p.stem
            if stem not in stem_map:
                stem_map[stem] = p
            else:
                existing = stem_map[stem]
                try:
                    if p.stat().st_mtime > existing.stat().st_mtime:
                        stem_map[stem] = p
                except OSError:
                    pass

    return sorted(stem_map.values())


def sync_save_sidecar(
    sidecar: LabelmeSidecar,
    primary_path: Path,
    images_dir: Path | None = None,
    annotations_dir: Path | None = None,
) -> None:
    """Save sidecar to primary_path and mirror to images_dir and annotations_dir if configured.

    Args:
        sidecar: Labelme sidecar document to write.
        primary_path: Target primary destination file path.
        images_dir: Optional image folder to mirror the sidecar to.
        annotations_dir: Optional annotations folder to mirror the sidecar to.
    """
    write_sidecar(primary_path, sidecar)
    try:
        primary_parent = primary_path.parent.resolve()
    except OSError:
        primary_parent = primary_path.parent

    mirror_dirs: list[Path] = []
    if images_dir is not None and images_dir.is_dir():
        mirror_dirs.append(images_dir)
    if annotations_dir is not None and annotations_dir.is_dir():
        mirror_dirs.append(annotations_dir)

    # If neither directory was passed explicitly, check for sibling annotations/ or images/
    if images_dir is None and annotations_dir is None:
        if primary_parent.name == "images":
            sib_ann = primary_parent.parent / "annotations"
            if sib_ann.is_dir():
                mirror_dirs.append(sib_ann)
        elif primary_parent.name == "annotations":
            sib_img = primary_parent.parent / "images"
            if sib_img.is_dir():
                mirror_dirs.append(sib_img)
        elif (primary_parent.parent / "annotations").is_dir():
            mirror_dirs.append(primary_parent.parent / "annotations")

    seen: set[Path] = {primary_parent}
    for mdir in mirror_dirs:
        try:
            resolved_mdir = mdir.resolve()
        except OSError:
            resolved_mdir = mdir
        if resolved_mdir not in seen:
            seen.add(resolved_mdir)
            write_sidecar(mdir / primary_path.name, sidecar)


def clear_propagated_shapes(sidecar: Sidecar, only_unedited: bool = False) -> int:
    """Remove propagated shapes from the sidecar in-place.

    Args:
        sidecar: Sidecar document to modify.
        only_unedited: If True, only removes propagated shapes that have not been
            manually edited (flags['edited'] is False or missing). If False,
            removes all propagated shapes that have not been explicitly accepted.

    Returns:
        Number of removed shapes.
    """
    kept: list[PolygonShape] = []
    removed = 0
    for poly in sidecar.polygons:
        if poly.propagated:
            if poly.accepted or (only_unedited and poly.edited):
                kept.append(poly)
            else:
                removed += 1
        else:
            kept.append(poly)
    sidecar.polygons = kept
    return removed


def remove_linked_shapes(
    sidecar: Sidecar,
    link_id: str | None,
    *,
    preserve_accepted_or_edited: bool = False,
    group_id: int | None = None,
) -> int:
    """Remove shapes with matching link_id (or fallback group_id) from the sidecar in-place.

    Args:
        sidecar: Sidecar document to modify.
        link_id: The unique propagation link identifier to match.
        preserve_accepted_or_edited: If True, only removes unaccepted, unedited
            propagated shapes (preserving manual, accepted, or user-edited shapes).
            If False, removes all matching shapes.
        group_id: Optional fallback group_id to match propagated shapes if link_id
            was not persisted on the source shape.

    Returns:
        Number of removed shapes.
    """
    kept: list[PolygonShape] = []
    removed = 0
    for poly in sidecar.polygons:
        matches = bool(
            (link_id is not None and poly.link_id == link_id)
            or (group_id is not None and poly.group_id == group_id and poly.propagated)
        )

        if matches:
            if preserve_accepted_or_edited and (
                not poly.propagated or poly.accepted or poly.edited
            ):
                kept.append(poly)
            else:
                removed += 1
        else:
            kept.append(poly)
    sidecar.polygons = kept
    return removed


ImageStatus = Literal["unconfirmed", "labelled", "unlabelled"]


def classify_sidecar_status(sidecar: Sidecar | None) -> ImageStatus:
    """Classify the annotation and review status of a sidecar document.

    - "unlabelled": 0 shapes or sidecar is None.
    - "unconfirmed": Contains at least one candidate shape awaiting review/acceptance
      (e.g. unaccepted propagated, AI prelabeled, or audit candidate).
    - "labelled": Contains at least one shape, and all shapes are verified/manual.
    """
    if sidecar is None or not sidecar.polygons:
        return "unlabelled"
    has_candidate = any(p.is_candidate for p in sidecar.polygons)
    if has_candidate:
        return "unconfirmed"
    return "labelled"


def classify_image_file_status(
    image_name: str,
    images_dir: Path | None = None,
    annotations_dir: Path | None = None,
) -> ImageStatus:
    """Classify image annotation status by inspecting its corresponding sidecar on disk."""
    img_dir = images_dir if images_dir is not None else Path(".")
    sidecar_path = resolve_sidecar_path(
        image_name,
        images_dir=img_dir,
        annotations_dir=annotations_dir,
    )
    if not sidecar_path.exists():
        return "unlabelled"
    try:
        sidecar = load_sidecar(sidecar_path)
        return classify_sidecar_status(sidecar)
    except Exception:
        return "unlabelled"
