"""End-to-End CLI Pipeline tests using Typer CliRunner."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import torch
from typer.testing import CliRunner

from raylabel.annotation.sidecar import PolygonShape, load_sidecar, write_sidecar
from raylabel.cli import app

runner = CliRunner()


def test_cli_gpu_info() -> None:
    """Test gpu-info command outputs device information and profile table."""
    result = runner.invoke(app, ["gpu-info"])
    assert result.exit_code == 0
    assert "RayLabel Hardware Profile" in result.output
    assert "Resolved Tier:" in result.output
    assert "RayLabel GPU Tier Execution Profiles" in result.output
    for tier in ("cpu", "lt2", "lt4", "lt8", "lt12", "lt16"):
        assert tier in result.output


def test_cli_pipeline_e2e(tmp_path: Path) -> None:
    """Complete end-to-end photogrammetry, propagation, slicing, SSL, and query pipeline."""
    workspace = tmp_path / "survey"

    # 1. Fetch synthetic sample dataset (6 images, 320px)
    res_sample = runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(workspace),
            "--num-images",
            "6",
            "--image-size",
            "320",
            "--synthetic",
        ],
    )
    assert res_sample.exit_code == 0, res_sample.output
    images_dir = workspace / "images"
    sparse_dir = workspace / "sparse" / "0"
    mesh_path = workspace / "mesh.ply"
    ann_dir = workspace / "annotations"

    assert images_dir.is_dir()
    image_files = sorted(images_dir.glob("*.jpg"))
    assert len(image_files) == 6
    assert mesh_path.is_file()
    assert sparse_dir.is_dir()
    assert (ann_dir / "img_000.json").is_file()

    # 2. Georeference sparse model to UTM
    aligned_sparse = tmp_path / "sparse_utm"
    georef_json = tmp_path / "georef.json"
    res_georef = runner.invoke(
        app,
        [
            "georef",
            "--sparse-dir",
            str(sparse_dir),
            "--images-dir",
            str(images_dir),
            "--output-dir",
            str(aligned_sparse),
            "--georef-json",
            str(georef_json),
        ],
    )
    assert res_georef.exit_code == 0, res_georef.output
    assert georef_json.is_file()
    georef_meta = json.loads(georef_json.read_text(encoding="utf-8"))
    assert georef_meta["num_aligned_images"] == 6
    assert georef_meta["epsg"] == 32632

    # 3. Orthophoto and DSM generation
    ortho_out = tmp_path / "ortho" / "orthophoto.tif"
    res_ortho = runner.invoke(
        app,
        [
            "ortho",
            "--workspace",
            str(workspace),
            "--output",
            str(ortho_out),
            "--resolution",
            "0.25",
            "--mesh",
            str(mesh_path),
            "--sparse-dir",
            str(sparse_dir),
            "--images-dir",
            str(images_dir),
        ],
    )
    assert res_ortho.exit_code == 0, res_ortho.output
    assert ortho_out.is_file()
    assert (ortho_out.parent / "dsm.tif").is_file()

    # 4. Polygon propagation across camera views
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--densify-step",
            "12.0",
            "--simplify-tol",
            "1.0",
            "--min-visible-ratio",
            "0.25",
        ],
    )
    assert res_prop.exit_code == 0, res_prop.output
    assert "Propagated Shapes" in res_prop.output
    propagated_sidecars = list(ann_dir.glob("*.json"))
    assert len(propagated_sidecars) >= 2

    # 5. Offline multi-scale slicing (160x160 and 256x256 tiles with 0.2 overlap)
    slices_dir = tmp_path / "slices"
    res_slice = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(images_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(slices_dir),
            "--slice-sizes",
            "160",
            "--slice-sizes",
            "256",
            "--overlap",
            "0.2",
        ],
    )
    assert res_slice.exit_code == 0, res_slice.output
    assert (slices_dir / "160" / "coco.json").is_file()
    assert (slices_dir / "256" / "coco.json").is_file()
    tiles_160 = list((slices_dir / "160" / "images").glob("*.png"))
    assert len(tiles_160) > 0
    tile_sidecars = list((slices_dir / "160" / "images").glob("*.json"))
    assert len(tile_sidecars) > 0

    # 6. Train SSL (1 epoch distillation on CPU)
    checkpoints_dir = tmp_path / "checkpoints"
    res_train = runner.invoke(
        app,
        [
            "train-ssl",
            "--data-dir",
            str(slices_dir / "160"),
            "--output-dir",
            str(checkpoints_dir),
            "--method",
            "distill",
            "--backbone",
            "yolo-n",
            "--gpu-tier",
            "cpu",
            "--epochs",
            "1",
            "--batch-size",
            "4",
            "--image-size",
            "64",
            "--max-samples",
            "6",
        ],
    )
    assert res_train.exit_code == 0, res_train.output
    backbone_pt = checkpoints_dir / "backbone.pt"
    embeddings_pt = checkpoints_dir / "embeddings.pt"
    assert backbone_pt.is_file()
    assert embeddings_pt.is_file()

    # 7. Query nearest neighbor tiles
    query_image = tiles_160[0]
    res_similar = runner.invoke(
        app,
        [
            "similar",
            "--embeddings",
            str(embeddings_pt),
            "--query",
            str(query_image),
            "--top-k",
            "3",
        ],
    )
    assert res_similar.exit_code == 0, res_similar.output
    assert query_image.name in res_similar.output
    assert "Cosine Similarity" in res_similar.output


def test_cli_reconstruct_and_annotate_headless(tmp_path: Path) -> None:
    """Test CLI reconstruct empty-detection and annotate headless execution."""
    empty_dir = tmp_path / "empty_images"
    empty_dir.mkdir()
    ws = tmp_path / "recon_ws"

    # reconstruct should fail cleanly when directory has no images and synthetic_if_empty=False
    res_fail = runner.invoke(
        app,
        ["reconstruct", "--images-dir", str(empty_dir), "--workspace", str(ws)],
    )
    assert res_fail.exit_code != 0
    assert "No images found" in res_fail.output

    # annotate in headless mode
    sample_dir = tmp_path / "sample_ann"
    runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(sample_dir),
            "--num-images",
            "3",
            "--image-size",
            "128",
        ],
    )
    res_ann = runner.invoke(
        app,
        [
            "annotate",
            "--images-dir",
            str(sample_dir / "images"),
            "--mesh",
            str(sample_dir / "mesh.ply"),
            "--colmap-dir",
            str(sample_dir / "sparse" / "0"),
            "--headless",
        ],
    )
    assert res_ann.exit_code == 0, res_ann.output


def test_cli_iterative_active_learning_workflow(tmp_path: Path) -> None:
    """Test iterative active learning workflow and raw UAV training invariants end-to-end."""
    workspace = tmp_path / "survey"

    # 1. Generate 6-image synthetic raw UAV survey (320px)
    res_sample = runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(workspace),
            "--num-images",
            "6",
            "--image-size",
            "320",
            "--synthetic",
        ],
    )
    assert res_sample.exit_code == 0, res_sample.output
    images_dir = workspace / "images"
    mesh_path = workspace / "mesh.ply"
    sparse_dir = workspace / "sparse" / "0"
    ann_dir = workspace / "annotations"

    # 2. Generate orthophoto and DSM
    ortho_out = tmp_path / "ortho" / "orthophoto.tif"
    res_ortho = runner.invoke(
        app,
        [
            "ortho",
            "--workspace",
            str(workspace),
            "--output",
            str(ortho_out),
            "--resolution",
            "0.25",
            "--mesh",
            str(mesh_path),
            "--sparse-dir",
            str(sparse_dir),
            "--images-dir",
            str(images_dir),
        ],
    )
    assert res_ortho.exit_code == 0, res_ortho.output
    assert ortho_out.is_file()
    assert (ortho_out.parent / "dsm.tif").is_file()

    # 3. Invariant check: passing orthophoto-only directory to slice or train-ssl must fail cleanly
    ortho_dir = ortho_out.parent
    res_slice_bad = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(ortho_dir),
            "--output-dir",
            str(tmp_path / "slices_bad"),
        ],
    )
    assert res_slice_bad.exit_code != 0
    assert "raw UAV" in res_slice_bad.output or "prohibited" in res_slice_bad.output

    res_ssl_bad = runner.invoke(
        app,
        [
            "train-ssl",
            "--data-dir",
            str(ortho_dir),
            "--output-dir",
            str(tmp_path / "ssl_bad"),
            "--method",
            "embed",
            "--epochs",
            "1",
        ],
    )
    assert res_ssl_bad.exit_code != 0
    assert "raw UAV" in res_ssl_bad.output or "prohibited" in res_ssl_bad.output

    # 4. Propagate from View 0 and keep seed labels only on the first 2 raw UAV views
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--ortho",
            str(ortho_out),
        ],
    )
    assert res_prop.exit_code == 0, res_prop.output

    # Ensure sidecars exist only for img_000.jpg and img_001.jpg
    for i in range(2, 6):
        p = ann_dir / f"img_{i:03d}.json"
        if p.exists():
            p.unlink()

    assert (ann_dir / "img_000.json").is_file()
    assert (ann_dir / "img_001.json").is_file()
    assert not (ann_dir / "img_002.json").exists()

    # 5. Slices the labeled raw UAV subset and runs train-model (Iteration 1)
    subset_dir = tmp_path / "subset_raw"
    subset_dir.mkdir(parents=True, exist_ok=True)
    for name in ("img_000.jpg", "img_001.jpg"):
        shutil.copy(images_dir / name, subset_dir / name)
    for name in ("img_000.json", "img_001.json"):
        shutil.copy(ann_dir / name, subset_dir / name)

    slices_iter1 = tmp_path / "slices_iter1"
    res_slice1 = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(subset_dir),
            "--output-dir",
            str(slices_iter1),
            "--slice-sizes",
            "160",
            "--overlap",
            "0.2",
        ],
    )
    assert res_slice1.exit_code == 0, res_slice1.output

    model_dir1 = tmp_path / "model_v1"
    res_train1 = runner.invoke(
        app,
        [
            "train-model",
            "--slices-dir",
            str(slices_iter1 / "160"),
            "--output-dir",
            str(model_dir1),
            "--epochs",
            "3",
            "--batch-size",
            "2",
            "--image-size",
            "64",
        ],
    )
    assert res_train1.exit_code == 0, res_train1.output
    model_pt1 = model_dir1 / "model.pt"
    assert model_pt1.is_file()

    # 6. Prelabel remaining raw UAV images with 3D raycast multi-view consensus
    res_prelabel = runner.invoke(
        app,
        [
            "prelabel",
            "--images-dir",
            str(images_dir),
            "--model",
            str(model_pt1),
            "--annotations-dir",
            str(ann_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--confidence-threshold",
            "0.30",
            "--only-unlabeled",
        ],
    )
    assert res_prelabel.exit_code == 0, res_prelabel.output
    assert "Prelabeled Images" in res_prelabel.output

    # 7. Inject a bogus FP polygon on background in img_000.json
    sc0 = load_sidecar(ann_dir / "img_000.json")
    bogus_points = np.array([[2.0, 2.0], [22.0, 2.0], [22.0, 22.0], [2.0, 22.0]], dtype=np.float64)
    bogus_shape = PolygonShape(label="building", points=bogus_points)
    sc0.polygons.append(bogus_shape)
    write_sidecar(ann_dir / "img_000.json", sc0)

    # 8. Audit labels: first --flag-only verifying audit_report.json exists and flags issues
    audit_report = tmp_path / "audit_report.json"
    res_audit_flag = runner.invoke(
        app,
        [
            "audit-labels",
            "--images-dir",
            str(images_dir),
            "--model",
            str(model_pt1),
            "--annotations-dir",
            str(ann_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--fp-threshold",
            "0.35",
            "--report-path",
            str(audit_report),
            "--flag-only",
        ],
    )
    assert res_audit_flag.exit_code == 0, res_audit_flag.output
    assert audit_report.is_file()
    report_data = json.loads(audit_report.read_text(encoding="utf-8"))
    assert report_data["summary"]["fp_candidates"] >= 1

    # Verify bogus shape is tagged with audit_fp_candidate
    sc0_flagged = load_sidecar(ann_dir / "img_000.json")
    assert any(p.flags.get("audit_fp_candidate", False) for p in sc0_flagged.polygons)

    # 9. Audit labels: run with --auto-correct
    res_audit_correct = runner.invoke(
        app,
        [
            "audit-labels",
            "--images-dir",
            str(images_dir),
            "--model",
            str(model_pt1),
            "--annotations-dir",
            str(ann_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--report-path",
            str(audit_report),
            "--auto-correct",
        ],
    )
    assert res_audit_correct.exit_code == 0, res_audit_correct.output
    assert "Auto-Corrected Shapes" in res_audit_correct.output

    # Verify bogus FP shape was pruned
    sc0_clean = load_sidecar(ann_dir / "img_000.json")
    for p in sc0_clean.polygons:
        if p.points.shape == bogus_points.shape:
            assert not np.allclose(p.points, bogus_points)

    # 10. Re-slices all raw UAV images and runs Iteration-2 train-model
    slices_iter2 = tmp_path / "slices_iter2"
    res_slice2 = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(images_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(slices_iter2),
            "--slice-sizes",
            "160",
            "--overlap",
            "0.2",
        ],
    )
    assert res_slice2.exit_code == 0, res_slice2.output

    model_dir2 = tmp_path / "model_v2"
    res_train2 = runner.invoke(
        app,
        [
            "train-model",
            "--slices-dir",
            str(slices_iter2 / "160"),
            "--output-dir",
            str(model_dir2),
            "--epochs",
            "3",
            "--batch-size",
            "2",
            "--image-size",
            "64",
        ],
    )
    assert res_train2.exit_code == 0, res_train2.output
    model_pt2 = model_dir2 / "model.pt"
    assert model_pt2.is_file()


def test_cli_bbox_task_type_pipeline(tmp_path: Path) -> None:
    """End-to-end test of the --task-type bbox pipeline across propagate, slice, train, prelabel, and audit."""
    workspace = tmp_path / "survey"

    # 1. Fetch synthetic sample dataset (4 images, 160px)
    res_sample = runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(workspace),
            "--num-images",
            "4",
            "--image-size",
            "160",
            "--synthetic",
        ],
    )
    assert res_sample.exit_code == 0, res_sample.output
    images_dir = workspace / "images"
    mesh_path = workspace / "mesh.ply"
    sparse_dir = workspace / "sparse" / "0"
    ann_dir = workspace / "annotations"

    # Convert seed shape on image 0 to rectangle/bbox
    sc0_path = ann_dir / "img_000.json"
    assert sc0_path.is_file()
    sc0 = load_sidecar(sc0_path)
    sc0.polygons = [p.as_task_type("bbox") for p in sc0.polygons]
    write_sidecar(sc0_path, sc0)
    write_sidecar(images_dir / "img_000.json", sc0)

    # 2. Propagate with --task-type bbox
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--task-type",
            "bbox",
        ],
    )
    assert res_prop.exit_code == 0, res_prop.output

    # Verify propagated shapes are rectangle with 2 points
    prop_sidecars = [p for p in ann_dir.glob("*.json") if p.name != "img_000.json"]
    assert len(prop_sidecars) >= 1
    for p in prop_sidecars:
        raw_json = json.loads(p.read_text(encoding="utf-8"))
        for shape in raw_json.get("shapes", []):
            assert shape.get("shape_type") == "rectangle"
            assert len(shape.get("points", [])) == 2

    # 3. Slice with --task-type bbox
    slices_dir = tmp_path / "slices"
    res_slice = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(images_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(slices_dir),
            "--slice-sizes",
            "128",
            "--overlap",
            "0.2",
            "--task-type",
            "bbox",
        ],
    )
    assert res_slice.exit_code == 0, res_slice.output
    tile_sidecars = list((slices_dir / "128" / "images").glob("*.json"))
    assert len(tile_sidecars) >= 1
    found_tile_bbox = False
    for tp in tile_sidecars:
        raw_json = json.loads(tp.read_text(encoding="utf-8"))
        for shape in raw_json.get("shapes", []):
            assert shape.get("shape_type") == "rectangle"
            assert len(shape.get("points", [])) == 2
            found_tile_bbox = True
    assert found_tile_bbox

    # 4. Train supervised model with --task-type bbox
    model_dir = tmp_path / "model_bbox"
    res_train = runner.invoke(
        app,
        [
            "train-model",
            "--slices-dir",
            str(slices_dir / "128"),
            "--output-dir",
            str(model_dir),
            "--epochs",
            "1",
            "--batch-size",
            "2",
            "--image-size",
            "64",
            "--task-type",
            "bbox",
        ],
    )
    assert res_train.exit_code == 0, res_train.output
    model_pt = model_dir / "model.pt"
    assert model_pt.is_file()
    payload = torch.load(model_pt, map_location="cpu", weights_only=False)
    assert payload.get("task_type") == "bbox"

    # 5. Prelabel with --task-type bbox (clear non-seed sidecars first)
    for i in range(1, 4):
        p = ann_dir / f"img_{i:03d}.json"
        if p.exists():
            p.unlink()

    res_prelabel = runner.invoke(
        app,
        [
            "prelabel",
            "--images-dir",
            str(images_dir),
            "--model",
            str(model_pt),
            "--annotations-dir",
            str(ann_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--confidence-threshold",
            "0.10",
            "--only-unlabeled",
            "--task-type",
            "bbox",
        ],
    )
    assert res_prelabel.exit_code == 0, res_prelabel.output

    # Verify all generated sidecars have rectangle shapes with 2 points
    for p in ann_dir.glob("*.json"):
        raw_json = json.loads(p.read_text(encoding="utf-8"))
        for shape in raw_json.get("shapes", []):
            assert shape.get("shape_type") == "rectangle"
            assert len(shape.get("points", [])) == 2

    # 6. Audit labels with --task-type bbox
    audit_report = tmp_path / "audit_report_bbox.json"
    res_audit = runner.invoke(
        app,
        [
            "audit-labels",
            "--images-dir",
            str(images_dir),
            "--model",
            str(model_pt),
            "--annotations-dir",
            str(ann_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--report-path",
            str(audit_report),
            "--auto-correct",
            "--task-type",
            "bbox",
        ],
    )
    assert res_audit.exit_code == 0, res_audit.output
    assert audit_report.is_file()

    # Verify after auto-correction all sidecars still have rectangle shapes with 2 points
    for p in ann_dir.glob("*.json"):
        raw_json = json.loads(p.read_text(encoding="utf-8"))
        for shape in raw_json.get("shapes", []):
            assert shape.get("shape_type") == "rectangle"
            assert len(shape.get("points", [])) == 2


def test_cli_download_weights_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Test raylabel download-weights command with monkeypatched download function."""
    fake_saved: dict[str, Path] = {
        "vitl16-sat493m": tmp_path / "vitl16-sat493m",
        "convnext-tiny": tmp_path / "convnext-tiny",
    }
    for p in fake_saved.values():
        p.mkdir(parents=True, exist_ok=True)

    def mock_download(
        variants: list[str] | None = None,
        output_root: Path = Path("checkpoints/dinov3"),
        token: str | None = None,
    ) -> dict[str, Path]:
        return fake_saved

    monkeypatch.setattr("raylabel.cli.download_dinov3_weights", mock_download)

    dummy_secret = "hf_super_secret_token_12345"
    env_file = tmp_path / ".env"
    env_file.write_text(f"HF_TOKEN={dummy_secret}\n", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "download-weights",
            "-v",
            "sat493m",
            "-v",
            "convnext-tiny",
            "--output-dir",
            str(tmp_path / "checkpoints"),
            "--env-file",
            str(env_file),
        ],
        env={"COLUMNS": "250"},
    )
    assert result.exit_code == 0, result.output
    assert "Downloaded DINOv3 Checkpoints" in result.output
    assert "vitl16-sat493m" in result.output
    assert "convnext-tiny" in result.output
    assert "facebook/dinov3-vitl16-pretrain-sat493m" in result.output
    assert "facebook/dinov3-convnext-tiny-pretrain-lvd1689m" in result.output
    # Invariant: Never print or log the token value
    assert dummy_secret not in result.output


