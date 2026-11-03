# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""COLMAP adapter: Camera intrinsics wrapping pycolmap, reconstruction IO, and CLI runner."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pycolmap  # type: ignore[import-untyped]

from raylabel.camera import PinholeIntrinsics, View
from raylabel.types import (
    Mat3,
    Points2D,
    Points3D,
    UInt8Image,
    Vec3,
    as_points2d,
    as_points3d,
)

pc: Any = pycolmap


class ColmapIntrinsics:
    """Intrinsics adapter wrapping a pycolmap Camera."""

    def __init__(self, camera: Any) -> None:
        self._camera: Any = camera

    @property
    def camera(self) -> Any:
        return self._camera

    @property
    def width(self) -> int:
        return int(self._camera.width)

    @property
    def height(self) -> int:
        return int(self._camera.height)

    def cam_from_img(self, uv: Points2D) -> Points2D:
        pts = as_points2d(uv)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        res = self._camera.cam_from_img(pts)
        return np.ascontiguousarray(np.asarray(res, dtype=np.float64))

    def img_from_cam(self, xy: Points2D) -> Points2D:
        pts = as_points2d(xy)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        # pycolmap 4.2 img_from_cam takes (N, 3) 3D camera coordinates (x, y, z)
        pts_3d = np.column_stack([pts, np.ones(len(pts), dtype=np.float64)])
        res = self._camera.img_from_cam(pts_3d, check_cheirality=False)
        return np.ascontiguousarray(np.asarray(res, dtype=np.float64))


@dataclass(slots=True)
class LoadedReconstruction:
    views: dict[str, View]
    points3d: Points3D
    point_colors: UInt8Image


def load_reconstruction(model_dir: Path) -> LoadedReconstruction:
    """Load a COLMAP sparse reconstruction directory (containing cameras, images, points3D)."""
    p = Path(model_dir)
    target = (
        p / "0" if (p / "0" / "cameras.bin").exists() or (p / "0" / "cameras.txt").exists() else p
    )
    if (
        not (target / "cameras.bin").exists()
        and not (target / "cameras.txt").exists()
        and not (p / "cameras.bin").exists()
        and not (p / "cameras.txt").exists()
    ):
        raise FileNotFoundError(f"No COLMAP cameras.bin/cameras.txt found in {model_dir}")

    rec: Any = pc.Reconstruction(str(target))
    views: dict[str, View] = {}
    reg_ids = set(rec.reg_image_ids())
    for img_id in reg_ids:
        img: Any = rec.images[img_id]
        pose: Any = img.cam_from_world()
        r_mat = pose.rotation.matrix()
        R: Mat3 = np.ascontiguousarray(np.asarray(r_mat, dtype=np.float64))
        t: Vec3 = np.ascontiguousarray(np.asarray(pose.translation, dtype=np.float64))
        cam: Any = rec.cameras[img.camera_id]
        intr = ColmapIntrinsics(cam)
        name = str(img.name)
        views[name] = View(name=name, R=R, t=t, intrinsics=intr, image_id=int(img_id))

    if rec.points3D:
        xyz_list = [p.xyz for p in rec.points3D.values()]
        rgb_list = [p.color for p in rec.points3D.values()]
        pts3d: Points3D = np.ascontiguousarray(np.array(xyz_list, dtype=np.float64))
        cols: UInt8Image = np.ascontiguousarray(np.array(rgb_list, dtype=np.uint8))
    else:
        pts3d = np.zeros((0, 3), dtype=np.float64)
        cols = np.zeros((0, 3), dtype=np.uint8)
    return LoadedReconstruction(views=views, points3d=pts3d, point_colors=cols)


