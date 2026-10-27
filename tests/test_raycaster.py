"""Tests for Raycast Annotation Engine and propagation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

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
from raylabel.types import Float64Array, Points3D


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
