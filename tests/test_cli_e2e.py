"""End-to-End CLI Pipeline tests using Typer CliRunner."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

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