def save_synthetic_reconstruction(
    model_dir: Path,
    views: list[View],
    points3d: Points3D,
    colors: UInt8Image | None = None,
) -> Path:
    """Save views and 3D points as a valid COLMAP reconstruction (.bin files)."""
    rec: Any = pc.Reconstruction()
    cam_id_map: dict[tuple[int, int, str], int] = {}
    next_cam_id = 1

    for v_idx, view in enumerate(views):
        img_id = view.image_id if view.image_id > 0 else v_idx + 1
        intr = view.intrinsics

        if isinstance(intr, ColmapIntrinsics):
            cam = intr.camera
            cam_id = int(cam.camera_id)
            if not rec.exists_camera(cam_id):
                rec.add_camera_with_trivial_rig(cam)
        elif isinstance(intr, PinholeIntrinsics):
            key = (
                intr.width,
                intr.height,
                f"{intr.fx:.2f}_{intr.fy:.2f}_{intr.cx:.2f}_{intr.cy:.2f}",
            )
            if key not in cam_id_map:
                cam = pc.Camera(
                    model="PINHOLE",
                    width=intr.width,
                    height=intr.height,
                    params=[float(intr.fx), float(intr.fy), float(intr.cx), float(intr.cy)],
                    camera_id=next_cam_id,
                )
                rec.add_camera_with_trivial_rig(cam)
                cam_id_map[key] = next_cam_id
                next_cam_id += 1
            cam_id = cam_id_map[key]
        else:
            w, h = intr.width, intr.height
            key = (w, h, "generic")
            if key not in cam_id_map:
                cam = pc.Camera(
                    model="PINHOLE",
                    width=w,
                    height=h,
                    params=[float(max(w, h)), float(max(w, h)), float(w) / 2.0, float(h) / 2.0],
                    camera_id=next_cam_id,
                )
                rec.add_camera_with_trivial_rig(cam)
                cam_id_map[key] = next_cam_id
                next_cam_id += 1
            cam_id = cam_id_map[key]

        img: Any = pc.Image(view.name, camera_id=cam_id, image_id=img_id)
        rot: Any = pc.Rotation3d(np.ascontiguousarray(view.R))
        pose: Any = pc.Rigid3d(rot, np.ascontiguousarray(view.t))
        rec.add_image_with_trivial_frame(img, pose)

    pts = as_points3d(points3d)
    if colors is not None and len(colors) == len(pts):
        cols = np.ascontiguousarray(colors.astype(np.uint8))
    else:
        cols = np.full((len(pts), 3), 128, dtype=np.uint8)
    for i in range(len(pts)):
        rec.add_point3D(pts[i], pc.Track(), cols[i])

    out_dir = Path(model_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rec.write(str(out_dir))
    return out_dir


def transform_reconstruction(
    model_dir: Path,
    out_dir: Path,
    scale: float,
    rotation: Mat3,
    translation: Vec3,
) -> Path:
    """Apply a 3D similarity transform (s, R, t) to a reconstruction and save to out_dir."""
    p = Path(model_dir)
    target = (
        p / "0" if (p / "0" / "cameras.bin").exists() or (p / "0" / "cameras.txt").exists() else p
    )
    rec: Any = pc.Reconstruction(str(target))
    rot: Any = pc.Rotation3d(np.ascontiguousarray(rotation))
    sim: Any = pc.Sim3d(float(scale), rot, np.ascontiguousarray(translation))
    rec.transform(sim)
    out_dir.mkdir(parents=True, exist_ok=True)
    rec.write(str(out_dir))
    return out_dir


def find_colmap_binary() -> str:
    """Find the COLMAP binary executable in PATH or conda/pixi environment."""
    found = shutil.which("colmap")
    if found:
        return found
    prefix = Path(sys.prefix)
    candidates = [
        prefix / "Library" / "bin" / "colmap.exe",
        prefix / "Library" / "bin" / "colmap.bat",
        prefix / "bin" / "colmap.exe",
        prefix / "bin" / "colmap",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "colmap"


def run_colmap(args: Sequence[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    """Invoke the COLMAP binary in the pixi environment."""
    colmap_bin = find_colmap_binary()
    cmd = [colmap_bin, *args]
    env = os.environ.copy()
    lib_bin = str(Path(sys.prefix) / "Library" / "bin")
    if lib_bin not in env.get("PATH", ""):
        env["PATH"] = f"{lib_bin};{env.get('PATH', '')}"
    res = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env)
    if check and res.returncode != 0:
        raise subprocess.CalledProcessError(
            returncode=res.returncode,
            cmd=cmd,
            output=res.stdout,
            stderr=res.stderr,
        )
    return res
