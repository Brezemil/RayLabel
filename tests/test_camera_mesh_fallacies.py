"""Regression tests for Fallacies F1 (camera distortion/look_at), F2 (MeshScene precision), and F3 (ODM I/O)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from raylabel._typed.o3d import MeshScene, save_mesh
from raylabel._typed.odm import load_reconstruction, save_synthetic_reconstruction
from raylabel.camera import (
    FisheyeIntrinsics,
    OpenCVIntrinsics,
    PinholeIntrinsics,
    Pose,
    SimpleRadialIntrinsics,
    View,
    look_at,
)


def test_f1_barrel_distortion_foldover_rejected() -> None:
    """Extreme out-of-FOV 3D points must be rejected instead of folding back inside image bounds."""
    intr = OpenCVIntrinsics(
        fx=300.0,
        fy=300.0,
        cx=500.0,
        cy=500.0,
        k1=-0.35,
        k2=0.05,
        p1=0.0,
        p2=0.0,
        width=1000,
        height=1000,
    )
    pose = Pose(R=np.eye(3, dtype=np.float64), t=np.zeros(3, dtype=np.float64))
    view = View(name="barrel.jpg", R=pose.R, t=pose.t, intrinsics=intr)

    # Point 0: valid in-FOV point; Points 1 & 2: beyond radial foldover where r*(1+k1*r^2+k2*r^4) folds
    pts_world = np.array(
        [
            [0.2, 0.1, 1.0],
            [1.6, 0.0, 1.0],
            [2.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    uv, valid = view.project(pts_world)
    assert bool(valid[0])
    assert np.isfinite(uv[0]).all()
    assert not bool(valid[1])
    assert not bool(valid[2])
    assert np.all(np.isnan(uv[1:]))

    # SimpleRadialIntrinsics barrel foldover
    sr_intr = SimpleRadialIntrinsics(
        focal=400.0, cx=500.0, cy=500.0, k1=-0.35, width=1000, height=1000
    )
    sr_view = View(name="sr.jpg", R=pose.R, t=pose.t, intrinsics=sr_intr)
    sr_uv, sr_valid = sr_view.project(
        np.array([[0.15, 0.1, 1.0], [1.5, 0.0, 1.0]], dtype=np.float64)
    )
    assert bool(sr_valid[0])
    assert not bool(sr_valid[1])
    assert np.all(np.isnan(sr_uv[1]))

    # FisheyeIntrinsics barrel foldover
    fe_intr = FisheyeIntrinsics(
        fx=400.0, fy=400.0, cx=500.0, cy=500.0, k1=-0.35, k2=0.05, width=1000, height=1000
    )
    fe_view = View(name="fe.jpg", R=pose.R, t=pose.t, intrinsics=fe_intr)
    pts_fe = np.array([[0.2, 0.1, 1.0], [5.0, 0.0, 1.0]], dtype=np.float64)
    uv_fe_3d, valid_fe_3d = fe_intr.img_from_cam(pts_fe)
    assert bool(valid_fe_3d[0])
    assert not bool(valid_fe_3d[1])
    assert np.all(np.isnan(uv_fe_3d[1]))

    uv_fe_proj, valid_fe_proj = fe_view.project(pts_fe)
    assert bool(valid_fe_proj[0])
    assert not bool(valid_fe_proj[1])
    assert np.all(np.isnan(uv_fe_proj[1]))


def test_f1_damped_newton_roundtrip_and_invalid_pixels() -> None:
    """Damped Newton undistortion round-trips < 1e-6 px and sets out-of-domain pixels to NaN."""
    pose = Pose(R=np.eye(3, dtype=np.float64), t=np.zeros(3, dtype=np.float64))

    # 1. OpenCVIntrinsics (roundtrip with k3, and foldover/out-of-domain rejection with k1=-0.35, k2=0.05)
    ocv_k3 = OpenCVIntrinsics(
        fx=1200.0,
        fy=1200.0,
        cx=600.0,
        cy=450.0,
        k1=-0.35,
        k2=0.05,
        p1=0.002,
        p2=-0.001,
        width=1200,
        height=900,
        k3=0.01,
    )
    xy_in = np.array([[0.0, 0.0], [0.25, -0.15], [-0.3, 0.2]], dtype=np.float64)
    uv_dist_k3 = ocv_k3.img_from_cam(xy_in)
    xy_rec_k3 = ocv_k3.cam_from_img(uv_dist_k3)
    uv_rec_k3 = ocv_k3.img_from_cam(xy_rec_k3)
    assert float(np.max(np.abs(uv_rec_k3 - uv_dist_k3))) < 1e-6

    ocv = OpenCVIntrinsics(
        fx=1200.0,
        fy=1200.0,
        cx=600.0,
        cy=450.0,
        k1=-0.35,
        k2=0.05,
        p1=0.002,
        p2=-0.001,
        width=1200,
        height=900,
        k3=0.0,
    )
    uv_dist = ocv.img_from_cam(xy_in)
    xy_rec = ocv.cam_from_img(uv_dist)
    uv_rec = ocv.img_from_cam(xy_rec)
    assert float(np.max(np.abs(uv_rec - uv_dist))) < 1e-6

    # Far outer pixel beyond monotonic radial limit must yield NaN in cam_from_img & pixel_rays
    uv_mixed_ocv = np.vstack([uv_dist, np.array([[600.0 + 1200.0 * 2.0, 450.0 + 1200.0 * 2.0]])])
    xy_mixed_ocv = ocv.cam_from_img(uv_mixed_ocv)
    assert np.isfinite(xy_mixed_ocv[:3]).all()
    assert np.all(np.isnan(xy_mixed_ocv[3]))
    _, dirs_ocv = View(name="ocv", R=pose.R, t=pose.t, intrinsics=ocv).pixel_rays(uv_mixed_ocv)
    assert np.allclose(np.linalg.norm(dirs_ocv[:3], axis=1), 1.0, atol=1e-12)
    assert np.all(np.isnan(dirs_ocv[3]))

    # 2. SimpleRadialIntrinsics
    sr = SimpleRadialIntrinsics(focal=1000.0, cx=500.0, cy=500.0, k1=-0.35, width=1000, height=1000)
    uv_sr = sr.img_from_cam(xy_in)
    xy_sr_rec = sr.cam_from_img(uv_sr)
    uv_sr_rec = sr.img_from_cam(xy_sr_rec)
    assert float(np.max(np.abs(uv_sr_rec - uv_sr))) < 1e-6

    # rd = 0.8 exceeds peak distorted radius (~0.6506) for k1 = -0.35 -> singular / non-convergent
    uv_mixed_sr = np.vstack([uv_sr, np.array([[500.0 + 800.0, 500.0], [np.nan, 500.0]])])
    xy_mixed_sr = sr.cam_from_img(uv_mixed_sr)
    assert np.isfinite(xy_mixed_sr[:3]).all()
    assert np.all(np.isnan(xy_mixed_sr[3]))
    assert np.all(np.isnan(xy_mixed_sr[4]))
    _, dirs_sr = View(name="sr", R=pose.R, t=pose.t, intrinsics=sr).pixel_rays(uv_mixed_sr)
    assert np.allclose(np.linalg.norm(dirs_sr[:3], axis=1), 1.0, atol=1e-12)
    assert np.all(np.isnan(dirs_sr[3:]))

    # 3. FisheyeIntrinsics
    fe = FisheyeIntrinsics(
        fx=1000.0, fy=1000.0, cx=500.0, cy=500.0, k1=-0.35, k2=0.0, width=1000, height=1000
    )
    uv_fe = fe.img_from_cam(xy_in)
    assert not isinstance(uv_fe, tuple)
    xy_fe_rec, valid_fe = fe.cam_from_img(uv_fe)
    assert bool(valid_fe.all())
    uv_fe_rec = fe.img_from_cam(xy_fe_rec)
    assert not isinstance(uv_fe_rec, tuple)
    assert float(np.max(np.abs(uv_fe_rec - uv_fe))) < 1e-6

    # theta_d = 0.8 exceeds peak distorted angle (~0.6506) -> invalid
    uv_mixed_fe = np.vstack([uv_fe, np.array([[500.0 + 800.0, 500.0]])])
    xy_mixed_fe, valid_mixed_fe = fe.cam_from_img(uv_mixed_fe)
    assert bool(valid_mixed_fe[:3].all())
    assert not bool(valid_mixed_fe[3])
    assert np.all(np.isnan(xy_mixed_fe[3]))
    _, dirs_fe = View(name="fe", R=pose.R, t=pose.t, intrinsics=fe).pixel_rays(uv_mixed_fe)
    assert np.allclose(np.linalg.norm(dirs_fe[:3], axis=1), 1.0, atol=1e-12)
    assert np.all(np.isnan(dirs_fe[3]))


def test_f1_look_at_y_axis_singularity() -> None:
    """look_at along +Y and -Y with up=[0, 1, 0] produces valid orthonormal R without NaNs."""
    center = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    up = np.array([0.0, 1.0, 0.0], dtype=np.float64)

    for target_y in (10.0, -10.0):
        target = np.array([0.0, target_y, 0.0], dtype=np.float64)
        R, t = look_at(center, target, up)
        assert np.isfinite(R).all()
        assert np.isfinite(t).all()
        assert np.allclose(R @ R.T, np.eye(3), atol=1e-12)
        assert np.isclose(np.linalg.det(R), 1.0, atol=1e-12)
        expected_z = np.array([0.0, np.sign(target_y), 0.0], dtype=np.float64)
        assert np.allclose(R[2], expected_z, atol=1e-12)


def test_f2_utm_mesh_precision_and_non_unit_directions(tmp_path: Path) -> None:
    """MeshScene achieves < 1e-4 m precision at UTM coordinates and handles non-unit/invalid rays."""
    x0, y0, z0 = 610860.1234, 5277713.5678, 450.123456
    verts = np.array(
        [
            [x0 - 10.0, y0 - 10.0, z0],
            [x0 + 10.0, y0 - 10.0, z0],
            [x0 + 10.0, y0 + 10.0, z0],
            [x0 - 10.0, y0 + 10.0, z0],
        ],
        dtype=np.float64,
    )
    tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int64)
    scene = MeshScene((verts, tris))

    # Original vertices remain in float64 world coordinates
    assert scene.vertices.dtype == np.float64
    assert np.allclose(scene.vertices[0], [x0 - 10.0, y0 - 10.0, z0], atol=1e-12)

    expected_dist = 100.0
    origins = np.array(
        [
            [x0 + 0.25, y0 - 0.5, z0 + expected_dist],
            [x0 + 0.25, y0 - 0.5, z0 + expected_dist],
            [x0 + 0.25, y0 - 0.5, z0 + expected_dist],
            [x0 + 0.25, y0 - 0.5, z0 + expected_dist],
        ],
        dtype=np.float64,
    )
    directions = np.array(
        [
            [0.0, 0.0, -1.0],  # unit ray
            [0.0, 0.0, -5.0],  # non-unit ray -> must still return Euclidean distance 100.0
            [0.0, 0.0, 0.0],  # zero-length -> must return inf
            [np.nan, 0.0, -1.0],  # NaN -> must return inf
        ],
        dtype=np.float64,
    )
    t_hit = scene.cast_rays(origins, directions)
    assert abs(float(t_hit[0]) - expected_dist) < 1e-4
    assert abs(float(t_hit[1]) - expected_dist) < 1e-4
    assert np.isinf(t_hit[2])
    assert np.isinf(t_hit[3])

    t_full, normals = scene.cast_rays_full(origins, directions)
    assert abs(float(t_full[0]) - expected_dist) < 1e-4
    assert abs(float(t_full[1]) - expected_dist) < 1e-4
    assert np.isinf(t_full[2]) and np.isinf(t_full[3])
    assert np.allclose(np.abs(normals[0]), [0.0, 0.0, 1.0], atol=1e-5)
    assert np.allclose(normals[2:], 0.0)

    # File-path loading branch also shifts origin properly
    ply_path = save_mesh(
        tmp_path / "local_quad.ply",
        verts - np.array([[x0, y0, z0]]),
        tris,
    )
    file_scene = MeshScene(ply_path)
    t_file = file_scene.cast_rays(
        np.array([[0.0, 0.0, 50.0]], dtype=np.float64),
        np.array([[0.0, 0.0, -3.0]], dtype=np.float64),
    )
    assert abs(float(t_file[0]) - 50.0) < 1e-4


def test_f3_load_largest_subreconstruction_and_camera_dedup(tmp_path: Path) -> None:
    """load_reconstruction picks largest shot-count block; save keeps distinct camera intrinsics."""
    # 1. Multi-sub-reconstruction selection
    rec_file = tmp_path / "reconstruction.json"
    multi_rec = [
        {
            "cameras": {
                "cam_small": {
                    "projection_type": "perspective",
                    "width": 1000,
                    "height": 1000,
                    "focal": 1.0,
                }
            },
            "shots": {
                "s1.jpg": {
                    "camera": "cam_small",
                    "rotation": [0.0, 0.0, 0.0],
                    "translation": [0.0, 0.0, 0.0],
                }
            },
            "points": {},
        },
        {
            "cameras": {
                "cam_large": {
                    "projection_type": "perspective",
                    "width": 2000,
                    "height": 1500,
                    "focal": 0.8,
                }
            },
            "shots": {
                f"l{i}.jpg": {
                    "camera": "cam_large",
                    "rotation": [0.0, 0.0, 0.0],
                    "translation": [float(i), 0.0, 0.0],
                }
                for i in range(3)
            },
            "points": {},
        },
    ]
    rec_file.write_text(json.dumps(multi_rec), encoding="utf-8")
    loaded = load_reconstruction(rec_file)
    assert set(loaded.views.keys()) == {"l0.jpg", "l1.jpg", "l2.jpg"}
    assert loaded.views["l0.jpg"].width == 2000

    # 2. Save two cameras with identical (w, h, proj_type, fx) but different k1 and cx
    R = np.eye(3, dtype=np.float64)
    t = np.zeros(3, dtype=np.float64)
    intr_a = OpenCVIntrinsics(
        fx=1200.0,
        fy=1200.0,
        cx=1000.0,
        cy=750.0,
        k1=-0.10,
        k2=0.01,
        p1=0.0,
        p2=0.0,
        width=2000,
        height=1500,
    )
    intr_b = OpenCVIntrinsics(
        fx=1200.0,
        fy=1205.0,
        cx=1015.0,
        cy=750.0,
        k1=-0.25,
        k2=0.01,
        p1=0.0,
        p2=0.0,
        width=2000,
        height=1500,
    )
    intr_pinhole_a = PinholeIntrinsics(fx=1200.0, fy=1200.0, cx=1000.0, cy=750.0, w=2000, h=1500)
    intr_pinhole_b = PinholeIntrinsics(fx=1200.0, fy=1200.0, cx=1020.0, cy=750.0, w=2000, h=1500)

    views = [
        View(name="img_a.jpg", R=R, t=t, intrinsics=intr_a),
        View(name="img_b.jpg", R=R, t=t, intrinsics=intr_b),
        View(name="img_pa.jpg", R=R, t=t, intrinsics=intr_pinhole_a),
        View(name="img_pb.jpg", R=R, t=t, intrinsics=intr_pinhole_b),
    ]
    out_json = save_synthetic_reconstruction(
        tmp_path / "dedup_rec",
        views=views,
        points3d=np.array([[0.0, 0.0, 5.0]], dtype=np.float64),
    )
    raw_saved = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(raw_saved[0]["cameras"]) == 4

    reloaded = load_reconstruction(out_json)
    intr_ra = reloaded.views["img_a.jpg"].intrinsics
    intr_rb = reloaded.views["img_b.jpg"].intrinsics
    intr_rpa = reloaded.views["img_pa.jpg"].intrinsics
    intr_rpb = reloaded.views["img_pb.jpg"].intrinsics
    assert isinstance(intr_ra, OpenCVIntrinsics)
    assert isinstance(intr_rb, OpenCVIntrinsics)
    assert isinstance(intr_rpa, PinholeIntrinsics)
    assert isinstance(intr_rpb, PinholeIntrinsics)
    assert abs(intr_ra.k1 - (-0.10)) < 1e-6
    assert abs(intr_rb.k1 - (-0.25)) < 1e-6
    assert abs(intr_ra.cx - 1000.0) < 1e-4
    assert abs(intr_rb.cx - 1015.0) < 1e-4
    assert abs(intr_rpa.cx - 1000.0) < 1e-4
    assert abs(intr_rpb.cx - 1020.0) < 1e-4


def test_project_unbounded_fov_domain_still_enforces_barrel_monotonicity() -> None:
    """Unbounded projection projects off-frame pinhole vertices for ref_area while still blocking barrel foldover."""
    pinhole = PinholeIntrinsics(fx=100.0, fy=100.0, cx=50.0, cy=50.0, w=100, h=100)
    pose = Pose(R=np.eye(3, dtype=np.float64), t=np.zeros(3, dtype=np.float64))
    view_p = View(name="pin.jpg", R=pose.R, t=pose.t, intrinsics=pinhole)
    # Normalized radius = 1.5 > 1.25 * sqrt(0.5^2 + 0.5^2) = 0.884
    far_pt = np.array([[1.5, 0.0, 1.0]], dtype=np.float64)
    _, ok_bounded = view_p.project(far_pt, enforce_fov_domain=True)
    uv_unbounded, ok_unbounded = view_p.project(far_pt, enforce_fov_domain=False)
    assert not bool(ok_bounded[0])
    assert bool(ok_unbounded[0])
    assert np.allclose(uv_unbounded[0], [200.0, 50.0], atol=1e-6)

    # Strong negative-k1 barrel lens must STILL reject beyond monotonic turnaround!
    barrel = OpenCVIntrinsics(
        fx=300.0,
        fy=300.0,
        cx=500.0,
        cy=500.0,
        k1=-0.35,
        k2=0.05,
        p1=0.0,
        p2=0.0,
        width=1000,
        height=1000,
    )
    view_b = View(name="barrel.jpg", R=pose.R, t=pose.t, intrinsics=barrel)
    _, ok_fold = view_b.project(
        np.array([[2.0, 0.0, 1.0]], dtype=np.float64), enforce_fov_domain=False
    )
    assert not bool(ok_fold[0])
