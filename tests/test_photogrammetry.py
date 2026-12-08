"""Unit and integration tests for OpenDroneMap (ODM) typed adapters, meshing, and acceptance gates."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from raylabel._typed.o3d import MeshScene, save_mesh
from raylabel._typed.odm import (
    ProjectFrame,
    load_project_frame,
    load_reconstruction,
    resolve_odm_paths,
    save_synthetic_reconstruction,
)
from raylabel._typed.raster import RasterReader, read_geotransform, read_raster_crs
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.camera import (
    FisheyeIntrinsics,
    OpenCVIntrinsics,
    PinholeIntrinsics,
    SimpleRadialIntrinsics,
    View,
    rodrigues_to_rotmat,
)
from raylabel.types import Float64Array, Points2D, Points3D
from tests.synthetic_odm import generate_synthetic_drone_dataset


def test_o3d_mesh_scene_raycasting(tmp_path: Path) -> None:
    """Test Open3D mesh scene loading, bounding box calculation, and raycasting."""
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


def test_odm_aspect_ratio_and_utm_zone_regex(tmp_path: Path) -> None:
    """Verify OpenSfM aspect_ratio, 'UTM zone XXN' parsing, and explicit 0 0 0 coords preservation."""
    coords_z = tmp_path / "coords_zone.txt"
    coords_z.write_text("WGS84 UTM zone 33N\n610860 5277713\n", encoding="utf-8")
    pf_z = load_project_frame(coords_z)
    assert pf_z.epsg == 32633
    assert pf_z.offset_xyz == (610860.0, 5277713.0, 0.0)

    # Explicit 0 0 0 in coords.txt must not be clobbered by legacy georef.json
    explicit_dir = tmp_path / "explicit_zero"
    (explicit_dir / "odm_georeferencing").mkdir(parents=True)
    (explicit_dir / "odm_georeferencing" / "coords.txt").write_text(
        "WGS84 UTM 32N\n0 0 0\n", encoding="utf-8"
    )
    (explicit_dir / "georef.json").write_text(
        json.dumps({"epsg": 32632, "origin_utm": [500000.0, 5200000.0, 100.0]}),
        encoding="utf-8",
    )
    pf_explicit = load_project_frame(explicit_dir)
    assert pf_explicit.offset_xyz == (0.0, 0.0, 0.0)

    # OpenSfM camera with aspect_ratio != 1.0 and no explicit focal_y
    rec_dir = tmp_path / "opensfm_aspect"
    rec_dir.mkdir(parents=True)
    rec_json = [
        {
            "cameras": {
                "cam0": {
                    "projection_type": "perspective",
                    "width": 1000,
                    "height": 800,
                    "focal": 0.9,
                    "aspect_ratio": 1.25,
                }
            },
            "shots": {
                "img_0.jpg": {
                    "camera": "cam0",
                    "rotation": [0.0, 0.0, 0.0],
                    "translation": [0.0, 0.0, 0.0],
                }
            },
            "points": {},
        }
    ]
    (rec_dir / "reconstruction.json").write_text(json.dumps(rec_json), encoding="utf-8")
    rec = load_reconstruction(rec_dir)
    intr = rec.views["img_0.jpg"].intrinsics
    assert isinstance(intr, PinholeIntrinsics)
    assert np.isclose(intr.fx, 900.0)
    assert np.isclose(intr.fy, 900.0 * 1.25)


def test_odm_project_frame_and_paths(tmp_path: Path) -> None:
    """Test ProjectFrame coordinate transformations, coords.txt parsing, and ODM path resolution."""
    # 1. ProjectFrame transformations
    pf = ProjectFrame(
        epsg=32633,
        offset_xyz=(610860.0, 5277713.0, 0.0),
        proj4="+proj=utm +zone=33 +datum=WGS84 +units=m +no_defs",
    )
    assert pf.has_offset()

    pf_zero = ProjectFrame(epsg=32633, offset_xyz=(0.0, 0.0, 0.0))
    assert not pf_zero.has_offset()

    # 2D points to/from UTM
    xy: Points2D = np.array([[10.0, 20.0], [0.0, 0.0]], dtype=np.float64)
    utm_xy = pf.to_utm_xy(xy)
    assert np.allclose(utm_xy, [[610870.0, 5277733.0], [610860.0, 5277713.0]])
    loc_xy = pf.to_local_xy(utm_xy)
    assert np.allclose(loc_xy, xy)

    # 3D points to/from UTM
    xyz: Points3D = np.array([[10.0, 20.0, 30.0], [0.0, 0.0, -5.0]], dtype=np.float64)
    utm_xyz = pf.to_utm_xyz(xyz)
    assert np.allclose(utm_xyz, [[610870.0, 5277733.0, 30.0], [610860.0, 5277713.0, -5.0]])
    loc_xyz = pf.to_local_xyz(utm_xyz)
    assert np.allclose(loc_xyz, xyz)

    # Single vector conversion
    vec: tuple[float, float, float] = (10.0, 20.0, 30.0)
    utm_vec = pf.to_utm_vec3(vec)
    assert utm_vec == (610870.0, 5277733.0, 30.0)

    # Bounds conversion
    bounds_local = (0.0, 0.0, 100.0, 200.0)
    bounds_utm = pf.to_utm_bounds_xy(bounds_local)
    assert bounds_utm == (610860.0, 5277713.0, 610960.0, 5277913.0)

    # 2. Parsing coords.txt
    coords_file = tmp_path / "coords.txt"
    coords_file.write_text("WGS84 UTM 33N\n610860 5277713\n", encoding="utf-8")
    loaded_pf = load_project_frame(coords_file)
    assert loaded_pf.epsg == 32633
    assert loaded_pf.offset_xyz == (610860.0, 5277713.0, 0.0)

    # 3. Path resolution
    odm_dir = tmp_path / "odm_project"
    odm_dir.mkdir()
    (odm_dir / "images").mkdir()
    (odm_dir / "odm_meshing").mkdir()
    (odm_dir / "opensfm").mkdir()
    (odm_dir / "odm_georeferencing").mkdir()
    (odm_dir / "odm_orthophoto").mkdir()

    mesh_f = odm_dir / "odm_meshing" / "odm_mesh.ply"
    mesh_f.touch()
    rec_f = odm_dir / "opensfm" / "reconstruction.json"
    rec_f.write_text("[]", encoding="utf-8")
    coords_f = odm_dir / "odm_georeferencing" / "coords.txt"
    coords_f.write_text("WGS84 UTM 33N\n610860 5277713\n", encoding="utf-8")
    ortho_f = odm_dir / "odm_orthophoto" / "odm_orthophoto.tif"
    ortho_f.touch()

    paths = resolve_odm_paths(odm_dir)
    assert paths.mesh_path == mesh_f
    assert paths.reconstruction_path == rec_f
    assert paths.coords_path == coords_f
    assert paths.images_dir == odm_dir / "images"
    assert paths.ortho_path == ortho_f

    # Fallback to 2.5D mesh when 3D mesh is missing
    mesh_f.unlink()
    mesh_25d = odm_dir / "odm_meshing" / "odm_25dmesh.ply"
    mesh_25d.touch()
    paths_25d = resolve_odm_paths(odm_dir)
    assert paths_25d.mesh_path == mesh_25d


def test_odm_reconstruction_save_load_roundtrip(tmp_path: Path) -> None:
    """Test saving and loading OpenSfM reconstruction across all camera models."""
    rec_dir = tmp_path / "recon_test"

    pinhole = PinholeIntrinsics(fx=800.0, fy=800.0, cx=320.0, cy=240.0, w=640, h=480)
    radial = SimpleRadialIntrinsics(
        focal=600.0, cx=400.0, cy=300.0, k1=-0.05, width=800, height=600
    )
    brown = OpenCVIntrinsics(
        fx=4340.0,
        fy=4340.0,
        cx=2720.6,
        cy=1772.7,
        k1=0.04,
        k2=-0.17,
        p1=0.003,
        p2=-0.001,
        width=5472,
        height=3648,
        k3=0.20,
    )
    fisheye = FisheyeIntrinsics(
        fx=1500.0,
        fy=1500.0,
        cx=2000.0,
        cy=1500.0,
        k1=-0.05,
        k2=0.01,
        width=4000,
        height=3000,
    )

    v1 = View(
        "v1.jpg", R=np.eye(3, dtype=np.float64), t=np.array([1.0, 2.0, 3.0]), intrinsics=pinhole
    )
    v2 = View(
        "v2.jpg",
        R=rodrigues_to_rotmat(np.array([0.1, 0.2, -0.3])),
        t=np.array([4.0, 5.0, 6.0]),
        intrinsics=radial,
    )
    v3 = View(
        "v3.jpg",
        R=rodrigues_to_rotmat(np.array([-0.2, 0.4, 0.1])),
        t=np.array([7.0, 8.0, 9.0]),
        intrinsics=brown,
    )
    v4 = View(
        "v4.jpg",
        R=rodrigues_to_rotmat(np.array([0.3, -0.1, 0.2])),
        t=np.array([10.0, 11.0, 12.0]),
        intrinsics=fisheye,
    )

    pts3d: Points3D = np.array(
        [[0.0, 0.0, 5.0], [1.0, 1.0, 6.0], [-2.0, 3.0, 10.0]], dtype=np.float64
    )
    colors = np.array([[255, 0, 0], [0, 255, 0], [0, 0, 255]], dtype=np.uint8)
    pf = ProjectFrame(
        epsg=32632,
        offset_xyz=(500000.0, 5200000.0, 0.0),
        proj4="+proj=utm +zone=32 +datum=WGS84 +units=m +no_defs",
    )

    save_synthetic_reconstruction(
        rec_dir,
        views=[v1, v2, v3, v4],
        points3d=pts3d,
        colors=colors,
        project_frame=pf,
    )

    rec = load_reconstruction(rec_dir)
    assert len(rec.views) == 4

    for v in (v1, v2, v3, v4):
        loaded_v = rec.views[v.name]
        assert np.allclose(loaded_v.R, v.R, atol=1e-5)
        assert np.allclose(loaded_v.t, v.t, atol=1e-5)
        assert np.allclose(loaded_v.center, v.center, atol=1e-5)
        assert loaded_v.width == v.width
        assert loaded_v.height == v.height

        # Intrinsics projection equivalence at image center
        norm_pt: Points2D = np.array([[0.05, -0.05]], dtype=np.float64)
        uv_orig_res = v.intrinsics.img_from_cam(norm_pt)
        uv_orig = uv_orig_res[0] if isinstance(uv_orig_res, tuple) else uv_orig_res
        uv_load_res = loaded_v.intrinsics.img_from_cam(norm_pt)
        uv_load = uv_load_res[0] if isinstance(uv_load_res, tuple) else uv_load_res
        assert np.allclose(uv_orig, uv_load, atol=1e-3)

    assert len(rec.points3d) == 3
    assert np.allclose(rec.points3d, pts3d, atol=1e-5)

    assert rec.project_frame is not None
    assert rec.project_frame.epsg == 32632
    assert rec.project_frame.offset_xyz == (500000.0, 5200000.0, 0.0)


def test_generate_synthetic_drone_dataset_odm_layout(tmp_path: Path) -> None:
    """Test synthetic drone dataset generator produces canonical ODM directory layout."""
    workspace = tmp_path / "survey"
    paths = generate_synthetic_drone_dataset(workspace, num_images=4, image_size=200)

    images_dir = paths["images"]
    opensfm_dir = paths["sparse"]
    mesh_path = paths["mesh"]
    ortho_path = paths["ortho"]
    ann_dir = paths["annotations"]

    assert images_dir.is_dir()
    assert (opensfm_dir / "reconstruction.json").is_file()
    assert mesh_path.is_file()
    assert ortho_path.is_file()
    assert ann_dir.is_dir()
    assert (workspace / "odm_georeferencing" / "coords.txt").is_file()

    # Verify cleanly constructable via RaycastingEngine.from_odm and UTM-aligned ortho
    engine = RaycastingEngine.from_odm(workspace)
    assert len(engine.views) == 4
    assert engine.scene is not None
    assert engine.project_frame is not None
    assert engine.project_frame.epsg == 32632
    assert engine.project_frame.has_offset()
    gt = read_geotransform(ortho_path)
    assert np.isclose(gt[0], engine.project_frame.offset_xyz[0] - 35.0, atol=1e-3)
    assert np.isclose(gt[3], engine.project_frame.offset_xyz[1] + 35.0, atol=1e-3)


HELENENSCHACHT_DIR = Path(r"C:\Users\emilb\Documents\GitHub\__data\odm_data_helenenschacht")


def _has_helenenschacht() -> bool:
    try:
        return HELENENSCHACHT_DIR.is_dir()
    except OSError:
        return False


HELENENSCHACHT_PRESENT = _has_helenenschacht()


@pytest.mark.skipif(
    not HELENENSCHACHT_PRESENT,
    reason="Real ODM dataset odm_data_helenenschacht not present",
)
def test_helenenschacht_odm_loader_and_gates() -> None:
    """Validate real-world Helenenschacht ODM reconstruction against all 6 acceptance gates."""
    # 1. Load via resolve_odm_paths and load_reconstruction
    paths = resolve_odm_paths(HELENENSCHACHT_DIR)
    assert paths.odm_dir == HELENENSCHACHT_DIR
    rec = load_reconstruction(HELENENSCHACHT_DIR)

    # 2. Verify view count and canonical project frame
    assert len(rec.views) == 176
    assert rec.project_frame is not None
    assert rec.project_frame.epsg == 32633
    assert rec.project_frame.offset_xyz == (610860.0, 5277713.0, 0.0)

    # 3. Gate 3 (Camera centers vs RTK GPS)
    rec_json_path = HELENENSCHACHT_DIR / "opensfm" / "reconstruction.json"
    rec_data = json.loads(rec_json_path.read_text(encoding="utf-8"))
    shots = rec_data[0]["shots"]

    gps_errors: list[float] = []
    for shot_name, shot in shots.items():
        if "gps_position" in shot and shot_name in rec.views:
            gps_pos = np.array(shot["gps_position"], dtype=np.float64)
            view = rec.views[shot_name]
            err = float(np.linalg.norm(view.center - gps_pos))
            gps_errors.append(err)

    assert len(gps_errors) > 0
    median_gps_err = float(np.median(gps_errors))
    assert median_gps_err < 1.0, f"Gate 3 failed: median GPS error {median_gps_err:.3f} m >= 1.0 m"

    # 4. Gate 4 (Image dimensions & orientation)
    images_dir = HELENENSCHACHT_DIR / "images"
    img_files = list(images_dir.glob("*.JPG")) + list(images_dir.glob("*.jpg"))
    assert len(img_files) > 0
    from PIL import Image

    with Image.open(img_files[0]) as im:
        raw_w, raw_h = im.width, im.height
    assert raw_w == 5472
    assert raw_h == 3648

    for view in rec.views.values():
        assert view.width == 5472
        assert view.height == 3648

    # 5. Gate 5 (Orthophoto alignment)
    ortho_path = HELENENSCHACHT_DIR / "odm_orthophoto" / "odm_orthophoto.tif"
    assert ortho_path.exists()
    gt = read_geotransform(ortho_path)
    _, ortho_epsg = read_raster_crs(ortho_path)
    assert ortho_epsg == 32633
    with RasterReader(ortho_path) as rr:
        ortho_w, ortho_h = rr.width, rr.height
    x_min = gt[0]
    x_max = x_min + gt[1] * ortho_w
    y_max = gt[3]
    y_min = y_max + gt[5] * ortho_h

    # Verify bounds contain the UTM-shifted camera centers
    for view in rec.views.values():
        utm_x, utm_y, _ = rec.project_frame.to_utm_vec3(view.center)
        # Margin of 20 m for drone turning / flight borders
        assert x_min - 20.0 <= utm_x <= x_max + 20.0
        assert y_min - 20.0 <= utm_y <= y_max + 20.0

    # 6. Gate 6 (Multi-view GCP raycast & reprojection)
    gcp_file = HELENENSCHACHT_DIR / "GCP" / "gcp_list.txt"
    assert gcp_file.exists()
    lines = [
        line.strip() for line in gcp_file.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    obs_lines = lines[1:]  # skip CRS header line
    assert len(obs_lines) == 35

    gcp_groups: dict[str, list[tuple[str, float, float]]] = {}
    for line in obs_lines:
        parts = line.split()
        if len(parts) >= 7:
            px_x = float(parts[3])
            px_y = float(parts[4])
            img_name = parts[5]
            gcp_id = parts[6]
            gcp_groups.setdefault(gcp_id, []).append((img_name, px_x, px_y))

    assert len(gcp_groups) == 5
    for obs_list in gcp_groups.values():
        assert len(obs_list) == 7

    engine = RaycastingEngine.from_odm(HELENENSCHACHT_DIR)
    spreads: list[float] = []
    reproj_errors: list[float] = []

    for gcp_id, obs_list in gcp_groups.items():
        pts_3d_list: list[Float64Array] = []
        for img_name, px_x, px_y in obs_list:
            view = engine.views[img_name]
            uv: Points2D = np.array([[px_x, px_y]], dtype=np.float64)
            hit_pts, valid = engine.raycast_pixels(view, uv)
            assert bool(valid[0]), f"GCP {gcp_id} raycast missed mesh in {img_name}"
            pts_3d_list.append(hit_pts[0])

        pts_3d_arr = np.array(pts_3d_list, dtype=np.float64)
        centroid_3d = np.mean(pts_3d_arr, axis=0)
        dists = np.linalg.norm(pts_3d_arr - centroid_3d, axis=1)
        spreads.append(float(np.mean(dists)))

        for img_name, px_x, px_y in obs_list:
            view = engine.views[img_name]
            proj_uv, valid_proj = view.project(centroid_3d[None, :])
            assert bool(valid_proj[0]), f"Centroid behind camera {img_name}"
            target_px: Points2D = np.array([[px_x, px_y]], dtype=np.float64)
            diff: Float64Array = proj_uv[0] - target_px[0]
            err = float(np.sqrt(float(np.sum(diff * diff))))
            reproj_errors.append(err)

    mean_spread = float(np.mean(spreads))
    median_reproj_err = float(np.median(reproj_errors))

    assert mean_spread < 0.15, f"Gate 6 failed: mean spread {mean_spread:.3f} m >= 0.15 m"
    assert median_reproj_err < 6.0, (
        f"Gate 6 failed: median reprojection error {median_reproj_err:.3f} px >= 6.0 px"
    )