def test_cli_spatial_split_and_eval_3d_workflow(tmp_path: Path) -> None:
    """Test raylabel spatial-split and eval-3d end-to-end CLI commands."""
    workspace = tmp_path / "survey"

    # 1. Generate synthetic survey (fetch-sample --mode synthetic)
    res_sample = runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(workspace),
            "--num-images",
            "6",
            "--image-size",
            "256",
            "--mode",
            "synthetic",
        ],
    )
    assert res_sample.exit_code == 0, res_sample.output
    images_dir = workspace / "images"
    sparse_dir = workspace / "sparse" / "0"
    mesh_path = workspace / "mesh.ply"
    ann_dir = workspace / "annotations"

    assert images_dir.is_dir()
    assert sparse_dir.is_dir()
    assert mesh_path.is_file()

    # 2. Run raylabel spatial-split via CliRunner
    split_file = tmp_path / "data" / "spatial_split.json"
    res_split = runner.invoke(
        app,
        [
            "spatial-split",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output",
            str(split_file),
            "--train-ratio",
            "0.60",
            "--val-ratio",
            "0.20",
            "--test-ratio",
            "0.20",
            "--buffer-m",
            "2.0",
        ],
    )
    assert res_split.exit_code == 0, res_split.output
    assert split_file.is_file()
    assert (tmp_path / "data" / "spatial_split_map.png").is_file()
    assert (tmp_path / "data" / "spatial_split_qgis.geojson").is_file()
    assert "Buffer-Excluded Views" in res_split.output
    split_meta = json.loads(split_file.read_text(encoding="utf-8"))
    assert split_meta["leaked_objects_count"] == 0
    assert len(split_meta["train_images"]) > 0
    assert len(split_meta["val_images"]) > 0

    # 3. Run raylabel propagate with --split-file and --split train
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--split-file",
            str(split_file),
            "--split",
            "train",
        ],
    )
    assert res_prop.exit_code == 0, res_prop.output
    assert "Propagated Shapes" in res_prop.output

    buffer_views = split_meta.get("buffer_excluded_images", [])
    for b_view in buffer_views:
        b_sc = ann_dir / f"{Path(b_view).stem}.json"
        if b_sc.is_file():
            sc_obj = load_sidecar(b_sc)
            assert not any(p.propagated for p in sc_obj.polygons)

    # 4. Run raylabel slice --split-file ... --split train
    slices_dir = tmp_path / "slices_train"
    res_slice = runner.invoke(
        app,
        [
            "slice",
            "--images-dir",
            str(images_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(slices_dir),
            "--slice-sizes",
            "256",
            "--split-file",
            str(split_file),
            "--split",
            "train",
        ],
    )
    assert res_slice.exit_code == 0, res_slice.output
    coco_path = slices_dir / "256" / "coco.json"
    assert coco_path.is_file()

    # 5. Run raylabel eval-3d via CliRunner
    eval_dir = tmp_path / "eval_3d"
    res_eval = runner.invoke(
        app,
        [
            "eval-3d",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(eval_dir),
            "--split-file",
            str(split_file),
            "--eps",
            "1.5",
            "--eps",
            "3.0",
            "--iou",
            "0.50",
            "--num-conf-steps",
            "5",
            "--slice-size",
            "256",
        ],
    )
    assert res_eval.exit_code == 0, res_eval.output
    assert (eval_dir / "minpts_1").is_dir()
    assert (eval_dir / "minpts_2").is_dir()
    assert (eval_dir / "minpts_3").is_dir()
    assert (eval_dir / "summary").is_dir()

    # Check that each minpts folder contains expected png, json, and csv
    for m in (1, 2, 3):
        m_dir = eval_dir / f"minpts_{m}"
        assert (m_dir / "f1_confidence_curve.png").is_file()
        assert (m_dir / "precision_recall_curve.png").is_file()
        assert (m_dir / "dbscan_grid_heatmap.png").is_file()
        assert (m_dir / "spatial_clusters_3d.png").is_file()
        assert (m_dir / f"metrics_minpts_{m}.json").is_file()
        assert (m_dir / f"grid_search_minpts_{m}.csv").is_file()

    # Check summary folder includes map overlays and geojson
    assert (eval_dir / "summary" / "minpts_1_2_3_comparison.png").is_file()
    assert (eval_dir / "summary" / "eval_3d_summary.csv").is_file()
    assert (eval_dir / "summary" / "eval_3d_report.json").is_file()
    assert (eval_dir / "summary" / "map_predictions_vs_gt.png").is_file()
    assert (eval_dir / "summary" / "map_predictions_only.png").is_file()
    assert (eval_dir / "summary" / "predictions_vs_gt.geojson").is_file()
    assert (eval_dir / "summary" / "predictions_only.geojson").is_file()

    # 6. Run raylabel export-map in default mode (Predictions vs. GT + Predictions-Only)
    map_dir = tmp_path / "eval_3d" / "map"
    res_export = runner.invoke(
        app,
        [
            "export-map",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--annotations-dir",
            str(ann_dir),
            "--output-dir",
            str(map_dir),
            "--split-file",
            str(split_file),
            "--slice-size",
            "256",
        ],
    )
    assert res_export.exit_code == 0, res_export.output
    assert "Map-Space Prediction Map Summary" in res_export.output
    assert (map_dir / "map_predictions_vs_gt.png").is_file()
    assert (map_dir / "map_predictions_only.png").is_file()
    assert (map_dir / "predictions_vs_gt.geojson").is_file()
    assert (map_dir / "predictions_only.geojson").is_file()

    # 7. Run raylabel export-map with --predictions-only
    map_pred_dir = tmp_path / "eval_3d" / "map_pred_only"
    res_export_only = runner.invoke(
        app,
        [
            "export-map",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--output-dir",
            str(map_pred_dir),
            "--split-file",
            str(split_file),
            "--predictions-only",
            "--slice-size",
            "256",
        ],
    )
    assert res_export_only.exit_code == 0, res_export_only.output
    assert "Map-Space Prediction Map Summary" in res_export_only.output
    assert (map_pred_dir / "map_predictions_only.png").is_file()
    assert (map_pred_dir / "predictions_only.geojson").is_file()
    assert not (map_pred_dir / "map_predictions_vs_gt.png").exists()


def test_cli_readme_quickguide_step0_to_step3(tmp_path: Path) -> None:
    """Validate Step 0, Step 1, Step 2, and Step 3 of README Quick Guide."""
    workspace = tmp_path / "odm_survey"

    # Step 0: Download or generate ODM sample dataset
    res0 = runner.invoke(
        app,
        [
            "fetch-sample",
            "--output-dir",
            str(workspace),
            "--mode",
            "download",
            "--max-images",
            "8",
            "--image-size",
            "256",
        ],
    )
    assert res0.exit_code == 0, res0.output
    images_dir = workspace / "images"
    mesh_path = workspace / "mesh.ply"
    sparse_dir = workspace / "sparse" / "0"

    assert images_dir.is_dir()
    assert len(list(images_dir.glob("*.jpg"))) == 8
    assert mesh_path.is_file()
    assert sparse_dir.is_dir()

    # Step 1: reconstruct, georef, ortho
    res_recon = runner.invoke(
        app,
        [
            "reconstruct",
            "--images-dir",
            str(images_dir),
            "--workspace",
            str(workspace),
        ],
    )
    assert res_recon.exit_code == 0, res_recon.output
    assert mesh_path.is_file()

    sparse_utm = workspace / "sparse_utm"
    res_georef = runner.invoke(
        app,
        [
            "georef",
            "--sparse-dir",
            str(sparse_dir),
            "--images-dir",
            str(images_dir),
            "--output-dir",
            str(sparse_utm),
        ],
    )
    assert res_georef.exit_code == 0, res_georef.output
    assert sparse_utm.is_dir()
    assert (sparse_utm / "georef_report.json").is_file()
    assert (workspace / "georef_report.json").is_file()

    ortho_path = workspace / "ortho.tif"
    res_ortho = runner.invoke(
        app,
        [
            "ortho",
            "--workspace",
            str(workspace),
            "--output",
            str(ortho_path),
            "--resolution",
            "0.25",
        ],
    )
    assert res_ortho.exit_code == 0, res_ortho.output
    assert ortho_path.is_file()
    assert (workspace / "dsm.tif").is_file()

    # Step 2: spatial-split
    split_file = workspace / "spatial_split.json"
    res_split = runner.invoke(
        app,
        [
            "spatial-split",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--ortho",
            str(ortho_path),
            "--output",
            str(split_file),
            "--buffer-m",
            "2.0",
        ],
    )
    assert res_split.exit_code == 0, res_split.output
    assert split_file.is_file()
    assert (workspace / "spatial_split_map.png").is_file()
    assert (workspace / "spatial_split_qgis.geojson").is_file()

    split_manifest = json.loads(split_file.read_text(encoding="utf-8"))
    assert split_manifest["leaked_objects_count"] == 0
    assert len(split_manifest["train_images"]) > 0

    # Step 3: propagate --split-file ... --split train --task-type segmentation
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--images-dir",
            str(images_dir),
            "--mesh",
            str(mesh_path),
            "--colmap-dir",
            str(sparse_dir),
            "--ortho",
            str(ortho_path),
            "--split-file",
            str(split_file),
            "--split",
            "train",
            "--task-type",
            "segmentation",
        ],
    )
    assert res_prop.exit_code == 0, res_prop.output
    assert "Propagated Shapes" in res_prop.output
    assert "Source Polygons" in res_prop.output
