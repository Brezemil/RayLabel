"""Unit tests for Labelme sidecars and offline multi-scale slicing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from raylabel._typed.labelme_gui import extract_polygon_shape
from raylabel._typed.raster import write_image
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    bbox_to_ring_points,
    clear_propagated_shapes,
    discover_sidecar_paths,
    group_id_for_link,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    new_link_id,
    points_equal,
    remove_linked_shapes,
    resolve_sidecar_path,
    resolve_view_key,
    ring_to_bbox_points,
    sidecar_path,
    write_sidecar,
)
from raylabel.slicing import (
    SliceConfig,
    clip_polygons_to_tile,
    is_derived_geo_raster,
    list_images,
    slice_dataset,
)
from raylabel.training import find_tile_images
from raylabel.types import Points2D


def test_sidecar_roundtrip(tmp_path: Path) -> None:
    json_path = tmp_path / "test_frame.json"

    pts_manual: Points2D = np.array(
        [[10.0, 10.0], [50.0, 10.0], [50.0, 40.0], [10.0, 40.0]], dtype=np.float64
    )
    pts_prop: Points2D = np.array(
        [[100.0, 100.0], [150.0, 100.0], [150.0, 150.0], [100.0, 150.0]], dtype=np.float64
    )

    shape_manual = PolygonShape(
        label="solar_panel",
        points=pts_manual,
        group_id=1,
        description="manual roof panel",
        flags={"manual": True},
    )
    shape_prop = PolygonShape(
        label="inverter",
        points=pts_prop,
        group_id=42,
        description="propagated inverter",
        flags={"propagated": True},
        link_id="link_abc123",
        source_image="frame_0001.jpg",
    )

    other_shape: dict[str, Any] = {
        "label": "point_marker",
        "points": [[200.0, 200.0]],
        "shape_type": "point",
        "flags": dict[str, Any](),
    }

    sc = Sidecar(
        image_path="test_frame.jpg",
        image_width=1920,
        image_height=1080,
        polygons=[shape_manual, shape_prop],
        other_shapes=[other_shape],
        flags={"reviewed": True},
    )

    write_sidecar(json_path, sc)
    assert json_path.exists()

    loaded = load_sidecar(json_path)
    assert loaded.image_path == "test_frame.jpg"
    assert loaded.image_width == 1920
    assert loaded.image_height == 1080
    assert loaded.flags.get("reviewed") is True
    assert len(loaded.other_shapes) == 1
    assert loaded.other_shapes[0]["shape_type"] == "point"

    assert len(loaded.polygons) == 2

    # Check manual shape
    poly0 = loaded.polygons[0]
    assert poly0.label == "solar_panel"
    assert not poly0.propagated
    assert poly0.group_id == 1
    assert points_equal(poly0.points, pts_manual)

    # Check propagated shape
    poly1 = loaded.polygons[1]
    assert poly1.label == "inverter"
    assert poly1.propagated
    assert poly1.link_id == "link_abc123"
    assert poly1.source_image == "frame_0001.jpg"
    assert poly1.group_id == 42
    assert points_equal(poly1.points, pts_prop)


def test_merge_propagated() -> None:
    sc = Sidecar(image_path="view.jpg", image_width=800, image_height=600)

    # Manual shape with no link
    m1 = PolygonShape(
        label="m1",
        points=np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]], dtype=np.float64),
    )
    # Manual shape that shares link_id="link_a" (must NOT be removed)
    m2 = PolygonShape(
        label="m2",
        points=np.array([[20.0, 20.0], [30.0, 20.0], [30.0, 30.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": False},
    )
    # Propagated shape for "link_a"
    p1 = PolygonShape(
        label="p1",
        points=np.array([[40.0, 40.0], [50.0, 40.0], [50.0, 50.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": True},
    )
    # Propagated shape for "link_b"
    p2 = PolygonShape(
        label="p2",
        points=np.array([[60.0, 60.0], [70.0, 60.0], [70.0, 70.0]], dtype=np.float64),
        link_id="link_b",
        flags={"propagated": True},
    )
    sc.polygons = [m1, m2, p1, p2]

    new_p1 = PolygonShape(
        label="p1_updated",
        points=np.array([[40.0, 40.0], [55.0, 40.0], [55.0, 55.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": True},
    )

    removed = merge_propagated(sc, "link_a", [new_p1])
    assert removed == 1  # Only p1 removed, m2 kept!

    labels = [p.label for p in sc.polygons]
    assert labels == ["m1", "m2", "p2", "p1_updated"]


def test_link_id_and_group_id() -> None:
    lid = new_link_id()
    assert isinstance(lid, str)
    assert len(lid) == 32
    int(lid, 16)  # must be valid hex

    gid1 = group_id_for_link(lid)
    gid2 = group_id_for_link(lid)
    assert gid1 == gid2
    assert 0 <= gid1 <= 0x7FFFFFFF


def test_load_or_create_sidecar(tmp_path: Path) -> None:
    img_path = tmp_path / "images" / "drone_01.jpg"
    img_path.parent.mkdir(parents=True)
    img_path.touch()

    json_path = sidecar_path(img_path)
    # When file does not exist, create in-memory sidecar
    sc = load_or_create_sidecar(json_path, img_path, width=1024, height=768)
    assert sc.image_width == 1024
    assert sc.image_height == 768
    assert len(sc.polygons) == 0

    write_sidecar(json_path, sc)
    assert json_path.exists()

    # When file exists, loads from disk
    loaded = load_or_create_sidecar(json_path, img_path, width=1024, height=768)
    assert loaded.image_width == 1024
    assert loaded.image_height == 768


def test_clip_polygons_to_tile() -> None:
    # Tile covers [100, 100, 300, 300]
    tile = (100, 100, 300, 300)

    # Polygon 1: [150, 150] to [250, 250], area = 10,000, fully inside
    poly_inside = PolygonShape(
        label="box1",
        points=np.array(
            [[150.0, 150.0], [250.0, 150.0], [250.0, 250.0], [150.0, 250.0]],
            dtype=np.float64,
        ),
    )

    # Polygon 2: spans [50, 150] to [150, 250], crosses x=100 boundary.
    # Inside tile: [100, 150] to [150, 250], area = 5,000.
    poly_cross = PolygonShape(
        label="box2",
        points=np.array(
            [[50.0, 150.0], [150.0, 150.0], [150.0, 250.0], [50.0, 250.0]],
            dtype=np.float64,
        ),
    )

    # Polygon 3: tiny sliver crossing tile, clipped area < min_area_px
    poly_tiny = PolygonShape(
        label="tiny",
        points=np.array(
            [[99.0, 150.0], [102.0, 150.0], [102.0, 152.0], [99.0, 152.0]],
            dtype=np.float64,
        ),
    )

    shapes, dropped = clip_polygons_to_tile(
        [poly_inside, poly_cross, poly_tiny],
        tile,
        min_area_fraction=0.01,
        min_area_px=16.0,
    )

    assert len(shapes) == 2
    assert dropped >= 1

    # Verify tile-local coordinates (offset by [100, 100])
    # Box1 should be [50, 50] to [150, 150]
    assert np.allclose(shapes[0].points.min(axis=0), [50.0, 50.0])
    assert np.allclose(shapes[0].points.max(axis=0), [150.0, 150.0])

    # Box2 should be [0, 50] to [50, 150]
    assert np.allclose(shapes[1].points.min(axis=0), [0.0, 50.0])
    assert np.allclose(shapes[1].points.max(axis=0), [50.0, 150.0])


def test_slice_dataset_end_to_end(tmp_path: Path) -> None:
    images_dir = tmp_path / "images"
    images_dir.mkdir(parents=True)
    output_dir = tmp_path / "sliced"

    # Create synthetic 800 x 600 RGB image
    w, h = 800, 600
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[:, :, 0] = np.linspace(0, 255, w, dtype=np.uint8)[None, :]
    rgb[:, :, 1] = np.linspace(0, 255, h, dtype=np.uint8)[:, None]

    img_path = images_dir / "raw_uav_frame_01.png"
    write_image(img_path, rgb)
    assert img_path.exists()

    found_images = list_images(images_dir)
    assert found_images == [img_path]

    # Create a polygon crossing tile boundary
    # Tile size 512 with 800x600 image gives tiles at x=0..512 and x=288..800
    # Rectangle spanning x=200..600, y=100..300 crosses both tiles!
    poly_large = PolygonShape(
        label="roof",
        points=np.array(
            [[200.0, 100.0], [600.0, 100.0], [600.0, 300.0], [200.0, 300.0]],
            dtype=np.float64,
        ),
        group_id=10,
        flags={"propagated": True},
        link_id="link_roof_01",
    )

    # Polygon spanning x=511..535, y=50..52: area is 48 px^2.
    # In tile x=0..512, clipped area is 2 px^2 < min_area_px (16.0), so it is dropped.
    poly_sliver = PolygonShape(
        label="wire",
        points=np.array(
            [[511.0, 50.0], [535.0, 50.0], [535.0, 52.0], [511.0, 52.0]],
            dtype=np.float64,
        ),
        group_id=11,
    )

    sc = Sidecar(
        image_path=img_path.name,
        image_width=w,
        image_height=h,
        polygons=[poly_large, poly_sliver],
    )
    write_sidecar(images_dir / f"{img_path.stem}.json", sc)

    config = SliceConfig(
        sizes=(512,),
        overlap=0.2,
        min_area_fraction=0.01,
        min_area_px=16.0,
    )

    stats = slice_dataset(
        images=[img_path],
        annotations_dir=images_dir,
        output_dir=output_dir,
        config=config,
    )

    assert stats.images == 1
    assert stats.tiles[512] > 0
    assert stats.polygons[512] > 0
    assert stats.dropped_parts > 0  # sliver in first tile was dropped

    # Check tile directory layout
    tile_dir = output_dir / "512" / "images"
    assert tile_dir.exists()
    tile_images = list(tile_dir.glob("*.png"))
    assert len(tile_images) == stats.tiles[512]

    tile_jsons = list(tile_dir.glob("*.json"))
    assert len(tile_jsons) == stats.tiles[512]

    # Verify per-tile sidecar content
    sample_json = tile_jsons[0]
    loaded_tile_sc = load_sidecar(sample_json)
    assert loaded_tile_sc.image_width == 512
    assert loaded_tile_sc.image_height == 512
    for shape in loaded_tile_sc.polygons:
        # Check coordinates are tile-local
        pts = shape.points
        assert np.all(pts[:, 0] >= -1e-6)
        assert np.all(pts[:, 0] <= 512.0 + 1e-6)
        assert np.all(pts[:, 1] >= -1e-6)
        assert np.all(pts[:, 1] <= 512.0 + 1e-6)

    # Verify coco.json
    coco_path = output_dir / "512" / "coco.json"
    assert coco_path.exists()
    coco_data = json.loads(coco_path.read_text(encoding="utf-8"))

    assert "images" in coco_data
    assert "annotations" in coco_data
    assert "categories" in coco_data

    assert len(coco_data["images"]) == stats.tiles[512]
    assert len(coco_data["annotations"]) == stats.polygons[512]

    # Validate image entries
    for img_entry in coco_data["images"]:
        assert "id" in img_entry
        assert "file_name" in img_entry
        assert "width" in img_entry
        assert "height" in img_entry
        assert img_entry["source_image"] == img_path.name
        assert len(img_entry["tile"]) == 4

    # Validate annotation entries
    for ann in coco_data["annotations"]:
        assert "id" in ann
        assert "image_id" in ann
        assert "category_id" in ann
        assert "segmentation" in ann
        assert "bbox" in ann
        assert "area" in ann
        assert ann["area"] >= config.min_area_px

    # Validate categories
    cat_names = {cat["name"] for cat in coco_data["categories"]}
    assert "roof" in cat_names


def test_is_derived_geo_raster() -> None:
    # Derived stems
    assert is_derived_geo_raster(Path("ortho.tif"))
    assert is_derived_geo_raster(Path("orthophoto.tif"))
    assert is_derived_geo_raster(Path("orthomosaic.tif"))
    assert is_derived_geo_raster(Path("dsm.tif"))
    assert is_derived_geo_raster(Path("dem.tif"))
    assert is_derived_geo_raster(Path("dtm.tif"))
    assert is_derived_geo_raster(Path("site_ortho.tif"))
    assert is_derived_geo_raster(Path("highres_dsm.tif"))
    assert is_derived_geo_raster(Path("ortho_01.png"))
    assert is_derived_geo_raster(Path("dsm-level.tif"))

    # Raw UAV stems
    assert not is_derived_geo_raster(Path("DJI_0001.JPG"))
    assert not is_derived_geo_raster(Path("frame_001.png"))
    assert not is_derived_geo_raster(Path("camera_raw.tif"))
    assert not is_derived_geo_raster(Path("demonstration.jpg"))
    assert not is_derived_geo_raster(Path("academic_roof.tif"))


def test_list_images_derived_guard(tmp_path: Path) -> None:
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    rgb = np.zeros((32, 32, 3), dtype=np.uint8)

    write_image(images_dir / "DJI_0001.jpg", rgb)
    write_image(images_dir / "orthophoto.tif", rgb)
    write_image(images_dir / "dsm.tif", rgb)
    write_image(images_dir / "site_ortho.tif", rgb)

    # By default, derived rasters must be excluded!
    raw_images = list_images(images_dir)
    assert raw_images == [images_dir / "DJI_0001.jpg"]

    # When include_derived=True, all images are returned
    all_images = list_images(images_dir, include_derived=True)
    assert len(all_images) == 4


def test_slice_dataset_ortho_guard_raises(tmp_path: Path) -> None:
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    out_dir = tmp_path / "slices"
    rgb = np.zeros((64, 64, 3), dtype=np.uint8)

    ortho_path = images_dir / "orthophoto.tif"
    write_image(ortho_path, rgb)

    config = SliceConfig(sizes=(32,))

    # Default allow_orthophoto=False must raise ValueError
    with pytest.raises(
        ValueError, match="Model training and slicing must use raw UAV input imagery"
    ):
        slice_dataset(
            images=[ortho_path],
            annotations_dir=None,
            output_dir=out_dir,
            config=config,
        )

    # With allow_orthophoto=True, it succeeds
    stats = slice_dataset(
        images=[ortho_path],
        annotations_dir=None,
        output_dir=out_dir,
        config=config,
        allow_orthophoto=True,
    )
    assert stats.images == 1


def test_find_tile_images_derived_guard(tmp_path: Path) -> None:
    data_dir = tmp_path / "dataset"
    data_dir.mkdir()
    rgb = np.zeros((32, 32, 3), dtype=np.uint8)

    # 1. Path is directly an ortho raster
    ortho_file = data_dir / "ortho.tif"
    write_image(ortho_file, rgb)
    with pytest.raises(ValueError, match="never on orthophotos or DSMs"):
        find_tile_images(ortho_file)

    # 2. Directory contains ONLY derived rasters
    dsm_file = data_dir / "dsm.tif"
    write_image(dsm_file, rgb)
    with pytest.raises(ValueError, match="never on orthophotos or DSMs"):
        find_tile_images(data_dir)

    # 3. Directory contains both raw UAV tiles and ortho rasters
    raw_tile = data_dir / "raw_tile_001.png"
    write_image(raw_tile, rgb)
    discovered = find_tile_images(data_dir)
    assert discovered == [raw_tile]


def test_sidecar_rectangle_roundtrip(tmp_path: Path) -> None:
    json_path = tmp_path / "rect_frame.json"

    pts_bbox = np.array([[10.0, 20.0], [50.0, 80.0]], dtype=np.float64)
    rect_shape = PolygonShape(
        label="solar_panel",
        points=pts_bbox,
        group_id=5,
        description="roof panel bbox",
        flags={"manual": True},
        shape_type="rectangle",
    )

    # Check ring_points returns (4, 2)
    ring = rect_shape.ring_points()
    assert ring.shape == (4, 2)
    expected_ring = np.array(
        [[10.0, 20.0], [50.0, 20.0], [50.0, 80.0], [10.0, 80.0]], dtype=np.float64
    )
    assert points_equal(ring, expected_ring)

    # Check helpers
    assert points_equal(bbox_to_ring_points(pts_bbox), expected_ring)
    assert points_equal(ring_to_bbox_points(expected_ring), pts_bbox)

    # Check as_task_type
    as_seg = rect_shape.as_task_type("segmentation")
    assert as_seg.shape_type == "polygon"
    assert len(as_seg.points) == 4
    assert points_equal(as_seg.points, expected_ring)

    as_box = as_seg.as_task_type("bbox")
    assert as_box.shape_type == "rectangle"
    assert len(as_box.points) == 2
    assert points_equal(as_box.points, pts_bbox)

    # Write and reload sidecar
    sc = Sidecar(
        image_path="rect_frame.jpg",
        image_width=1000,
        image_height=800,
        polygons=[rect_shape],
    )
    write_sidecar(json_path, sc)

    loaded = load_sidecar(json_path)
    assert len(loaded.polygons) == 1
    poly = loaded.polygons[0]
    assert poly.shape_type == "rectangle"
    assert len(poly.points) == 2
    assert points_equal(poly.points, pts_bbox)

    # Test loading from Labelme 4-point rectangle dict
    four_pt_dict: dict[str, Any] = {
        "label": "inverter",
        "points": [[10.0, 20.0], [50.0, 20.0], [50.0, 80.0], [10.0, 80.0]],
        "shape_type": "rectangle",
        "flags": dict[str, Any](),
    }
    parsed = PolygonShape.from_json(four_pt_dict)
    assert parsed is not None
    assert parsed.shape_type == "rectangle"
    assert len(parsed.points) == 2
    assert points_equal(parsed.points, pts_bbox)


def test_slice_dataset_bbox_mode(tmp_path: Path) -> None:
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    out_dir = tmp_path / "slices"

    # Create synthetic raw UAV image (128x128)
    rgb = np.full((128, 128, 3), 50, dtype=np.uint8)
    img_path = images_dir / "drone_tile.jpg"
    write_image(img_path, rgb)

    # Sidecar with rectangle
    rect = PolygonShape(
        label="building",
        points=np.array([[20.0, 20.0], [60.0, 60.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    sc = Sidecar(
        image_path="drone_tile.jpg",
        image_width=128,
        image_height=128,
        polygons=[rect],
    )
    write_sidecar(images_dir / "drone_tile.json", sc)

    stats = slice_dataset(
        images=[img_path],
        annotations_dir=images_dir,
        output_dir=out_dir,
        config=SliceConfig(sizes=(64,), overlap=0.0, task_type="bbox"),
    )
    assert stats.images == 1

    # Check tile sidecar
    tile_json = out_dir / "64" / "images" / "drone_tile_s64_x0_y0.json"
    assert tile_json.exists()
    sc_tile = load_sidecar(tile_json)
    assert len(sc_tile.polygons) >= 1
    tile_poly = sc_tile.polygons[0]
    assert tile_poly.shape_type == "rectangle"
    assert len(tile_poly.points) == 2
    assert np.allclose(tile_poly.points, [[20.0, 20.0], [60.0, 60.0]])

    # Check coco.json
    coco_path = out_dir / "64" / "coco.json"
    assert coco_path.exists()
    coco_data = json.loads(coco_path.read_text(encoding="utf-8"))
    assert len(coco_data["annotations"]) >= 1
    anno = coco_data["annotations"][0]
    assert len(anno["segmentation"][0]) == 8
    assert anno["bbox"] == [20.0, 20.0, 40.0, 40.0]
    assert anno["area"] == pytest.approx(1600.0)


def test_sidecar_resolution_and_shape_extraction(tmp_path: Path) -> None:
    """Test resolve_view_key, resolve_sidecar_path, discover_sidecar_paths, and extract_polygon_shape."""
    # 1. resolve_view_key
    views = {"drone_001.jpg": None, "drone_002.png": None}
    assert resolve_view_key(views, tmp_path / "drone_001.json") == "drone_001.jpg"
    assert resolve_view_key(views, tmp_path / "drone_002_s512_x0_y0.json") == "drone_002.png"
    assert resolve_view_key(views, tmp_path / "unknown_frame.json") is None

    # 2. resolve_sidecar_path
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    ann_dir = tmp_path / "annotations"
    ann_dir.mkdir()
    p_ann = resolve_sidecar_path("drone_001.jpg", images_dir=images_dir, annotations_dir=ann_dir)
    assert p_ann == ann_dir / "drone_001.json"
    p_img = resolve_sidecar_path("drone_001.jpg", images_dir=images_dir, annotations_dir=None)
    assert p_img == images_dir / "drone_001.json"

    # 3. discover_sidecar_paths
    (images_dir / "frame_a.json").write_text("{}", encoding="utf-8")
    (images_dir / "frame_b.json").write_text("{}", encoding="utf-8")
    (images_dir / "coco.json").write_text("{}", encoding="utf-8")
    (images_dir / "spatial_split.json").write_text("{}", encoding="utf-8")
    discovered = discover_sidecar_paths(images_dir)
    discovered_names = [p.name for p in discovered]
    assert "frame_a.json" in discovered_names
    assert "frame_b.json" in discovered_names
    assert "coco.json" not in discovered_names
    assert "spatial_split.json" not in discovered_names

    # 4. extract_polygon_shape with rectangle
    class MockRectangleCanvasShape:
        def __init__(self) -> None:
            self.label = "solar_panel"
            self.shape_type = "rectangle"
            self.points = [[10.0, 20.0], [50.0, 80.0]]
            self.group_id = 42
            self.description = "panel box"
            self.flags = {"manual": True}
            self.other_data = {"raylabel": {"link_id": "link_123", "source_image": "img_01.jpg"}}

    shape = extract_polygon_shape(MockRectangleCanvasShape())
    assert shape is not None
    assert shape.shape_type == "rectangle"
    assert shape.label == "solar_panel"
    assert shape.group_id == 42
    assert shape.link_id == "link_123"
    assert shape.source_image == "img_01.jpg"
    assert shape.points.shape == (2, 2)
    assert shape.points[0, 0] == 10.0
    assert shape.points[1, 1] == 80.0


def test_sidecar_clear_and_remove_linked(tmp_path: Path) -> None:
    pts1: Points2D = np.array([[10.0, 10.0], [50.0, 10.0], [50.0, 40.0]], dtype=np.float64)
    pts2: Points2D = np.array([[60.0, 10.0], [90.0, 10.0], [90.0, 40.0]], dtype=np.float64)
    pts3: Points2D = np.array([[10.0, 50.0], [50.0, 50.0], [50.0, 80.0]], dtype=np.float64)

    manual = PolygonShape(label="panel", points=pts1, flags={"manual": True})
    prop_unedited = PolygonShape(
        label="panel", points=pts2, flags={"propagated": True}, link_id="link_1"
    )
    prop_edited = PolygonShape(
        label="panel",
        points=pts3,
        flags={"propagated": True, "edited": True},
        link_id="link_2",
    )

    sidecar = Sidecar(
        image_path="test.jpg",
        image_width=100,
        image_height=100,
        polygons=[manual, prop_unedited, prop_edited],
    )

    # 1. Clear only unedited
    removed = clear_propagated_shapes(sidecar, only_unedited=True)
    assert removed == 1
    assert len(sidecar.polygons) == 2
    assert sidecar.polygons[0].label == "panel"
    assert not sidecar.polygons[0].propagated
    assert sidecar.polygons[1].link_id == "link_2"
    assert sidecar.polygons[1].edited

    # 2. Clear all remaining propagated
    removed_all = clear_propagated_shapes(sidecar, only_unedited=False)
    assert removed_all == 1
    assert len(sidecar.polygons) == 1
    assert sidecar.polygons[0] == manual

    # 3. Remove linked shapes
    sidecar.polygons = [manual, prop_unedited, prop_edited]
    rem_linked = remove_linked_shapes(sidecar, "link_1")
    assert rem_linked == 1
    assert len(sidecar.polygons) == 2
    assert "link_1" not in [p.link_id for p in sidecar.polygons]
