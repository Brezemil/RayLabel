"""Photogrammetry pipeline: Sparse SfM, dense stereo fusion, and Poisson meshing."""

from __future__ import annotations

import subprocess
from pathlib import Path

from raylabel._typed.colmap import load_reconstruction, run_colmap
from raylabel._typed.o3d import poisson_mesh_from_points


def run_sfm(
    images_dir: Path,
    workspace: Path,
    max_image_size: int = 2400,
    matcher: str = "exhaustive",
) -> Path:
    """Execute COLMAP sparse reconstruction (feature extraction, matching, incremental mapper).

    Returns:
        The directory containing the reconstructed model (e.g. ``workspace / 'sparse' / '0'``).
    """
    workspace.mkdir(parents=True, exist_ok=True)
    database_path = workspace / "database.db"
    sparse_dir = workspace / "sparse"
    sparse_dir.mkdir(parents=True, exist_ok=True)

    # 1. Feature extraction
    run_colmap(
        [
            "feature_extractor",
            "--database_path",
            str(database_path),
            "--image_path",
            str(images_dir),
            "--ImageReader.camera_model",
            "OPENCV",
            "--ImageReader.single_camera",
            "1",
            "--FeatureExtraction.max_image_size",
            str(max_image_size),
        ]
    )

    # 2. Feature matching
    matcher_cmd = f"{matcher}_matcher"
    run_colmap([matcher_cmd, "--database_path", str(database_path)])

    # 3. Incremental mapper
    run_colmap(
        [
            "mapper",
            "--database_path",
            str(database_path),
            "--image_path",
            str(images_dir),
            "--output_path",
            str(sparse_dir),
        ]
    )

    submodel = sparse_dir / "0"
    return submodel if submodel.exists() else sparse_dir


def run_dense(
    images_dir: Path,
    sparse_dir: Path,
    dense_dir: Path,
    max_image_size: int = 2000,
) -> Path:
    """Run dense stereo reconstruction: image undistortion, patch match stereo, and fusion.

    Returns:
        Path to the fused point cloud (``fused.ply``).
    """
    dense_dir.mkdir(parents=True, exist_ok=True)
    fused_ply = dense_dir / "fused.ply"

    # 1. Image undistortion
    run_colmap(
        [
            "image_undistorter",
            "--image_path",
            str(images_dir),
            "--input_path",
            str(sparse_dir),
            "--output_path",
            str(dense_dir),
            "--max_image_size",
            str(max_image_size),
        ]
    )

    # 2. Patch Match Stereo
    run_colmap(
        [
            "patch_match_stereo",
            "--workspace_path",
            str(dense_dir),
            "--workspace_format",
            "COLMAP",
            "--PatchMatchStereo.geom_consistency",
            "true",
        ]
    )

    # 3. Stereo Fusion
    run_colmap(
        [
            "stereo_fusion",
            "--workspace_path",
            str(dense_dir),
            "--workspace_format",
            "COLMAP",
            "--input_type",
            "geometric",
            "--output_path",
            str(fused_ply),
        ]
    )

    return fused_ply


def run_meshing(
    dense_dir: Path | None,
    sparse_dir: Path,
    output_mesh: Path,
    allow_sparse_mesh: bool = True,
) -> Path:
    """Reconstruct a triangle mesh from dense fused points or fall back to sparse points.

    If fused.ply exists in dense_dir, runs COLMAP poisson_mesher. Otherwise, if
    allow_sparse_mesh is True, extracts 3D points from sparse_dir and runs Open3D
    Poisson meshing.
    """
    output_mesh.parent.mkdir(parents=True, exist_ok=True)

    if dense_dir is not None:
        fused = dense_dir / "fused.ply"
        if fused.exists():
            try:
                run_colmap(
                    [
                        "poisson_mesher",
                        "--input_path",
                        str(fused),
                        "--output_path",
                        str(output_mesh),
                    ]
                )
                if output_mesh.exists():
                    return output_mesh
            except subprocess.CalledProcessError:
                pass

    if allow_sparse_mesh:
        rec = load_reconstruction(sparse_dir)
        return poisson_mesh_from_points(
            xyz=rec.points3d,
            rgb=rec.point_colors,
            out_path=output_mesh,
            depth=8,
        )

    raise RuntimeError("Meshing failed and allow_sparse_mesh is False")


def reconstruct_pipeline(
    images_dir: Path,
    workspace: Path,
    max_image_size: int = 2400,
    run_dense_step: bool = False,
    matcher: str = "exhaustive",
    allow_sparse_mesh: bool = True,
) -> tuple[Path, Path]:
    """Orchestrate SfM, dense stereo (optional), and meshing.

    Returns:
        (sparse_dir, mesh_path)
    """
    sparse_dir = run_sfm(
        images_dir,
        workspace,
        max_image_size=max_image_size,
        matcher=matcher,
    )

    dense_dir: Path | None = workspace / "dense" if run_dense_step else None
    if dense_dir is not None:
        run_dense(
            images_dir,
            sparse_dir,
            dense_dir,
            max_image_size=max_image_size,
        )

    mesh_path = workspace / "mesh.ply"
    run_meshing(dense_dir, sparse_dir, mesh_path, allow_sparse_mesh=allow_sparse_mesh)

    return sparse_dir, mesh_path
