r"""Camera views: poses, pixel rays, and projection geometry.

This module models rigid 3D camera poses, lens intrinsics, and image views
according to the COLMAP photogrammetric coordinate convention.

Rigid Coordinate Conventions:
World points are mapped to camera-frame coordinates via:

$$
\\mathbf{p}_{\\text{cam}} = \\mathbf{R} \\mathbf{p}_{\\text{world}} + \\mathbf{t}
$$

The optical center of the camera in world coordinates is:

$$
\\mathbf{C} = -\\mathbf{R}^T \\mathbf{t}
$$

The inverse transformation from camera to world coordinates is:

$$
\\mathbf{p}_{\\text{world}} = \\mathbf{R}^T (\\mathbf{p}_{\\text{cam}} - \\mathbf{t})
$$

COLMAP Pixel Convention:
The upper-left corner of the upper-left pixel is $(0.0, 0.0)$, and the center
of the upper-left pixel is $(0.5, 0.5)$. Continuous pixel coordinates $(u, v)$
represent physical sensor samples without any half-pixel offsets.

Ray Generation:
Given pixel coordinates $(u, v)$, camera intrinsics unproject them to normalized
camera coordinates $(x_n, y_n) = \\text{cam\\_from\\_img}(u, v)$. The unit-length
direction vector in camera coordinates is:

$$
\\mathbf{d}_{\\text{cam}} = \\frac{(x_n, y_n, 1)^T}{\\|(x_n, y_n, 1)\\|_2}
$$

The world-space ray direction and origin are:

$$
\\mathbf{d}_{\\text{world}} = \\mathbf{R}^T \\mathbf{d}_{\\text{cam}}
$$

$$
\\mathbf{o}_{\\text{world}} = \\mathbf{C}
$$
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from raylabel.types import (
    BoolMask,
    Float64Array,
    Mat3,
    Points2D,
    Points3D,
    Vec3,
    as_points2d,
    as_points3d,
)


class Intrinsics(Protocol):
    """Lens model protocol mapping between pixel and normalized coordinates."""

    @property
    def width(self) -> int:
        """Sensor image width in pixels."""
        ...

    @property
    def height(self) -> int:
        """Sensor image height in pixels."""
        ...

    def cam_from_img(self, uv: Points2D) -> Points2D:
        """Undistort image pixels to normalized coordinates $(x/z, y/z)$."""
        ...

    def img_from_cam(self, xy: Points2D) -> Points2D:
        """Distort normalized coordinates $(x/z, y/z)$ to image pixels."""
        ...


CameraIntrinsics = Intrinsics


def _corner_radius(intr: Intrinsics) -> float:
    """Compute maximum normalized distance of sensor border points from optical axis."""
    w, h = float(intr.width), float(intr.height)
    border = np.array(
        [
            [0.0, 0.0],
            [w, 0.0],
            [w, h],
            [0.0, h],
            [w / 2.0, 0.0],
            [w, h / 2.0],
            [w / 2.0, h],
            [0.0, h / 2.0],
        ],
        dtype=np.float64,
    )
    xy = intr.cam_from_img(border)
    return float(np.max(np.linalg.norm(xy, axis=1)))


def _compute_pixel_rays(
    pose: Pose,
    intr: Intrinsics,
    uv: Points2D,
) -> tuple[Points3D, Points3D]:
    """Compute world-space ray origins and unit directions through pixels uv."""
    pts = as_points2d(uv)
    xy = intr.cam_from_img(pts)
    d_cam = np.column_stack([xy, np.ones(len(xy), dtype=np.float64)])
    d_cam /= np.linalg.norm(d_cam, axis=1, keepdims=True)
    d_world = d_cam @ pose.R  # Equivalent to (pose.R.T @ d_cam.T).T
    origins = np.broadcast_to(pose.center, d_world.shape).copy()
    return origins, np.ascontiguousarray(d_world)


def _project_points(
    pose: Pose,
    intr: Intrinsics,
    pts_world: Points3D,
    max_radius: float,
) -> tuple[Points2D, BoolMask]:
    """Project world points into image pixels and determine valid cheirality."""
    cam = pose.cam_from_world(pts_world)
    z = cam[:, 2]
    valid = z > 1e-9
    xy = np.full((len(cam), 2), np.nan, dtype=np.float64)
    xy[valid] = cam[valid, :2] / z[valid, None]
    r = np.linalg.norm(np.nan_to_num(xy, nan=np.inf), axis=1)
    valid &= r <= max_radius
    uv = np.full((len(cam), 2), np.nan, dtype=np.float64)
    if bool(valid.any()):
        uv[valid] = intr.img_from_cam(xy[valid])
    valid &= np.isfinite(uv).all(axis=1)
    return uv, valid


def _is_in_image(
    uv: Points2D,
    width: int,
    height: int,
    margin: float = 0.0,
) -> BoolMask:
    """Check whether pixel coordinates fall within image dimensions plus margin."""
    ok = np.isfinite(uv).all(axis=1)
    u = np.nan_to_num(uv[:, 0], nan=-1e18)
    v = np.nan_to_num(uv[:, 1], nan=-1e18)
    return ok & (u >= -margin) & (v >= -margin) & (u <= width + margin) & (v <= height + margin)


@dataclass(slots=True)
class Pose:
    """Rigid 3D transformation between world and camera coordinate frames.

    Attributes:
        R: 3x3 orthonormal rotation matrix mapping world to camera vectors.
        t: 3D translation vector from world origin to camera center in camera frame.
    """

    R: Mat3
    t: Vec3

    @property
    def center(self) -> Vec3:
        """Camera optical center in world coordinates: $C = -R^T t$."""
        return np.ascontiguousarray(-(self.R.T @ self.t))

    def cam_from_world(self, pts_world: Points3D) -> Points3D:
        r"""Transform world points to camera coordinates: $p_{\text{cam}} = R p_{\text{world}} + t$."""
        pts = as_points3d(pts_world)
        return np.ascontiguousarray(pts @ self.R.T + self.t)

    def world_to_camera(self, pts_world: Points3D) -> Points3D:
        """Alias of :meth:`cam_from_world`."""
        return self.cam_from_world(pts_world)

    def world_from_cam(self, pts_cam: Points3D) -> Points3D:
        r"""Transform camera points to world coordinates: $p_{\text{world}} = R^T (p_{\text{cam}} - t)$."""
        pts = as_points3d(pts_cam)
        return np.ascontiguousarray((pts - self.t) @ self.R)

    def camera_to_world(self, pts_cam: Points3D) -> Points3D:
        """Alias of :meth:`world_from_cam`."""
        return self.world_from_cam(pts_cam)

    @classmethod
    def from_Rt(cls, R: Mat3, t: Vec3) -> Pose:  # noqa: N802
        """Construct a Pose from a 3x3 rotation matrix and translation vector."""
        return cls(R=np.ascontiguousarray(R), t=np.ascontiguousarray(t))

    from_rt = from_Rt

    @classmethod
    def from_quat_tvec(
        cls,
        qvec: Sequence[float] | Float64Array,
        tvec: Sequence[float] | Float64Array,
    ) -> Pose:
        """Construct a Pose from a Hamilton quaternion (qw, qx, qy, qz) and translation vector."""
        q = np.asarray(qvec, dtype=np.float64)
        w, x, y, z = float(q[0]), float(q[1]), float(q[2]), float(q[3])
        n = np.sqrt(w * w + x * x + y * y + z * z)
        if n > 1e-12:
            w, x, y, z = w / n, x / n, y / n, z / n
        R = np.array(
            [
                [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
                [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
                [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
            ],
            dtype=np.float64,
        )
        t = np.ascontiguousarray(np.asarray(tvec, dtype=np.float64))
        return cls(R=R, t=t)


@dataclass(slots=True)
class CameraSpec:
    """Camera specification pairing rigid 3D pose with lens intrinsics model.

    Attributes:
        pose: Rigid 3D transformation between world and camera coordinates.
        intrinsics: Lens intrinsics model.
        domain_scale: Radial factor beyond image bounds where projections are rejected.
    """

    pose: Pose
    intrinsics: Intrinsics
    domain_scale: float = 1.25
    _max_radius: float = field(default=-1.0, init=False, repr=False)

    @property
    def width(self) -> int:
        """Image width in pixels."""
        return self.intrinsics.width

    @property
    def height(self) -> int:
        """Image height in pixels."""
        return self.intrinsics.height

    @property
    def center(self) -> Vec3:
        """Camera optical center in world coordinates."""
        return self.pose.center

    @property
    def R(self) -> Mat3:
        """Camera orientation rotation matrix."""
        return self.pose.R

    @property
    def t(self) -> Vec3:
        """Camera translation vector."""
        return self.pose.t

    @property
    def max_radius(self) -> float:
        """Maximum valid radial distortion distance in normalized coordinates."""
        if self._max_radius < 0.0:
            self._max_radius = _corner_radius(self.intrinsics) * self.domain_scale
        return self._max_radius

    def cam_from_world(self, pts_world: Points3D) -> Points3D:
        """Transform world points to camera coordinates."""
        return self.pose.cam_from_world(pts_world)

    def world_to_camera(self, pts_world: Points3D) -> Points3D:
        """Alias of :meth:`cam_from_world`."""
        return self.pose.cam_from_world(pts_world)

    def world_from_cam(self, pts_cam: Points3D) -> Points3D:
        """Transform camera points to world coordinates."""
        return self.pose.world_from_cam(pts_cam)

    def camera_to_world(self, pts_cam: Points3D) -> Points3D:
        """Alias of :meth:`world_from_cam`."""
        return self.pose.world_from_cam(pts_cam)

    def pixel_rays_world(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Compute world-space ray origins and unit directions through pixels uv."""
        return _compute_pixel_rays(self.pose, self.intrinsics, uv)

    def pixel_rays(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Alias of :meth:`pixel_rays_world`."""
        return self.pixel_rays_world(uv)

    def project_world(self, pts_world: Points3D) -> tuple[Points2D, BoolMask]:
        """Project world points to pixel coordinates."""
        return _project_points(self.pose, self.intrinsics, pts_world, self.max_radius)

    def project(self, pts_world: Points3D) -> tuple[Points2D, BoolMask]:
        """Alias of :meth:`project_world`."""
        return self.project_world(pts_world)

    def in_image(self, uv: Points2D, margin: float = 0.0) -> BoolMask:
        """Check whether pixel coordinates fall within sensor boundaries."""
        return _is_in_image(uv, self.width, self.height, margin)

    def to_view(self, name: str = "", image_id: int = -1) -> View:
        """Convert this camera specification into a registered View."""
        return View(
            name=name,
            R=self.pose.R,
            t=self.pose.t,
            intrinsics=self.intrinsics,
            image_id=image_id,
            domain_scale=self.domain_scale,
        )

    @classmethod
    def from_view(cls, view: View) -> CameraSpec:
        """Create a CameraSpec from an existing View."""
        return cls(pose=view.pose, intrinsics=view.intrinsics, domain_scale=view.domain_scale)

    @classmethod
    def from_Rt(  # noqa: N802
        cls,
        R: Mat3,
        t: Vec3,
        intrinsics: Intrinsics,
        domain_scale: float = 1.25,
    ) -> CameraSpec:
        """Construct CameraSpec from rotation matrix, translation vector, and intrinsics."""
        return cls(pose=Pose(R=R, t=t), intrinsics=intrinsics, domain_scale=domain_scale)

    from_rt = from_Rt


@dataclass(slots=True)
class View:
    """A registered image view with name, pose, and lens intrinsics.

    Attributes:
        name: Image identifier or filename (e.g. 'DJI_0001.JPG').
        R: 3x3 rotation matrix mapping world to camera frame.
        t: 3D translation vector in camera frame.
        intrinsics: Camera intrinsics lens model.
        image_id: Unique integer identifier assigned by reconstruction engine.
        domain_scale: Radial scale factor for projection validity rejection.
    """

    name: str
    R: Mat3
    t: Vec3
    intrinsics: Intrinsics
    image_id: int = -1
    domain_scale: float = 1.25
    _max_radius: float = field(default=-1.0, init=False, repr=False)

    @property
    def pose(self) -> Pose:
        """Rigid 3D pose of this camera view."""
        return Pose(R=self.R, t=self.t)

    @property
    def width(self) -> int:
        """Sensor image width in pixels."""
        return self.intrinsics.width

    @property
    def height(self) -> int:
        """Sensor image height in pixels."""
        return self.intrinsics.height

    @property
    def center(self) -> Vec3:
        """Camera optical center in world coordinates: $C = -R^T t$."""
        return self.pose.center

    @property
    def max_radius(self) -> float:
        """Maximum radial distortion distance in normalized coordinates."""
        if self._max_radius < 0.0:
            self._max_radius = _corner_radius(self.intrinsics) * self.domain_scale
        return self._max_radius

    def pixel_rays(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Compute world-space ray origins and unit directions through pixels uv."""
        return _compute_pixel_rays(self.pose, self.intrinsics, uv)

    def pixel_rays_world(self, uv: Points2D) -> tuple[Points3D, Points3D]:
        """Alias of :meth:`pixel_rays`."""
        return self.pixel_rays(uv)

    def to_camera(self, points: Points3D) -> Points3D:
        """Transform world points to camera coordinates."""
        return self.pose.cam_from_world(points)

    def cam_from_world(self, points: Points3D) -> Points3D:
        """Alias of :meth:`to_camera`."""
        return self.to_camera(points)

    def world_to_camera(self, points: Points3D) -> Points3D:
        """Alias of :meth:`to_camera`."""
        return self.to_camera(points)

    def world_from_cam(self, points: Points3D) -> Points3D:
        """Transform camera coordinates to world coordinates."""
        return self.pose.world_from_cam(points)

    def camera_to_world(self, points: Points3D) -> Points3D:
        """Alias of :meth:`world_from_cam`."""
        return self.world_from_cam(points)

    def project(self, points: Points3D) -> tuple[Points2D, BoolMask]:
        """Project world points to pixel coordinates."""
        return _project_points(self.pose, self.intrinsics, points, self.max_radius)

    def project_world(self, points: Points3D) -> tuple[Points2D, BoolMask]:
        """Alias of :meth:`project`."""
        return self.project(points)

    def in_image(self, uv: Points2D, margin: float = 0.0) -> BoolMask:
        """Check whether pixel coordinates fall within sensor boundaries."""
        return _is_in_image(uv, self.width, self.height, margin)

    def to_spec(self) -> CameraSpec:
        """Convert this View into a CameraSpec."""
        return CameraSpec.from_view(self)

    @classmethod
    def from_spec(cls, spec: CameraSpec, name: str = "", image_id: int = -1) -> View:
        """Construct a View from a CameraSpec."""
        return spec.to_view(name=name, image_id=image_id)

    @classmethod
    def from_Rt(  # noqa: N802
        cls,
        name: str,
        R: Mat3,
        t: Vec3,
        intrinsics: Intrinsics,
        image_id: int = -1,
        domain_scale: float = 1.25,
    ) -> View:
        """Construct a View directly from rotation and translation arrays."""
        return cls(
            name=name,
            R=np.ascontiguousarray(R),
            t=np.ascontiguousarray(t),
            intrinsics=intrinsics,
            image_id=image_id,
            domain_scale=domain_scale,
        )

    from_rt = from_Rt

    @classmethod
    def from_quat_tvec(
        cls,
        name: str,
        qvec: Sequence[float] | Float64Array,
        tvec: Sequence[float] | Float64Array,
        intrinsics: Intrinsics,
        image_id: int = -1,
        domain_scale: float = 1.25,
    ) -> View:
        """Construct a View from a quaternion and translation vector."""
        p = Pose.from_quat_tvec(qvec, tvec)
        return cls(
            name=name,
            R=p.R,
            t=p.t,
            intrinsics=intrinsics,
            image_id=image_id,
            domain_scale=domain_scale,
        )


@dataclass(frozen=True, slots=True)
class PinholeIntrinsics:
    """Ideal distortion-free pinhole camera model.

    Attributes:
        fx: Focal length in horizontal pixel units.
        fy: Focal length in vertical pixel units.
        cx: Principal point horizontal coordinate in pixels.
        cy: Principal point vertical coordinate in pixels.
        w: Image sensor width in pixels.
        h: Image sensor height in pixels.
    """

    fx: float
    fy: float
    cx: float
    cy: float
    w: int
    h: int

    @property
    def width(self) -> int:
        """Image width in pixels."""
        return self.w

    @property
    def height(self) -> int:
        """Image height in pixels."""
        return self.h

    def cam_from_img(self, uv: Points2D) -> Points2D:
        """Unproject pixels to normalized coordinates $(x/z, y/z)$."""
        pts = as_points2d(uv)
        return np.column_stack([(pts[:, 0] - self.cx) / self.fx, (pts[:, 1] - self.cy) / self.fy])

    def img_from_cam(self, xy: Points2D) -> Points2D:
        """Project normalized coordinates $(x/z, y/z)$ to pixels."""
        pts = as_points2d(xy)
        return np.column_stack([pts[:, 0] * self.fx + self.cx, pts[:, 1] * self.fy + self.cy])

    @property
    def K(self) -> Mat3:
        """3x3 upper-triangular camera calibration matrix."""
        return np.array(
            [[self.fx, 0.0, self.cx], [0.0, self.fy, self.cy], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )


def look_at(center: Vec3, target: Vec3, up: Vec3) -> tuple[Mat3, Vec3]:
    """Construct a COLMAP camera-from-world pose looking from center towards target.

    Follows the standard COLMAP camera orientation:
    - X-axis points to the right.
    - Y-axis points downwards.
    - Z-axis points forward along the optical viewing axis.

    Args:
        center: Optical center coordinates in world space.
        target: Target coordinates in world space.
        up: World up direction vector.

    Returns:
        tuple[Mat3, Vec3]: Orthonormal rotation matrix R and translation vector t.
    """
    c = np.asarray(center, dtype=np.float64)
    z = np.asarray(target, dtype=np.float64) - c
    z /= np.linalg.norm(z)
    x = np.cross(z, np.asarray(up, dtype=np.float64))
    if np.linalg.norm(x) < 1e-9:
        x = np.cross(z, np.array([0.0, 1.0, 0.0], dtype=np.float64))
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    t = -R @ c
    return np.ascontiguousarray(R), np.ascontiguousarray(t)
