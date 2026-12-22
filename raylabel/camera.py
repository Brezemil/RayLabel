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

    def cam_from_img(self, uv: Points2D) -> Points2D | tuple[Points2D, BoolMask]:
        """Undistort image pixels to normalized coordinates $(x/z, y/z)$."""
        ...

    def img_from_cam(self, xy: Points2D) -> Points2D | tuple[Points2D, BoolMask]:
        """Distort normalized coordinates $(x/z, y/z)$ to image pixels."""
        ...


CameraIntrinsics = Intrinsics


def _monotonic_radial_limit(
    k1: float,
    k2: float = 0.0,
    k3: float = 0.0,
    k4: float = 0.0,
    max_r: float = 10.0,
) -> float:
    """Compute maximum normalized radius before radial distortion becomes non-monotonic."""
    coeffs = [9.0 * k4, 7.0 * k3, 5.0 * k2, 3.0 * k1, 1.0]
    if all(abs(c) < 1e-15 for c in coeffs[:-1]):
        return max_r
    roots = np.asarray(np.roots(coeffs), dtype=np.complex128)
    mask = (np.abs(np.imag(roots)) < 1e-10) & (np.real(roots) > 0.0)
    if not bool(np.any(mask)):
        return max_r
    r_root = float(np.sqrt(np.min(np.real(roots[mask]))))
    return min(max_r, 0.98 * r_root)


def _monotonic_fisheye_theta_limit(k1: float, k2: float = 0.0) -> float:
    """Compute maximum incidence angle theta (rad) before fisheye distortion folds over."""
    coeffs = [5.0 * k2, 3.0 * k1, 1.0]
    if abs(coeffs[0]) < 1e-15 and abs(coeffs[1]) < 1e-15:
        return 1.55
    roots = np.asarray(np.roots(coeffs), dtype=np.complex128)
    mask = (np.abs(np.imag(roots)) < 1e-10) & (np.real(roots) > 0.0)
    if not bool(np.any(mask)):
        return 1.55
    theta_root = float(np.sqrt(np.min(np.real(roots[mask]))))
    return min(1.55, 0.98 * theta_root)


def _effective_max_radius(intr: Intrinsics, max_radius: float) -> float:
    """Clamp max_radius to the monotonic radial distortion domain of intr."""
    if isinstance(intr, SimpleRadialIntrinsics):
        return min(max_radius, _monotonic_radial_limit(intr.k1))
    if isinstance(intr, OpenCVIntrinsics):
        return min(max_radius, _monotonic_radial_limit(intr.k1, intr.k2, intr.k3, intr.k4))
    if isinstance(intr, FisheyeIntrinsics):
        theta_limit = _monotonic_fisheye_theta_limit(intr.k1, intr.k2)
        return min(max_radius, float(np.tan(theta_limit)))
    return max_radius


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
    res = intr.cam_from_img(border)
    xy = res[0] if isinstance(res, tuple) else res
    norms = np.linalg.norm(xy, axis=1)
    finite_norms = norms[np.isfinite(norms)]
    if len(finite_norms) == 0:
        return _effective_max_radius(intr, 10.0)
    return float(np.max(finite_norms))


def _compute_pixel_rays(
    pose: Pose,
    intr: Intrinsics,
    uv: Points2D,
) -> tuple[Points3D, Points3D]:
    """Compute world-space ray origins and unit directions through pixels uv."""
    pts = as_points2d(uv)
    if len(pts) == 0:
        return np.zeros((0, 3), dtype=np.float64), np.zeros((0, 3), dtype=np.float64)
    res = intr.cam_from_img(pts)
    if isinstance(res, tuple):
        xy, valid_mask = res
        xy = xy.copy()
        if not bool(valid_mask.all()):
            xy[~valid_mask] = np.nan
    else:
        xy = res
    d_cam = np.column_stack([xy, np.ones(len(xy), dtype=np.float64)])
    norms = np.linalg.norm(d_cam, axis=1, keepdims=True)
    ok = np.isfinite(norms[:, 0]) & (norms[:, 0] > 1e-12)
    d_cam_norm = np.full_like(d_cam, np.nan)
    if bool(np.any(ok)):
        d_cam_norm[ok] = d_cam[ok] / norms[ok]
    d_world = d_cam_norm @ pose.R  # Equivalent to (pose.R.T @ d_cam.T).T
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
    eff_max_radius = _effective_max_radius(intr, max_radius)
    valid &= r <= eff_max_radius
    uv = np.full((len(cam), 2), np.nan, dtype=np.float64)
    if bool(valid.any()):
        res = intr.img_from_cam(xy[valid])
        if isinstance(res, tuple):
            uv[valid] = res[0]
            valid[valid] &= res[1]
        else:
            uv[valid] = res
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

    def project(
        self, points: Points3D, *, enforce_fov_domain: bool = True
    ) -> tuple[Points2D, BoolMask]:
        """Project world points to pixel coordinates."""
        limit = self.max_radius if enforce_fov_domain else 10.0
        return _project_points(self.pose, self.intrinsics, points, limit)

    def project_world(
        self, points: Points3D, *, enforce_fov_domain: bool = True
    ) -> tuple[Points2D, BoolMask]:
        """Alias of :meth:`project`."""
        return self.project(points, enforce_fov_domain=enforce_fov_domain)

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


