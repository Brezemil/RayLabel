"""Unit and integration tests for slice-direct 3D spatial splitting and multi-format export."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from raylabel._typed.raster import RasterReader, write_image
from raylabel._typed.shapes import intersection_over_min_area
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import PolygonShape, load_sidecar, write_sidecar
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.export import (
    ExportConfig,
    compute_slice_grid,
    compute_slice_spatial_split,
    export_dataset,
)
from raylabel.export.exporter import extract_padded_tile
from raylabel.export.grid import SliceSpec
from raylabel.types import Float64Array, Points3D
from tests.synthetic_odm import generate_synthetic_drone_dataset


def test_compute_slice_grid_shiftback_pad_and_full_frame(tmp_path: Path) -> None:
    """Verify shiftback, pad (uniform stride + black borders), and full-frame modes."""
    # 1. shiftback on 500x300 with size=256, overlap=0.2 (stride=205)
    sb = compute_slice_grid(500, 300, slice_size=256, overlap=0.2, boundary_mode="shiftback")
    assert all(s.out_w == 256 and s.out_h == 256 and not s.is_padded for s in sb)
    assert any(s.x0 == 500 - 256 for s in sb)
    assert any(s.y0 == 300 - 256 for s in sb)

    # 2. pad on 500x300 with size=256, overlap=0.2 (stride=205): xs=[0, 205, 410], ys=[0, 205]
    pad_specs = compute_slice_grid(500, 300, slice_size=256, overlap=0.2, boundary_mode="pad")
    assert len(pad_specs) == 6
    assert all(s.out_w == 256 and s.out_h == 256 for s in pad_specs)
    edge_spec = next(s for s in pad_specs if s.x0 == 410 and s.y0 == 205)
    assert edge_spec.read_w == 90
    assert edge_spec.read_h == 95
    assert edge_spec.is_padded

    # Verify pixel extraction zero-pads right/bottom remainder with black (0, 0, 0)
    src = np.full((300, 500, 3), 210, dtype=np.uint8)
    img_p = tmp_path / "src.png"
    write_image(img_p, src)
    with RasterReader(img_p) as rr:
        tile = extract_padded_tile(rr, edge_spec, jpeg_quality=None, skip_empty_alpha=True)
    assert tile is not None
    assert tile.shape == (256, 256, 3)
    assert int(tile[0, 0, 0]) == 210
    assert int(tile[94, 89, 0]) == 210
    assert int(tile[95, 0, 0]) == 0
    assert int(tile[0, 90, 0]) == 0

    # 3. full-frame mode (slice_size=None)
    ff = compute_slice_grid(500, 300, slice_size=None, overlap=0.2)
    assert ff == [SliceSpec(x0=0, y0=0, read_w=500, read_h=300, out_w=500, out_h=300)]


def test_iomin_containment_and_cross_split_overlap_pruning(tmp_path: Path) -> None:
    """IoMin catches small-inside-large containment and diverts conflicting slices to buffer."""
    small = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0]], dtype=np.float64)
    large = np.array([[-5.0, -5.0], [10.0, -5.0], [10.0, 10.0], [-5.0, 10.0]], dtype=np.float64)
    # IoMin is 1.0 even though regular IoU is tiny (4 / 225 = 0.017)!
    assert intersection_over_min_area(small, large) == pytest.approx(1.0, abs=1e-6)

    class FlatGroundScene:
        @property
        def diagonal(self) -> float:
            return 100.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = np.full(len(origins), np.inf, dtype=np.float64)
            dz = directions[:, 2]
            ok = np.abs(dz) > 1e-6
            t_cand = (0.0 - origins[ok, 2]) / dz[ok]
            pos = t_cand > 0.0
            t[np.flatnonzero(ok)[pos]] = t_cand[pos]
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    views: dict[str, View] = {}
    xs = [0.0, 10.0, 20.0, 30.0]
    for i, x in enumerate(xs):
        r, tv = look_at(
            center=np.array([x, 0.0, 10.0], dtype=np.float64),
            target=np.array([x, 0.0, 0.0], dtype=np.float64),
            up=np.array([0.0, -1.0, 0.0], dtype=np.float64),
        )
        views[f"v{i}.png"] = View(name=f"v{i}.png", R=r, t=tv, intrinsics=intr)
        write_image(tmp_path / f"v{i}.png", np.full((100, 100, 3), 100, dtype=np.uint8))

    # Add an extra oblique wide view looking from x=28 over the train/val boundary around x=15..25
    r_w, t_w = look_at(
        center=np.array([28.0, 0.0, 45.0], dtype=np.float64),
        target=np.array([14.0, 0.0, 0.0], dtype=np.float64),
        up=np.array([0.0, -1.0, 0.0], dtype=np.float64),
    )
    views["wide.png"] = View(name="wide.png", R=r_w, t=t_w, intrinsics=intr)
    write_image(tmp_path / "wide.png", np.full((100, 100, 3), 100, dtype=np.uint8))

    engine = RaycastingEngine(scene=FlatGroundScene(), views=views)
    full_spec = SliceSpec(0, 0, 100, 100, 100, 100)
    res = compute_slice_spatial_split(
        engine=engine,
        slice_inputs=[(tmp_path / k, v, full_spec, [], ".png") for k, v in views.items()],
        train_ratio=0.5,
        val_ratio=0.5,
        test_ratio=0.0,
        buffer_m=0.0,
        max_footprint_overlap=0.0,
    )
    assert res.cross_split_overlap_violations == 0
    assert any(sf.split == "buffer" for sf in res.slices)


def test_sky_off_mesh_slice_diverted_to_buffer(tmp_path: Path) -> None:
    """Horizon/sky slices with <3 mesh hits are placed in buffer with reason='no_mesh_hit'."""

    class GroundOnlyXPosScene:
        @property
        def diagonal(self) -> float:
            return 50.0

        def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
            t = np.full(len(origins), np.inf, dtype=np.float64)
            dz = directions[:, 2]
            # Only hit Z=0 plane when x_hit >= -5.0 (miss everything for steep upward/sky look)
            for i in range(len(origins)):
                if abs(dz[i]) > 1e-6:
                    tc = -origins[i, 2] / dz[i]
                    if tc > 0.0 and origins[i, 0] + tc * directions[i, 0] >= -5.0:
                        t[i] = tc
            return t

    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    views: dict[str, View] = {}
    for i, x in enumerate((0.0, 10.0, 20.0)):
        r, tv = look_at(
            center=np.array([x, 0.0, 10.0], dtype=np.float64),
            target=np.array([x, 0.0, 0.0], dtype=np.float64),
            up=np.array([0.0, -1.0, 0.0], dtype=np.float64),
        )
        views[f"nadir_{i}.png"] = View(name=f"nadir_{i}.png", R=r, t=tv, intrinsics=intr)
        write_image(tmp_path / f"nadir_{i}.png", np.full((100, 100, 3), 100, dtype=np.uint8))

    # Upward-pointing sky view (hits 0 triangles)
    r_sky, t_sky = look_at(
        center=np.array([0.0, 0.0, 10.0], dtype=np.float64),
        target=np.array([0.0, 0.0, 30.0], dtype=np.float64),
        up=np.array([0.0, 1.0, 0.0], dtype=np.float64),
    )
    views["sky.png"] = View(name="sky.png", R=r_sky, t=t_sky, intrinsics=intr)
    write_image(tmp_path / "sky.png", np.full((100, 100, 3), 100, dtype=np.uint8))

    engine = RaycastingEngine(scene=GroundOnlyXPosScene(), views=views)
    full_spec = SliceSpec(0, 0, 100, 100, 100, 100)
    res = compute_slice_spatial_split(
        engine=engine,
        slice_inputs=[(tmp_path / k, v, full_spec, [], ".png") for k, v in views.items()],
        train_ratio=0.7,
        val_ratio=0.3,
        test_ratio=0.0,
        buffer_m=1.0,
    )
    sky_sf = next(s for s in res.slices if s.source_image == "sky.png")
    assert sky_sf.split == "buffer"
    assert sky_sf.exclusion_reason == "no_mesh_hit"
    assert sky_sf.geojson_split == "overlap"
    assert not sky_sf.has_ground_footprint


def test_export_verified_only_and_multi_format_pad_and_pca_origin(tmp_path: Path) -> None:
    """Full export integration test: verified-only vs unverified, pad mode, COCO/YOLO/Labelme, GeoJSON."""
    survey = tmp_path / "survey"
    paths = generate_synthetic_drone_dataset(survey, num_images=8, image_size=200)
    ann_dir = paths["annotations"]

    # Inject on img_000: 1 manual box + 1 accepted propagated box + 1 unaccepted propagated box
    sc0_p = ann_dir / "img_000.json"
    sc0 = load_sidecar(sc0_p)
    accepted_prop = PolygonShape(
        label="solar",
        points=np.array([[20.0, 20.0], [50.0, 20.0], [50.0, 50.0], [20.0, 50.0]], dtype=np.float64),
        flags={"propagated": True, "accepted": True},
        link_id="acc_1",
    )
    unaccepted_prop = PolygonShape(
        label="unconfirmed_thing",
        points=np.array(
            [[130.0, 130.0], [160.0, 130.0], [160.0, 160.0], [130.0, 160.0]], dtype=np.float64
        ),
        flags={"propagated": True},
        link_id="unconf_1",
    )
    sc0.polygons.extend([accepted_prop, unaccepted_prop])
    write_sidecar(sc0_p, sc0)

    # 1. Verified-only (default) + pad mode + format=all
    out_ver = tmp_path / "export_verified"
    summary_ver = export_dataset(
        ExportConfig(
            output_dir=out_ver,
            odm_dir=paths["odm_dir"],
            formats=("all",),
            task_type="segmentation",
            slice_size=128,
            overlap=0.2,
            boundary_mode="pad",
            verified_only=True,
        )
    )
    assert "unconfirmed_thing" not in summary_ver.categories
    assert "roof" in summary_ver.categories
    assert "solar" in summary_ver.categories
    assert summary_ver.cross_split_overlap_violations == 0
    assert summary_ver.leaked_objects_count == 0

    # Verify shared layout + pad exact 128x128 black border + COCO + YOLO + Labelme + GeoJSON
    assert (out_ver / "annotations" / "instances_train.json").is_file()
    assert (out_ver / "annotations" / "instances_buffer.json").is_file()
    assert (out_ver / "data.yaml").is_file()
    assert summary_ver.geojson_path.is_file()
    assert summary_ver.map_path.is_file()
    assert summary_ver.summary_path.is_file()

    # Check a right/bottom padded PNG has exact 128x128 dimensions and black right edge
    padded_tiles = [
        p
        for split_dir in ("train", "val", "test", "buffer")
        for p in (out_ver / "images" / split_dir).glob("*_x102_y102.png")
    ]
    assert len(padded_tiles) >= 1
    with Image.open(padded_tiles[0]) as im:
        assert im.size == (128, 128)
        arr = np.asarray(im)
        # x=98 (inside valid width 200-102=98 -> index 97 real, index >= 98 black zero)
        assert int(arr[120, 120, 0]) == 0

    # Check GeoJSON uses 'overlap' tag for buffer slices and valid split tags
    gj = json.loads(summary_ver.geojson_path.read_text(encoding="utf-8"))
    fp_features = [
        f for f in gj["features"] if f["properties"].get("feature_type") == "slice_footprint"
    ]
    assert len(fp_features) > 0
    assert all(f["properties"]["split"] in ("train", "val", "test", "overlap") for f in fp_features)

    # Check YOLO data.yaml + .txt label presence
    data_yaml = (out_ver / "data.yaml").read_text(encoding="utf-8")
    assert "nc: 2" in data_yaml
    yolo_txts = list((out_ver / "labels").rglob("*.txt"))
    assert len(yolo_txts) == sum(summary_ver.slices_by_split.values())

    # 2. Include unverified -> unconfirmed_thing IS included, and bbox mode emits 5-token YOLO rows
    out_unver = tmp_path / "export_unverified_bbox"
    summary_unver = export_dataset(
        ExportConfig(
            output_dir=out_unver,
            odm_dir=paths["odm_dir"],
            formats=("yolo", "coco"),
            task_type="bbox",
            slice_size=None,  # full-frame mode
            verified_only=False,
        )
    )
    assert "unconfirmed_thing" in summary_unver.categories
    assert (
        summary_unver.slices_by_split["train"]
        + summary_unver.slices_by_split["val"]
        + summary_unver.slices_by_split["test"]
        + summary_unver.slices_by_split["buffer"]
        == 8
    )
    # Full-frame YOLO bbox label must have exactly 5 whitespace tokens per line
    non_empty_txts = [
        p for p in (out_unver / "labels").rglob("*.txt") if p.read_text(encoding="utf-8").strip()
    ]
    assert len(non_empty_txts) >= 1
    for line in non_empty_txts[0].read_text(encoding="utf-8").strip().splitlines():
        assert len(line.split()) == 5

    # Unused variable guard check for axis_origin stored accurately
    assert len(summary_ver.split_result.axis_origin) == 2
    assert summary_ver.split_result.axis_origin[0] > 400000.0
