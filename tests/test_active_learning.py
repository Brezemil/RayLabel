"""Tests for Active-Learning Loop, mask operations, pre-labeling, and dataset auditing."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
import torch

from raylabel._typed.masks import (
    extract_mask_polygons,
    mean_polygon_probability,
    polygon_iou,
    rasterize_polygons,
)
from raylabel._typed.raster import write_image
from raylabel._typed.ssl_backends import load_dinov3_backbone
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    load_sidecar,
    write_sidecar,
)
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.slicing.slicer import SliceConfig, slice_dataset
from raylabel.training.active_learning import (
    AuditConfig,
    PrelabelConfig,
    SupervisedConfig,
    SupervisedSegModel,
    audit_dataset_labels,
    is_raw_uav_path,
    load_seg_model,
    prelabel_raw_images,
    train_supervised_model,
    validate_raw_uav_images,
    validate_raw_uav_slices,
)
from raylabel.types import Float64Array, Points3D

# ---------------------------------------------------------------------------
# Mock 3D Planar Scene for Fast Multi-View Raycast Consensus Tests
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


def _create_mock_views() -> dict[str, View]:
    intr = PinholeIntrinsics(fx=100.0, fy=100.0, cx=64.0, cy=64.0, w=128, h=128)
    r1, t1 = look_at(
        center=np.array([0.0, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v1 = View(name="drone_v1.png", R=r1, t=t1, intrinsics=intr)

    r2, t2 = look_at(
        center=np.array([0.5, 0.0, 0.0]),
        target=np.array([0.0, 0.0, 5.0]),
        up=np.array([0.0, -1.0, 0.0]),
    )
    v2 = View(name="drone_v2.png", R=r2, t=t2, intrinsics=intr)
    return {"drone_v1.png": v1, "drone_v2.png": v2}


# ---------------------------------------------------------------------------
# 1. Mask Operations & Geometry Metric Unit Tests
# ---------------------------------------------------------------------------


def test_rasterize_polygons() -> None:
    # Empty polygons -> zeros
    empty_mask = rasterize_polygons([], width=50, height=50)
    assert empty_mask.shape == (50, 50)
    assert not np.any(empty_mask)

    # Square polygon from (10, 10) to (30, 30) with class_id 1
    poly_pts = np.array([[10.0, 10.0], [30.0, 10.0], [30.0, 30.0], [10.0, 30.0]], dtype=np.float64)
    mask = rasterize_polygons([(poly_pts, 1)], width=50, height=50)
    assert mask.shape == (50, 50)
    assert mask[20, 20] == 1
    assert mask[5, 5] == 0
    assert mask[45, 45] == 0

    # Overlapping polygon with class_id 2
    poly_pts2 = np.array([[25.0, 25.0], [40.0, 25.0], [40.0, 40.0], [25.0, 40.0]], dtype=np.float64)
    mask_multi = rasterize_polygons([(poly_pts, 1), (poly_pts2, 2)], width=50, height=50)
    assert mask_multi[20, 20] == 1
    assert mask_multi[30, 30] == 2  # class 2 overwrote class 1
    assert mask_multi[35, 35] == 2


def test_extract_mask_polygons() -> None:
    prob_map = np.full((100, 100), 0.1, dtype=np.float32)
    # Bright region (area 30x30 = 900 px)
    prob_map[20:50, 20:50] = 0.95
    # Small noise spot (area 2x2 = 4 px, below min_area_px 16.0)
    prob_map[80:82, 80:82] = 0.95

    polys = extract_mask_polygons(prob_map, threshold=0.5, min_area_px=16.0)
    assert len(polys) == 1
    pts, conf = polys[0]
    assert len(pts) >= 4
    assert conf >= 0.90


def test_mean_polygon_probability() -> None:
    prob_map = np.zeros((100, 100), dtype=np.float32)
    prob_map[10:60, 10:60] = 0.85

    square = np.array([[20.0, 20.0], [40.0, 20.0], [40.0, 40.0], [20.0, 40.0]], dtype=np.float64)
    prob_inside = mean_polygon_probability(prob_map, square)
    assert pytest.approx(prob_inside, abs=0.05) == 0.85

    bg_square = np.array([[70.0, 70.0], [90.0, 70.0], [90.0, 90.0], [70.0, 90.0]], dtype=np.float64)
    prob_outside = mean_polygon_probability(prob_map, bg_square)
    assert prob_outside == 0.0

    # Degenerate polygon
    assert mean_polygon_probability(prob_map, np.empty((0, 2), dtype=np.float64)) == 0.0


def test_polygon_iou() -> None:
    sq1 = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]], dtype=np.float64)
    sq2 = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]], dtype=np.float64)
    assert pytest.approx(polygon_iou(sq1, sq2)) == 1.0

    # 50% horizontal overlap
    sq3 = np.array([[5.0, 0.0], [15.0, 0.0], [15.0, 10.0], [5.0, 10.0]], dtype=np.float64)
    # Area sq1 = 100, Area sq3 = 100, Inter = 50, Union = 150 -> IoU = 50/150 = 1/3
    assert pytest.approx(polygon_iou(sq1, sq3)) == 1.0 / 3.0

    # Disjoint
    sq4 = np.array([[20.0, 0.0], [30.0, 0.0], [30.0, 10.0], [20.0, 10.0]], dtype=np.float64)
    assert polygon_iou(sq1, sq4) == 0.0

    # Degenerate
    assert polygon_iou(sq1, np.empty((0, 2), dtype=np.float64)) == 0.0


def test_raw_uav_guards(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    img_dir.mkdir()

    # Reject orthophotos and DSMs
    ortho_p = img_dir / "ortho_mosaic.png"
    dsm_p = img_dir / "dsm_elevation.tif"
    raw_p = img_dir / "DJI_0042.jpg"

    write_image(ortho_p, np.zeros((32, 32, 3), dtype=np.uint8))
    write_image(dsm_p, np.zeros((32, 32, 3), dtype=np.uint8))
    write_image(raw_p, np.zeros((32, 32, 3), dtype=np.uint8))

    assert not is_raw_uav_path(ortho_p)
    assert not is_raw_uav_path(dsm_p)
    assert is_raw_uav_path(raw_p)

    # Derived raster variants must be rejected
    assert not is_raw_uav_path(img_dir / "orthomosaic.tif")
    assert not is_raw_uav_path(img_dir / "survey_dtm.tif")

    # Perspective UAV images with substrings must be accepted
    assert is_raw_uav_path(img_dir / "demonstration_01.jpg") is True
    assert is_raw_uav_path(img_dir / "orthopedic_02.jpg") is True

    valid_imgs = validate_raw_uav_images(img_dir)
    assert len(valid_imgs) == 1
    assert valid_imgs[0].name == "DJI_0042.jpg"

    # If only orthophotos exist, raises ValueError
    ortho_only_dir = tmp_path / "orthos"
    ortho_only_dir.mkdir()
    write_image(ortho_only_dir / "ortho.png", np.zeros((32, 32, 3), dtype=np.uint8))
    with pytest.raises(ValueError, match="Orthophotos and DSMs are prohibited"):
        validate_raw_uav_images(ortho_only_dir)

    with pytest.raises(ValueError, match="Orthophotos and DSMs are prohibited"):
        validate_raw_uav_slices(ortho_only_dir)


def test_load_seg_model_dinov3_variant(tmp_path: Path) -> None:
    """Verify load_seg_model works with DINOv3 variants like convnext-tiny."""
    device = torch.device("cpu")
    bundle = load_dinov3_backbone(size="convnext-tiny", frozen_blocks=12)
    model = SupervisedSegModel(bundle.module, embed_dim=bundle.embed_dim, num_classes=2)
    model_path = tmp_path / "model_convnext.pt"
    torch.save(
        {
            "backbone_name": "convnext-tiny",
            "embed_dim": bundle.embed_dim,
            "classes": ["building"],
            "image_size": 128,
            "task_type": "segmentation",
            "backbone_state": model.backbone.state_dict(),
            "head_state": model.head.state_dict(),
        },
        model_path,
    )
    loaded_model, classes, img_sz = load_seg_model(model_path, device)
    assert classes == ["building"]
    assert img_sz == 128
    assert loaded_model.embed_dim == 768
    assert isinstance(loaded_model, SupervisedSegModel)


# ---------------------------------------------------------------------------
# 2. Full Active-Learning Loop on Synthetic Raw UAV Imagery
# ---------------------------------------------------------------------------


def test_active_learning_workflow(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "raw_uav"
    raw_images_dir.mkdir()

    # Create 3 synthetic raw UAV frames (256x256):
    # Dark terrain background [35, 35, 35] with bright red building roof [225, 45, 45]
    for i, name in enumerate(["drone_001.png", "drone_002.png", "drone_003.png"]):
        arr = np.full((256, 256, 3), 35, dtype=np.uint8)
        # Shift roof slightly per frame to mimic real camera movement
        rx0 = 60 + i * 10
        ry0 = 60
        rx1 = rx0 + 80
        ry1 = ry0 + 80
        arr[ry0:ry1, rx0:rx1] = [225, 45, 45]
        write_image(raw_images_dir / name, arr)

    # Frame 1 has manual ground-truth sidecar (seed label)
    roof_poly = PolygonShape(
        label="building",
        points=np.array(
            [[60.0, 60.0], [140.0, 60.0], [140.0, 140.0], [60.0, 140.0]], dtype=np.float64
        ),
    )
    sc1 = Sidecar(
        image_path="drone_001.png",
        image_width=256,
        image_height=256,
        polygons=[roof_poly],
    )
    write_sidecar(raw_images_dir / "drone_001.json", sc1)

    # Slice frame 1 into training tiles (128x128 with 20% overlap)
    slices_root = tmp_path / "slices"
    slice_dataset(
        images=[raw_images_dir / "drone_001.png"],
        annotations_dir=raw_images_dir,
        output_dir=slices_root,
        config=SliceConfig(sizes=(128,), overlap=0.2),
    )
    slices_128_dir = slices_root / "128"
    assert (slices_128_dir / "images").is_dir()

    # 1. Train Iteration-1 Supervised Segmentation Model
    model_dir = tmp_path / "models" / "iter1"
    train_summary = train_supervised_model(
        SupervisedConfig(
            slices_dir=slices_128_dir,
            output_dir=model_dir,
            epochs=8,
            lr=3e-3,
            image_size=128,
        )
    )
    assert train_summary.model_path.exists()
    assert train_summary.num_tiles > 0
    assert train_summary.num_labeled_tiles > 0
    assert train_summary.classes == ["building"]

    # 2. Run prelabel_raw_images on remaining unlabeled raw UAV frames
    prelabel_summary = prelabel_raw_images(
        PrelabelConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            confidence_threshold=0.50,
            min_area_px=25.0,
            only_unlabeled=True,
        )
    )
    assert prelabel_summary.processed_images == 3
    assert prelabel_summary.prelabeled_images >= 1
    assert prelabel_summary.predicted_polygons >= 1

    # Verify drone_001 keeps manual label while drone_002 received prelabeled polygon
    sc1_after = load_sidecar(raw_images_dir / "drone_001.json")
    assert any(not p.flags.get("prelabeled", False) for p in sc1_after.polygons)

    sc2_path = raw_images_dir / "drone_002.json"
    assert sc2_path.exists()
    sc2 = load_sidecar(sc2_path)
    assert len(sc2.polygons) >= 1
    assert sc2.polygons[0].flags.get("prelabeled", False)

    # 3. Inject Synthetic FP (on background) and FN (omit roof) on an already-labeled image
    # On drone_001: inject bogus FP polygon on bare background [10, 10] to [40, 40]
    bogus_fp = PolygonShape(
        label="building",
        points=np.array([[10.0, 10.0], [40.0, 10.0], [40.0, 40.0], [10.0, 40.0]], dtype=np.float64),
    )
    # Also delete the roof on drone_001 so it becomes an omitted roof (False Negative)
    sc1_corrupted = Sidecar(
        image_path="drone_001.png",
        image_width=256,
        image_height=256,
        polygons=[bogus_fp],
    )
    write_sidecar(raw_images_dir / "drone_001.json", sc1_corrupted)

    # Run audit_dataset_labels (auto_correct=False)
    audit_summary_1 = audit_dataset_labels(
        AuditConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            fp_prob_threshold=0.35,
            fn_prob_threshold=0.60,
            iou_threshold=0.20,
            auto_correct=False,
        )
    )
    assert audit_summary_1.fp_candidates >= 1
    assert audit_summary_1.fn_candidates >= 1
    assert audit_summary_1.report_path.exists()

    report_data = json.loads(audit_summary_1.report_path.read_text(encoding="utf-8"))
    assert report_data["summary"]["fp_candidates"] >= 1
    assert report_data["summary"]["fn_candidates"] >= 1

    # Verify drone_001 sidecar has both flagged candidate shapes
    sc1_audited = load_sidecar(raw_images_dir / "drone_001.json")
    has_fp_flag = any(p.flags.get("audit_fp_candidate", False) for p in sc1_audited.polygons)
    has_fn_flag = any(p.flags.get("audit_fn_candidate", False) for p in sc1_audited.polygons)
    assert has_fp_flag, "Expected bogus background polygon to be flagged audit_fp_candidate"
    assert has_fn_flag, (
        "Expected omitted building roof to be detected and flagged audit_fn_candidate"
    )

    # 4. Run audit_dataset_labels with auto_correct=True
    audit_summary_2 = audit_dataset_labels(
        AuditConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            auto_correct=True,
        )
    )
    assert audit_summary_2.corrected_shapes >= 2

    # Verify that the bogus FP was removed and the FN was promoted to verified=True
    sc1_cleaned = load_sidecar(raw_images_dir / "drone_001.json")
    assert not any(p.flags.get("audit_fp_candidate", False) for p in sc1_cleaned.polygons)
    verified_polys = [p for p in sc1_cleaned.polygons if p.flags.get("verified", False)]
    assert len(verified_polys) >= 1
    # Check that verified roof roughly matches the true roof coordinates (around [60, 60] to [140, 140])
    roof_pts = verified_polys[0].points
    center = roof_pts.mean(axis=0)
    assert 70.0 <= center[0] <= 130.0
    assert 70.0 <= center[1] <= 130.0


# ---------------------------------------------------------------------------
# 3. Multi-View Raycast Consensus in Prelabeling & Auditing
# ---------------------------------------------------------------------------


def test_raycast_multiview_prelabeling_and_auditing(tmp_path: Path) -> None:
    raw_images_dir = tmp_path / "raw_uav"
    raw_images_dir.mkdir()

    # Create two views
    views = _create_mock_views()
    scene = MockPlanarScene(diagonal=20.0, plane_z=5.0)
    engine = RaycastingEngine(scene=scene, views=views)

    # Frame 1 and 2
    for name in ["drone_v1.png", "drone_v2.png"]:
        arr = np.full((128, 128, 3), 30, dtype=np.uint8)
        arr[40:80, 40:80] = [230, 40, 40]
        write_image(raw_images_dir / name, arr)

    # Seed annotation on drone_v1
    roof_poly = PolygonShape(
        label="building",
        points=np.array([[44.0, 44.0], [76.0, 44.0], [76.0, 76.0], [44.0, 76.0]], dtype=np.float64),
    )
    write_sidecar(
        raw_images_dir / "drone_v1.json",
        Sidecar(image_path="drone_v1.png", image_width=128, image_height=128, polygons=[roof_poly]),
    )

    # Train miniature model on sliced tile from v1
    slices_root = tmp_path / "slices"
    slice_dataset(
        images=[raw_images_dir / "drone_v1.png"],
        annotations_dir=raw_images_dir,
        output_dir=slices_root,
        config=SliceConfig(sizes=(128,), overlap=0.0),
    )
    model_dir = tmp_path / "model"
    train_summary = train_supervised_model(
        SupervisedConfig(
            slices_dir=slices_root / "128",
            output_dir=model_dir,
            epochs=5,
            image_size=128,
        )
    )

    # Pre-label with 3D raycast multi-view consensus enabled via engine
    summary = prelabel_raw_images(
        PrelabelConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            engine=engine,
            confidence_threshold=0.5,
        )
    )
    assert summary.processed_images == 2
    # Check that drone_v2 received prelabeled polygon (from model and/or raycast consensus)
    sc2 = load_sidecar(raw_images_dir / "drone_v2.json")
    assert len(sc2.polygons) >= 1


def test_active_learning_bbox_mode(tmp_path: Path) -> None:
    import torch

    raw_images_dir = tmp_path / "raw_uav"
    raw_images_dir.mkdir()

    # Create two raw UAV images
    for name in ["drone_001.png", "drone_002.png"]:
        arr = np.full((128, 128, 3), 30, dtype=np.uint8)
        arr[30:90, 30:90] = [230, 40, 40]
        write_image(raw_images_dir / name, arr)

    # Seed annotation on drone_001 with 2-point rectangle bbox
    roof_bbox = PolygonShape(
        label="building",
        points=np.array([[30.0, 30.0], [90.0, 90.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    write_sidecar(
        raw_images_dir / "drone_001.json",
        Sidecar(
            image_path="drone_001.png", image_width=128, image_height=128, polygons=[roof_bbox]
        ),
    )

    # 1. Slice in bbox mode
    slices_root = tmp_path / "slices"
    slice_dataset(
        images=[raw_images_dir / "drone_001.png"],
        annotations_dir=raw_images_dir,
        output_dir=slices_root,
        config=SliceConfig(sizes=(128,), overlap=0.0, task_type="bbox"),
    )
    sc_tile = load_sidecar(slices_root / "128" / "images" / "drone_001_s128_x0_y0.json")
    assert len(sc_tile.polygons) >= 1
    assert sc_tile.polygons[0].shape_type == "rectangle"
    assert sc_tile.polygons[0].points.shape == (2, 2)

    # 2. Train supervised model in bbox mode
    model_dir = tmp_path / "model"
    train_summary = train_supervised_model(
        SupervisedConfig(
            slices_dir=slices_root / "128",
            output_dir=model_dir,
            epochs=4,
            image_size=128,
            task_type="bbox",
        )
    )
    ckpt = torch.load(train_summary.model_path, map_location="cpu", weights_only=False)
    assert ckpt["task_type"] == "bbox"

    # 3. Pre-label drone_002 in bbox mode
    prelabel_summary = prelabel_raw_images(
        PrelabelConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            confidence_threshold=0.3,
            min_area_px=10.0,
            task_type="bbox",
        )
    )
    assert prelabel_summary.processed_images == 2
    sc2 = load_sidecar(raw_images_dir / "drone_002.json")
    assert len(sc2.polygons) >= 1
    for p in sc2.polygons:
        assert p.shape_type == "rectangle"
        assert p.points.shape == (2, 2)

    # 4. Audit dataset in bbox mode with a seeded FP
    bogus_fp = PolygonShape(
        label="building",
        points=np.array([[5.0, 5.0], [15.0, 15.0]], dtype=np.float64),
        shape_type="rectangle",
    )
    sc1 = load_sidecar(raw_images_dir / "drone_001.json")
    sc1.polygons.append(bogus_fp)
    write_sidecar(raw_images_dir / "drone_001.json", sc1)

    audit_summary = audit_dataset_labels(
        AuditConfig(
            images_dir=raw_images_dir,
            model_path=train_summary.model_path,
            fp_prob_threshold=0.35,
            task_type="bbox",
        )
    )
    assert audit_summary.audited_images == 2
    sc1_audited = load_sidecar(raw_images_dir / "drone_001.json")
    for p in sc1_audited.polygons:
        assert p.shape_type == "rectangle"
        assert p.points.shape == (2, 2)
