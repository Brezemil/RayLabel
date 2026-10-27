"""Camera views: poses, pixel rays and projection.

Pose convention (COLMAP): ``x_cam = R @ X_world + t`` ("cam_from_world"). The camera
centre in world coordinates is ``C = -R^T t``.

Lens models are delegated to an :class:`Intrinsics` implementation (in production the
pycolmap adapter), which maps between *image pixels* and *normalised camera-plane
coordinates* ``(x/z, y/z)`` including distortion and the perspective divide.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from raylabel.types import BoolMask, Mat3, Points2D, Points3D, Vec3, as_points2d, as_points3d


class Intrinsics(Protocol):
    """Lens model: pixels <-> normalised image-plane coordinates."""

    @property
    def width(self) -> int: ...

    @property
    def height(self) -> int: ...

    def cam_from_img(self, uv: Points2D) -> Points2D:
        """Undistort pixels to normalised coordinates ``(x/z, y/z)``."""
        ...

    def img_from_cam(self, xy: Points2D) -> Points2D:
        """Distort normalised coordinates ``(x/z, y/z)`` to pixels."""
        ...


def _corner_radius(intr: Intrinsics) -> float:
    w, h = float(intr.width), float(intr.height)
    border = np.array(
        [[0, 0], [w, 0], [w, h], [0, h], [w / 2, 0], [w, h / 2], [w / 2, h], [0, h / 2]],
        dtype=np.float64,
    )
    xy = intr.cam_from_img(border)
    return float(np.max(np.linalg.norm(xy, axis=1)))


@dataclass(slots=True)
class Pose:
    """Rigid 3D transformation between world and camera coordinate systems.

    Follows COLMAP convention: ``p_cam = R @ p_world + t`` ("cam_from_world").
    The camera center in world coordinates is ``C = -R.T @ t``.
    """

    R: Mat3
    t: Vec3

    @property
    def center(self) -> Vec3:
        """Camera optical center in world coordinates: C = -R.T @ t."""
        return np.ascontiguousarray(-(self.R.T @ self.t))

    def cam_from_world(self, pts_world: Points3D) -> Points3D:
        """Transform world coordinates to camera coordinates: p_cam = R @ p_world + t."""
        pts = as_points3d(pts_world)
        return np.ascontiguousarray(pts @ self.R.T + self.t)

    def world_from_cam(self, pts_cam: Points3D) -> Points3D:
        """Transform camera coordinates to world coordinates: p_world = R.T @ (p_cam - t)."""
        pts = as_points3d(pts_cam)
        return np.ascontiguousarray((pts - self.t) @ self.R)


@dataclass(slots=True)
class CameraSpec:
    """Camera specification pairing rigid 3D pose with lens intrinsics model."""

    pose: Pose
    intrinsics: Intrinsics
    domain_scale: float = 1.25
    _max_radius: float = field(default=-1.0, init=False, repr=False)

    @property
    def width(self) -> int:
        return self.intrinsics.width

    @property
    def height(self) -> int:
        return self.intrinsics.height

    @property
    def center(self) -> Vec3:
        return self.pose.center

    @property
    def max_radius(self) -> float:
        if self._max_radius < 0:
            self._max_radius = _corner_radius(self.intrinsics) * self.domain_scale
        return self._max_radius

    def pixel_rays_world(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Compute world-space ray origins and unit directions through pixels uv."""
        pts = as_points2d(uv)
        xy = self.intrinsics.cam_from_img(pts)
        d_cam = np.column_stack([xy, np.ones(len(xy), dtype=np.float64)])
        d_cam /= np.linalg.norm(d_cam, axis=1, keepdims=True)
        d_world = d_cam @ self.pose.R
        origins = np.broadcast_to(self.center, d_world.shape).copy()
        return origins, np.ascontiguousarray(d_world)

    def project_world(self, pts_world: Points3D) -> tuple[Points2D, BoolMask]:
        """Project world points to pixel coordinates."""
        cam = self.pose.cam_from_world(pts_world)
        z = cam[:, 2]
        valid = z > 1e-9
        xy = np.full((len(cam), 2), np.nan, dtype=np.float64)
        xy[valid] = cam[valid, :2] / z[valid, None]
        r = np.linalg.norm(np.nan_to_num(xy, nan=np.inf), axis=1)
        valid &= r <= self.max_radius
        uv = np.full((len(cam), 2), np.nan, dtype=np.float64)
        if bool(valid.any()):
            uv[valid] = self.intrinsics.img_from_cam(xy[valid])
        valid &= np.isfinite(uv).all(axis=1)
        return uv, valid


