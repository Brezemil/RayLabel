# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Shapely & scikit-image adapter: polygon repair, clipping, overlap checks, and mask contours."""

from __future__ import annotations

import base64
import io
from collections.abc import Sequence
from typing import Any

import numpy as np
import shapely  # type: ignore[import-untyped]
from PIL import Image
from shapely import STRtree  # type: ignore[import-untyped]
from shapely.geometry import Polygon, box  # type: ignore[import-untyped]
from skimage.measure import find_contours  # type: ignore[import-untyped]

from raylabel.types import Points2D, UInt8Image, as_points2d

BBox = tuple[float, float, float, float]
"""``(xmin, ymin, xmax, ymax)``."""


def _polygon_parts(geom: Any) -> list[Any]:
    """Flatten any geometry into its polygonal parts."""
    if geom is None or geom.is_empty:
        return []
    gtype: str = geom.geom_type
    if gtype == "Polygon":
        return [geom]
    if gtype in ("MultiPolygon", "GeometryCollection"):
        parts: list[Any] = []
        for g in geom.geoms:
            parts.extend(_polygon_parts(g))
        return parts
    return []


def _exterior(poly: Any) -> Points2D:
    coords = np.asarray(poly.exterior.coords, dtype=np.float64)
    # Shapely repeats the first vertex at the end; labelme rings are implicitly closed.
    return as_points2d(coords[:-1, :2])


def repair_ring(ring: Points2D) -> list[Points2D]:
    """Turn a possibly self-intersecting ring into a list of valid simple rings."""
    pts = as_points2d(ring)
    if len(pts) < 3:
        return []
    geom: Any = Polygon(pts)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    return [_exterior(p) for p in _polygon_parts(geom) if p.area > 0]


def ring_area(ring: Points2D) -> float:
    """Area of the valid region enclosed by ``ring`` (self-intersections repaired)."""
    pts = as_points2d(ring)
    if len(pts) < 3:
        return 0.0
    geom: Any = Polygon(pts)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    return float(geom.area)


def union_area(rings: list[Points2D]) -> float:
    """Area of the union of rings (overlaps counted once)."""
    polys: list[Any] = []
    for r in rings:
        if len(r) >= 3:
            g: Any = Polygon(r)
            polys.append(g if g.is_valid else shapely.make_valid(g))
    if not polys:
        return 0.0
    return float(shapely.union_all(polys).area)


def clip_ring(ring: Points2D, bbox: BBox, min_area: float = 0.0) -> list[Points2D]:
    """Clip ``ring`` to an axis-aligned box and return the surviving polygon parts.

    Holes produced by clipping are impossible for a box clip of a simple polygon, but
    repaired self-intersecting inputs may contain them; only exteriors are returned.
    """
    pts = as_points2d(ring)
    if len(pts) < 3:
        return []
    geom: Any = Polygon(pts)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    clipped: Any = geom.intersection(box(*bbox))
    return [_exterior(p) for p in _polygon_parts(clipped) if float(p.area) > min_area]


def consolidate_clipped_ring(
    ring: Points2D,
    bbox: BBox,
    min_area: float = 0.0,
) -> tuple[Points2D | None, float]:
    """Clip ``ring`` to ``bbox`` and consolidate self-intersecting lobes into one polygon.

    When an off-nadir perimeter is projected into another view, depth jumps across the
    mesh can cause the 2D ring to self-intersect (``shapely.make_valid`` decomposes it
    into multiple triangular lobes). This function:
    1. Drops tiny self-intersection artifacts (``< 5%`` of total clipped area).
    2. If only one major lobe remains, returns its exterior ring.
    3. If multiple major lobes remain, merges them into a single clean polygon via
       union or outer convex hull clipped to ``bbox``.

    Returns:
        ``(consolidated_exterior_ring, visible_area)`` or ``(None, 0.0)`` if empty.
    """
    pts = as_points2d(ring)
    if len(pts) < 3:
        return None, 0.0
    frame_box: Any = box(*bbox)
    geom: Any = Polygon(pts)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    clipped: Any = geom.intersection(frame_box)
    parts = [p for p in _polygon_parts(clipped) if float(p.area) > min_area]
    if not parts:
        hull_clipped: Any = Polygon(pts).convex_hull.intersection(frame_box)
        parts = [p for p in _polygon_parts(hull_clipped) if float(p.area) > min_area]
        if not parts:
            return None, 0.0

    vis_area = float(shapely.union_all(parts).area)
    if vis_area <= min_area:
        return None, 0.0

    if len(parts) == 1:
        return _exterior(parts[0]), vis_area

    major = [p for p in parts if float(p.area) >= 0.05 * vis_area]
    if not major:
        major = [max(parts, key=lambda p: float(p.area))]

    if len(major) == 1:
        return _exterior(major[0]), vis_area

    unioned: Any = shapely.union_all(major)
    if unioned.geom_type == "Polygon":
        return _exterior(unioned), vis_area

    hull_poly: Any = unioned.convex_hull.intersection(frame_box)
    hull_parts = _polygon_parts(hull_poly)
    if hull_parts:
        largest = max(hull_parts, key=lambda p: float(p.area))
        return _exterior(largest), vis_area

    largest = max(major, key=lambda p: float(p.area))
    return _exterior(largest), vis_area


def simplify_ring(ring: Points2D, tolerance: float) -> Points2D:
    """Douglas-Peucker simplification that preserves topology."""
    pts = as_points2d(ring)
    if len(pts) < 4 or tolerance <= 0:
        return pts
    geom: Any = Polygon(pts)
    simple: Any = geom.simplify(tolerance, preserve_topology=True)
    parts = _polygon_parts(simple)
    if not parts:
        return pts
    largest = max(parts, key=lambda p: float(p.area))
    return _exterior(largest)


