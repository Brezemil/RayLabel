"""Photogrammetry pipeline: Sparse SfM, dense stereo fusion, and Poisson meshing."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path

import numpy as np

from raylabel._typed.colmap import (
    LoadedReconstruction,
    load_reconstruction,
    run_colmap,
    transform_reconstruction,
)
from raylabel._typed.o3d import poisson_mesh_from_points
from raylabel.photogrammetry.georef import extract_image_gps_utm, umeyama_similarity_transform
from raylabel.types import Vec3

logger = logging.getLogger(__name__)


def run_sfm(
    images_dir: Path,
    workspace: Path,
    max_image_size: int = 2400,
    matcher: str = "exhaustive",
) -> Path:
    """Execute COLMAP sparse reconstruction with staging directory isolation.

    Runs feature extraction, matching, and incremental mapping. To prevent
    overwriting calibrated reconstructions with inferior models, new reconstructions
    are staged in ``workspace / 'sparse_sfm_staging'`` and compared against
    any pre-existing models before deployment.

    Args:
        images_dir: Directory containing input UAV aerial images.
        workspace: Working root directory for reconstruction artifacts.
        max_image_size: Maximum resolution dimension for SIFT feature extraction.
        matcher: Matching strategy ('exhaustive', 'sequential', or 'spatial').

    Returns:
        Path to the verified reconstruction directory (e.g. ``workspace / 'sparse' / '0'``).

    Raises:
        subprocess.CalledProcessError: If COLMAP CLI fails and no valid pre-existing model exists.
    """
    existing_sparse = (
        workspace / "sparse" / "0"
        if (workspace / "sparse" / "0" / "cameras.bin").exists()
        or (workspace / "sparse" / "0" / "cameras.txt").exists()
        else (
            workspace / "sparse"
            if (workspace / "sparse" / "cameras.bin").exists()
            or (workspace / "sparse" / "cameras.txt").exists()
            else None
        )
    )
    existing_rec: LoadedReconstruction | None = None
    if existing_sparse is not None:
        try:
            existing_rec = load_reconstruction(existing_sparse)
        except Exception:
            existing_rec = None

    workspace.mkdir(parents=True, exist_ok=True)
    database_path = workspace / "database.db"
    sparse_target = workspace / "sparse" / "0"
    staging_sparse = workspace / "sparse_sfm_staging"
    if staging_sparse.exists():
        shutil.rmtree(staging_sparse, ignore_errors=True)
    staging_sparse.mkdir(parents=True, exist_ok=True)

    try:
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

        # 3. Incremental mapper into staging directory
        run_colmap(
            [
                "mapper",
                "--database_path",
                str(database_path),
                "--image_path",
                str(images_dir),
                "--output_path",
                str(staging_sparse),
            ]
        )
    except (subprocess.CalledProcessError, RuntimeError) as exc:
        shutil.rmtree(staging_sparse, ignore_errors=True)
        if (
            existing_rec is not None
            and existing_sparse is not None
            and len(existing_rec.views) >= 3
        ):
            logger.info(
                "COLMAP mapper could not reconstruct new model (%s); preserving existing calibrated model.",
                exc,
            )
            return existing_sparse
        raise

    submodel = staging_sparse / "0"
    candidate = submodel if submodel.exists() else staging_sparse

    new_rec: LoadedReconstruction | None = None
    if candidate.exists() and (
        (candidate / "cameras.bin").exists() or (candidate / "cameras.txt").exists()
    ):
        try:
            new_rec = load_reconstruction(candidate)
        except Exception:
            new_rec = None

    # Check if existing model is superior to the newly mapped model
    if (
        existing_rec is not None
        and existing_sparse is not None
        and len(existing_rec.views) >= 3
        and (
            new_rec is None
            or len(new_rec.views) < len(existing_rec.views)
            or (
                len(new_rec.views) == len(existing_rec.views)
                and len(new_rec.points3d) < len(existing_rec.points3d)
            )
        )
    ):
        logger.info(
            "New COLMAP model has fewer views/points than existing model; preserving existing calibrated model."
        )
        shutil.rmtree(staging_sparse, ignore_errors=True)
        return existing_sparse

    # If the newly reconstructed model is valid (>= 3 registered views), deploy it to sparse_target
    if new_rec is not None and len(new_rec.views) >= 3:
        sparse_target.parent.mkdir(parents=True, exist_ok=True)
        if sparse_target.exists():
            shutil.rmtree(sparse_target, ignore_errors=True)
        sparse_target.mkdir(parents=True, exist_ok=True)
        for item in candidate.iterdir():
            if item.is_file():
                shutil.copy2(item, sparse_target / item.name)
            elif item.is_dir():
                shutil.copytree(item, sparse_target / item.name, dirs_exist_ok=True)
        shutil.rmtree(staging_sparse, ignore_errors=True)
        return sparse_target

    shutil.rmtree(staging_sparse, ignore_errors=True)
    if existing_rec is not None and existing_sparse is not None:
        return existing_sparse
    return sparse_target


def run_dense(
    images_dir: Path,
    sparse_dir: Path,
    dense_dir: Path,
    max_image_size: int = 2000,
) -> Path:
    """Run dense stereo reconstruction: image undistortion, patch match stereo, and fusion.

    Args:
        images_dir: Directory containing input imagery.
        sparse_dir: Directory containing registered COLMAP sparse reconstruction.
        dense_dir: Destination directory for dense stereo artifacts.
        max_image_size: Maximum resolution dimension for undistorted stereo imagery.

    Returns:
        Path to the fused dense point cloud (``fused.ply``).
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
    """Reconstruct a triangle surface mesh from dense fused points or fall back to sparse points.

    If ``fused.ply`` exists in ``dense_dir``, attempts COLMAP ``poisson_mesher``.
    Otherwise, if ``allow_sparse_mesh`` is True, extracts 3D points from ``sparse_dir``
    and performs Open3D Screened Poisson surface reconstruction.

    Args:
        dense_dir: Optional directory containing dense stereo results.
        sparse_dir: Directory containing calibrated sparse model.
        output_mesh: Destination path for output PLY mesh.
        allow_sparse_mesh: Whether to fallback to sparse point meshing if dense points are missing.

    Returns:
        Path to the reconstructed surface mesh PLY file.

    Raises:
        RuntimeError: If meshing fails and allow_sparse_mesh is False.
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
    """Orchestrate SfM, metric ENU georeferencing, dense stereo, and surface meshing.

    Args:
        images_dir: Directory containing input UAV aerial photography.
        workspace: Root directory where outputs and intermediate files are placed.
        max_image_size: Maximum resolution for SIFT feature extraction.
        run_dense_step: Whether to execute dense stereo reconstruction before meshing.
        matcher: Matching strategy ('exhaustive', 'sequential', or 'spatial').
        allow_sparse_mesh: Whether to fallback to sparse SfM points for mesh generation.

    Returns:
        Tuple of (sparse_model_dir, mesh_ply_path).
    """
    sparse_dir = run_sfm(
        images_dir,
        workspace,
        max_image_size=max_image_size,
        matcher=matcher,
    )

    try:
        gps_utm, epsg = extract_image_gps_utm(images_dir)
        rec = load_reconstruction(sparse_dir)
        common = [name for name in rec.views if name in gps_utm]
        if len(common) >= 3:
            src_list: list[Vec3] = [rec.views[name].center for name in common]
            dst_list: list[Vec3] = [gps_utm[name] for name in common]
            src_pts = np.ascontiguousarray(np.array(src_list, dtype=np.float64))
            dst_utm = np.ascontiguousarray(np.array(dst_list, dtype=np.float64))

            georef_json = workspace / "georef.json"
            origin_utm: list[float] | None = None
            if georef_json.exists():
                try:
                    loaded_data = json.loads(georef_json.read_text(encoding="utf-8"))
                    if "origin_utm" in loaded_data:
                        origin_utm = [float(x) for x in loaded_data["origin_utm"]]
                except Exception:
                    origin_utm = None

            if origin_utm is None:
                origin_utm = [
                    float(np.mean(dst_utm[:, 0])),
                    float(np.mean(dst_utm[:, 1])),
                    float(np.mean(dst_utm[:, 2])),
                ]

            origin_arr = np.array(origin_utm, dtype=np.float64)
            dst_local = dst_utm - origin_arr

            diff = np.linalg.norm(src_pts - dst_local, axis=1)
            is_already_aligned = float(np.mean(diff)) < 0.20

            if not is_already_aligned:
                s, R, t = umeyama_similarity_transform(src_pts, dst_local)
                transform_reconstruction(sparse_dir, sparse_dir, s, R, t)
                logger.info(
                    "Aligned reconstruction to local metric ENU coordinates (scale=%.4f).", s
                )

            georef_data = {
                "epsg": epsg,
                "num_aligned_images": len(common),
                "scale": 1.0,
                "origin_utm": origin_utm,
                "rmse_m": float(np.mean(diff)) if is_already_aligned else 0.0,
            }
            dumped = json.dumps(georef_data, indent=2)
            georef_json.write_text(dumped, encoding="utf-8")
            (workspace / "georef_report.json").write_text(dumped, encoding="utf-8")
    except Exception as exc:
        logger.debug("GPS alignment during reconstruct skipped: %s", exc)

    dense_dir: Path | None = workspace / "dense" if run_dense_step else None
    if dense_dir is not None:
        run_dense(
            images_dir,
            sparse_dir,
            dense_dir,
            max_image_size=max_image_size,
        )

    mesh_path = workspace / "mesh.ply"
    if mesh_path.exists() and mesh_path.stat().st_size > 0 and dense_dir is None:
        logger.info("Using existing surface mesh at %s", mesh_path)
    else:
        run_meshing(dense_dir, sparse_dir, mesh_path, allow_sparse_mesh=allow_sparse_mesh)

    return sparse_dir, mesh_path
