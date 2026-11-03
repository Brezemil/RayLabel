r"""Pure-NumPy 2D polygon geometric operations.

This module provides vectorised routines for densifying polygon boundaries,
extracting contiguous unoccluded cyclic intervals, calculating shoelace areas,
and delegating geometric repair, simplification, and bounding box clipping.

Mathematical Foundations:

Shoelace Formula:
For a non-self-intersecting planar polygon defined by vertices $(x_i, y_i)$,
the enclosed geometric area is computed as:

$$
A = \\frac{1}{2} \\left| \\sum_{i=0}^{N-1} (x_i y_{i+1} - x_{i+1} y_i) \\right|
$$

with cyclic wrap-around $(x_N, y_N) = (x_0, y_0)$.

Edge Densification:
For consecutive vertices $\\mathbf{a}$ and $\\mathbf{b}$ separated by Euclidean distance
$L = \\|\\mathbf{b} - \\mathbf{a}\\|_2$, the segment is partitioned into $n = \\lceil L / s \\rceil$ sub-intervals:

$$
\\mathbf{p}(t) = \\mathbf{a} + t (\\mathbf{b} - \\mathbf{a}), \\quad t \\in \\left\\{ 0, \\frac{1}{n}, \\dots, \\frac{n-1}{n} \\right\\}
$$

ensuring that the spacing between consecutive raycast samples never exceeds step size $s$.
"""

from __future__ import annotations

import math

import numpy as np

from raylabel.types import BoolMask, Points2D, as_points2d


def densify_ring(ring: Points2D, step_px: float) -> Points2D:
    """Insert samples along every edge of a closed ring so no gap exceeds step_px.

    The ring is treated as implicitly closed (the last vertex connects to the first).
    The original vertices are always preserved, so reconnecting the samples with
    straight line segments faithfully reproduces the exact polygon contour.

    Args:
        ring: (N, 2) polygon vertex array in pixel coordinates, with N >= 2.
        step_px: Maximum spacing between consecutive output samples in pixels.

    Returns:
        (M, 2) densified sample array, with M >= N.

    Raises:
        ValueError: If step_px is less than or equal to zero.
    """
    pts = as_points2d(ring)
    if step_px <= 0.0:
        raise ValueError("step_px must be positive")
    if len(pts) < 2:
        return pts.copy()
    nxt = np.roll(pts, -1, axis=0)
    out: list[Points2D] = []
    for a, b in zip(pts, nxt, strict=True):
        diff = b - a
        length = math.hypot(float(diff[0]), float(diff[1]))
        n = max(1, int(np.ceil(length / step_px)))
        t = np.arange(n, dtype=np.float64) / n
        out.append(a[None, :] + t[:, None] * (b - a)[None, :])
    return np.concatenate(out, axis=0)


def cyclic_runs(mask: BoolMask) -> list[tuple[int, int]]:
    """Return [start, stop) index intervals of contiguous True runs in a cyclic mask.

    A run that wraps around the boundary of the array is returned with ``stop > len(mask)``;
    callers index into the underlying array using ``np.arange(start, stop) % len(mask)``.

    Args:
        mask: (N,) boolean array representing cyclically connected sample flags.

    Returns:
        List of (start, stop) half-open index tuples for each contiguous True segment.
    """
    m = np.asarray(mask, dtype=np.bool_)
    n = int(m.size)
    if n == 0 or not bool(m.any()):
        return []
    if bool(m.all()):
        return [(0, n)]
    # Rotate so that index 0 is False; then runs never wrap around the end in the rotated frame.
    first_false = int(np.flatnonzero(~m)[0])
    rotated = np.roll(m, -first_false)
    padded = np.concatenate([[False], rotated, [False]]).astype(np.int8)
    diff = np.diff(padded)
    starts = np.flatnonzero(diff == 1)
    stops = np.flatnonzero(diff == -1)
    return [
        (int(s) + first_false, int(e) + first_false) for s, e in zip(starts, stops, strict=True)
    ]


def take_cyclic(points: Points2D, run: tuple[int, int]) -> Points2D:
    """Select the subset of cyclic vertices corresponding to an index interval.

    Args:
        points: (N, 2) vertex array.
        run: (start, stop) index tuple, possibly with stop > N.

    Returns:
        Selected vertices with cyclic modulo indexing applied.
    """
    idx = np.arange(run[0], run[1]) % len(points)
    return points[idx]


def shoelace_area(ring: Points2D) -> float:
    """Compute the unsigned area of a simple planar closed ring using the shoelace formula.

    Args:
        ring: (N, 2) polygon vertex coordinates.

    Returns:
        Enclosed geometric area in squared coordinate units. Returns 0.0 if N < 3.
    """
    pts = as_points2d(ring)
    if len(pts) < 3:
        return 0.0
    x = pts[:, 0]
    y = pts[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def ring_area(ring: Points2D) -> float:
    """Calculate the area enclosed by a closed ring, repairing self-intersections if needed.

    Args:
        ring: (N, 2) polygon vertex coordinates.

    Returns:
        Total valid polygonal area.
    """
    from raylabel._typed.shapes import ring_area as _typed_ring_area

    return _typed_ring_area(ring)


def simplify_ring(ring: Points2D, tolerance: float) -> Points2D:
    """Simplify a closed polygon ring using Douglas-Peucker algorithm while preserving topology.

    Args:
        ring: (N, 2) polygon vertex coordinates.
        tolerance: Maximum distance in coordinate units from original vertices to simplified segments.

    Returns:
        Simplified polygon vertex coordinates.
    """
    from raylabel._typed.shapes import simplify_ring as _typed_simplify_ring

    return _typed_simplify_ring(ring, tolerance)


def clip_ring_to_rect(
    ring: Points2D,
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
    min_area: float = 0.0,
) -> list[Points2D]:
    """Clip a closed polygon ring against an axis-aligned bounding box.

    Args:
        ring: (N, 2) polygon vertex coordinates.
        xmin: Minimum bounding box horizontal coordinate.
        ymin: Minimum bounding box vertical coordinate.
        xmax: Maximum bounding box horizontal coordinate.
        ymax: Maximum bounding box vertical coordinate.
        min_area: Minimum area threshold below which clipped fragments are discarded.

    Returns:
        List of surviving polygon component vertex arrays.
    """
    from raylabel._typed.shapes import clip_ring as _typed_clip_ring

    return _typed_clip_ring(ring, (xmin, ymin, xmax, ymax), min_area=min_area)
