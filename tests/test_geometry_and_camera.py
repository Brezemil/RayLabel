"""Unit tests for geometry algorithms and camera projections."""

from __future__ import annotations

import numpy as np
import pytest

from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.geometry import cyclic_runs, densify_ring, shoelace_area, take_cyclic
from raylabel.types import BoolMask, Points2D, Points3D, Vec3


def test_densify_ring_spacing_and_preservation() -> None:
    ring: Points2D = np.array(
        [[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]], dtype=np.float64
    )
    step_px = 2.0
    dense: Points2D = densify_ring(ring, step_px=step_px)

    assert len(dense) >= len(ring)
    # Check that consecutive distances do not exceed step_px.
    nxt = np.roll(dense, -1, axis=0)
    dists = np.sqrt(np.sum((nxt - dense) ** 2, axis=1))
    assert bool(np.all(dists <= step_px + 1e-9))

    # Check that original vertices are present in dense.
    for i in range(len(ring)):
        diffs = np.sqrt(np.sum((dense - ring[i : i + 1]) ** 2, axis=1))
        assert bool(np.any(diffs < 1e-9))


def test_densify_ring_edge_cases() -> None:
    ring: Points2D = np.array([[2.5, 3.5]], dtype=np.float64)
    # < 2 points returns copy
    out = densify_ring(ring, step_px=1.0)
    assert len(out) == len(ring)
    assert np.allclose(out, ring)

    with pytest.raises(ValueError, match="positive"):
        densify_ring(ring, step_px=0.0)
    with pytest.raises(ValueError, match="positive"):
        densify_ring(ring, step_px=-1.5)


def test_cyclic_runs_empty_and_uniform() -> None:
    empty_mask: BoolMask = np.array([], dtype=np.bool_)
    assert cyclic_runs(empty_mask) == []

    all_false: BoolMask = np.array([False, False, False], dtype=np.bool_)
    assert cyclic_runs(all_false) == []

    all_true: BoolMask = np.array([True, True, True, True], dtype=np.bool_)
    assert cyclic_runs(all_true) == [(0, 4)]


def test_cyclic_runs_internal_and_wrapping() -> None:
    # Single non-wrapping run
    mask1: BoolMask = np.array([False, True, True, False], dtype=np.bool_)
    assert cyclic_runs(mask1) == [(1, 3)]

    # Wrapping run: starts at index 3, wraps past 5 to index 1 (length 5)
    mask2: BoolMask = np.array([True, False, False, True, True], dtype=np.bool_)
    runs2 = cyclic_runs(mask2)
    assert len(runs2) == 1
    start, stop = runs2[0]
    indices = np.arange(start, stop) % len(mask2)
    assert list(indices) == [3, 4, 0]

    # Multiple runs
    mask3: BoolMask = np.array([True, False, True, True, False], dtype=np.bool_)
    runs3 = cyclic_runs(mask3)
    assert len(runs3) == 2


def test_take_cyclic() -> None:
    pts: Points2D = np.array(
        [[0.0, 0.0], [1.0, 1.0], [2.0, 2.0], [3.0, 3.0], [4.0, 4.0]], dtype=np.float64
    )
    run = (3, 6)  # wrapped: 3, 4, 0
    selected = take_cyclic(pts, run)
    expected: Points2D = np.array([[3.0, 3.0], [4.0, 4.0], [0.0, 0.0]], dtype=np.float64)
    assert np.allclose(selected, expected)


def test_shoelace_area() -> None:
    # Unit square
    square_ccw: Points2D = np.array(
        [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], dtype=np.float64
    )
    assert np.isclose(shoelace_area(square_ccw), 1.0)

    # Clockwise should yield the same positive area
    square_cw: Points2D = square_ccw[::-1]
    assert np.isclose(shoelace_area(square_cw), 1.0)

    # Triangle with base 4, height 3 -> area 6
    tri: Points2D = np.array([[0.0, 0.0], [4.0, 0.0], [0.0, 3.0]], dtype=np.float64)
    assert np.isclose(shoelace_area(tri), 6.0)

    # Degenerate rings
    line: Points2D = np.array([[0.0, 0.0], [1.0, 1.0]], dtype=np.float64)
    assert shoelace_area(line) == 0.0