def _solve_radial_newton(
    target: Float64Array,
    k1: float,
    k2: float,
    limit: float,
) -> tuple[Float64Array, BoolMask]:
    """Solve x * (1 + k1*x^2 + k2*x^4) = target via damped Newton-Raphson."""
    finite_in = np.isfinite(target)
    target_safe = np.where(finite_in, target, 0.0)
    x = target_safe.copy()
    max_step = 0.5
    tol = 1e-11

    for _ in range(25):
        x2 = x * x
        x4 = x2 * x2
        f = x * (1.0 + k1 * x2 + k2 * x4) - target_safe
        res_norm = np.abs(f)
        active = finite_in & (res_norm > tol)
        if not bool(np.any(active)):
            break
        df = 1.0 + 3.0 * k1 * x2 + 5.0 * k2 * x4
        good_df = active & (np.abs(df) > 1e-12)
        step = np.zeros_like(x)
        step[good_df] = f[good_df] / df[good_df]
        step = np.clip(step, -max_step, max_step)

        x_next = x - step
        for _ in range(4):
            xn2 = x_next * x_next
            xn4 = xn2 * xn2
            f_next = x_next * (1.0 + k1 * xn2 + k2 * xn4) - target_safe
            worse = good_df & (~np.isfinite(f_next) | (np.abs(f_next) > res_norm))
            if not bool(np.any(worse)):
                break
            step = np.where(worse, 0.5 * step, step)
            x_next = x - step

        xn2 = x_next * x_next
        xn4 = xn2 * xn2
        f_try = x_next * (1.0 + k1 * xn2 + k2 * xn4) - target_safe
        accept = good_df & np.isfinite(f_try) & (np.abs(f_try) <= res_norm)
        x = np.where(accept, x_next, x)

    x2_end = x * x
    x4_end = x2_end * x2_end
    res_end = np.abs(x * (1.0 + k1 * x2_end + k2 * x4_end) - target_safe)
    valid: BoolMask = (
        finite_in & np.isfinite(x) & (res_end <= 1e-4) & (np.abs(x) <= limit) & (x >= 0.0)
    )
    return x, np.ascontiguousarray(valid, dtype=np.bool_)


