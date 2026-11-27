# pyright: reportPrivateUsage=false
"""Tests for downstream raycast fallacy remedies (F9, F10, F11)."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Polygon as ShapelyPolygon

from raylabel._typed.labelme_gui import HAS_QT
from raylabel._typed.minimap_widget import (
    OrthophotoMiniMapWidget,
    _compute_view_footprint_utm,
    _split_feature_raycast_utm,
)
from raylabel._typed.odm import ProjectFrame
from raylabel._typed.raster import write_image
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import PolygonShape, Sidecar, write_sidecar
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.training.consensus_eval import _raycast_shape_to_3d
from raylabel.training.spatial_split import (
    ObjectFootprint3D,
    PartitionZone,
    SpatialSplitConfig,
    _verify_post_exclusion_leakage,
    compute_spatial_split,
)
from raylabel.types import Float64Array, Points3D


class MockForegroundElevatedScene:
    """Scene with an elevated mound at Z=mound_z over a Z=ground_z ground plane."""

    def __init__(
        self,
        mound_x_range: tuple[float, float] = (-1.0, 1.0),
        mound_y_range: tuple[float, float] = (-1.0, 1.0),
        mound_z: float = 3.0,
        ground_z: float = 0.0,
        diagonal: float = 50.0,
    ) -> None:
        self.mound_x_range = mound_x_range
        self.mound_y_range = mound_y_range
        self.mound_z = mound_z
        self.ground_z = ground_z
        self._diagonal = diagonal

    @property
    def diagonal(self) -> float:
        return self._diagonal

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        t = np.full(len(origins), np.inf, dtype=np.float64)
        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6
        idx_valid = np.flatnonzero(valid)

        # First intersect the elevated mound plane
        t_mound = (self.mound_z - origins[idx_valid, 2]) / dz[idx_valid]
        mound_pos = t_mound > 0.0
        pts_mound = origins[idx_valid] + t_mound[:, None] * directions[idx_valid]
        in_mound = (
            mound_pos
            & (pts_mound[:, 0] >= self.mound_x_range[0])
            & (pts_mound[:, 0] <= self.mound_x_range[1])
            & (pts_mound[:, 1] >= self.mound_y_range[0])
            & (pts_mound[:, 1] <= self.mound_y_range[1])
        )
        t[idx_valid[in_mound]] = t_mound[in_mound]

        # Remaining rays fall through to ground plane
        rem = idx_valid[~in_mound]
        if len(rem) > 0:
            t_ground = (self.ground_z - origins[rem, 2]) / dz[rem]
            g_ok = t_ground > 0.0
            t[rem[g_ok]] = t_ground[g_ok]
        return t


class MockPartialGroundScene:
    """Scene with finite ground patch at Z=ground_z so off-patch rays miss."""

    def __init__(
        self,
        x_bounds: tuple[float, float],
        y_bounds: tuple[float, float],
        ground_z: float = 0.0,
        diagonal: float = 100.0,
    ) -> None:
        self.x_bounds = x_bounds
        self.y_bounds = y_bounds
        self.ground_z = ground_z
        self._diagonal = diagonal

    @property
    def diagonal(self) -> float:
        return self._diagonal

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        t = np.full(len(origins), np.inf, dtype=np.float64)
        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6
        idx = np.flatnonzero(valid)
        t_cand = (self.ground_z - origins[idx, 2]) / dz[idx]
        pos = t_cand > 0.0
        pts = origins[idx] + t_cand[:, None] * directions[idx]
        inside = (
            pos
            & (pts[:, 0] >= self.x_bounds[0])
            & (pts[:, 0] <= self.x_bounds[1])
            & (pts[:, 1] >= self.y_bounds[0])
            & (pts[:, 1] <= self.y_bounds[1])
        )
        t[idx[inside]] = t_cand[inside]
        return t


def _make_nadir_view(name: str, x: float, y: float, z: float = 10.0) -> View:
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=128.0, cy=128.0, w=256, h=256)
    r, t = look_at(
        center=np.array([x, y, z], dtype=np.float64),
        target=np.array([x, y, 0.0], dtype=np.float64),
        up=np.array([0.0, -1.0, 0.0], dtype=np.float64),
    )
    return View(name=name, R=r, t=t, intrinsics=intr, image_id=1)


def _make_oblique_mound_view(name: str = "oblique.png") -> View:
    intr = PinholeIntrinsics(fx=120.0, fy=120.0, cx=128.0, cy=128.0, w=256, h=256)
    r, t = look_at(
        center=np.array([0.0, -4.0, 10.0], dtype=np.float64),
        target=np.array([0.0, 0.0, 3.0], dtype=np.float64),
        up=np.array([0.0, 0.0, 1.0], dtype=np.float64),
    )
    return View(name=name, R=r, t=t, intrinsics=intr, image_id=1)


# ---------------------------------------------------------------------------
# F9: spatial_split.py Tests
# ---------------------------------------------------------------------------


def test_f9_spatial_split_elevated_mound_corner_graze(tmp_path: Path) -> None:
    """Verify interior+foreground filtering places bbox centroid on Z=3.0 mound, not Z=0.0."""
    raw_dir = tmp_path / "images"
    ann_dir = tmp_path / "annotations"
    raw_dir.mkdir()
    ann_dir.mkdir()

    xs = [0.0, 5.0, 10.0, 15.0]
    views: dict[str, View] = {}
    for i, x in enumerate(xs):
        name = f"drone_{i:03d}.png"
        views[name] = _make_nadir_view(name, x=x, y=0.0, z=10.0)
        write_image(raw_dir / name, np.full((256, 256, 3), 64, dtype=np.uint8))

    # Project corners slightly outside the [-1, 1] x [-1, 1] mound at Z=3.0
    # so all 4 bbox corners graze onto Z=0.0 ground, while interior hits Z=3.0 mound.
    uv_corners, _ = views["drone_000.png"].project(
        np.array([[-1.15, -1.15, 3.0], [1.15, 1.15, 3.0]], dtype=np.float64)
    )
    bbox = PolygonShape(
        label="mound_obj",
        points=np.array(
            [
                [float(uv_corners[0, 0]), float(uv_corners[0, 1])],
                [float(uv_corners[1, 0]), float(uv_corners[1, 1])],
            ],
            dtype=np.float64,
        ),
        shape_type="rectangle",
    )
    write_sidecar(
        ann_dir / "drone_000.json",
        Sidecar(image_path="drone_000.png", image_width=256, image_height=256, polygons=[bbox]),
    )

    scene = MockForegroundElevatedScene(
        mound_x_range=(-1.0, 1.0),
        mound_y_range=(-1.0, 1.0),
        mound_z=3.0,
        ground_z=0.0,
    )
    engine = RaycastingEngine(scene=scene, views=views)

    manifest = compute_spatial_split(
        SpatialSplitConfig(
            images_dir=raw_dir,
            annotations_dir=ann_dir,
            output_path=tmp_path / "split.json",
            train_ratio=0.50,
            val_ratio=0.50,
            test_ratio=0.0,
            buffer_m=1.0,
            engine=engine,
        )
    )

    assert len(manifest.object_footprints) == 1
    obj = manifest.object_footprints[0]
    assert obj.centroid_world[2] > 2.0
    assert abs(obj.centroid_world[2] - 3.0) < 0.1
    assert manifest.leaked_objects_count == 0


def test_f9_spatial_split_ray_miss_uses_ground_footprint_not_airborne_center(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """When all annotation rays miss, fallback must use ground centroid_world without double UTM shift."""
    raw_dir = tmp_path / "images"
    ann_dir = tmp_path / "annotations"
    raw_dir.mkdir()
    ann_dir.mkdir()

    xs = [0.0, 5.0, 10.0, 15.0]
    views: dict[str, View] = {}
    for i, x in enumerate(xs):
        name = f"drone_{i:03d}.png"
        # Cameras fly at Z=50.0 looking at ground Z=0.0
        views[name] = _make_nadir_view(name, x=x, y=0.0, z=50.0)
        write_image(raw_dir / name, np.full((256, 256, 3), 64, dtype=np.uint8))

    # Annotation far off the finite ground patch (y_px ~ 10 -> y_world ~ -59 m, outside [-10, 10])
    miss_poly = PolygonShape(
        label="missed_obj",
        points=np.array([[10.0, 10.0], [30.0, 10.0], [30.0, 20.0], [10.0, 20.0]], dtype=np.float64),
        shape_type="polygon",
    )
    write_sidecar(
        ann_dir / "drone_000.json",
        Sidecar(
            image_path="drone_000.png", image_width=256, image_height=256, polygons=[miss_poly]
        ),
    )

    scene = MockPartialGroundScene(x_bounds=(-30.0, 45.0), y_bounds=(-10.0, 10.0), ground_z=0.0)
    pf = ProjectFrame(offset_xyz=(500000.0, 4000000.0, 100.0))
    engine = RaycastingEngine(scene=scene, views=views, project_frame=pf)

    with caplog.at_level(logging.WARNING):
        manifest = compute_spatial_split(
            SpatialSplitConfig(
                images_dir=raw_dir,
                annotations_dir=ann_dir,
                output_path=tmp_path / "split.json",
                train_ratio=0.50,
                val_ratio=0.50,
                test_ratio=0.0,
                buffer_m=1.0,
                engine=engine,
            )
        )

    assert len(manifest.object_footprints) == 1
    obj = manifest.object_footprints[0]
    vf_0 = next(vf for vf in manifest.view_footprints if vf.image_name == "drone_000.png")
    # Must equal ground footprint centroid in UTM (Z=100.0), NOT airborne view.center (Z=150.0)
    # and NOT double-shifted (X ~ 1_000_000).
    assert obj.centroid_world == pytest.approx(vf_0.centroid_world, abs=1e-6)
    assert abs(obj.centroid_world[2] - 100.0) < 1e-6
    assert abs(obj.centroid_world[0] - 500000.0) < 25.0
    assert any("missed mesh" in rec.message for rec in caplog.records)


def test_f9_verify_post_exclusion_leakage_detects_violations() -> None:
    """Verify _verify_post_exclusion_leakage catches unexcluded cross-split & buffer violations."""
    obj_a = ObjectFootprint3D(
        object_id="obj_a",
        label="car",
        centroid_world=(1.0, 0.0, 0.0),
        radius_m=0.5,
        split="train",
        views=("v_train.png", "v_val.png"),
    )
    obj_b = ObjectFootprint3D(
        object_id="obj_b",
        label="car",
        centroid_world=(2.0, 0.0, 0.0),
        radius_m=0.5,
        split="val",
        views=("v_val.png",),
    )
    shape_to_obj = {
        ("v_train.png", 0): obj_a,
        ("v_val.png", 0): obj_a,
        ("v_val.png", 1): obj_b,
    }
    view_split_map: dict[str, PartitionZone] = {
        "v_train.png": "train",
        "v_val.png": "val",
    }

    # Without exclusions, obj_a leaks across train/val (and is within buffer_m of obj_b)
    assert (
        _verify_post_exclusion_leakage(
            object_footprints=(obj_a, obj_b),
            shape_to_obj=shape_to_obj,
            view_split_map=view_split_map,
            excluded_shape_indices={},
            buffer_m=2.0,
        )
        == 1
    )

    # Excluding obj_a from both active splits (or v_val + proximity in v_train) drops leakage to 0
    assert (
        _verify_post_exclusion_leakage(
            object_footprints=(obj_a, obj_b),
            shape_to_obj=shape_to_obj,
            view_split_map=view_split_map,
            excluded_shape_indices={"v_train.png": (0,), "v_val.png": (0,)},
            buffer_m=2.0,
        )
        == 0
    )


# ---------------------------------------------------------------------------
# F10: consensus_eval.py Tests
# ---------------------------------------------------------------------------


def test_f10_raycast_shape_to_3d_elevated_mound_oblique() -> None:
    """Verify _raycast_shape_to_3d filters background corner misses on an oblique elevated mound."""
    view = _make_oblique_mound_view("oblique.png")
    scene = MockForegroundElevatedScene(
        mound_x_range=(-1.0, 1.0),
        mound_y_range=(-1.0, 1.0),
        mound_z=3.0,
        ground_z=0.0,
    )
    engine = RaycastingEngine(scene=scene, views={"oblique.png": view})

    # Project bbox slightly wider than the mound at Z=3.0 so corners hit Z=0.0 background
    uv_corners, _ = view.project(
        np.array([[-1.15, -1.15, 3.0], [1.15, 1.15, 3.0]], dtype=np.float64)
    )
    shape = PolygonShape(
        label="mound",
        points=np.array(
            [
                [float(uv_corners[0, 0]), float(uv_corners[0, 1])],
                [float(uv_corners[1, 0]), float(uv_corners[1, 1])],
            ],
            dtype=np.float64,
        ),
        shape_type="rectangle",
    )

    centroid, footprint, pts_valid, ok = _raycast_shape_to_3d(engine, view, shape)
    assert ok is True
    assert centroid[2] > 2.5
    assert abs(float(centroid[2]) - 3.0) < 0.1
    assert len(footprint) >= 3
    assert len(pts_valid) >= 3


# ---------------------------------------------------------------------------
# F11: minimap_widget.py Tests
# ---------------------------------------------------------------------------


def test_f11_split_feature_raycast_utm_excludes_centroid_from_boundary() -> None:
    """Verify _split_feature_raycast_utm separates boundary polygon from centroid marker."""
    # 8-point octagon boundary + 1 center point (9th)
    angles = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)
    boundary = np.column_stack([2.0 * np.cos(angles), 2.0 * np.sin(angles), np.full(8, 3.0)])
    center = np.array([[0.0, 0.0, 3.0]], dtype=np.float64)
    pts_3d = np.vstack([boundary, center])
    hit_mask = np.ones(9, dtype=np.bool_)

    pf = ProjectFrame(offset_xyz=(1000.0, 2000.0, 50.0))
    feat_3d, boundary_utm, centroid_utm = _split_feature_raycast_utm(pts_3d, hit_mask, pf)

    assert feat_3d is not None and len(feat_3d) == 9
    assert boundary_utm is not None and len(boundary_utm) == 8
    assert centroid_utm == pytest.approx((1000.0, 2000.0), abs=1e-6)
    poly = ShapelyPolygon([(float(p[0]), float(p[1])) for p in boundary_utm])
    assert poly.is_valid


def test_f11_compute_view_footprint_utm_uses_optical_center_and_repairs_bowtie() -> None:
    """Verify _compute_view_footprint_utm uses optical center hit for centroid_utm and 16 perimeter samples."""
    view = _make_nadir_view("mound_view.png", x=0.0, y=0.0, z=10.0)
    # Asymmetric mound around optical center so optical center hits Z=3.0 at (0, 0)
    # while perimeter hits Z=0.0.
    scene = MockForegroundElevatedScene(
        mound_x_range=(-0.5, 0.5),
        mound_y_range=(-0.5, 0.5),
        mound_z=3.0,
        ground_z=0.0,
    )
    pf = ProjectFrame(offset_xyz=(500.0, 600.0, 10.0))
    engine = RaycastingEngine(scene=scene, views={"mound_view.png": view}, project_frame=pf)

    info, poly_geom = _compute_view_footprint_utm(engine, "mound_view.png", view)
    assert len(info.polygon_utm) == 16
    assert info.centroid_utm == pytest.approx((500.0, 600.0), abs=1e-6)
    assert poly_geom is not None and poly_geom.is_valid
    assert ShapelyPolygon(info.polygon_utm).is_valid


def test_f11_minimap_widget_update_selected_feature_no_bowtie(tmp_path: Path) -> None:
    """Verify OrthophotoMiniMapWidget.update_selected_feature stores boundary-only UTM polygon."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    view = _make_nadir_view("view_0.png", x=0.0, y=0.0, z=10.0)
    scene = MockForegroundElevatedScene(
        mound_x_range=(-1.0, 1.0),
        mound_y_range=(-1.0, 1.0),
        mound_z=3.0,
        ground_z=0.0,
    )
    pf = ProjectFrame(offset_xyz=(100.0, 200.0, 0.0))
    engine = RaycastingEngine(scene=scene, views={"view_0.png": view}, project_frame=pf)

    widget = OrthophotoMiniMapWidget(engine=engine)
    widget.set_active_image("view_0.png")

    rect_pts = np.array([[96.0, 96.0], [160.0, 160.0]], dtype=np.float64)
    widget.update_selected_feature(points=rect_pts, label="roof")

    assert widget.selected_feature_3d is not None
    assert len(widget.selected_feature_3d) == 9
    assert widget.selected_feature_utm is not None
    assert len(widget.selected_feature_utm) == 8
    assert widget.selected_feature_centroid_utm == pytest.approx((100.0, 200.0), abs=1e-6)
    poly = ShapelyPolygon([(float(p[0]), float(p[1])) for p in widget.selected_feature_utm])
    assert poly.is_valid
