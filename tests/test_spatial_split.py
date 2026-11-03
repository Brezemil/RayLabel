"""Tests for 3D raycast spatial dataset splitter and split-aware workflows."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from raylabel._typed.raster import GeoGrid, GeoTiffWriter, write_image
from raylabel.annotation.raycaster import RaycastingEngine, propagate_dataset
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    load_sidecar,
    new_link_id,
    write_sidecar,
)
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.photogrammetry.sample_data import generate_synthetic_drone_dataset
from raylabel.slicing.slicer import SliceConfig, list_images, slice_dataset
from raylabel.training.active_learning import (
    AuditConfig,
    PrelabelConfig,
    SupervisedConfig,
    audit_dataset_labels,
    prelabel_raw_images,
    train_supervised_model,
)
from raylabel.training.spatial_split import (
    ObjectFootprint3D,
    SpatialSplitConfig,
    SpatialSplitManifest,
    ViewFootprint3D,
    compute_spatial_split,
    load_spatial_split,
)
from raylabel.types import Float64Array, Points3D

# ---------------------------------------------------------------------------
# Fast Mock 3D Planar Scene for Split Tests
# ---------------------------------------------------------------------------


class MockPlanarScene:
    """Mock triangular mesh scene that intersects rays with the plane Z = 5.0."""

    def __init__(self, diagonal: float = 50.0, plane_z: float = 5.0) -> None:
        self._diagonal = diagonal
        self.plane_z = plane_z

    @property
    def diagonal(self) -> float:
        return self._diagonal

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        t = np.full(len(origins), np.inf, dtype=np.float64)
        dz = directions[:, 2]
        valid = np.abs(dz) > 1e-6
        t_cand = (self.plane_z - origins[valid, 2]) / dz[valid]
        ok = t_cand > 0
        indices = np.flatnonzero(valid)[ok]
        t[indices] = t_cand[ok]
        return t


def _create_linear_flight_views(xs: list[float]) -> dict[str, View]:
    """Create nadir drone views looking down at Z=5.0 from Z=0.0 along the X axis."""
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=64.0, cy=64.0, w=128, h=128)
    views: dict[str, View] = {}
    for i, x in enumerate(xs):
        r, t = look_at(
            center=np.array([x, 0.0, 0.0], dtype=np.float64),
            target=np.array([x, 0.0, 5.0], dtype=np.float64),
            up=np.array([0.0, -1.0, 0.0], dtype=np.float64),
        )
        name = f"drone_{i:03d}.png"
        views[name] = View(name=name, R=r, t=t, intrinsics=intr, image_id=i + 1)
    return views


# ---------------------------------------------------------------------------
# 1. Full Pipeline on Synthetic Drone Survey
# ---------------------------------------------------------------------------


def test_spatial_split_synthetic_survey(tmp_path: Path) -> None:
    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=6, image_size=128)

    split_path = survey_dir / "spatial_split.json"
    config = SpatialSplitConfig(
        images_dir=res["images"],
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
        annotations_dir=res["annotations"],
        output_path=split_path,
        train_ratio=0.70,
        val_ratio=0.15,
        test_ratio=0.15,
        buffer_m=2.0,
    )

    manifest = compute_spatial_split(config)

    # 1. Verification of disjoint partitions covering all raw images
    all_raw_images = [p.name for p in list_images(res["images"])]
    assert len(all_raw_images) == 6
    train_set = set(manifest.train_images)
    val_set = set(manifest.val_images)
    test_set = set(manifest.test_images)

    assert len(train_set) > 0
    assert len(val_set) > 0
    assert len(test_set) > 0
    assert train_set.isdisjoint(val_set)
    assert train_set.isdisjoint(test_set)
    assert val_set.isdisjoint(test_set)
    assert (train_set | val_set | test_set | set(manifest.buffer_excluded_images)) == set(
        all_raw_images
    )
    assert manifest.active_images() == (train_set | val_set | test_set)

    # 2. Footprint checks
    assert len(manifest.view_footprints) == 6
    for vf in manifest.view_footprints:
        assert vf.num_ray_hits > 0
        assert len(vf.centroid_world) == 3
        assert vf.bounds_xy[0] <= vf.bounds_xy[2]
        assert vf.bounds_xy[1] <= vf.bounds_xy[3]
        assert vf.split in ("train", "val", "test", "buffer")

    # 3. Object footprints & 0 cross-split leakage
    assert manifest.leaked_objects_count == 0
    assert len(manifest.object_footprints) >= 1
    roof_obj = manifest.object_footprints[0]
    assert roof_obj.label == "roof"
    assert len(roof_obj.centroid_world) == 3
    assert roof_obj.radius_m > 0

    # 4. JSON file written and loadable, map and geojson generated
    assert split_path.is_file()
    assert manifest.map_path is not None and manifest.map_path.is_file()
    assert manifest.geojson_path is not None and manifest.geojson_path.is_file()
    loaded = load_spatial_split(split_path)
    assert loaded.train_images == manifest.train_images
    assert loaded.val_images == manifest.val_images
    assert loaded.test_images == manifest.test_images
    assert loaded.buffer_excluded_images == manifest.buffer_excluded_images
    assert loaded.buffer_m == manifest.buffer_m
    assert loaded.leaked_objects_count == 0
    assert loaded.map_path == manifest.map_path
    assert loaded.geojson_path == manifest.geojson_path
    assert len(loaded.view_footprints) == len(manifest.view_footprints)
    assert len(loaded.object_footprints) == len(manifest.object_footprints)


def test_spatial_split_manifest_roundtrip_json(tmp_path: Path) -> None:
    vf = ViewFootprint3D(
        image_name="test_01.jpg",
        centroid_world=(10.0, 20.0, 5.0),
        bounds_xy=(5.0, 15.0, 15.0, 25.0),
        axis_coord=12.5,
        split="train",
        num_ray_hits=25,
    )
    of = ObjectFootprint3D(
        object_id="link_abc",
        label="building",
        centroid_world=(10.5, 20.5, 5.0),
        radius_m=3.2,
        split="train",
        views=("test_01.jpg", "test_02.jpg"),
    )
    manifest = SpatialSplitManifest(
        train_images=("test_01.jpg",),
        val_images=("test_02.jpg",),
        test_images=(),
        view_footprints=(vf,),
        object_footprints=(of,),
        excluded_shape_indices={"test_02.jpg": (0, 1)},
        buffer_m=2.5,
        leaked_objects_count=0,
        output_path=tmp_path / "out.json",
        leaked_3d_objects_before_filter=1,
        spatial_axis_vector=(0.6, 0.8),
        buffer_excluded_images=("test_03.jpg",),
        map_path=tmp_path / "out_map.png",
        geojson_path=tmp_path / "out_qgis.geojson",
        crs_wkt="EPSG:32632",
        u_boundaries=(12.0, 18.0),
    )

    data = manifest.to_json()
    reconstructed = SpatialSplitManifest.from_json(data, path=tmp_path / "out.json")

    assert reconstructed.train_images == ("test_01.jpg",)
    assert reconstructed.val_images == ("test_02.jpg",)
    assert reconstructed.test_images == ()
    assert reconstructed.buffer_excluded_images == ("test_03.jpg",)
    assert reconstructed.buffer_m == 2.5
    assert reconstructed.leaked_objects_count == 0
    assert reconstructed.leaked_3d_objects_before_filter == 1
    assert reconstructed.spatial_axis_vector == (0.6, 0.8)
    assert reconstructed.map_path == tmp_path / "out_map.png"
    assert reconstructed.geojson_path == tmp_path / "out_qgis.geojson"
    assert reconstructed.crs_wkt == "EPSG:32632"
    assert reconstructed.u_boundaries == (12.0, 18.0)
    assert reconstructed.excluded_shape_indices == {"test_02.jpg": (0, 1)}
    assert len(reconstructed.view_footprints) == 1
    assert reconstructed.view_footprints[0].centroid_world == (10.0, 20.0, 5.0)
    assert reconstructed.images_for_split("train") == {"test_01.jpg"}
    assert reconstructed.images_for_split("val") == {"test_02.jpg"}
    assert reconstructed.images_for_split("test") == set()
    assert reconstructed.active_images() == {"test_01.jpg", "test_02.jpg"}
    assert reconstructed.active_images("train") == {"test_01.jpg"}
    assert reconstructed.split_for_image("test_01.jpg") == "train"
    assert reconstructed.split_for_image("test_02.jpg") == "val"
    assert reconstructed.split_for_image("test_03.jpg") == "buffer"
    assert reconstructed.split_for_image("unknown.jpg") is None


# ---------------------------------------------------------------------------
# 2. Slicing Filtering: Disjoint Tile Sets with Zero Shared 3D Objects
# ---------------------------------------------------------------------------


def test_spatial_split_slicing_disjoint_and_leakage_free(tmp_path: Path) -> None:
    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=6, image_size=128)
    split_path = survey_dir / "spatial_split.json"
    config = SpatialSplitConfig(
        images_dir=res["images"],
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
        annotations_dir=res["annotations"],
        output_path=split_path,
        train_ratio=0.70,
        val_ratio=0.15,
        test_ratio=0.15,
    )
    manifest = compute_spatial_split(config)

    images = list_images(res["images"])

    # Slice train
    slices_train_dir = tmp_path / "slices_train"
    stats_train = slice_dataset(
        images=images,
        annotations_dir=res["annotations"],
        output_dir=slices_train_dir,
        config=SliceConfig(
            sizes=(128,),
            overlap=0.0,
            split_file=split_path,
            split_name="train",
        ),
    )
    assert stats_train.images == len(manifest.train_images)

    # Slice val
    slices_val_dir = tmp_path / "slices_val"
    stats_val = slice_dataset(
        images=images,
        annotations_dir=res["annotations"],
        output_dir=slices_val_dir,
        config=SliceConfig(
            sizes=(128,),
            overlap=0.0,
            split_file=split_path,
            split="val",
        ),
    )
    assert stats_val.images == len(manifest.val_images)

    # Verify tile sets are disjoint
    train_coco = json.loads((slices_train_dir / "128" / "coco.json").read_text(encoding="utf-8"))
    val_coco = json.loads((slices_val_dir / "128" / "coco.json").read_text(encoding="utf-8"))

    train_src_imgs = {img["source_image"] for img in train_coco["images"]}
    val_src_imgs = {img["source_image"] for img in val_coco["images"]}

    assert train_src_imgs.issubset(set(manifest.train_images))
    assert val_src_imgs.issubset(set(manifest.val_images))
    assert train_src_imgs.isdisjoint(val_src_imgs)


# ---------------------------------------------------------------------------
# 3. Cross-Split Multi-View Leakage Exclusion & Buffer Enforcement
# ---------------------------------------------------------------------------


def test_cross_split_multi_view_leakage_exclusion(tmp_path: Path) -> None:
    """Test that a 3D object observed by views in different splits has its cross-split

    shapes excluded from the sidecars, guaranteeing zero 3D leakage.
    """
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()
    annotations_dir = tmp_path / "annotations"
    annotations_dir.mkdir()

    # Create 4 views along X axis: 0, 5, 10, 15
    # With train_ratio=0.5, val_ratio=0.5:
    # drone_000 (x=0) and drone_001 (x=5) -> train
    # drone_002 (x=10) and drone_003 (x=15) -> val
    xs = [0.0, 5.0, 10.0, 15.0]
    views = _create_linear_flight_views(xs)

    for name in views:
        img_arr = np.full((128, 128, 3), 40, dtype=np.uint8)
        write_image(raw_images_dir / name, img_arr)

    # Seed an identical 3D object on drone_001 (train) and drone_002 (val)
    # Target 3D point at (7.5, 0.0, 5.0) which projects into both views
    shared_link = new_link_id()

    # drone_001 looking at (5, 0, 5), object at (7.5, 0, 5): projects to pixel
    uv_001, _ = views["drone_001.png"].project(np.array([[7.0, -0.5, 5.0], [8.0, 0.5, 5.0]]))
    poly_001 = PolygonShape(
        label="box",
        points=np.array([[uv_001[0, 0], uv_001[0, 1]], [uv_001[1, 0], uv_001[1, 1]]]),
        shape_type="rectangle",
        link_id=shared_link,
    )
    write_sidecar(
        annotations_dir / "drone_001.json",
        Sidecar(image_path="drone_001.png", image_width=128, image_height=128, polygons=[poly_001]),
    )

    # drone_002 looking at (10, 0, 5), object at (7.5, 0, 5): projects to pixel
    uv_002, _ = views["drone_002.png"].project(np.array([[7.0, -0.5, 5.0], [8.0, 0.5, 5.0]]))
    poly_002 = PolygonShape(
        label="box",
        points=np.array([[uv_002[0, 0], uv_002[0, 1]], [uv_002[1, 0], uv_002[1, 1]]]),
        shape_type="rectangle",
        link_id=shared_link,
    )
    write_sidecar(
        annotations_dir / "drone_002.json",
        Sidecar(image_path="drone_002.png", image_width=128, image_height=128, polygons=[poly_002]),
    )

    scene = MockPlanarScene(diagonal=40.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    split_path = tmp_path / "split.json"
    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "dummy_mesh.ply",
        colmap_dir=tmp_path / "dummy_colmap",
        annotations_dir=annotations_dir,
        output_path=split_path,
        train_ratio=0.50,
        val_ratio=0.50,
        test_ratio=0.0,
        buffer_m=1.0,
        engine=engine,
    )

    manifest = compute_spatial_split(config)

    # Verify that multi-view cross-split object was detected as leaked before filter
    assert manifest.leaked_3d_objects_before_filter >= 1
    # After filter, leakage is strictly 0
    assert manifest.leaked_objects_count == 0

    # One of the views must have shape 0 excluded!
    # Because the object was assigned to one split, the observation in the other split view is masked out.
    excluded_views = set(manifest.excluded_shape_indices.keys())
    assert ("drone_001.png" in excluded_views) or ("drone_002.png" in excluded_views)
    if "drone_001.png" in excluded_views:
        assert 0 in manifest.excluded_shape_indices["drone_001.png"]
    if "drone_002.png" in excluded_views:
        assert 0 in manifest.excluded_shape_indices["drone_002.png"]

    # Verify that propagate_dataset skips propagating shapes listed in excluded_shape_indices
    engine.config.split_file = split_path
    prop_summary = propagate_dataset(
        engine=engine,
        images_dir=raw_images_dir,
        annotations_dir=annotations_dir,
    )
    # The shape with index in excluded_shape_indices was skipped from propagation sources
    assert prop_summary["source_polygons"] <= 1


def test_spatial_split_buffer_zone_exclusion(tmp_path: Path) -> None:
    """Test that a 3D object in train whose 3D centroid lies within buffer_m of a val

    object has its shapes excluded from train sidecars.
    """
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()
    annotations_dir = tmp_path / "annotations"
    annotations_dir.mkdir()

    # Views at X = 0, 5, 10, 15
    xs = [0.0, 5.0, 10.0, 15.0]
    views = _create_linear_flight_views(xs)
    for name in views:
        write_image(raw_images_dir / name, np.full((128, 128, 3), 50, dtype=np.uint8))

    # Object 1 on drone_001 (train view, center at X=5.0) -> object at X=7.0 (u = -0.5, train)
    uv_1, _ = views["drone_001.png"].project(np.array([[6.8, -0.2, 5.0], [7.2, 0.2, 5.0]]))
    poly_1 = PolygonShape(
        label="car",
        points=np.array([[uv_1[0, 0], uv_1[0, 1]], [uv_1[1, 0], uv_1[1, 1]]]),
        shape_type="rectangle",
    )
    write_sidecar(
        annotations_dir / "drone_001.json",
        Sidecar(image_path="drone_001.png", image_width=128, image_height=128, polygons=[poly_1]),
    )

    # Object 2 on drone_002 (val view, center at X=10.0) -> object at X=8.0 (u = +0.5, val)
    # The two objects are at X=7.0 and X=8.0 -> 3D distance is 1.0 m!
    uv_2, _ = views["drone_002.png"].project(np.array([[7.8, -0.2, 5.0], [8.2, 0.2, 5.0]]))
    poly_2 = PolygonShape(
        label="car",
        points=np.array([[uv_2[0, 0], uv_2[0, 1]], [uv_2[1, 0], uv_2[1, 1]]]),
        shape_type="rectangle",
    )
    write_sidecar(
        annotations_dir / "drone_002.json",
        Sidecar(image_path="drone_002.png", image_width=128, image_height=128, polygons=[poly_2]),
    )

    scene = MockPlanarScene(diagonal=40.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    # Set buffer_m = 2.0 m (larger than 1.5 m distance between the two objects)
    split_path = tmp_path / "split.json"
    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "colmap",
        annotations_dir=annotations_dir,
        output_path=split_path,
        train_ratio=0.50,
        val_ratio=0.50,
        test_ratio=0.0,
        buffer_m=2.0,
        object_cluster_eps_m=1.0,  # 1.0 < 1.5, so they remain separate objects
        engine=engine,
    )
    manifest = compute_spatial_split(config)

    assert manifest.leaked_objects_count == 0
    # Because distance 1.5 <= buffer_m (2.0), the object in train must be excluded to protect val
    assert "drone_001.png" in manifest.excluded_shape_indices
    assert 0 in manifest.excluded_shape_indices["drone_001.png"]


# ---------------------------------------------------------------------------
# 4. Active-Learning Loop Split-Aware Integration
# ---------------------------------------------------------------------------


def test_active_learning_split_filtering(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()
    slices_dir = tmp_path / "slices"
    slices_dir.mkdir()

    # 4 images
    for i in range(4):
        name = f"drone_{i:03d}.jpg"
        write_image(raw_images_dir / name, np.full((128, 128, 3), 60, dtype=np.uint8))
        # Create tile slices
        tile_name = f"drone_{i:03d}_s128_x0_y0.png"
        write_image(slices_dir / tile_name, np.full((128, 128, 3), 60, dtype=np.uint8))
        sc_tile = Sidecar(
            image_path=tile_name,
            image_width=128,
            image_height=128,
            polygons=[
                PolygonShape(
                    label="building", points=np.array([[10, 10], [50, 50]], dtype=np.float64)
                )
            ],
        )
        write_sidecar(slices_dir / f"drone_{i:03d}_s128_x0_y0.json", sc_tile)

    # Mock manifest: train=(drone_000.jpg, drone_001.jpg), val=(drone_002.jpg,), test=(drone_003.jpg,)
    manifest = SpatialSplitManifest(
        train_images=("drone_000.jpg", "drone_001.jpg"),
        val_images=("drone_002.jpg",),
        test_images=("drone_003.jpg",),
        view_footprints=(),
        object_footprints=(),
        excluded_shape_indices={},
        buffer_m=2.0,
        leaked_objects_count=0,
        output_path=tmp_path / "split.json",
    )
    split_file = tmp_path / "split.json"
    split_file.write_text(json.dumps(manifest.to_json(), indent=2), encoding="utf-8")

    # 1. train_supervised_model with split_file and split="train"
    train_summary = train_supervised_model(
        SupervisedConfig(
            slices_dir=slices_dir,
            output_dir=tmp_path / "model",
            epochs=2,
            image_size=128,
            split_file=split_file,
            split="train",
        )
    )
    # Only 2 tiles match train images (drone_000 and drone_001)
    assert train_summary.num_tiles == 2

    # 2. prelabel_raw_images with split_file and split="val"
    prelabel_summary = prelabel_raw_images(
        PrelabelConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            split_file=split_file,
            split="val",
        )
    )
    # Only 1 image is in val (drone_002)
    assert prelabel_summary.processed_images == 1

    # 3. audit_dataset_labels with split_file and split="test"
    audit_summary = audit_dataset_labels(
        AuditConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            split_file=split_file,
            split="test",
        )
    )
    # Only 1 image is in test (drone_003)
    assert audit_summary.audited_images == 1


# ---------------------------------------------------------------------------
# 5. Orthophoto Rejection Guard & Edge Cases
# ---------------------------------------------------------------------------


def test_spatial_split_orthophoto_rejection(tmp_path: Path) -> None:
    ortho_dir = tmp_path / "orthos"
    ortho_dir.mkdir()
    write_image(ortho_dir / "orthophoto_dsm.tif", np.zeros((64, 64, 3), dtype=np.uint8))

    config = SpatialSplitConfig(
        images_dir=ortho_dir,
        mesh_path=tmp_path / "dummy.ply",
        colmap_dir=tmp_path / "dummy_sparse",
    )
    with pytest.raises(ValueError, match="Orthophotos and DSMs are prohibited"):
        compute_spatial_split(config)


def test_spatial_split_two_view_edge_case(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()

    xs = [0.0, 10.0]
    views = _create_linear_flight_views(xs)
    for name in views:
        write_image(raw_images_dir / name, np.full((128, 128, 3), 70, dtype=np.uint8))

    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "colmap",
        output_path=tmp_path / "split_2v.json",
        train_ratio=0.70,
        val_ratio=0.15,
        test_ratio=0.15,
        engine=engine,
    )
    manifest = compute_spatial_split(config)
    # For N=2 views: guaranteed 1 in train, 1 in val, 0 in test
    assert len(manifest.train_images) == 1
    assert len(manifest.val_images) == 1
    assert len(manifest.test_images) == 0
    assert manifest.train_images[0] != manifest.val_images[0]


def test_load_spatial_split_nonexistent(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="not found"):
        load_spatial_split(tmp_path / "non_existent.json")


def test_buffer_excluded_images_sorting_at_boundary(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()

    # 8 views along X axis
    xs = [0.0, 3.0, 5.5, 6.5, 9.5, 10.5, 13.0, 16.0]
    views = _create_linear_flight_views(xs)
    for name in views:
        write_image(raw_images_dir / name, np.full((128, 128, 3), 70, dtype=np.uint8))

    scene = MockPlanarScene(diagonal=40.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    split_path = tmp_path / "split_buf.json"
    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "colmap",
        output_path=split_path,
        train_ratio=0.50,
        val_ratio=0.50,
        test_ratio=0.0,
        buffer_m=2.0,
        engine=engine,
    )
    manifest = compute_spatial_split(config)

    # Initial partition had 4 in train (0, 3, 5.5, 6.5) and 4 in val (9.5, 10.5, 13, 16).
    # Boundary is u = 0.5 * (6.5 + 9.5) = 8.0.
    # Distances to boundary:
    # drone_003 (x=6.5): |6.5 - 8.0| = 1.5 <= 2.0 (train)
    # drone_004 (x=9.5): |9.5 - 8.0| = 1.5 <= 2.0 (val)
    # Both are within buffer_m and train/val both retain >= 1 view!
    assert "drone_003.png" in manifest.buffer_excluded_images
    assert "drone_004.png" in manifest.buffer_excluded_images
    assert manifest.split_for_image("drone_003.png") == "buffer"
    assert manifest.split_for_image("drone_004.png") == "buffer"
    assert manifest.split_for_image("drone_000.png") == "train"
    assert manifest.split_for_image("drone_007.png") == "val"

    # Active images should not contain buffer-excluded views
    assert "drone_003.png" not in manifest.active_images()
    assert "drone_004.png" not in manifest.active_images()
    assert len(manifest.active_images("train")) == 3
    assert len(manifest.active_images("val")) == 3
    assert len(manifest.train_images) == 3
    assert len(manifest.val_images) == 3
    assert len(manifest.buffer_excluded_images) == 2


def test_spatial_split_qgis_geojson_and_visual_map(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()
    annotations_dir = tmp_path / "annotations"
    annotations_dir.mkdir()

    xs = [0.0, 5.0, 10.0, 15.0]
    views = _create_linear_flight_views(xs)
    for name in views:
        write_image(raw_images_dir / name, np.full((128, 128, 3), 80, dtype=np.uint8))

    # Add a 3D object annotation
    uv_0, _ = views["drone_000.png"].project(np.array([[0.0, 0.0, 5.0]]))
    poly = PolygonShape(
        label="solar_panel",
        points=np.array([[uv_0[0, 0] - 5, uv_0[0, 1] - 5], [uv_0[0, 0] + 5, uv_0[0, 1] + 5]]),
        shape_type="rectangle",
    )
    write_sidecar(
        annotations_dir / "drone_000.json",
        Sidecar(image_path="drone_000.png", image_width=128, image_height=128, polygons=[poly]),
    )

    # Create a synthetic georeferenced orthophoto
    ortho_path = tmp_path / "ortho.tif"
    grid = GeoGrid(x0=-5.0, y0=25.0, res=0.25, width=100, height=100, epsg=32632)
    writer = GeoTiffWriter(ortho_path, grid, bands=3, dtype="uint8")
    tile_rgb = np.full((100, 100, 3), 120, dtype=np.uint8)
    writer.write_block(0, 0, tile_rgb)
    writer.finalize(cog=False)

    scene = MockPlanarScene(diagonal=30.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    split_path = tmp_path / "spatial_split.json"
    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "colmap",
        annotations_dir=annotations_dir,
        output_path=split_path,
        ortho_path=ortho_path,
        train_ratio=0.50,
        val_ratio=0.50,
        test_ratio=0.0,
        buffer_m=1.0,
        engine=engine,
    )
    manifest = compute_spatial_split(config)

    # 1. Map file validation
    assert manifest.map_path is not None
    assert manifest.map_path.is_file()
    assert manifest.map_path.stat().st_size > 1000

    # 2. GeoJSON validation
    assert manifest.geojson_path is not None
    assert manifest.geojson_path.is_file()
    geo_data = json.loads(manifest.geojson_path.read_text(encoding="utf-8"))
    assert geo_data["type"] == "FeatureCollection"
    assert "crs" in geo_data
    assert "32632" in str(geo_data["crs"])

    features = geo_data["features"]
    assert len(features) > 0

    split_zones = [f for f in features if f["properties"].get("feature_type") == "split_zone"]
    assert len(split_zones) >= 2
    for sz in split_zones:
        assert sz["properties"]["zone"] in ("train", "val", "test", "buffer")
        assert "fill_color" in sz["properties"]
        assert sz["geometry"]["type"] == "Polygon"
        coords = sz["geometry"]["coordinates"][0]
        assert len(coords) == 5  # 4 corners + closed point
        assert coords[0] == coords[-1]

    camera_footprints = [
        f for f in features if f["properties"].get("feature_type") == "camera_footprint"
    ]
    assert len(camera_footprints) == 4
    for cf in camera_footprints:
        assert cf["properties"]["split"] in ("train", "val", "test", "buffer")
        assert cf["geometry"]["type"] == "Polygon"
        assert len(cf["geometry"]["coordinates"][0]) == 5

    camera_centroids = [
        f for f in features if f["properties"].get("feature_type") == "camera_centroid"
    ]
    assert len(camera_centroids) == 4
    for cc in camera_centroids:
        assert cc["geometry"]["type"] == "Point"
        assert len(cc["geometry"]["coordinates"]) == 2

    object_3ds = [f for f in features if f["properties"].get("feature_type") == "object_3d"]
    assert len(object_3ds) == 1
    assert object_3ds[0]["properties"]["label"] == "solar_panel"
    assert object_3ds[0]["geometry"]["type"] == "Polygon"
    assert len(object_3ds[0]["geometry"]["coordinates"][0]) == 9  # octagon closed ring


def test_buffer_aware_split_aware_propagation(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "images"
    raw_images_dir.mkdir()
    annotations_dir = tmp_path / "annotations"
    annotations_dir.mkdir()

    xs = [0.0, 4.0, 6.0, 8.0, 10.0, 14.0]
    views = _create_linear_flight_views(xs)
    for name in views:
        write_image(raw_images_dir / name, np.full((128, 128, 3), 90, dtype=np.uint8))

    scene = MockPlanarScene(diagonal=30.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    split_path = tmp_path / "split.json"
    config = SpatialSplitConfig(
        images_dir=raw_images_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "colmap",
        output_path=split_path,
        train_ratio=0.50,
        val_ratio=0.50,
        test_ratio=0.0,
        buffer_m=2.5,
        engine=engine,
    )
    manifest = compute_spatial_split(config)
    assert set(manifest.train_images) == {"drone_000.png", "drone_001.png"}
    assert set(manifest.buffer_excluded_images) == {"drone_002.png", "drone_003.png"}
    assert set(manifest.val_images) == {"drone_004.png", "drone_005.png"}

    # Add a manual annotation on drone_000 (train view)
    # The object is near X=2.0, which projects into drone_000 and drone_001
    uv_0, _ = views["drone_000.png"].project(np.array([[1.8, -0.2, 5.0], [2.2, 0.2, 5.0]]))
    poly = PolygonShape(
        label="target_box",
        points=np.array([[uv_0[0, 0], uv_0[0, 1]], [uv_0[1, 0], uv_0[1, 1]]]),
        shape_type="rectangle",
    )
    write_sidecar(
        annotations_dir / "drone_000.json",
        Sidecar(image_path="drone_000.png", image_width=128, image_height=128, polygons=[poly]),
    )

    # Run buffer-aware and split-aware propagation with split="train"
    engine.config.split_file = split_path
    engine.config.split = "train"

    res = propagate_dataset(
        engine=engine,
        images_dir=raw_images_dir,
        annotations_dir=annotations_dir,
    )
    assert res["source_polygons"] >= 1

    # Verify:
    # 1. drone_001 (train view) received the propagated polygon
    sc_001_p = annotations_dir / "drone_001.json"
    assert sc_001_p.exists()
    sc_001 = load_sidecar(sc_001_p)
    assert len(sc_001.polygons) >= 1
    assert sc_001.polygons[0].propagated is True

    # 2. drone_002 and drone_003 (buffer views) must NEVER receive propagated annotations
    assert not (annotations_dir / "drone_002.json").exists()
    assert not (annotations_dir / "drone_003.json").exists()

    # 3. drone_004 and drone_005 (val views) must NEVER receive propagated annotations from train
    assert not (annotations_dir / "drone_004.json").exists()
    assert not (annotations_dir / "drone_005.json").exists()

    # Now add an annotation directly to a buffer view (drone_002) and verify it is skipped
    poly_buf = PolygonShape(
        label="buffer_box",
        points=np.array([[20.0, 20.0], [40.0, 40.0]]),
        shape_type="rectangle",
    )
    write_sidecar(
        annotations_dir / "drone_002.json",
        Sidecar(image_path="drone_002.png", image_width=128, image_height=128, polygons=[poly_buf]),
    )
    propagate_dataset(
        engine=engine,
        images_dir=raw_images_dir,
        annotations_dir=annotations_dir,
    )
    # The buffer view must be skipped as a source
    # And no annotations should have been propagated from it to val views
    sc_004_p = annotations_dir / "drone_004.json"
    assert not sc_004_p.exists()
