"""Unit tests for Labelme sidecars, mask contour extraction, and slice grid/clipping."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from raylabel._typed.labelme_gui import extract_polygon_shape
from raylabel._typed.raster import write_image
from raylabel._typed.shapes import encode_mask_png_b64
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
    resolve_annotations_dir,
    resolve_sidecar_path,
    resolve_view_key,
    ring_to_bbox_points,
    sidecar_path,
    write_sidecar,
)
from raylabel.export.grid import (
    SliceSpec,
    clip_polygons_to_slice,
    is_derived_geo_raster,
    list_raw_uav_images,
    validate_raw_uav_images,
)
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
        "flags": {},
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
    loaded = load_sidecar(json_path)

    assert loaded.image_path == "test_frame.jpg"
    assert loaded.image_width == 1920
    assert loaded.image_height == 1080
    assert loaded.flags.get("reviewed") is True
    assert len(loaded.other_shapes) == 1
    assert len(loaded.polygons) == 2
    assert not loaded.polygons[0].propagated
    assert loaded.polygons[1].propagated
    assert loaded.polygons[1].link_id == "link_abc123"


def test_mask_shape_roundtrip_and_contour_extraction(tmp_path: Path) -> None:
    """Labelme 'mask' shapes (e.g. Create AI-Mask) survive sidecar I/O and convert cleanly to polygons."""
    mask_u8 = np.zeros((30, 40), dtype=np.uint8)
    mask_u8[5:25, 8:32] = 255
    raw_mask: dict[str, Any] = {
        "label": "ai_roof",
        "points": [[100.0, 200.0], [140.0, 230.0]],
        "group_id": 7,
        "description": "sam mask",
        "shape_type": "mask",
        "flags": {},
        "mask": encode_mask_png_b64(mask_u8),
    }

    sc = Sidecar(
        image_path="frame.jpg",
        image_width=800,
        image_height=600,
        other_shapes=[raw_mask],
    )
    jp = tmp_path / "frame.json"
    write_sidecar(jp, sc)
    loaded = load_sidecar(jp)
    assert len(loaded.other_shapes) == 1
    assert loaded.other_shapes[0]["shape_type"] == "mask"

    extracted = loaded.extractable_polygons()
    assert len(extracted) == 1
    p = extracted[0]
    assert p.label == "ai_roof"
    assert p.shape_type == "polygon"
    assert p.group_id == 7
    assert np.min(p.points[:, 0]) >= 107.0
    assert np.max(p.points[:, 0]) <= 133.0
    assert np.min(p.points[:, 1]) >= 204.0
    assert np.max(p.points[:, 1]) <= 226.0


def test_merge_propagated_preserves_manual_and_accepted() -> None:
    sc = Sidecar(image_path="view.jpg", image_width=800, image_height=600)
    m1 = PolygonShape(
        label="m1",
        points=np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]], dtype=np.float64),
    )
    m2 = PolygonShape(
        label="m2",
        points=np.array([[20.0, 20.0], [30.0, 20.0], [30.0, 30.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": False},
    )
    p1 = PolygonShape(
        label="p1",
        points=np.array([[40.0, 40.0], [50.0, 40.0], [50.0, 50.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": True},
    )
    p2_acc = PolygonShape(
        label="p2_acc",
        points=np.array([[60.0, 60.0], [70.0, 60.0], [70.0, 70.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": True, "accepted": True},
    )
    sc.polygons = [m1, m2, p1, p2_acc]

    new_p1 = PolygonShape(
        label="p1_updated",
        points=np.array([[40.0, 40.0], [55.0, 40.0], [55.0, 55.0]], dtype=np.float64),
        link_id="link_a",
        flags={"propagated": True},
    )
    removed = merge_propagated(sc, "link_a", [new_p1])
    assert removed == 1
    assert [p.label for p in sc.polygons] == ["m1", "m2", "p2_acc", "p1_updated"]


def test_link_id_and_group_id() -> None:
    lid = new_link_id()
    assert len(lid) == 32
    int(lid, 16)
    assert group_id_for_link(lid) == group_id_for_link(lid)
    assert 0 <= group_id_for_link(lid) <= 0x7FFFFFFF


def test_load_or_create_sidecar(tmp_path: Path) -> None:
    img_path = tmp_path / "images" / "drone_01.jpg"
    img_path.parent.mkdir(parents=True)
    img_path.touch()

    json_path = sidecar_path(img_path)
    sc = load_or_create_sidecar(json_path, img_path, width=1024, height=768)
    assert sc.image_width == 1024
    assert sc.image_height == 768
    write_sidecar(json_path, sc)

    loaded = load_or_create_sidecar(json_path, img_path, width=1024, height=768)
    assert loaded.image_width == 1024


def test_clip_polygons_to_slice() -> None:
    spec = SliceSpec(x0=100, y0=100, read_w=200, read_h=200, out_w=200, out_h=200)
    poly_inside = PolygonShape(
        label="box1",
        points=np.array(
            [[150.0, 150.0], [250.0, 150.0], [250.0, 250.0], [150.0, 250.0]], dtype=np.float64
        ),
    )
    poly_cross = PolygonShape(
        label="box2",
        points=np.array(
            [[50.0, 150.0], [150.0, 150.0], [150.0, 250.0], [50.0, 250.0]], dtype=np.float64
        ),
    )
    poly_tiny = PolygonShape(
        label="tiny",
        points=np.array(
            [[99.0, 150.0], [102.0, 150.0], [102.0, 152.0], [99.0, 152.0]], dtype=np.float64
        ),
    )

    shapes, dropped = clip_polygons_to_slice(
        [poly_inside, poly_cross, poly_tiny],
        spec,
        min_area_fraction=0.01,
        min_area_px=16.0,
    )
    assert len(shapes) == 2
    assert dropped >= 1
    assert np.allclose(shapes[0].points.min(axis=0), [50.0, 50.0])
    assert np.allclose(shapes[0].points.max(axis=0), [150.0, 150.0])
    assert np.allclose(shapes[1].points.min(axis=0), [0.0, 50.0])
    assert np.allclose(shapes[1].points.max(axis=0), [50.0, 150.0])


def test_is_derived_geo_raster_and_guard(tmp_path: Path) -> None:
    assert is_derived_geo_raster(Path("ortho.tif"))
    assert is_derived_geo_raster(Path("orthophoto.tif"))
    assert is_derived_geo_raster(Path("dsm.tif"))
    assert not is_derived_geo_raster(Path("DJI_0001.JPG"))
    assert not is_derived_geo_raster(Path("demonstration.jpg"))

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    rgb = np.zeros((32, 32, 3), dtype=np.uint8)
    write_image(images_dir / "orthophoto.tif", rgb)
    write_image(images_dir / "dsm.tif", rgb)

    with pytest.raises(ValueError, match="raw UAV"):
        validate_raw_uav_images(images_dir)

    write_image(images_dir / "DJI_0001.jpg", rgb)
    assert list_raw_uav_images(images_dir) == [images_dir / "DJI_0001.jpg"]
    assert validate_raw_uav_images(images_dir) == [images_dir / "DJI_0001.jpg"]


def test_sidecar_rectangle_roundtrip(tmp_path: Path) -> None:
    json_path = tmp_path / "rect_frame.json"
    pts_bbox = np.array([[10.0, 20.0], [50.0, 80.0]], dtype=np.float64)
    rect_shape = PolygonShape(
        label="solar_panel",
        points=pts_bbox,
        group_id=5,
        flags={"manual": True},
        shape_type="rectangle",
    )
    expected_ring = np.array(
        [[10.0, 20.0], [50.0, 20.0], [50.0, 80.0], [10.0, 80.0]], dtype=np.float64
    )
    assert points_equal(rect_shape.ring_points(), expected_ring)
    assert points_equal(bbox_to_ring_points(pts_bbox), expected_ring)
    assert points_equal(ring_to_bbox_points(expected_ring), pts_bbox)

    as_seg = rect_shape.as_task_type("segmentation")
    assert as_seg.shape_type == "polygon"
    assert points_equal(as_seg.points, expected_ring)
    as_auto = rect_shape.as_task_type("auto")
    assert as_auto.shape_type == "rectangle"

    sc = Sidecar(image_path="rect.jpg", image_width=100, image_height=100, polygons=[rect_shape])
    write_sidecar(json_path, sc)
    loaded = load_sidecar(json_path)
    assert loaded.polygons[0].shape_type == "rectangle"
    assert points_equal(loaded.polygons[0].points, pts_bbox)


def test_canonical_sidecar_resolution_and_discovery(tmp_path: Path) -> None:
    """Single canonical sidecar directory resolution never duplicates sidecars."""
    views = {"drone_001.jpg": None, "drone_002.png": None}
    assert resolve_view_key(views, tmp_path / "drone_001.json") == "drone_001.jpg"
    assert resolve_view_key(views, tmp_path / "drone_002_s512_x0_y0.json") == "drone_002.png"
    assert resolve_view_key(views, tmp_path / "unknown_frame.json") is None

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    assert resolve_annotations_dir(images_dir) == images_dir
    assert (
        resolve_sidecar_path("drone_001.jpg", images_dir=images_dir)
        == images_dir / "drone_001.json"
    )

    ann_dir = tmp_path / "annotations"
    ann_dir.mkdir()
    # Once sibling annotations/ directory exists, it becomes canonical
    assert resolve_annotations_dir(images_dir) == ann_dir
    assert (
        resolve_sidecar_path("drone_001.jpg", images_dir=images_dir) == ann_dir / "drone_001.json"
    )

    (ann_dir / "frame_a.json").write_text("{}", encoding="utf-8")
    (ann_dir / "coco.json").write_text("{}", encoding="utf-8")
    (ann_dir / "instances_train.json").write_text("{}", encoding="utf-8")
    (ann_dir / "export_summary.json").write_text("{}", encoding="utf-8")
    discovered_names = [p.name for p in discover_sidecar_paths(images_dir)]
    assert discovered_names == ["frame_a.json"]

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
    assert shape.link_id == "link_123"


def test_sidecar_clear_and_remove_linked() -> None:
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
    assert clear_propagated_shapes(sidecar, only_unedited=True) == 1
    assert len(sidecar.polygons) == 2
    assert clear_propagated_shapes(sidecar, only_unedited=False) == 1
    assert sidecar.polygons == [manual]

    sidecar.polygons = [manual, prop_unedited, prop_edited]
    assert remove_linked_shapes(sidecar, "link_1") == 1
    assert "link_1" not in [p.link_id for p in sidecar.polygons]
