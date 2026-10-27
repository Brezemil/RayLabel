"""Unit and geometry tests for photogrammetry, Open3D, and COLMAP typed adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pycolmap  # type: ignore[import-untyped]
import pytest

from raylabel._typed.colmap import (
    ColmapIntrinsics,
    load_reconstruction,
    save_synthetic_reconstruction,
)
from raylabel._typed.exif import read_gps
from raylabel._typed.o3d import MeshScene, poisson_mesh_from_points, save_mesh
from raylabel._typed.raster import RasterReader, raster_size
from raylabel.camera import PinholeIntrinsics, View
from raylabel.photogrammetry.georef import (
    align_reconstruction_to_utm,
    extract_image_gps_utm,
    umeyama_similarity_transform,
    utm_epsg_from_latlon,
    wgs84_to_utm_epsg,
)
from raylabel.photogrammetry.ortho import (
    GeoTransform,
    bilinear_sample_rgb,
    generate_orthomosaic,
)
from raylabel.photogrammetry.pipeline import run_meshing
from raylabel.photogrammetry.sample_data import generate_synthetic_drone_dataset
from raylabel.types import Mat3, Points3D, Vec3

pc: Any = pycolmap


def test_o3d_mesh_scene_raycasting(tmp_path: Path) -> None:
    # Create a box [0, 1] x [0, 1] x [0, 1]
    v = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 0.0, 1.0],
            [1.0, 1.0, 1.0],
            [0.0, 1.0, 1.0],
        ],
        dtype=np.float64,
    )
    t = np.array(
        [
            # Top face (z=1)
            [4, 5, 6],
            [4, 6, 7],
            # Bottom face (z=0)
            [0, 2, 1],
            [0, 3, 2],
        ],
        dtype=np.int64,
    )
    mesh_path = tmp_path / "box.ply"
    save_mesh(mesh_path, v, t)
    assert mesh_path.exists()

    scene = MeshScene(mesh_path)
    min_b, max_b = scene.bounds
    assert np.allclose(min_b, [0.0, 0.0, 0.0], atol=1e-5)
    assert np.allclose(max_b, [1.0, 1.0, 1.0], atol=1e-5)
    assert abs(scene.diagonal - np.sqrt(3.0)) < 1e-4

    # Cast downward ray towards top face
    origins = np.array([[0.5, 0.5, 2.0], [5.0, 5.0, 2.0]], dtype=np.float64)
    dirs = np.array([[0.0, 0.0, -1.0], [0.0, 0.0, -1.0]], dtype=np.float64)

    t_hit, normals = scene.cast_rays_full(origins, dirs)
    # First ray hits at z=1 (distance 1.0 from z=2)
    assert abs(t_hit[0] - 1.0) < 1e-4
    assert np.allclose(normals[0], [0.0, 0.0, 1.0], atol=1e-4)
    # Second ray misses
    assert np.isinf(t_hit[1])

    # Test direct array initialization
    scene2 = MeshScene((v, t))
    t_hit2 = scene2.cast_rays(origins, dirs)
    assert np.allclose(t_hit[:1], t_hit2[:1], atol=1e-4)


def test_poisson_mesh_from_points(tmp_path: Path) -> None:
    pts = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.5, 0.5, 0.5],
        ],
        dtype=np.float64,
    )
    rgb = np.full((len(pts), 3), 200, dtype=np.uint8)
    out_mesh = tmp_path / "poisson.ply"
    res = poisson_mesh_from_points(pts, rgb, out_mesh, depth=6)
    assert res.exists()
    assert res.stat().st_size > 0


def test_colmap_intrinsics_pinhole_and_opencv() -> None:
    # 1. SIMPLE_PINHOLE
    cam_sp = pc.Camera(
        model="SIMPLE_PINHOLE",
        width=640,
        height=480,
        params=[500.0, 320.0, 240.0],
    )
    intr_sp = ColmapIntrinsics(cam_sp)
    assert intr_sp.width == 640
    assert intr_sp.height == 480

    uv = np.array([[320.0, 240.0], [100.0, 150.0]], dtype=np.float64)
    xy = intr_sp.cam_from_img(uv)
    assert np.allclose(xy[0], [0.0, 0.0], atol=1e-6)
    uv_proj = intr_sp.img_from_cam(xy)
    assert np.allclose(uv, uv_proj, atol=1e-6)

    # 2. OPENCV camera model with distortion parameters
    cam_cv = pc.Camera(
        model="OPENCV",
        width=800,
        height=600,
        params=[600.0, 600.0, 400.0, 300.0, 0.05, -0.02, 0.001, -0.001],
    )
    intr_cv = ColmapIntrinsics(cam_cv)
    uv_cv = np.array([[400.0, 300.0], [200.0, 250.0], [600.0, 450.0]], dtype=np.float64)
    xy_cv = intr_cv.cam_from_img(uv_cv)
    uv_cv_proj = intr_cv.img_from_cam(xy_cv)
    assert np.allclose(uv_cv, uv_cv_proj, atol=1e-5)


def test_reconstruction_save_load_roundtrip(tmp_path: Path) -> None:
    model_dir = tmp_path / "sparse"
    intr = PinholeIntrinsics(500.0, 500.0, 320.0, 240.0, 640, 480)
    R: Mat3 = np.eye(3, dtype=np.float64)
    t: Vec3 = np.array([1.0, 2.0, 3.0], dtype=np.float64)
    v1 = View("frame_001.jpg", R, t, intr, image_id=1)
    v2 = View("frame_002.jpg", R, t + np.array([2.0, 0.0, 0.0]), intr, image_id=2)

    pts3d: Points3D = np.array([[0.0, 0.0, 5.0], [1.0, 1.0, 6.0]], dtype=np.float64)
    colors = np.array([[255, 0, 0], [0, 255, 0]], dtype=np.uint8)

    save_synthetic_reconstruction(model_dir, views=[v1, v2], points3d=pts3d, colors=colors)
    assert (model_dir / "cameras.bin").exists() or (model_dir / "cameras.txt").exists()

    rec = load_reconstruction(model_dir)
    assert len(rec.views) == 2
    assert "frame_001.jpg" in rec.views
    assert "frame_002.jpg" in rec.views

    v1_loaded = rec.views["frame_001.jpg"]
    assert np.allclose(v1_loaded.center, v1.center, atol=1e-4)
    assert len(rec.points3d) == 2
    assert np.allclose(rec.points3d, pts3d, atol=1e-4)


def test_utm_epsg_from_latlon() -> None:
    # Zurich: lat 47.37, lon 8.54 -> UTM Zone 32N -> EPSG 32632
    assert utm_epsg_from_latlon(47.37, 8.54) == 32632
    # San Francisco: lat 37.77, lon -122.41 -> UTM Zone 10N -> EPSG 32610
    assert utm_epsg_from_latlon(37.77, -122.41) == 32610
    # Sydney: lat -33.86, lon 151.20 -> UTM Zone 56S -> EPSG 32756
    assert utm_epsg_from_latlon(-33.86, 151.20) == 32756

    with pytest.raises(ValueError):
        utm_epsg_from_latlon(89.0, 0.0)


def test_umeyama_similarity_transform() -> None:
    rng = np.random.RandomState(42)
    src = rng.randn(10, 3)
    # Known ground-truth transformation
    theta = np.pi / 4.0
    R_gt: Mat3 = np.array(
        [
            [np.cos(theta), -np.sin(theta), 0.0],
            [np.sin(theta), np.cos(theta), 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    s_gt = 2.5
    t_gt: Vec3 = np.array([100.0, -50.0, 25.0], dtype=np.float64)

    dst = s_gt * (src @ R_gt.T) + t_gt

    s, R, t = umeyama_similarity_transform(src, dst)
    assert abs(s - s_gt) < 1e-10
    assert np.allclose(R, R_gt, atol=1e-10)
    assert np.allclose(t, t_gt, atol=1e-10)


def test_bilinear_sample_rgb() -> None:
    # Create simple 2x2 image
    img = np.array(
        [
            [[10, 20, 30], [50, 60, 70]],
            [[90, 100, 110], [130, 140, 150]],
        ],
        dtype=np.uint8,
    )
    # Sampling at center of pixel (0, 0) in COLMAP convention is uv = (0.5, 0.5)
    uv_center = np.array([[0.5, 0.5]], dtype=np.float64)
    c00 = bilinear_sample_rgb(img, uv_center)
    assert np.allclose(c00[0], [10, 20, 30])

    # Midpoint between (0.5, 0.5) and (1.5, 0.5) is (1.0, 0.5) -> average of [10,20,30] and [50,60,70]
    uv_mid = np.array([[1.0, 0.5]], dtype=np.float64)
    c_mid = bilinear_sample_rgb(img, uv_mid)
    assert np.allclose(c_mid[0], [30, 40, 50])


def test_generate_synthetic_drone_dataset_and_ortho(tmp_path: Path) -> None:
    workspace = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(workspace, num_images=4, image_size=200)

    images_dir = res["images"]
    sparse_dir = res["sparse"]
    mesh_path = res["mesh"]
    annotations_dir = res["annotations"]

    assert images_dir.exists()
    assert sparse_dir.exists()
    assert mesh_path.exists()
    assert annotations_dir.exists()

    image_files = list(images_dir.glob("*.jpg"))
    assert len(image_files) == 4

    # Verify EXIF GPS fix on rendered images
    gps0 = read_gps(image_files[0])
    assert gps0 is not None
    assert abs(gps0.latitude - 47.3769) < 0.1
    assert abs(gps0.longitude - 8.5417) < 0.1

    # Verify COLMAP reconstruction
    rec = load_reconstruction(sparse_dir)
    assert len(rec.views) == 4
    assert len(rec.points3d) > 0

    # Verify sidecar JSON
    sidecar_files = list(annotations_dir.glob("*.json"))
    assert len(sidecar_files) >= 1

    # Test GPS extraction and reconstruction alignment
    coords, epsg = extract_image_gps_utm(images_dir)
    assert len(coords) == 4
    assert epsg == 32632

    out_aligned = workspace / "sparse_utm"
    georef_json = workspace / "georef.json"
    n_aligned = align_reconstruction_to_utm(
        sparse_dir,
        images_dir,
        out_aligned,
        georef_json,
    )
    assert n_aligned == 4
    assert out_aligned.exists()

    # Test true orthophoto and DSM generation
    ortho_tif = workspace / "ortho.tif"
    out_ortho, out_dsm = generate_orthomosaic(
        workspace=workspace,
        output_tif=ortho_tif,
        resolution=0.5,
        mesh_path=mesh_path,
        sparse_dir=sparse_dir,
        images_dir=images_dir,
    )
    assert out_ortho.exists()
    assert out_dsm.exists()

    w, h = raster_size(out_ortho)
    assert w > 10 and h > 10
    with RasterReader(out_ortho) as rr:
        assert rr.bands == 4
        rgb = rr.read_rgb(0, 0, 10, 10)
        assert rgb.shape == (10, 10, 3)

    # Test sparse meshing fallback in pipeline
    out_mesh = workspace / "sparse_mesh.ply"
    mesh_res = run_meshing(dense_dir=None, sparse_dir=sparse_dir, output_mesh=out_mesh)
    assert mesh_res.exists()


def test_geotransform_pixel_to_map_roundtrip() -> None:
    gt = GeoTransform(x_origin=500000.0, y_origin=5200000.0, dx=0.05, dy=0.05)

    # 1. Scalar coordinates
    x0, y0 = gt.pixel_to_map(0.0, 0.0)
    assert np.isclose(x0, 500000.025)
    assert np.isclose(y0, 5200000.0 - 0.025)

    c0, r0 = gt.map_to_pixel(x0, y0)
    assert np.isclose(c0, 0.0)
    assert np.isclose(r0, 0.0)

    # Subpixel coordinates
    col_in = 123.456
    row_in = 789.012
    mx, my = gt.pixel_to_map(col_in, row_in)
    col_out, row_out = gt.map_to_pixel(mx, my)
    assert np.isclose(col_out, col_in)
    assert np.isclose(row_out, row_in)

    # 2. Vectorized 1D arrays
    cols = np.array([0.0, 10.0, 100.5, 512.75], dtype=np.float64)
    rows = np.array([0.0, 20.0, 200.5, 256.25], dtype=np.float64)
    xs, ys = gt.pixel_to_map(cols, rows)
    cols_rec, rows_rec = gt.map_to_pixel(xs, ys)
    assert np.allclose(cols_rec, cols, atol=1e-8)
    assert np.allclose(rows_rec, rows, atol=1e-8)

    # 3. from_gdal tuple (x0, dx, rot_x, y0, rot_y, -dy)
    gdal_gt = (500000.0, 0.05, 0.0, 5200000.0, 0.0, -0.05)
    gt_from_gdal = GeoTransform.from_gdal(gdal_gt)
    assert gt_from_gdal.x_origin == 500000.0
    assert gt_from_gdal.y_origin == 5200000.0
    assert gt_from_gdal.dx == 0.05
    assert gt_from_gdal.dy == 0.05


def test_wgs84_to_utm_epsg_zones() -> None:
    # Alias check
    assert wgs84_to_utm_epsg is utm_epsg_from_latlon

    # Zurich, Switzerland: lat 47.3769, lon 8.5417 -> Zone 32N (32632)
    assert wgs84_to_utm_epsg(47.3769, 8.5417) == 32632

    # Sydney, Australia: lat -33.8688, lon 151.2093 -> Zone 56S (32756)
    assert wgs84_to_utm_epsg(-33.8688, 151.2093) == 32756

    # Prime meridian: lon 0.0 -> Zone 31N (32631)
    assert wgs84_to_utm_epsg(51.5074, 0.0) == 32631

    # Latitude out of bounds
    with pytest.raises(ValueError, match="bounds"):
        wgs84_to_utm_epsg(85.0, 0.0)
    with pytest.raises(ValueError, match="bounds"):
        wgs84_to_utm_epsg(-85.0, 0.0)
