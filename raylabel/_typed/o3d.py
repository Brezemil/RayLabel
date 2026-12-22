# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Open3D adapter: RaycastingScene and triangle mesh loading/saving."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import open3d as o3d  # type: ignore[import-untyped]

from raylabel.types import (
    BoolMask,
    Float64Array,
    Int64Array,
    Points3D,
    Vec3,
    as_points3d,
)


def _load_obj_float64(path: Path) -> tuple[Points3D, Int64Array]:
    """Load Wavefront ``.obj`` vertices in ``float64`` and fan-triangulate faces.

    Open3D's OBJ reader truncates coordinates to ``float32`` before returning,
    which introduces ~0.1-0.5 m quantization error on raw UTM coordinates.
    """
    verts: list[list[float]] = []
    tris: list[list[int]] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith("f "):
                parts = line.split()[1:]
                if len(parts) < 3:
                    continue
                n_v = len(verts)
                face_idx: list[int] = []
                for tok in parts:
                    head = tok.split("/", 1)[0]
                    if not head:
                        continue
                    idx = int(head)
                    face_idx.append(idx - 1 if idx > 0 else n_v + idx)
                if len(face_idx) < 3:
                    continue
                v0 = face_idx[0]
                for k in range(1, len(face_idx) - 1):
                    tris.append([v0, face_idx[k], face_idx[k + 1]])

    v_arr: Points3D = (
        np.ascontiguousarray(np.asarray(verts, dtype=np.float64))
        if verts
        else np.zeros((0, 3), dtype=np.float64)
    )
    t_arr: Int64Array = (
        np.ascontiguousarray(np.asarray(tris, dtype=np.int64))
        if tris
        else np.zeros((0, 3), dtype=np.int64)
    )
    return v_arr, t_arr


class MeshScene:
    """Raycasting scene wrapping an Open3D triangle mesh."""

    def __init__(
        self,
        mesh_or_path: Path | str | tuple[Points3D, Int64Array],
    ) -> None:
        if isinstance(mesh_or_path, (Path, str)):
            p = Path(mesh_or_path)
            if not p.exists():
                raise FileNotFoundError(f"Mesh file not found: {p}")
            if p.suffix.lower() == ".obj":
                self._vertices, self._triangles = _load_obj_float64(p)
            else:
                tmesh_raw: Any = o3d.t.io.read_triangle_mesh(p)  # type: ignore[arg-type]
                v_arr = tmesh_raw.vertex.positions.numpy()
                t_arr = tmesh_raw.triangle.indices.numpy()
                self._vertices = np.ascontiguousarray(v_arr.astype(np.float64))
                self._triangles = np.ascontiguousarray(t_arr.astype(np.int64))
        else:
            verts, tris = mesh_or_path
            self._vertices = as_points3d(verts)
            self._triangles = np.ascontiguousarray(np.asarray(tris, dtype=np.int64))

        if len(self._vertices) > 0:
            self._origin_shift: Vec3 = np.ascontiguousarray(
                0.5 * (np.min(self._vertices, axis=0) + np.max(self._vertices, axis=0))
            )
        else:
            self._origin_shift = np.zeros(3, dtype=np.float64)

        centered_v = np.ascontiguousarray(
            (self._vertices - self._origin_shift[None, :]).astype(np.float32)
        )
        v_tensor: Any = o3d.core.Tensor.from_numpy(centered_v)
        t_tensor: Any = o3d.core.Tensor.from_numpy(self._triangles)
        tmesh: Any = o3d.t.geometry.TriangleMesh(v_tensor, t_tensor)
        self._scene: Any = o3d.t.geometry.RaycastingScene()
        self._scene.add_triangles(tmesh)

    @property
    def vertices(self) -> Points3D:
        return self._vertices

    @property
    def triangles(self) -> Int64Array:
        return self._triangles

    @property
    def bounds(self) -> tuple[Vec3, Vec3]:
        if len(self._vertices) == 0:
            zeros: Vec3 = np.zeros(3, dtype=np.float64)
            return zeros, zeros
        min_b: Vec3 = np.ascontiguousarray(np.min(self._vertices, axis=0))
        max_b: Vec3 = np.ascontiguousarray(np.max(self._vertices, axis=0))
        return min_b, max_b

    @property
    def diagonal(self) -> float:
        min_b, max_b = self.bounds
        return float(np.linalg.norm(max_b - min_b))

    def _cast_rays_impl(
        self,
        origins: Points3D,
        directions: Points3D,
    ) -> tuple[Float64Array, Points3D, BoolMask, dict[str, Any] | None]:
        orig = as_points3d(origins)
        dirs = as_points3d(directions)
        if len(orig) != len(dirs):
            raise ValueError(f"Origins ({len(orig)}) and directions ({len(dirs)}) must match")
        n = len(orig)
        t_hit: Float64Array = np.full(n, np.inf, dtype=np.float64)
        normals: Points3D = np.zeros((n, 3), dtype=np.float64)
        if n == 0:
            return t_hit, normals, np.zeros(0, dtype=np.bool_), None

        dir_norms = np.linalg.norm(dirs, axis=1)
        valid_mask: BoolMask = (
            np.isfinite(orig).all(axis=1) & np.isfinite(dirs).all(axis=1) & (dir_norms > 1e-12)
        )
        if not bool(valid_mask.any()):
            return t_hit, normals, valid_mask, None

        orig_shifted = (orig[valid_mask] - self._origin_shift[None, :]).astype(np.float32)
        dirs_unit = (dirs[valid_mask] / dir_norms[valid_mask, None]).astype(np.float32)
        rays = np.ascontiguousarray(np.column_stack([orig_shifted, dirs_unit]))
        r_tensor: Any = o3d.core.Tensor.from_numpy(rays)
        ans: dict[str, Any] = self._scene.cast_rays(r_tensor)
        t_hit[valid_mask] = ans["t_hit"].numpy().astype(np.float64)
        return t_hit, normals, valid_mask, ans

    def cast_rays(self, origins: Points3D, directions: Points3D) -> Float64Array:
        t_hit, _, _, _ = self._cast_rays_impl(origins, directions)
        return t_hit

    def cast_rays_full(
        self, origins: Points3D, directions: Points3D
    ) -> tuple[Float64Array, Points3D]:
        t_hit, normals, valid_mask, ans = self._cast_rays_impl(origins, directions)
        if ans is not None:
            normals[valid_mask] = ans["primitive_normals"].numpy().astype(np.float64)
        return t_hit, normals


def save_mesh(
    path: Path,
    vertices: Points3D,
    triangles: Int64Array,
    vertex_colors: Float64Array | None = None,
) -> Path:
    """Save vertices and triangles to a .ply or .obj mesh file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    v_pts = as_points3d(vertices)
    t_arr = np.ascontiguousarray(np.asarray(triangles, dtype=np.int64))
    v_tensor: Any = o3d.core.Tensor.from_numpy(v_pts.astype(np.float32))
    t_tensor: Any = o3d.core.Tensor.from_numpy(t_arr)
    tmesh: Any = o3d.t.geometry.TriangleMesh(v_tensor, t_tensor)
    if vertex_colors is not None:
        c_arr = np.ascontiguousarray(np.asarray(vertex_colors, dtype=np.float32))
        if c_arr.max() > 1.0:
            c_arr = c_arr / 255.0
        tmesh.vertex.colors = o3d.core.Tensor.from_numpy(c_arr)
    o3d.t.io.write_triangle_mesh(path, tmesh)  # type: ignore[arg-type]
    return path