def test_pinhole_intrinsics() -> None:
    intr = PinholeIntrinsics(fx=800.0, fy=800.0, cx=320.0, cy=240.0, w=640, h=480)
    assert intr.width == 640
    assert intr.height == 480
    assert intr.K.shape == (3, 3)
    assert intr.K[0, 0] == 800.0
    assert intr.K[0, 2] == 320.0

    uv: Points2D = np.array(
        [[0.5, 0.5], [320.0, 240.0], [639.5, 479.5], [123.4, 432.1]], dtype=np.float64
    )
    xy = intr.cam_from_img(uv)
    uv_rec = intr.img_from_cam(xy)
    assert np.allclose(uv, uv_rec, atol=1e-12)


def test_look_at_and_view_reprojection() -> None:
    center: Vec3 = np.array([5.0, -3.0, 12.0], dtype=np.float64)
    target: Vec3 = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    up: Vec3 = np.array([0.0, -1.0, 0.0], dtype=np.float64)

    R, t = look_at(center, target, up)
    # Check orthonormal rotation
    assert np.allclose(R @ R.T, np.eye(3), atol=1e-12)
    assert np.isclose(float(np.linalg.det(R)), 1.0, atol=1e-12)

    # Check camera center C = -R^T t
    recovered_center = -R.T @ t
    assert np.allclose(recovered_center, center, atol=1e-12)

    # Check forward axis points towards target
    expected_forward = target - center
    expected_forward /= np.linalg.norm(expected_forward)
    assert np.allclose(R[2, :], expected_forward, atol=1e-12)

    intr = PinholeIntrinsics(fx=1200.0, fy=1200.0, cx=960.0, cy=540.0, w=1920, h=1080)
    view = View(name="cam01", R=R, t=t, intrinsics=intr)
    assert np.allclose(view.center, center, atol=1e-12)
    assert view.width == 1920
    assert view.height == 1080

    # Test unprojecting pixels with pixel_rays and projecting 3D points
    uv_samples: Points2D = np.array(
        [
            [0.5, 0.5],
            [960.0, 540.0],
            [1919.5, 1079.5],
            [100.25, 200.75],
            [1500.8, 800.4],
            [50.0, 950.0],
        ],
        dtype=np.float64,
    )

    origins, directions = view.pixel_rays(uv_samples)
    assert origins.shape == (len(uv_samples), 3)
    assert directions.shape == (len(uv_samples), 3)
    assert np.allclose(origins, np.broadcast_to(center, origins.shape), atol=1e-12)
    # Directions must be unit vectors
    norms = np.sqrt(np.sum(directions**2, axis=1))
    assert np.allclose(norms, 1.0, atol=1e-12)

    # Project 3D points at multiple positive distances along the rays
    depths = np.array([2.5, 5.0, 10.0, 20.0, 50.0, 100.0], dtype=np.float64)[:, None]
    pts3d: Points3D = origins + directions * depths

    uv_proj, valid = view.project(pts3d)
    assert valid.all()
    max_err = float(np.max(np.abs(uv_samples - uv_proj)))
    assert max_err < 1e-6, f"Reprojection error {max_err} exceeds 1e-6 px"


def test_view_visibility_and_in_image() -> None:
    center: Vec3 = np.array([0.0, 0.0, 10.0], dtype=np.float64)
    target: Vec3 = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    up: Vec3 = np.array([0.0, -1.0, 0.0], dtype=np.float64)
    R, t = look_at(center, target, up)
    intr = PinholeIntrinsics(fx=500.0, fy=500.0, cx=250.0, cy=250.0, w=500, h=500)
    view = View(name="test", R=R, t=t, intrinsics=intr)

    # Point behind camera (z_cam < 0)
    pts_behind: Points3D = np.array([[0.0, 0.0, 20.0]], dtype=np.float64)
    uv_behind, valid_behind = view.project(pts_behind)
    assert not bool(valid_behind[0])
    assert np.isnan(uv_behind[0]).all()

    # in_image tests
    uv_test: Points2D = np.array(
        [
            [250.0, 250.0],  # inside
            [-5.0, 250.0],  # slightly outside left
            [505.0, 250.0],  # slightly outside right
            [np.nan, 250.0],  # NaN
        ],
        dtype=np.float64,
    )
    in_img = view.in_image(uv_test, margin=0.0)
    assert bool(in_img[0])
    assert not bool(in_img[1])
    assert not bool(in_img[2])
    assert not bool(in_img[3])

    # with margin
    in_img_margin = view.in_image(uv_test, margin=10.0)
    assert bool(in_img_margin[0])
    assert bool(in_img_margin[1])
    assert bool(in_img_margin[2])
    assert not bool(in_img_margin[3])
