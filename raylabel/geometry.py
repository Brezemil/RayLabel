"""Pure-NumPy 2D polygon helpers used by propagation and slicing."""

from __future__ import annotations

import math

import numpy as np

from raylabel.types import BoolMask, Points2D, as_points2d


def densify_ring(ring: Points2D, step_px: float) -> Points2D:
    """Insert samples along every edge of a closed ring so that no gap exceeds ``step_px``.

    The ring is treated as implicitly closed (last vertex connects to the first). The
    original vertices are always kept, so the shape is reproduced exactly when the
    samples are re-connected with straight segments.

    Args:
        ring: ``(N, 2)`` polygon vertices, ``N >= 3``.
        step_px: maximum spacing between consecutive output samples (pixels).

    Returns:
        ``(M, 2)`` samples, ``M >= N``.
    """
    pts = as_points2d(ring)
    if step_px <= 0:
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
    """Return ``[start, stop)`` index runs of ``True`` values in a cyclic boolean mask.

    A run that wraps around the end of the array is returned with ``stop > len(mask)``;
    callers index with ``np.arange(start, stop) % len(mask)``.
    """
    m = np.asarray(mask, dtype=np.bool_)
    n = int(m.size)
    if n == 0 or not bool(m.any()):
        return []
    if bool(m.all()):
        return [(0, n)]
    # Rotate so that index 0 is False; then runs never wrap in the rotated frame.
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
    """Select the points of a run returned by :func:`cyclic_runs`."""
    idx = np.arange(run[0], run[1]) % len(points)
    return points[idx]


def shoelace_area(ring: Points2D) -> float:
    """Unsigned area of a simple closed ring (shoelace formula)."""
    pts = as_points2d(ring)
    if len(pts) < 3:
        return 0.0
    x = pts[:, 0]
    y = pts[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
