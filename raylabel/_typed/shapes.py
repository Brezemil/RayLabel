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