@dataclass(frozen=True, slots=True)
class SimpleRadialIntrinsics:
    """Simple radial camera model with single focal length and radial distortion parameter k1.

    Normalized coordinates $(x_n, y_n)$ are distorted via:

    $$
    r^2 = x_n^2 + y_n^2
    $$

    $$
    x_d = x_n (1 + k_1 r^2)
    $$

    $$
    y_d = y_n (1 + k_1 r^2)
    $$
    """

    focal: float
    cx: float
    cy: float
    k1: float
    width: int
    height: int

    @property
    def fx(self) -> float:
        """Horizontal focal length in pixels."""
        return self.focal

    @property
    def fy(self) -> float:
        """Vertical focal length in pixels."""
        return self.focal

    def cam_from_img(self, uv: Points2D) -> Points2D:
        """Undistort image pixels to normalized coordinates $(x/z, y/z)$."""
        pts = as_points2d(uv)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        xd = (pts[:, 0] - self.cx) / self.focal
        yd = (pts[:, 1] - self.cy) / self.focal
        rd = np.hypot(xd, yd)
        r_limit = _monotonic_radial_limit(self.k1)
        r, valid = _solve_radial_newton(rd, self.k1, 0.0, r_limit)
        scale = np.where(rd > 1e-8, r / np.where(rd > 1e-8, rd, 1.0), 1.0)
        xy = as_points2d(np.column_stack([xd * scale, yd * scale]))
        if not bool(valid.all()):
            xy[~valid] = np.nan
        return xy

    def img_from_cam(self, xy: Points2D) -> Points2D:
        """Distort normalized coordinates $(x/z, y/z)$ to image pixels."""
        pts = as_points2d(xy)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        xn = pts[:, 0]
        yn = pts[:, 1]
        r2 = xn * xn + yn * yn
        radial = 1.0 + self.k1 * r2
        u = self.focal * (xn * radial) + self.cx
        v = self.focal * (yn * radial) + self.cy
        return as_points2d(np.column_stack([u, v]))

    @property
    def K(self) -> Mat3:
        """3x3 upper-triangular camera calibration matrix."""
        return np.array(
            [[self.focal, 0.0, self.cx], [0.0, self.focal, self.cy], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )


@dataclass(frozen=True, slots=True)
class OpenCVIntrinsics:
    """OpenCV / Brown-Conrady camera model with radial and tangential distortion.

    Distortion maps normalized coordinates $(x_n, y_n)$ via:

    $$
    r^2 = x_n^2 + y_n^2
    $$

    $$
    r_{\\text{radial}} = 1 + k_1 r^2 + k_2 r^4 + k_3 r^6
    $$

    $$
    \\delta_x = 2 p_1 x_n y_n + p_2 (r^2 + 2 x_n^2)
    $$

    $$
    \\delta_y = p_1 (r^2 + 2 y_n^2) + 2 p_2 x_n y_n
    $$

    $$
    x_d = x_n r_{\\text{radial}} + \\delta_x
    $$

    $$
    y_d = y_n r_{\\text{radial}} + \\delta_y
    $$
    """

    fx: float
    fy: float
    cx: float
    cy: float
    k1: float
    k2: float
    p1: float
    p2: float
    width: int
    height: int
    k3: float = 0.0
    k4: float = 0.0
    b2: float = 0.0

    def _residual(
        self,
        xn: Float64Array,
        yn: Float64Array,
        xd: Float64Array,
        yd: Float64Array,
    ) -> tuple[Float64Array, Float64Array]:
        r2 = xn * xn + yn * yn
        r4 = r2 * r2
        r6 = r4 * r2
        r8 = r4 * r4
        radial = 1.0 + self.k1 * r2 + self.k2 * r4 + self.k3 * r6 + self.k4 * r8
        dx = 2.0 * self.p1 * xn * yn + self.p2 * (r2 + 2.0 * xn * xn)
        dy = self.p1 * (r2 + 2.0 * yn * yn) + 2.0 * self.p2 * xn * yn
        return xn * radial + dx - xd, yn * radial + dy - yd

    def cam_from_img(self, uv: Points2D) -> Points2D:
        """Undistort image pixels to normalized coordinates $(x/z, y/z)$."""
        pts = as_points2d(uv)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        yd = (pts[:, 1] - self.cy) / self.fy
        xd = (pts[:, 0] - self.cx - self.b2 * yd) / self.fx
        finite_in = np.isfinite(xd) & np.isfinite(yd)
        xd_safe = np.where(finite_in, xd, 0.0)
        yd_safe = np.where(finite_in, yd, 0.0)
        xn = xd_safe.copy()
        yn = yd_safe.copy()
        r_limit = _monotonic_radial_limit(self.k1, self.k2, self.k3, self.k4)
        max_step = 0.5
        tol = 1e-11

        for _ in range(25):
            r2 = xn * xn + yn * yn
            r4 = r2 * r2
            r6 = r4 * r2
            r8 = r4 * r4
            radial = 1.0 + self.k1 * r2 + self.k2 * r4 + self.k3 * r6 + self.k4 * r8
            drad_dr2 = self.k1 + 2.0 * self.k2 * r2 + 3.0 * self.k3 * r4 + 4.0 * self.k4 * r6

            dx = 2.0 * self.p1 * xn * yn + self.p2 * (r2 + 2.0 * xn * xn)
            dy = self.p1 * (r2 + 2.0 * yn * yn) + 2.0 * self.p2 * xn * yn

            fx_val = xn * radial + dx - xd_safe
            fy_val = yn * radial + dy - yd_safe
            res_norm = np.hypot(fx_val, fy_val)
            active = finite_in & (res_norm > tol)
            if not bool(np.any(active)):
                break

            j00 = radial + 2.0 * xn * xn * drad_dr2 + 2.0 * self.p1 * yn + 6.0 * self.p2 * xn
            j01 = 2.0 * xn * yn * drad_dr2 + 2.0 * self.p1 * xn + 2.0 * self.p2 * yn
            j10 = j01
            j11 = radial + 2.0 * yn * yn * drad_dr2 + 6.0 * self.p1 * yn + 2.0 * self.p2 * xn

            det = j00 * j11 - j01 * j10
            good_det = active & (np.abs(det) > 1e-12)
            step_x = np.zeros_like(xn)
            step_y = np.zeros_like(yn)
            step_x[good_det] = (
                j11[good_det] * fx_val[good_det] - j01[good_det] * fy_val[good_det]
            ) / det[good_det]
            step_y[good_det] = (
                -j10[good_det] * fx_val[good_det] + j00[good_det] * fy_val[good_det]
            ) / det[good_det]

            step_norm = np.hypot(step_x, step_y)
            too_big = step_norm > max_step
            if bool(np.any(too_big)):
                cap_scale = np.where(too_big, max_step / np.where(too_big, step_norm, 1.0), 1.0)
                step_x = step_x * cap_scale
                step_y = step_y * cap_scale

            xn_next = xn - step_x
            yn_next = yn - step_y
            for _ in range(4):
                fx_try, fy_try = self._residual(xn_next, yn_next, xd_safe, yd_safe)
                res_try = np.hypot(fx_try, fy_try)
                worse = good_det & (~np.isfinite(res_try) | (res_try > res_norm))
                if not bool(np.any(worse)):
                    break
                step_x = np.where(worse, 0.5 * step_x, step_x)
                step_y = np.where(worse, 0.5 * step_y, step_y)
                xn_next = xn - step_x
                yn_next = yn - step_y

            fx_try, fy_try = self._residual(xn_next, yn_next, xd_safe, yd_safe)
            res_try = np.hypot(fx_try, fy_try)
            accept = good_det & np.isfinite(res_try) & (res_try <= res_norm)
            xn = np.where(accept, xn_next, xn)
            yn = np.where(accept, yn_next, yn)

        fx_end, fy_end = self._residual(xn, yn, xd_safe, yd_safe)
        res_end = np.hypot(fx_end, fy_end)
        r_end = np.hypot(xn, yn)
        valid = finite_in & np.isfinite(r_end) & (res_end <= 1e-4) & (r_end <= r_limit)
        xy = as_points2d(np.column_stack([xn, yn]))
        if not bool(valid.all()):
            xy[~valid] = np.nan
        return xy

    def img_from_cam(self, xy: Points2D) -> Points2D:
        """Distort normalized coordinates $(x/z, y/z)$ to image pixels."""
        pts = as_points2d(xy)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        xn = pts[:, 0]
        yn = pts[:, 1]
        r2 = xn * xn + yn * yn
        r4 = r2 * r2
        r6 = r4 * r2
        r8 = r4 * r4
        radial = 1.0 + self.k1 * r2 + self.k2 * r4 + self.k3 * r6 + self.k4 * r8
        dx = 2.0 * self.p1 * xn * yn + self.p2 * (r2 + 2.0 * xn * xn)
        dy = self.p1 * (r2 + 2.0 * yn * yn) + 2.0 * self.p2 * xn * yn
        xd = xn * radial + dx
        yd = yn * radial + dy
        u = self.fx * xd + self.b2 * yd + self.cx
        v = self.fy * yd + self.cy
        return as_points2d(np.column_stack([u, v]))

    @property
    def K(self) -> Mat3:
        """3x3 upper-triangular camera calibration matrix."""
        return np.array(
            [[self.fx, self.b2, self.cx], [0.0, self.fy, self.cy], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )


@dataclass(frozen=True, slots=True)
class FisheyeIntrinsics:
    """OpenSfM equidistant fisheye camera model with radial distortion (k1, k2)."""

    fx: float
    fy: float
    cx: float
    cy: float
    k1: float
    k2: float
    width: int
    height: int

    def img_from_cam(self, xy: Points2D | Points3D) -> tuple[Points2D, BoolMask] | Points2D:
        """Project camera-frame points to distorted pixel coordinates."""
        pts = np.asarray(xy, dtype=np.float64)
        if len(pts) == 0:
            uv_empty = np.zeros((0, 2), dtype=np.float64)
            return (uv_empty, np.zeros(0, dtype=np.bool_)) if pts.shape[1] == 3 else uv_empty
        is_3d = pts.shape[1] == 3
        if is_3d:
            valid = pts[:, 2] > 1e-6
            z_safe = np.where(valid, pts[:, 2], 1.0)
            xn = pts[:, 0] / z_safe
            yn = pts[:, 1] / z_safe
        else:
            valid = np.ones(len(pts), dtype=np.bool_)
            xn = pts[:, 0]
            yn = pts[:, 1]
        r = np.hypot(xn, yn)
        theta = np.arctan(r)
        theta_limit = _monotonic_fisheye_theta_limit(self.k1, self.k2)
        valid &= np.isfinite(theta) & (theta <= theta_limit)
        theta2 = theta * theta
        theta4 = theta2 * theta2
        theta_d = theta * (1.0 + self.k1 * theta2 + self.k2 * theta4)
        scale = np.where(r > 1e-8, theta_d / np.where(r > 1e-8, r, 1.0), 1.0)
        u = self.fx * (xn * scale) + self.cx
        v = self.fy * (yn * scale) + self.cy
        uv = as_points2d(np.column_stack([u, v]))
        if not bool(valid.all()):
            uv[~valid] = np.nan
        return (uv, valid) if is_3d else uv

    def cam_from_img(self, uv: Points2D) -> tuple[Points2D, BoolMask]:
        """Undistort image pixels to normalized coordinates $(x/z, y/z)$."""
        pts = as_points2d(uv)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64), np.zeros(0, dtype=np.bool_)
        xd = (pts[:, 0] - self.cx) / self.fx
        yd = (pts[:, 1] - self.cy) / self.fy
        theta_d = np.hypot(xd, yd)
        theta_limit = _monotonic_fisheye_theta_limit(self.k1, self.k2)
        theta, valid = _solve_radial_newton(theta_d, self.k1, self.k2, theta_limit)
        r = np.tan(np.clip(theta, -theta_limit, theta_limit))
        scale = np.where(theta_d > 1e-8, r / np.where(theta_d > 1e-8, theta_d, 1.0), 1.0)
        xy = as_points2d(np.column_stack([xd * scale, yd * scale]))
        if not bool(valid.all()):
            xy[~valid] = np.nan
        return xy, valid

    @property
    def K(self) -> Mat3:
        """3x3 upper-triangular camera calibration matrix."""
        return np.array(
            [[self.fx, 0.0, self.cx], [0.0, self.fy, self.cy], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )


def rodrigues_to_rotmat(rvec: Float64Array) -> Mat3:
    r"""Convert a 3-element Rodrigues angle-axis vector to a 3x3 orthonormal rotation matrix.

    OpenSfM represents camera orientations as an angle-axis rotation vector
    $\mathbf{r} = [r_x, r_y, r_z]^T$, where the angle of rotation is $\theta = \|\mathbf{r}\|_2$
    and the unit axis of rotation is $\mathbf{k} = \mathbf{r} / \theta$.

    The rotation matrix is computed via Rodrigues' formula:

    $$
    \mathbf{R} = \mathbf{I} + \sin\theta [\mathbf{k}]_\times + (1 - \cos\theta) [\mathbf{k}]_\times^2
    $$

    Args:
        rvec: 3-element rotation vector.

    Returns:
        3x3 orthonormal rotation matrix.
    """
    r = np.asarray(rvec, dtype=np.float64).ravel()
    theta = float(np.linalg.norm(r))
    if theta < 1e-12:
        return np.eye(3, dtype=np.float64)
    k = r / theta
    kx, ky, kz = float(k[0]), float(k[1]), float(k[2])
    k_cross = np.array(
        [
            [0.0, -kz, ky],
            [kz, 0.0, -kx],
            [-ky, kx, 0.0],
        ],
        dtype=np.float64,
    )
    s = np.sin(theta)
    c = np.cos(theta)
    R = np.eye(3, dtype=np.float64) + s * k_cross + (1.0 - c) * (k_cross @ k_cross)
    return np.ascontiguousarray(R, dtype=np.float64)


def rotmat_to_rodrigues(R: Mat3) -> Vec3:
    r"""Convert a 3x3 orthonormal rotation matrix to a 3-element Rodrigues angle-axis vector.

    Computes $\theta = \arccos((\operatorname{tr}(\mathbf{R}) - 1) / 2)$ and extracts the unit axis $\mathbf{k}$
    from the skew-symmetric component:

    $$
    [\mathbf{k}]_\times = \frac{\mathbf{R} - \mathbf{R}^T}{2 \sin\theta}
    $$

    Args:
        R: 3x3 orthonormal rotation matrix.

    Returns:
        3-element Rodrigues rotation vector $\mathbf{r} = \theta \mathbf{k}$.
    """
    mat = np.asarray(R, dtype=np.float64)
    tr = float(mat[0, 0] + mat[1, 1] + mat[2, 2])
    cos_theta = float(np.clip((tr - 1.0) / 2.0, -1.0, 1.0))
    theta = float(np.arccos(cos_theta))
    if theta < 1e-12:
        return np.zeros(3, dtype=np.float64)
    if theta > np.pi - 1e-6:
        diag = np.array([mat[0, 0], mat[1, 1], mat[2, 2]], dtype=np.float64)
        best = int(np.argmax(diag))
        if best == 0:
            kx = np.sqrt(max(0.0, (mat[0, 0] + 1.0) / 2.0))
            ky = (mat[0, 1] + mat[1, 0]) / (4.0 * max(kx, 1e-12))
            kz = (mat[0, 2] + mat[2, 0]) / (4.0 * max(kx, 1e-12))
        elif best == 1:
            ky = np.sqrt(max(0.0, (mat[1, 1] + 1.0) / 2.0))
            kx = (mat[0, 1] + mat[1, 0]) / (4.0 * max(ky, 1e-12))
            kz = (mat[1, 2] + mat[2, 1]) / (4.0 * max(ky, 1e-12))
        else:
            kz = np.sqrt(max(0.0, (mat[2, 2] + 1.0) / 2.0))
            kx = (mat[0, 2] + mat[2, 0]) / (4.0 * max(kz, 1e-12))
            ky = (mat[1, 2] + mat[2, 1]) / (4.0 * max(kz, 1e-12))
        k = np.array([kx, ky, kz], dtype=np.float64)
        k_norm = np.linalg.norm(k)
        if k_norm > 1e-12:
            k /= k_norm
        return np.ascontiguousarray(theta * k, dtype=np.float64)

    sin_theta = np.sin(theta)
    kx = (mat[2, 1] - mat[1, 2]) / (2.0 * sin_theta)
    ky = (mat[0, 2] - mat[2, 0]) / (2.0 * sin_theta)
    kz = (mat[1, 0] - mat[0, 1]) / (2.0 * sin_theta)
    r = theta * np.array([kx, ky, kz], dtype=np.float64)
    return np.ascontiguousarray(r, dtype=np.float64)


__all__ = [
    "CameraIntrinsics",
    "CameraSpec",
    "FisheyeIntrinsics",
    "Intrinsics",
    "OpenCVIntrinsics",
    "PinholeIntrinsics",
    "Pose",
    "SimpleRadialIntrinsics",
    "View",
    "look_at",
    "rodrigues_to_rotmat",
    "rotmat_to_rodrigues",
]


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
        alt_up = (
            np.array([1.0, 0.0, 0.0], dtype=np.float64)
            if abs(float(z[1])) > 0.9
            else np.array([0.0, 1.0, 0.0], dtype=np.float64)
        )
        x = np.cross(z, alt_up)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    t = -R @ c
    return np.ascontiguousarray(R), np.ascontiguousarray(t)