def intersection_over_min_area(ring_a: Points2D, ring_b: Points2D) -> float:
    """Compute Intersection-over-Minimum-Area IoMin = Area(A ∩ B) / min(Area(A), Area(B))."""
    pts_a = as_points2d(ring_a)
    pts_b = as_points2d(ring_b)
    if len(pts_a) < 3 or len(pts_b) < 3:
        return 0.0

    min_a = np.min(pts_a, axis=0)
    max_a = np.max(pts_a, axis=0)
    min_b = np.min(pts_b, axis=0)
    max_b = np.max(pts_b, axis=0)
    if max_a[0] <= min_b[0] or max_b[0] <= min_a[0] or max_a[1] <= min_b[1] or max_b[1] <= min_a[1]:
        return 0.0

    geom_a: Any = Polygon(pts_a)
    if not geom_a.is_valid:
        geom_a = shapely.make_valid(geom_a)
    geom_b: Any = Polygon(pts_b)
    if not geom_b.is_valid:
        geom_b = shapely.make_valid(geom_b)

    area_a = float(geom_a.area)
    area_b = float(geom_b.area)
    denom = min(area_a, area_b)
    if denom <= 0.0:
        return 0.0

    inter_area = float(geom_a.intersection(geom_b).area)
    return min(1.0, max(0.0, inter_area / denom))


def find_cross_split_overlaps(
    rings_xy: Sequence[Points2D],
    splits: Sequence[str],
    max_iomin: float = 0.0,
) -> list[tuple[int, int, float]]:
    """Find active (train/val/test) pairs across different splits with IoMin > max_iomin."""
    active_indices: list[int] = []
    geoms: list[Any] = []
    for idx, (ring, split_name) in enumerate(zip(rings_xy, splits, strict=True)):
        if split_name not in ("train", "val", "test") or len(ring) < 3:
            continue
        geom: Any = Polygon(ring)
        if not geom.is_valid:
            geom = shapely.make_valid(geom)
        if geom.is_empty or float(geom.area) <= 0.0:
            continue
        active_indices.append(idx)
        geoms.append(geom)

    if len(geoms) < 2:
        return []

    tree: Any = STRtree(geoms)
    left_idxs, right_idxs = tree.query(geoms, predicate="intersects")
    violations: list[tuple[int, int, float]] = []
    seen: set[tuple[int, int]] = set()
    tol = float(max_iomin) + 1e-9

    for pos_a_raw, pos_b_raw in zip(left_idxs, right_idxs, strict=True):
        pos_a = int(pos_a_raw)
        pos_b = int(pos_b_raw)
        if pos_a >= pos_b:
            continue
        i = active_indices[pos_a]
        j = active_indices[pos_b]
        if splits[i] == splits[j]:
            continue
        pair = (i, j)
        if pair in seen:
            continue
        seen.add(pair)
        geom_a = geoms[pos_a]
        geom_b = geoms[pos_b]
        denom = min(float(geom_a.area), float(geom_b.area))
        if denom <= 0.0:
            continue
        inter_area = float(geom_a.intersection(geom_b).area)
        iomin = min(1.0, max(0.0, inter_area / denom))
        if iomin > tol:
            violations.append((i, j, iomin))

    return violations


def encode_mask_png_b64(mask: np.ndarray[Any, Any]) -> str:
    """Encode a 2D boolean/uint8 mask array as Labelme-compatible base64 PNG."""
    arr = np.asarray(mask)
    if arr.ndim == 3:
        arr = arr[:, :, 0]
    u8 = np.where(arr > 0, np.uint8(255), np.uint8(0))
    buf = io.BytesIO()
    Image.fromarray(u8, mode="L").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def decode_mask_png_b64(mask_b64: str) -> UInt8Image | None:
    """Decode a Labelme base64 PNG mask string into a 2D uint8 foreground array."""
    if not mask_b64:
        return None
    try:
        raw = base64.b64decode(mask_b64)
        with Image.open(io.BytesIO(raw)) as im:
            gray = im.convert("L")
            arr = np.asarray(gray, dtype=np.uint8)
        return np.ascontiguousarray(arr)
    except Exception:
        return None


def mask_to_exterior_ring(
    mask_arr: np.ndarray[Any, Any],
    origin_xy: tuple[float, float],
    min_area_px: float = 4.0,
) -> Points2D | None:
    """Extract the largest exterior polygon ring (N, 2) from a local 2D binary mask."""
    arr = np.asarray(mask_arr)
    if arr.ndim == 3:
        arr = arr[:, :, 0]
    if arr.ndim != 2 or arr.size == 0:
        return None
    padded = np.pad((arr > 0).astype(np.float64), 1, mode="constant", constant_values=0.0)
    contours = find_contours(padded, level=0.5)
    best_pts: Points2D | None = None
    best_area = 0.0
    ox, oy = float(origin_xy[0]), float(origin_xy[1])

    for cnt in contours:
        if len(cnt) < 4:
            continue
        # cnt columns are (row_pad, col_pad); shift by -0.5 to pixel boundary coordinates
        xs = cnt[:-1, 1] - 0.5 + ox
        ys = cnt[:-1, 0] - 0.5 + oy
        pts = as_points2d(np.column_stack([xs, ys]))
        repaired = repair_ring(pts)
        for part in repaired:
            cand_area = ring_area(part)
            if cand_area >= min_area_px and cand_area > best_area:
                simplified = simplify_ring(part, tolerance=0.5)
                best_pts = simplified if len(simplified) >= 3 else part
                best_area = cand_area

    return best_pts
