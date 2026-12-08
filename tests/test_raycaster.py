"""Tests for Raycast Annotation Engine and propagation."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import numpy as np
import pytest
from PIL import Image

from raylabel._typed.odm import ProjectFrame
from raylabel._typed.raster import GeoGrid, GeoTiffWriter, read_geotransform
from raylabel.annotation.app import launch_app
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycastingEngine,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    load_sidecar,
    write_sidecar,
)
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.geometry import clip_polygon_3d_near_plane, points_in_ring
from raylabel.types import Float64Array, Points2D, Points3D


class MockPlanarScene:
    """Mock triangular mesh scene that intersects rays with the plane Z = 5.0."""

    def __init__(
        self, diagonal: float = 50.0, plane_z: float = 5.0, occlude_target: bool = False
    ) -> None:
        self._diagonal = diagonal
        self.plane_z = plane_z
        self.occlude_target = occlude_target

    @property
    def diagonal(self) -> float:
        return self._diagonal

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        # If occlude_target is True and ray is cast from camera looking at mesh,
        # return a hit at distance 1.0 (occluder closer than mesh)
        t = np.full(len(origins), np.inf, dtype=np.float64)
        if self.occlude_target and len(origins) > 0 and origins[0, 2] < 2.0:
            return np.full(len(origins), 1.0, dtype=np.float64)

        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6
        t_cand = (self.plane_z - origins[valid, 2]) / dz[valid]
        ok = t_cand > 0
        indices = np.flatnonzero(valid)[ok]
        t[indices] = t_cand[ok]
        return t


def _create_test_views() -> dict[str, View]:
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    # Camera 1 at (0, 0, 0) looking at (0, 0, 5) with up (0, -1, 0)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="view1.jpg", R=r1, t=t1, intrinsics=intr)

    # Camera 2 at (1, 0, 0) looking at (0, 0, 5) with up (0, -1, 0)
    r2, t2 = look_at(
        center=np.array([1.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v2 = View(name="view2.jpg", R=r2, t=t2, intrinsics=intr)
    return {"view1.jpg": v1, "view2.jpg": v2}


def test_raycast_pixels_hit_and_miss() -> None:
    scene = MockPlanarScene(diagonal=10.0, plane_z=5.0)
    views = _create_test_views()
    engine = RaycastingEngine(scene=scene, views=views)

    # Pixel (50, 50) is optical center -> ray along +Z -> hits (0, 0, 5)
    uv = np.array([[50.0, 50.0]], dtype=np.float64)
    pts_3d, hit = engine.raycast_pixels(views["view1.jpg"], uv)
    assert bool(hit[0])
    assert np.allclose(pts_3d[0], [0.0, 0.0, 5.0], atol=1e-3)

    # Empty array
    empty_pts, empty_hit = engine.raycast_pixels(
        views["view1.jpg"], np.empty((0, 2), dtype=np.float64)
    )
    assert len(empty_pts) == 0
    assert len(empty_hit) == 0


def test_project_and_test_visibility() -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    engine = RaycastingEngine(scene=scene, views=views)

    # 3D point (0, 0, 5) is directly in front of view 1
    pts = np.array([[0.0, 0.0, 5.0], [0.0, 0.0, -5.0]], dtype=np.float64)
    uv, visible, in_front = engine.project_and_test_visibility(views["view1.jpg"], pts)
    assert in_front[0]
    assert not in_front[1]
    assert visible[0]
    assert not visible[1]
    assert np.allclose(uv[0], [50.0, 50.0], atol=1e-3)


def test_propagate_polygon_success() -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    config = PropagationConfig(densify_step_px=5.0, min_visible_ratio=0.1)
    engine = RaycastingEngine(scene=scene, views=views, config=config)

    # Square polygon centered at (50, 50) in view1
    square = np.array(
        [[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="building", points=square)
    propagated = engine.propagate_polygon("view1.jpg", poly)

    assert "view2.jpg" in propagated
    assert len(propagated["view2.jpg"]) >= 1
    target_poly = propagated["view2.jpg"][0]
    assert target_poly.label == "building"
    assert target_poly.propagated
    assert target_poly.link_id == poly.link_id
    assert target_poly.source_image == "view1.jpg"
    assert len(target_poly.points) >= 3


def test_propagate_polygon_occlusion_culling() -> None:
    # Scene where target view is completely occluded
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0, occlude_target=True)
    views = _create_test_views()
    engine = RaycastingEngine(scene=scene, views=views)

    square = np.array(
        [[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="roof", points=square)
    propagated = engine.propagate_polygon("view1.jpg", poly)
    # view2 should be culled due to occlusion
    assert "view2.jpg" not in propagated


def test_propagate_dataset(tmp_path: Path) -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    engine = RaycastingEngine(scene=scene, views=views)

    # Create dummy images and sidecar JSON for view1
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "view1.jpg").write_bytes(b"")
    (images_dir / "view2.jpg").write_bytes(b"")

    sidecar1_path = images_dir / "view1.json"
    poly = PolygonShape(
        label="tree",
        points=np.array([[45.0, 45.0], [55.0, 45.0], [55.0, 55.0], [45.0, 55.0]], dtype=np.float64),
    )
    sc1 = Sidecar(image_path="view1.jpg", image_width=100, image_height=100, polygons=[poly])
    write_sidecar(sidecar1_path, sc1)

    summary = propagate_dataset(engine, images_dir=images_dir)
    assert summary["source_polygons"] == 1
    assert summary["propagated_shapes"] >= 1
    assert summary["updated_sidecars"] >= 2

    # Verify target sidecar view2.json exists and has propagated shape
    sidecar2_path = images_dir / "view2.json"
    assert sidecar2_path.exists()
    sc2 = load_sidecar(sidecar2_path)
    assert len(sc2.polygons) >= 1
    assert sc2.polygons[0].propagated
    assert sc2.polygons[0].label == "tree"


def test_launch_app_headless(tmp_path: Path) -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    engine = RaycastingEngine(scene=scene, views=views)

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "view1.jpg").write_bytes(b"")
    (images_dir / "view2.jpg").write_bytes(b"")

    ret = launch_app(engine=engine, images_dir=images_dir, headless=True)
    assert ret == 0


def _create_synthetic_ortho_tif(path: Path) -> Path:
    grid = GeoGrid(
        x0=-1.0,
        y0=1.0,
        res=0.02,
        width=100,
        height=100,
        epsg=32632,
    )
    writer = GeoTiffWriter(path, grid=grid, bands=3, dtype="uint8")
    writer.write_block(0, 0, np.full((100, 100, 3), 128, dtype=np.uint8))
    writer.finalize(cog=False)
    return path


def test_propagate_ortho_polygon(tmp_path: Path) -> None:
    ortho_path = _create_synthetic_ortho_tif(tmp_path / "ortho.tif")
    gt = read_geotransform(ortho_path)
    assert gt[0] == -1.0
    assert np.isclose(gt[1], 0.02)

    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    config = PropagationConfig(densify_step_px=2.0, min_visible_ratio=0.1)
    engine = RaycastingEngine(scene=scene, views=views, config=config)

    # Square centered at (50, 50) in ortho (which maps to world (0, 0, 5))
    square = np.array(
        [[45.0, 45.0], [55.0, 45.0], [55.0, 55.0], [45.0, 55.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="building", points=square)
    propagated = engine.propagate_ortho_polygon(ortho_path, poly)

    assert "view1.jpg" in propagated
    assert "view2.jpg" in propagated
    assert len(propagated["view1.jpg"]) >= 1
    assert len(propagated["view2.jpg"]) >= 1

    poly1 = propagated["view1.jpg"][0]
    assert poly1.label == "building"
    assert poly1.propagated
    assert poly1.source_image == "ortho.tif"
    assert poly1.link_id == poly.link_id

    poly2 = propagated["view2.jpg"][0]
    assert poly2.label == "building"
    assert poly2.propagated
    assert poly2.source_image == "ortho.tif"
    assert poly2.link_id == poly.link_id

    # Nonexistent file raises FileNotFoundError
    with pytest.raises(FileNotFoundError):
        engine.propagate_ortho_polygon(tmp_path / "nonexistent.tif", poly)


def test_propagate_dataset_with_ortho(tmp_path: Path) -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    config = PropagationConfig(densify_step_px=2.0, min_visible_ratio=0.1)
    engine = RaycastingEngine(scene=scene, views=views, config=config)

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "view1.jpg").write_bytes(b"")
    (images_dir / "view2.jpg").write_bytes(b"")

    ortho_path = _create_synthetic_ortho_tif(images_dir / "ortho.tif")
    ortho_json = images_dir / "ortho.json"

    square = np.array(
        [[45.0, 45.0], [55.0, 45.0], [55.0, 55.0], [45.0, 55.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="roof", points=square)
    ortho_sc = Sidecar(image_path="ortho.tif", image_width=100, image_height=100, polygons=[poly])
    write_sidecar(ortho_json, ortho_sc)

    summary = propagate_dataset(engine, images_dir=images_dir, ortho_path=ortho_path)
    assert summary["source_polygons"] >= 1
    assert summary["propagated_shapes"] >= 2
    assert summary["updated_sidecars"] >= 2

    # Check both raw UAV views got the propagated shape
    v1_json = images_dir / "view1.json"
    assert v1_json.exists()
    sc1 = load_sidecar(v1_json)
    assert len(sc1.polygons) >= 1
    assert sc1.polygons[0].propagated
    assert sc1.polygons[0].source_image == "ortho.tif"

    v2_json = images_dir / "view2.json"
    assert v2_json.exists()
    sc2 = load_sidecar(v2_json)
    assert len(sc2.polygons) >= 1
    assert sc2.polygons[0].propagated
    assert sc2.polygons[0].source_image == "ortho.tif"


def test_raycast_propagation_bbox_mode(tmp_path: Path) -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    config = PropagationConfig(densify_step_px=2.0, min_visible_ratio=0.1, task_type="bbox")
    engine = RaycastingEngine(scene=scene, views=views, config=config)

    # Square centered at (50, 50) on view1 (looking at (0, 0, 5))
    rect_pts = np.array([[45.0, 45.0], [55.0, 55.0]], dtype=np.float64)
    poly = PolygonShape(label="roof", points=rect_pts, shape_type="rectangle")

    propagated = engine.propagate_polygon("view1.jpg", poly)
    assert "view2.jpg" in propagated
    assert len(propagated["view2.jpg"]) >= 1

    target_shape = propagated["view2.jpg"][0]
    assert target_shape.shape_type == "rectangle"
    assert target_shape.points.shape == (2, 2)
    assert target_shape.label == "roof"
    assert target_shape.propagated

    # Also test propagate_dataset with task_type="bbox"
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "view1.jpg").write_bytes(b"")
    (images_dir / "view2.jpg").write_bytes(b"")

    v1_json = images_dir / "view1.json"
    sc1 = Sidecar(image_path="view1.jpg", image_width=100, image_height=100, polygons=[poly])
    write_sidecar(v1_json, sc1)

    summary = propagate_dataset(engine, images_dir=images_dir, task_type="bbox")
    assert summary["source_polygons"] >= 1
    assert summary["propagated_shapes"] >= 1

    v2_json = images_dir / "view2.json"
    assert v2_json.exists()
    sc2 = load_sidecar(v2_json)
    assert len(sc2.polygons) >= 1
    p2 = sc2.polygons[0]
    assert p2.shape_type == "rectangle"
    assert p2.points.shape == (2, 2)


class MockForegroundElevatedScene:
    """Mock scene with ground plane at Z = 0.0 and raised mound at Z = 3.0."""

    def __init__(self, diagonal: float = 50.0) -> None:
        self._diagonal = diagonal

    @property
    def diagonal(self) -> float:
        return self._diagonal

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        t = np.full(len(origins), np.inf, dtype=np.float64)
        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6

        # Check mound top at Z = 3.0: X in [-1.0, 1.0], Y in [-1.0, 1.0]
        t_mound = (3.0 - origins[valid, 2]) / dz[valid]
        mound_ok = t_mound > 0.0
        idx_valid = np.flatnonzero(valid)
        for i_sub, ok in enumerate(mound_ok):
            if ok:
                i = idx_valid[i_sub]
                t_val = float(t_mound[i_sub])
                x_hit = origins[i, 0] + t_val * directions[i, 0]
                y_hit = origins[i, 1] + t_val * directions[i, 1]
                if -1.0 <= x_hit <= 1.0 and -1.0 <= y_hit <= 1.0:
                    t[i] = t_val

        # Remaining rays hit ground plane at Z = 0.0
        rem = np.isinf(t) & valid
        if np.any(rem):
            t_ground = (0.0 - origins[rem, 2]) / dz[rem]
            ground_ok = t_ground > 0.0
            idx_rem = np.flatnonzero(rem)[ground_ok]
            t[idx_rem] = t_ground[ground_ok]

        return t


def test_oblique_bbox_depth_core_rectification() -> None:
    scene = MockForegroundElevatedScene()
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)

    # Top-down view at (0, 0, 10) looking down at (0, 0, 0)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="cam_nadir.jpg", R=r1, t=t1, intrinsics=intr)

    # Oblique view at (8, 0, 8) looking at the raised object center (0, 0, 3)
    r2, t2 = look_at(
        center=np.array([8.0, 0.0, 8.0]),
        target=np.array([0.0, 0.0, 3.0]),
        up=np.array([0.0, 0.0, 1.0]),
    )
    v2 = View(name="cam_oblique.jpg", R=r2, t=t2, intrinsics=intr)

    views = {"cam_nadir.jpg": v1, "cam_oblique.jpg": v2}

    # Bounding box in cam_nadir from [30, 30] to [70, 70]
    # The raised box is [-1, 1] x [-1, 1] at Z=3.0 which spans [35.7, 64.3] in cam_nadir.
    # The 4 corners graze past the raised object onto Z=0.0 on the ground.
    bbox_nadir = np.array([[30.0, 30.0], [70.0, 70.0]], dtype=np.float64)
    poly = PolygonShape(label="mound", points=bbox_nadir, shape_type="rectangle")

    # 1. Propagate with rectify_mode="none"
    config_none = PropagationConfig(
        task_type="bbox",
        densify_step_px=10.0,
        rectify_mode="none",
        min_visible_ratio=0.1,
    )
    engine_none = RaycastingEngine(scene=scene, views=views, config=config_none)
    res_none = engine_none.propagate_polygon("cam_nadir.jpg", poly)
    assert "cam_oblique.jpg" in res_none
    poly_none = res_none["cam_oblique.jpg"][0]
    c_none = np.mean(poly_none.ring_points(), axis=0)

    # In cam_oblique, due to hitting ground at Z=0.0, rectify_mode="none" suffers massive parallax (v > 70).
    assert c_none[1] > 65.0

    # 2. Propagate with rectify_mode="depth"
    config_depth = PropagationConfig(
        task_type="bbox",
        densify_step_px=10.0,
        rectify_mode="depth",
        min_visible_ratio=0.1,
    )
    engine_depth = RaycastingEngine(scene=scene, views=views, config=config_depth)
    res_depth = engine_depth.propagate_polygon("cam_nadir.jpg", poly)
    assert "cam_oblique.jpg" in res_depth
    poly_depth = res_depth["cam_oblique.jpg"][0]
    c_depth = np.mean(poly_depth.ring_points(), axis=0)

    # Clamping corner rays to foreground object depth eliminates sideways parallax offset!
    # Centroid is now centered right around [50, 50] (within 3 pixels).
    assert abs(c_depth[0] - 50.0) < 3.0
    assert abs(c_depth[1] - 50.0) < 3.0
    assert abs(c_depth[1] - c_none[1]) > 15.0


def test_oblique_bbox_patch_matching_and_rectify_shape_on_target(tmp_path: Path) -> None:
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()  # view1.jpg and view2.jpg

    # Distinctive textured pattern
    pat = np.full((24, 24), 80, dtype=np.uint8)
    pat[2:22, 2:22] = 200
    pat[10:14, :] = 250
    pat[:, 10:14] = 250

    img1 = np.full((100, 100), 40, dtype=np.uint8)
    img2 = np.full((100, 100), 40, dtype=np.uint8)

    # Template in view1 at [38:62, 38:62]
    img1[38:62, 38:62] = pat

    # Compute raw geometric projection in view2
    poly1 = PolygonShape(
        label="crate",
        points=np.array([[38.0, 38.0], [62.0, 62.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    config_geom = PropagationConfig(task_type="bbox", densify_step_px=10.0, rectify_mode="none")
    eng_geom = RaycastingEngine(scene=scene, views=views, config=config_geom)
    res_geom = eng_geom.propagate_polygon("view1.jpg", poly1)
    raw_poly2 = res_geom["view2.jpg"][0]
    c_geom = np.mean(raw_poly2.ring_points(), axis=0)

    # In view2, shift visual target by (12, -8) pixels relative to geometric projection
    t_c = c_geom + np.array([12.0, -8.0], dtype=np.float64)
    tx0 = round(float(t_c[0]) - 12.0)
    ty0 = round(float(t_c[1]) - 12.0)
    img2[ty0 : ty0 + 24, tx0 : tx0 + 24] = pat

    Image.fromarray(img1).save(tmp_path / "view1.jpg")
    Image.fromarray(img2).save(tmp_path / "view2.jpg")

    # 1. Propagate with rectify_mode="depth+patch"
    config_patch = PropagationConfig(
        task_type="bbox",
        rectify_mode="depth+patch",
        images_dir=tmp_path,
        rectify_search_radius_px=32,
        rectify_min_corr=0.25,
    )
    eng_patch = RaycastingEngine(scene=scene, views=views, config=config_patch)
    res_patch = eng_patch.propagate_polygon("view1.jpg", poly1)
    assert "view2.jpg" in res_patch
    c_patch = np.mean(res_patch["view2.jpg"][0].ring_points(), axis=0)
    assert np.allclose(c_patch, t_c, atol=1.0)

    # 2. Test rectify_shape_on_target on-demand correction
    rect_poly, (dx, dy) = eng_patch.rectify_shape_on_target(
        target_name="view2.jpg",
        target_poly=raw_poly2,
        source_name="view1.jpg",
        source_poly=poly1,
        images_dir=tmp_path,
    )
    assert abs(dx - 12.0) <= 1.0
    assert abs(dy - (-8.0)) <= 1.0
    rect_c = np.mean(rect_poly.ring_points(), axis=0)
    assert np.allclose(rect_c, t_c, atol=1.0)


class MockNoisyObliqueScene:
    """Scene where alternating perimeter rays hit oscillating depths and partial occluders."""

    @property
    def diagonal(self) -> float:
        return 50.0

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        n = len(origins)
        t = np.full(n, np.inf, dtype=np.float64)
        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6

        # Reverse rays from target camera at [8, 0, 8]: occlude every 5th ray to break cyclic_runs
        if n > 0 and float(origins[0, 0]) > 4.0:
            t[:] = np.inf
            for i in range(n):
                if i % 5 == 0:
                    t[i] = 0.5  # Occlude this point to split cyclic_runs into multiple pieces
            return t

        # Forward rays from source camera: alternate depths between Z=0.0 and Z=3.5
        # to induce severe self-intersections (3+ triangular lobes) when projected obliquely
        for i in range(n):
            if not valid[i]:
                continue
            z_plane = 3.5 if (i % 3 == 0) else (1.5 if (i % 3 == 1) else 0.0)
            t_cand = float((z_plane - origins[i, 2]) / dz[i])
            if t_cand > 0.0:
                t[i] = t_cand
        return t


def test_off_nadir_bbox_and_polygon_never_split_into_triangles() -> None:
    """Verify off-nadir bounding boxes and polygons never split into 3 triangles and preserve source shape_type."""
    scene = MockNoisyObliqueScene()
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)

    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="cam_src.jpg", R=r1, t=t1, intrinsics=intr)

    r2, t2 = look_at(
        center=np.array([8.0, 0.0, 8.0]),
        target=np.array([0.0, 0.0, 1.5]),
        up=np.array([0.0, 0.0, 1.0]),
    )
    v2 = View(name="cam_oblique.jpg", R=r2, t=t2, intrinsics=intr)
    views = {"cam_src.jpg": v1, "cam_oblique.jpg": v2}

    # With task_type="auto", rectangles stay 1 rectangle and polygons stay 1 polygon!
    engine = RaycastingEngine(
        scene=scene,
        views=views,
        config=PropagationConfig(
            task_type="auto",
            densify_step_px=5.0,
            min_visible_ratio=0.05,
        ),
    )

    bbox_shape = PolygonShape(
        label="car",
        points=np.array([[30.0, 30.0], [70.0, 70.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    res_bbox = engine.propagate_polygon("cam_src.jpg", bbox_shape)
    assert "cam_oblique.jpg" in res_bbox
    assert len(res_bbox["cam_oblique.jpg"]) == 1
    out_bbox = res_bbox["cam_oblique.jpg"][0]
    assert out_bbox.shape_type == "rectangle"
    assert out_bbox.points.shape == (2, 2)

    poly_shape = PolygonShape(
        label="roof",
        points=np.array(
            [[30.0, 30.0], [70.0, 30.0], [75.0, 50.0], [70.0, 70.0], [30.0, 70.0]],
            dtype=np.float64,
        ),
        shape_type="polygon",
    )
    res_poly = engine.propagate_polygon("cam_src.jpg", poly_shape)
    assert "cam_oblique.jpg" in res_poly
    assert len(res_poly["cam_oblique.jpg"]) == 1
    out_poly = res_poly["cam_oblique.jpg"][0]
    assert out_poly.shape_type == "polygon"
    assert len(out_poly.points) >= 3

    # Explicit coercion with task_type="bbox" converts polygon -> rectangle
    engine.config.task_type = "bbox"
    res_forced_box = engine.propagate_polygon("cam_src.jpg", poly_shape)
    assert res_forced_box["cam_oblique.jpg"][0].shape_type == "rectangle"
    assert res_forced_box["cam_oblique.jpg"][0].points.shape == (2, 2)

    # Explicit coercion with task_type="segmentation" converts rectangle -> polygon
    engine.config.task_type = "segmentation"
    res_forced_seg = engine.propagate_polygon("cam_src.jpg", bbox_shape)
    assert res_forced_seg["cam_oblique.jpg"][0].shape_type == "polygon"
    assert len(res_forced_seg["cam_oblique.jpg"][0].points) >= 3


def test_f4_ortho_propagation_with_project_frame_offset(tmp_path: Path) -> None:
    """F4: RaycastingEngine with non-zero ProjectFrame.offset_xyz propagates ortho polygons accurately."""
    utm_x = 500000.0
    utm_y = 5400000.0
    grid = GeoGrid(
        x0=utm_x - 1.0,
        y0=utm_y + 1.0,
        res=0.02,
        width=100,
        height=100,
        epsg=32632,
    )
    ortho_path = tmp_path / "ortho_utm.tif"
    writer = GeoTiffWriter(ortho_path, grid=grid, bands=3, dtype="uint8")
    writer.write_block(0, 0, np.full((100, 100, 3), 128, dtype=np.uint8))
    writer.finalize(cog=False)

    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    config = PropagationConfig(densify_step_px=2.0, min_visible_ratio=0.1)
    pf = ProjectFrame(epsg=32632, offset_xyz=(utm_x, utm_y, 0.0))

    # Without offset, UTM coordinates do not project into local views
    engine_no_offset = RaycastingEngine(scene=scene, views=views, config=config)
    square = np.array(
        [[45.0, 45.0], [55.0, 45.0], [55.0, 55.0], [45.0, 55.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="building", points=square)
    assert engine_no_offset.propagate_ortho_polygon(ortho_path, poly) == {}

    # With ProjectFrame offset (as wired by CLI propagate), it maps onto local mesh and projects
    engine_offset = RaycastingEngine(scene=scene, views=views, config=config, project_frame=pf)
    propagated = engine_offset.propagate_ortho_polygon(ortho_path, poly)
    assert "view1.jpg" in propagated
    assert "view2.jpg" in propagated
    c1 = np.mean(propagated["view1.jpg"][0].ring_points(), axis=0)
    assert np.allclose(c1, [50.0, 50.0], atol=1.5)


def test_f5_partial_out_of_frame_and_full_frame_clipping() -> None:
    """F5: Partially out-of-frame polygons and oversized polygons clip cleanly to [0, w] x [0, h]."""
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)

    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="v1.jpg", R=r1, t=t1, intrinsics=intr)

    # Shifted view so polygon [60, 40]..[90, 70] from v1 lands across u in [90, 120] in v_partial
    r_part, t_part = look_at(
        center=np.array([-1.5, 0.0, 0.0]),
        target=np.array([-1.5, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v_partial = View(name="v_partial.jpg", R=r_part, t=t_part, intrinsics=intr)

    # Close view so [25, 25]..[75, 75] from v1 spans [-6.8, 106.8]^2 (larger than entire frame)
    r_zoom, t_zoom = look_at(
        center=np.array([0.0, 0.0, 2.8]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v_zoom = View(name="v_zoom.jpg", R=r_zoom, t=t_zoom, intrinsics=intr)

    engine = RaycastingEngine(
        scene=scene,
        views={"v1.jpg": v1, "v_partial.jpg": v_partial, "v_zoom.jpg": v_zoom},
        config=PropagationConfig(densify_step_px=5.0, min_visible_ratio=0.1, simplify_tol_px=0.5),
    )

    partial_sq = np.array(
        [[60.0, 40.0], [90.0, 40.0], [90.0, 70.0], [60.0, 70.0]],
        dtype=np.float64,
    )
    res_part = engine.propagate_polygon(
        "v1.jpg", PolygonShape(label="field", points=partial_sq), target_views={"v_partial.jpg"}
    )
    assert "v_partial.jpg" in res_part
    pts_part = res_part["v_partial.jpg"][0].ring_points()
    assert np.isclose(np.max(pts_part[:, 0]), 100.0, atol=1e-3)
    assert np.isclose(np.min(pts_part[:, 0]), 90.0, atol=0.5)

    oversized_sq = np.array(
        [[25.0, 25.0], [75.0, 25.0], [75.0, 75.0], [25.0, 75.0]],
        dtype=np.float64,
    )
    res_zoom = engine.propagate_polygon(
        "v1.jpg", PolygonShape(label="canopy", points=oversized_sq), target_views={"v_zoom.jpg"}
    )
    assert "v_zoom.jpg" in res_zoom
    pts_zoom = res_zoom["v_zoom.jpg"][0].ring_points()
    assert np.isclose(np.min(pts_zoom[:, 0]), 0.0, atol=1e-3)
    assert np.isclose(np.min(pts_zoom[:, 1]), 0.0, atol=1e-3)
    assert np.isclose(np.max(pts_zoom[:, 0]), 100.0, atol=1e-3)
    assert np.isclose(np.max(pts_zoom[:, 1]), 100.0, atol=1e-3)


def test_f5_near_plane_straddling_and_aabb_fast_reject() -> None:
    """F5: Near-plane straddling clips cleanly and off-screen views fast-reject before reverse raycast."""
    pts_cam = np.array(
        [[-1.0, 0.0, -1.0], [1.0, 0.0, -1.0], [1.0, 0.0, 1.0], [-1.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    clipped = clip_polygon_3d_near_plane(pts_cam, z_near=1e-3)
    assert len(clipped) == 4
    assert bool(np.all(clipped[:, 2] >= 1e-3 - 1e-12))

    # End-to-end propagation straddling z_cam = 0 + off-screen AABB fast-reject
    class CountingPlanarScene(MockPlanarScene):
        def __init__(self) -> None:
            super().__init__(diagonal=20.0, plane_z=5.0)
            self.calls: int = 0
            self.offscreen_calls: int = 0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            self.calls += 1
            if len(origins) > 0 and bool(np.any(origins[:, 0] < -40.0)):
                self.offscreen_calls += 1
            return super().cast_rays(origins, directions)

    scene = CountingPlanarScene()
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="v1.jpg", R=r1, t=t1, intrinsics=intr)

    # v_straddle sits at (-0.5, 0, 4.5) looking along +X, so X in [-2, 2] straddles z_cam = 0
    r_strad, t_strad = look_at(
        center=np.array([-0.5, 0.0, 4.5]),
        target=np.array([5.0, 0.0, 4.5]),
        up=np.array([0.0, 0.0, 1.0]),
    )
    v_straddle = View(name="v_straddle.jpg", R=r_strad, t=t_strad, intrinsics=intr)

    # v_offscreen sits at (-50, 0, 0) looking at (-50, 0, 5): polygon at (0,0,5) is in front (z_cam=5)
    # but projected far outside [0, 100] -> AABB fast-reject skips reverse raycast completely
    r_off, t_off = look_at(
        center=np.array([-50.0, 0.0, 0.0]),
        target=np.array([-50.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v_off = View(name="v_off.jpg", R=r_off, t=t_off, intrinsics=intr)

    engine = RaycastingEngine(
        scene=scene,
        views={"v1.jpg": v1, "v_straddle.jpg": v_straddle, "v_off.jpg": v_off},
        config=PropagationConfig(densify_step_px=5.0, min_visible_ratio=0.1),
    )

    wide_sq = np.array(
        [[30.0, 48.0], [70.0, 48.0], [70.0, 52.0], [30.0, 52.0]],
        dtype=np.float64,
    )
    poly = PolygonShape(label="road", points=wide_sq)
    res_strad = engine.propagate_polygon("v1.jpg", poly, target_views={"v_straddle.jpg"})
    assert "v_straddle.jpg" in res_strad

    calls_before_off = scene.calls
    res_off = engine.propagate_polygon("v1.jpg", poly, target_views={"v_off.jpg"})
    assert res_off == {}
    # Only the forward perimeter + interior raycasts in v1 ran; v_off did NOT trigger reverse raycasts
    assert scene.calls == calls_before_off + 2
    assert scene.offscreen_calls == 0


def test_f6_large_diagonal_culls_one_meter_occluder() -> None:
    """F6: Scene with diagonal=3000.0 still culls an occluder 1.0 m in front of the surface."""

    class OneMeterOccluderScene:
        @property
        def diagonal(self) -> float:
            return 3000.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = np.full(len(origins), np.inf, dtype=np.float64)
            dz = directions[:, 2]
            valid = np.abs(dz) > 1e-6
            # view2 at (1, 0, 0) gets hit by occluder 1.0 m in front of Z=5.0 (i.e. at Z=4.0)
            if len(origins) > 0 and float(origins[0, 0]) > 0.5:
                t_occ = (4.0 - origins[valid, 2]) / dz[valid]
                ok = t_occ > 0.0
                t[np.flatnonzero(valid)[ok]] = t_occ[ok]
                return t
            t_plane = (5.0 - origins[valid, 2]) / dz[valid]
            ok = t_plane > 0.0
            t[np.flatnonzero(valid)[ok]] = t_plane[ok]
            return t

    views = _create_test_views()
    engine = RaycastingEngine(scene=OneMeterOccluderScene(), views=views)
    square = np.array(
        [[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]],
        dtype=np.float64,
    )
    propagated = engine.propagate_polygon("view1.jpg", PolygonShape(label="roof", points=square))
    assert "view2.jpg" not in propagated


def test_f6_depth_rectify_culls_external_occluder_but_passes_self_occlusion() -> None:
    """F6: rectify_mode='depth' passes clamped self-occlusion but culls an external occluder 8 m in front."""

    class ElevatedWithOptionalOccluderScene(MockForegroundElevatedScene):
        def __init__(self, with_external_occluder: bool) -> None:
            super().__init__(diagonal=50.0)
            self.with_external_occluder = with_external_occluder

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = super().cast_rays(origins, directions)
            # External wall at X = 6.0 (between cam_oblique at X=10 and object at X=0)
            if self.with_external_occluder and len(origins) > 0 and float(origins[0, 0]) > 8.0:
                dx = directions[:, 0]
                valid_x = np.abs(dx) > 1e-6
                t_wall = (6.0 - origins[valid_x, 0]) / dx[valid_x]
                ok = (t_wall > 0.0) & (t_wall < t[valid_x])
                t[np.flatnonzero(valid_x)[ok]] = t_wall[ok]
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="cam_nadir.jpg", R=r1, t=t1, intrinsics=intr)
    r2, t2 = look_at(
        center=np.array([10.0, 0.0, 8.0]),
        target=np.array([0.0, 0.0, 3.0]),
        up=np.array([0.0, 0.0, 1.0]),
    )
    v2 = View(name="cam_oblique.jpg", R=r2, t=t2, intrinsics=intr)
    views = {"cam_nadir.jpg": v1, "cam_oblique.jpg": v2}

    bbox = np.array([[30.0, 30.0], [70.0, 70.0]], dtype=np.float64)
    poly = PolygonShape(label="mound", points=bbox, shape_type="rectangle")
    cfg = PropagationConfig(
        task_type="bbox", densify_step_px=10.0, rectify_mode="depth", min_visible_ratio=0.1
    )

    eng_clear = RaycastingEngine(
        scene=ElevatedWithOptionalOccluderScene(with_external_occluder=False),
        views=views,
        config=cfg,
    )
    res_clear = eng_clear.propagate_polygon("cam_nadir.jpg", poly)
    assert "cam_oblique.jpg" in res_clear

    eng_occl = RaycastingEngine(
        scene=ElevatedWithOptionalOccluderScene(with_external_occluder=True),
        views=views,
        config=cfg,
    )
    res_occl = eng_occl.propagate_polygon("cam_nadir.jpg", poly)
    assert "cam_oblique.jpg" not in res_occl


def test_f7_concave_l_shape_core_sampling() -> None:
    """F7: Concave L-shaped polygon core sampling stays inside the ring and ignores notch anomalies."""
    l_ring = np.array(
        [[20.0, 20.0], [80.0, 20.0], [80.0, 40.0], [40.0, 40.0], [40.0, 80.0], [20.0, 80.0]],
        dtype=np.float64,
    )
    probe = np.array([[30.0, 30.0], [30.0, 60.0], [60.0, 30.0], [60.0, 60.0]], dtype=np.float64)
    inside = points_in_ring(probe, l_ring)
    assert list(inside) == [True, True, True, False]

    # Scene where L-shape sits on Z=3.0 and the concave notch (x > -0.1, y > -0.1) has a deep pit Z=-20
    class ConcaveNotchPitScene:
        @property
        def diagonal(self) -> float:
            return 50.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = np.full(len(origins), np.inf, dtype=np.float64)
            for i in range(len(origins)):
                dz = float(directions[i, 2])
                if abs(dz) <= 1e-6:
                    continue
                t3 = (3.0 - float(origins[i, 2])) / dz
                if t3 > 0.0:
                    xh = float(origins[i, 0]) + t3 * float(directions[i, 0])
                    yh = float(origins[i, 1]) + t3 * float(directions[i, 1])
                    # Concave notch corresponds to x > -0.5 and y > -0.5 on Z=3 (u > 42, v > 42)
                    if xh > -0.5 and yh > -0.5:
                        t[i] = (-20.0 - float(origins[i, 2])) / dz
                    else:
                        t[i] = t3
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="v1.jpg", R=r1, t=t1, intrinsics=intr)
    r2, t2 = look_at(
        center=np.array([4.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 3.0]),
        up=np.array([0.0, 0.0, 1.0]),
    )
    v2 = View(name="v2.jpg", R=r2, t=t2, intrinsics=intr)

    engine = RaycastingEngine(
        scene=ConcaveNotchPitScene(),
        views={"v1.jpg": v1, "v2.jpg": v2},
        config=PropagationConfig(densify_step_px=5.0, rectify_mode="depth", min_visible_ratio=0.1),
    )
    res_l = engine.propagate_polygon("v1.jpg", PolygonShape(label="l_roof", points=l_ring))
    assert "v2.jpg" in res_l
    pts_v2 = res_l["v2.jpg"][0].ring_points()
    # True L-shape sits at Z=3.0; pit in notch (Z=-20.0) must not pull v2 projection off-target!
    expected_pts_3d = (
        v1.pixel_rays(l_ring)[0]
        + 7.0 / np.abs(v1.pixel_rays(l_ring)[1][:, 2:3]) * v1.pixel_rays(l_ring)[1]
    )
    expected_uv, _ = v2.project(expected_pts_3d)
    assert np.allclose(np.mean(pts_v2, axis=0), np.mean(expected_uv, axis=0), atol=2.0)


def test_f7_tilted_45_deg_roof_not_distorted() -> None:
    """F7: Flat 45-degree tilted roof viewed obliquely is NOT distorted by rectify_mode='depth'."""

    class TiltedRoofScene:
        @property
        def diagonal(self) -> float:
            return 40.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            # Plane: z = x  <=>  x - z = 0
            denom = directions[:, 0] - directions[:, 2]
            valid = np.abs(denom) > 1e-6
            t = np.full(len(origins), np.inf, dtype=np.float64)
            t_cand = (origins[valid, 2] - origins[valid, 0]) / denom[valid]
            ok = t_cand > 0.0
            t[np.flatnonzero(valid)[ok]] = t_cand[ok]
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="v1.jpg", R=r1, t=t1, intrinsics=intr)
    r2, t2 = look_at(
        center=np.array([4.0, 0.0, 10.0]),
        target=np.array([0.0, 0.0, 0.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v2 = View(name="v2.jpg", R=r2, t=t2, intrinsics=intr)
    views = {"v1.jpg": v1, "v2.jpg": v2}

    sq = np.array([[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]], dtype=np.float64)
    poly = PolygonShape(label="roof", points=sq)

    eng_none = RaycastingEngine(
        scene=TiltedRoofScene(),
        views=views,
        config=PropagationConfig(densify_step_px=5.0, rectify_mode="none", min_visible_ratio=0.1),
    )
    eng_depth = RaycastingEngine(
        scene=TiltedRoofScene(),
        views=views,
        config=PropagationConfig(densify_step_px=5.0, rectify_mode="depth", min_visible_ratio=0.1),
    )
    res_none = eng_none.propagate_polygon("v1.jpg", poly)["v2.jpg"][0].ring_points()
    res_depth = eng_depth.propagate_polygon("v1.jpg", poly)["v2.jpg"][0].ring_points()
    assert np.isclose(np.mean(res_none[:, 0]), np.mean(res_depth[:, 0]), atol=0.5)
    assert np.isclose(np.mean(res_none[:, 1]), np.mean(res_depth[:, 1]), atol=0.5)


def test_f7_rectify_shape_on_target_single_view_and_no_source_fallback() -> None:
    """F7: rectify_shape_on_target only projects onto target_name and fallback without source does not warp."""
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r3, t3 = look_at(
        center=np.array([-1.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v3 = View(name="view3.jpg", R=r3, t=t3, intrinsics=intr)

    # Spy on view3.jpg project calls
    v3_calls = 0
    orig_project = v3.project

    class SpyView(View):
        def project(
            self, points: Points3D, *, enforce_fov_domain: bool = True
        ) -> tuple[Points2D, np.ndarray]:
            nonlocal v3_calls
            v3_calls += 1
            return orig_project(points, enforce_fov_domain=enforce_fov_domain)

    spy_v3 = SpyView(name=v3.name, R=v3.R, t=v3.t, intrinsics=v3.intrinsics)
    all_views: dict[str, View] = {**views, "view3.jpg": spy_v3}

    engine = RaycastingEngine(scene=scene, views=all_views)
    src_poly = PolygonShape(
        label="car",
        points=np.array([[40.0, 40.0], [60.0, 60.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    tgt_poly = PolygonShape(
        label="car",
        points=np.array([[30.0, 40.0], [50.0, 60.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    _, _ = engine.rectify_shape_on_target(
        target_name="view2.jpg",
        target_poly=tgt_poly,
        source_name="view1.jpg",
        source_poly=src_poly,
    )
    assert v3_calls == 0

    # Fallback without source_poly & without images_dir must return target_poly unchanged
    poly_complex = PolygonShape(
        label="complex",
        points=np.array(
            [[20.0, 20.0], [30.0, 21.0], [40.0, 20.0], [40.0, 40.0], [20.0, 40.0]],
            dtype=np.float64,
        ),
        shape_type="polygon",
    )
    out_poly, (dx, dy) = engine.rectify_shape_on_target(
        target_name="view2.jpg",
        target_poly=poly_complex,
    )
    assert dx == 0.0 and dy == 0.0
    assert np.array_equal(out_poly.points, poly_complex.points)


def test_f8_rotated_180_deg_camera_pair_depth_patch(tmp_path: Path) -> None:
    """F8: 180-degree rotated camera pair snaps accurately with rectify_mode='depth+patch'."""
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)

    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="cam1.jpg", R=r1, t=t1, intrinsics=intr)

    # cam2 rotated 180 degrees around optical axis (up = +Y instead of -Y)
    r2, t2 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, 1.0, 0.0]),
    )
    v2 = View(name="cam2.jpg", R=r2, t=t2, intrinsics=intr)
    views = {"cam1.jpg": v1, "cam2.jpg": v2}

    # Asymmetric L-shaped bright pattern in 24x24 patch
    pat = np.full((24, 24), 60, dtype=np.uint8)
    pat[3:21, 3:8] = 240
    pat[3:8, 3:21] = 240
    pat_rot180 = np.rot90(pat, 2)

    img1 = np.full((100, 100), 30, dtype=np.uint8)
    img2 = np.full((100, 100), 30, dtype=np.uint8)
    img1[38:62, 38:62] = pat

    # Geometric projection in cam2 is also centered at (50, 50); shift visual target by (8, -6)
    img2[32:56, 46:70] = pat_rot180
    Image.fromarray(img1).save(tmp_path / "cam1.jpg")
    Image.fromarray(img2).save(tmp_path / "cam2.jpg")

    poly1 = PolygonShape(
        label="crate",
        points=np.array([[38.0, 38.0], [62.0, 62.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    cfg = PropagationConfig(
        task_type="bbox",
        rectify_mode="depth+patch",
        images_dir=tmp_path,
        rectify_search_radius_px=24,
        rectify_min_corr=0.25,
    )
    engine = RaycastingEngine(scene=scene, views=views, config=cfg)
    res = engine.propagate_polygon("cam1.jpg", poly1)
    assert "cam2.jpg" in res
    c2 = np.mean(res["cam2.jpg"][0].ring_points(), axis=0)
    assert np.allclose(c2, [58.0, 44.0], atol=1.0)


def test_f8_propagate_ortho_depth_patch_never_opens_ortho_pil(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F8: propagate_ortho_polygon with rectify_mode='depth+patch' never opens ortho_tif via PIL."""
    ortho_path = _create_synthetic_ortho_tif(tmp_path / "ortho.tif")
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    Image.fromarray(np.full((100, 100), 100, dtype=np.uint8)).save(tmp_path / "view1.jpg")
    Image.fromarray(np.full((100, 100), 100, dtype=np.uint8)).save(tmp_path / "view2.jpg")

    orig_open = Image.open

    def guarded_open(
        fp: str | Path,
        mode: Literal["r"] = "r",
        formats: list[str] | tuple[str, ...] | None = None,
    ) -> Image.Image:
        if "ortho.tif" in str(fp):
            raise AssertionError(f"PIL.Image.open should never be called on orthophoto: {fp}")
        return orig_open(fp, mode=mode, formats=formats)

    monkeypatch.setattr(Image, "open", guarded_open)

    cfg = PropagationConfig(
        densify_step_px=2.0,
        min_visible_ratio=0.1,
        rectify_mode="depth+patch",
        images_dir=tmp_path,
    )
    engine = RaycastingEngine(scene=scene, views=views, config=cfg)
    square = np.array(
        [[45.0, 45.0], [55.0, 45.0], [55.0, 55.0], [45.0, 55.0]],
        dtype=np.float64,
    )
    propagated = engine.propagate_ortho_polygon(
        ortho_path, PolygonShape(label="bldg", points=square)
    )
    assert "view1.jpg" in propagated
    assert "view2.jpg" in propagated


