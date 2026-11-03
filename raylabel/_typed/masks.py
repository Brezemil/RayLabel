# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Mask rasterization, contour polygon extraction, and geometry metrics.

Isolates OpenCV (`cv2`) and Shapely polygon operations for mask generation and active learning.
All untyped calls and `# type: ignore` comments are restricted to this adapter.
"""

from __future__ import annotations

from typing import Any

import cv2  # type: ignore[import-untyped]
import numpy as np
import shapely  # type: ignore[import-untyped]
import torch
from shapely.geometry import Polygon  # type: ignore[import-untyped]

from raylabel.types import Float32Array, Int64Array, Points2D, as_points2d


def rasterize_polygons(
    polygons: list[tuple[Points2D, int]],
    width: int,
    height: int,
) -> Int64Array:
    """Render a ``(height, width)`` int64 class mask (0 = background, 1..K = classes).

    Args:
        polygons: List of ``(points_2d, class_id)`` tuples.
        width: Raster width in pixels.
        height: Raster height in pixels.

    Returns:
        ``(height, width)`` array of int64 class IDs.
    """
    if width <= 0 or height <= 0:
        return np.zeros((max(0, height), max(0, width)), dtype=np.int64)

    mask = np.zeros((height, width), dtype=np.int32)
    for pts, class_id in polygons:
        arr = np.asarray(pts, dtype=np.float64)
        if len(arr) < 3:
            continue
        pts_i32 = np.round(arr).astype(np.int32)
        cv2.fillPoly(mask, [pts_i32], int(class_id))
    return mask.astype(np.int64)


def extract_mask_polygons(
    prob_map: Float32Array,
    threshold: float = 0.5,
    min_area_px: float = 16.0,
) -> list[tuple[Points2D, float]]:
    """Extract exterior polygon contours from a 2D probability map above a threshold.

    Args:
        prob_map: ``(H, W)`` float32 probability map with values in [0, 1].
        threshold: Binarization probability threshold.
        min_area_px: Minimum contour area in pixels to keep.

    Returns:
        List of ``(points_2d, confidence)`` tuples.
    """
    h, w = prob_map.shape[:2]
    binary = (prob_map >= threshold).astype(np.uint8)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    results: list[tuple[Points2D, float]] = []

    for cnt in contours:
        if len(cnt) < 3:
            continue
        area = float(cv2.contourArea(cnt))
        if area < min_area_px:
            continue
        pts = as_points2d(cnt.squeeze(1))
        if len(pts) < 3:
            continue

        c_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.drawContours(c_mask, [cnt], -1, 1, thickness=-1)
        mask_bool = c_mask > 0
        if not np.any(mask_bool):
            continue
        conf = float(np.mean(prob_map[mask_bool]))
        results.append((pts, conf))

    return results


def mean_polygon_probability(prob_map: Float32Array, ring: Points2D) -> float:
    """Compute the mean value of ``prob_map`` inside the interior of ``ring``.

    Args:
        prob_map: ``(H, W)`` float32 probability map.
        ring: ``(N, 2)`` polygon exterior vertex coordinates.

    Returns:
        Mean probability in [0, 1], or 0.0 if the rasterized polygon is empty.
    """
    pts = as_points2d(ring)
    if len(pts) < 3:
        return 0.0
    h, w = prob_map.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    pts_i32 = np.round(pts).astype(np.int32)
    cv2.fillPoly(mask, [pts_i32], 1)
    valid = mask > 0
    if not np.any(valid):
        return 0.0
    return float(np.mean(prob_map[valid]))


def polygon_iou(ring_a: Points2D, ring_b: Points2D) -> float:
    """Compute the exact Shapely Intersection-over-Union between two 2D polygon rings.

    Args:
        ring_a: ``(N, 2)`` polygon coordinates.
        ring_b: ``(M, 2)`` polygon coordinates.

    Returns:
        IoU value in [0.0, 1.0]. Returns 0.0 if invalid or disjoint.
    """
    pts_a = as_points2d(ring_a)
    pts_b = as_points2d(ring_b)
    if len(pts_a) < 3 or len(pts_b) < 3:
        return 0.0

    min_a = np.min(pts_a, axis=0)
    max_a = np.max(pts_a, axis=0)
    min_b = np.min(pts_b, axis=0)
    max_b = np.max(pts_b, axis=0)

    if max_a[0] < min_b[0] or max_b[0] < min_a[0] or max_a[1] < min_b[1] or max_b[1] < min_a[1]:
        return 0.0

    geom_a: Any = Polygon(pts_a)
    if not geom_a.is_valid:
        geom_a = shapely.make_valid(geom_a)
    geom_b: Any = Polygon(pts_b)
    if not geom_b.is_valid:
        geom_b = shapely.make_valid(geom_b)

    if geom_a.is_empty or geom_b.is_empty:
        return 0.0
    area_a = float(geom_a.area)
    area_b = float(geom_b.area)
    if area_a <= 0.0 or area_b <= 0.0:
        return 0.0

    inter: Any = geom_a.intersection(geom_b)
    inter_area = float(inter.area) if not inter.is_empty else 0.0
    union_area = area_a + area_b - inter_area
    if union_area <= 0.0:
        return 0.0
    return float(inter_area / union_area)


def numpy_to_tensor(arr: np.ndarray[Any, Any]) -> torch.Tensor:
    """Convert numpy array to torch tensor."""
    return torch.from_numpy(arr)  # type: ignore


def run_backward_and_step(loss: torch.Tensor, optimizer: torch.optim.Optimizer) -> None:
    """Execute backward pass and optimizer step."""
    loss.backward()  # type: ignore
    optimizer.step()  # type: ignore