@dataclass(slots=True)
class View:
    """A registered image: name, pose and lens model."""

    name: str
    R: Mat3
    t: Vec3
    intrinsics: Intrinsics
    image_id: int = -1
    domain_scale: float = 1.25
    """Projections whose normalised radius exceeds ``domain_scale`` times the radius of the
    image border are rejected: polynomial distortion models are not invertible (and
    diverge) far outside the calibrated field of view."""
    _max_radius: float = field(default=-1.0, init=False, repr=False)

    @property
    def width(self) -> int:
        return self.intrinsics.width

    @property
    def height(self) -> int:
        return self.intrinsics.height

    @property
    def center(self) -> Vec3:
        return -(self.R.T @ self.t)

    @property
    def max_radius(self) -> float:
        if self._max_radius < 0:
            self._max_radius = _corner_radius(self.intrinsics) * self.domain_scale
        return self._max_radius

    def pixel_rays(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """World-space rays through pixels.

        ``d_cam = normalise([x, y, 1])`` with ``(x, y) = cam_from_img(u, v)``;
        ``d_world = R^T d_cam``; origin ``o = C``.

        Returns:
            ``(origins, directions)``, both ``(N, 3)``; directions are unit length.
        """
        pts = as_points2d(uv)
        xy = self.intrinsics.cam_from_img(pts)
        d_cam = np.column_stack([xy, np.ones(len(xy), dtype=np.float64)])
        d_cam /= np.linalg.norm(d_cam, axis=1, keepdims=True)
        d_world = d_cam @ self.R  # == (R^T @ d_cam^T)^T
        origins = np.broadcast_to(self.center, d_world.shape).copy()
        return origins, np.ascontiguousarray(d_world)

    def to_camera(self, points: Points3D) -> Points3D:
        return as_points3d(points) @ self.R.T + self.t

    def project(self, points: Points3D) -> tuple[Points2D, BoolMask]:
        """Project world points to pixels.

        ``x_cam = R X + t``; valid iff ``z > 0`` and the normalised radius lies inside the
        lens model's domain; ``uv = img_from_cam(x/z, y/z)``.

        Returns:
            ``(uv, valid)``. ``uv`` rows for invalid points are NaN.
        """
        cam = self.to_camera(points)
        z = cam[:, 2]
        valid = z > 1e-9
        xy = np.full((len(cam), 2), np.nan, dtype=np.float64)
        xy[valid] = cam[valid, :2] / z[valid, None]
        r = np.linalg.norm(np.nan_to_num(xy, nan=np.inf), axis=1)
        valid &= r <= self.max_radius
        uv = np.full((len(cam), 2), np.nan, dtype=np.float64)
        if bool(valid.any()):
            uv[valid] = self.intrinsics.img_from_cam(xy[valid])
        valid &= np.isfinite(uv).all(axis=1)
        return uv, valid

    def in_image(self, uv: Points2D, margin: float = 0.0) -> BoolMask:
        ok = np.isfinite(uv).all(axis=1)
        u = np.nan_to_num(uv[:, 0], nan=-1e18)
        v = np.nan_to_num(uv[:, 1], nan=-1e18)
        return (
            ok
            & (u >= -margin)
            & (v >= -margin)
            & (u <= self.width + margin)
            & (v <= self.height + margin)
        )

    @property
    def pose(self) -> Pose:
        """Rigid 3D pose of this camera view."""
        return Pose(R=self.R, t=self.t)

    def pixel_rays_world(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Alias of pixel_rays."""
        return self.pixel_rays(uv)

    def project_world(self, points: Points3D) -> tuple[Points2D, BoolMask]:
        """Alias of project."""
        return self.project(points)

    def cam_from_world(self, points: Points3D) -> Points3D:
        """Alias of to_camera: p_cam = R @ p_world + t."""
        return self.to_camera(points)

    def world_from_cam(self, points: Points3D) -> Points3D:
        """Inverse transformation: p_world = R.T @ (p_cam - t)."""
        return self.pose.world_from_cam(points)


@dataclass(frozen=True, slots=True)
class PinholeIntrinsics:
    """Distortion-free pinhole model (used by tests and as a dependency-free fallback)."""

    fx: float
    fy: float
    cx: float
    cy: float
    w: int
    h: int

    @property
    def width(self) -> int:
        return self.w

    @property
    def height(self) -> int:
        return self.h

    def cam_from_img(self, uv: Points2D) -> Points2D:
        pts = as_points2d(uv)
        return np.column_stack([(pts[:, 0] - self.cx) / self.fx, (pts[:, 1] - self.cy) / self.fy])

    def img_from_cam(self, xy: Points2D) -> Points2D:
        pts = as_points2d(xy)
        return np.column_stack([pts[:, 0] * self.fx + self.cx, pts[:, 1] * self.fy + self.cy])

    @property
    def K(self) -> Mat3:
        return np.array(
            [[self.fx, 0.0, self.cx], [0.0, self.fy, self.cy], [0.0, 0.0, 1.0]], dtype=np.float64
        )


def look_at(center: Vec3, target: Vec3, up: Vec3) -> tuple[Mat3, Vec3]:
    """Build a COLMAP ``cam_from_world`` pose (x right, y down, z forward) looking at ``target``."""
    c = np.asarray(center, dtype=np.float64)
    z = np.asarray(target, dtype=np.float64) - c
    z /= np.linalg.norm(z)
    x = np.cross(z, np.asarray(up, dtype=np.float64))
    if np.linalg.norm(x) < 1e-9:
        x = np.cross(z, np.array([0.0, 1.0, 0.0]))
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])  # rows: camera axes expressed in world
    t = -R @ c
    return R, t
