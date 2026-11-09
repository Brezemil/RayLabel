# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Shapely adapter: polygon repair, clipping and simplification on NumPy rings."""

from __future__ import annotations

from typing import Any

import numpy as np
import shapely  # type: ignore[import-untyped]
from shapely.geometry import Polygon, box  # type: ignore[import-untyped]

from raylabel.types import Points2D, as_points2d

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