def test_central_occluder_blocks_bridging_and_culls_heavy_interior_occlusion() -> None:
    """Interior visibility test stops chord-bridging across central occluders and culls <30% visible objects."""

    class CentralPillarScene:
        @property
        def diagonal(self) -> float:
            return 40.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = np.full(len(origins), np.inf, dtype=np.float64)
            dz = directions[:, 2]
            valid = np.abs(dz) > 1e-6
            # Reverse rays from oblique target camera (origins[:, 0] > 2.0):
            # Rays from (3,0,0) to [-1,1] at Z=5 cross Z=2 at xp = 1.8 + 0.4*X in [1.4, 2.2];
            # intersect central pillar blocking xp in [1.52, 2.08] (70% central occlusion).
            for i in np.flatnonzero(valid):
                if origins[i, 0] > 2.0:
                    t_pil = (2.0 - origins[i, 2]) / dz[i]
                    if t_pil > 0.0:
                        xp = origins[i, 0] + t_pil * directions[i, 0]
                        yp = origins[i, 1] + t_pil * directions[i, 1]
                        if 1.52 <= xp <= 2.08 and -2.0 <= yp <= 2.0:
                            t[i] = t_pil
                            continue
                t_gnd = (5.0 - origins[i, 2]) / dz[i]
                if t_gnd > 0.0:
                    t[i] = t_gnd
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="src.jpg", R=r1, t=t1, intrinsics=intr)
    r2, t2 = look_at(
        center=np.array([3.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v2 = View(name="tgt.jpg", R=r2, t=t2, intrinsics=intr)

    # Large square spanning [-1.0, 1.0]^2 at Z=5 (70% blocked across its center!)
    sq = np.array([[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]], dtype=np.float64)
    engine = RaycastingEngine(
        scene=CentralPillarScene(),
        views={"src.jpg": v1, "tgt.jpg": v2},
        config=PropagationConfig(densify_step_px=2.0, min_visible_ratio=0.5),
    )
    res = engine.propagate_polygon("src.jpg", PolygonShape(label="target", points=sq))
    assert "tgt.jpg" not in res


def test_accepted_propagated_shapes_do_not_cascade_in_propagate_dataset(tmp_path: Path) -> None:
    """Accepting a propagated shape keeps propagated=True and never triggers O(K^2) re-propagation."""
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    r3, t3 = look_at(
        center=np.array([0.0, 1.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    views["view3.jpg"] = View(name="view3.jpg", R=r3, t=t3, intrinsics=intr)
    engine = RaycastingEngine(scene=scene, views=views)

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    for k in views:
        (images_dir / k).write_bytes(b"")

    # Only view2 has an accepted propagated shape; no manual shapes exist anywhere.
    accepted_prop = PolygonShape(
        label="roof",
        points=np.array([[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]], dtype=np.float64),
        flags={"propagated": True, "accepted": True},
        link_id="orig_link_1",
        source_image="view1.jpg",
    )
    write_sidecar(
        images_dir / "view2.json",
        Sidecar(
            image_path="view2.jpg", image_width=100, image_height=100, polygons=[accepted_prop]
        ),
    )

    summary = propagate_dataset(engine, images_dir=images_dir)
    assert summary["source_polygons"] == 0
    assert summary["propagated_shapes"] == 0
    assert not (images_dir / "view3.json").exists()


def test_rectify_shape_on_target_does_not_mutate_config(tmp_path: Path) -> None:
    """rectify_shape_on_target leaves engine.config.rectify_mode and images_dir untouched."""
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    views = _create_test_views()
    cfg = PropagationConfig(rectify_mode="none", images_dir=None)
    engine = RaycastingEngine(scene=scene, views=views, config=cfg)

    tgt_poly = PolygonShape(
        label="crate",
        points=np.array([[30.0, 40.0], [50.0, 60.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    src_poly = PolygonShape(
        label="crate",
        points=np.array([[40.0, 40.0], [60.0, 60.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    engine.rectify_shape_on_target(
        target_name="view2.jpg",
        target_poly=tgt_poly,
        source_name="view1.jpg",
        source_poly=src_poly,
        images_dir=tmp_path,
    )
    assert engine.config.rectify_mode == "none"
    assert engine.config.images_dir is None
