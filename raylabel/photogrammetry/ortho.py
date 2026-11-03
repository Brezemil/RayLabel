r"""True orthophoto and DSM generation via vertical downward mesh raycasting.

This module renders digital surface models (DSMs) and true orthophotos as
Cloud-Optimized GeoTIFFs (COGs).

True Orthophoto Algorithm:
1. For each pixel center $(col, row)$ on a regular geographic grid, a vertical downward
   ray is cast from $z_{\\text{max}} + 10$ along $(0, 0, -1)$ to find the surface intersection $\\mathbf{p}$.
2. For each hit point $\\mathbf{p}$, candidate registered cameras are evaluated for nadir angle:

$$
\\cos(\\theta_{\\text{nadir}}) = \\frac{C_z - p_z}{\\|\\mathbf{C} - \\mathbf{p}\\|_2}
$$

3. Reverse line-of-sight rays from the camera center $\\mathbf{C}$ to $\\mathbf{p}$ verify that
   no intervening geometry occludes the surface sample:

$$
t_{\\text{los}} \\ge \\|\\mathbf{p} - \\mathbf{C}\\|_2 - \\epsilon
$$

4. The unoccluded camera with the most-nadir viewing vector is sampled bilinearly and
   stored in an RGBA raster tile.

Coordinate Transformations:
Geographic map coordinates $(x, y)$ map to and from grid pixel centers $(col, row)$ via:

$$
x = x_{\\text{origin}} + (col + 0.5) \\cdot dx
$$

$$
y = y_{\\text{origin}} - (row + 0.5) \\cdot dy
$$

with exact analytical inverse:

$$
col = \\frac{x - x_{\\text{origin}}}{dx} - 0.5
$$

$$
row = \\frac{y_{\\text{origin}} - y}{dy} - 0.5
$$
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import overload

import numpy as np

from raylabel._typed.colmap import load_reconstruction
from raylabel._typed.o3d import MeshScene
from raylabel._typed.raster import GeoGrid, GeoTiffWriter, RasterReader, grid_points
from raylabel.camera import View
from raylabel.types import Float64Array, Points2D, UInt8Image


@dataclass(frozen=True, slots=True)
class GeoTransform:
    """Affine georeferenced coordinate transformation for north-up rasters.

    Follows GDAL geotransform convention with pixel centers at (col + 0.5, row + 0.5).

    Attributes:
        x_origin: Upper-left corner Easting/X map coordinate.
        y_origin: Upper-left corner Northing/Y map coordinate.
        dx: Pixel ground resolution along X axis (positive).
        dy: Pixel ground resolution along Y axis (positive).
    """

    x_origin: float
    y_origin: float
    dx: float
    dy: float

    @classmethod
    def from_gdal(
        cls, gt: tuple[float, float, float, float, float, float] | Sequence[float]
    ) -> GeoTransform:
        """Create from a 6-element GDAL geotransform tuple (x0, dx, rx, y0, ry, -dy)."""
        return cls(
            x_origin=float(gt[0]),
            y_origin=float(gt[3]),
            dx=float(gt[1]),
            dy=float(abs(gt[5])),
        )

    @overload
    def pixel_to_map(self, col: float, row: float) -> tuple[float, float]: ...

    @overload
    def pixel_to_map(
        self, col: Float64Array, row: Float64Array
    ) -> tuple[Float64Array, Float64Array]: ...

    def pixel_to_map(
        self,
        col: float | Float64Array,
        row: float | Float64Array,
    ) -> tuple[float, float] | tuple[Float64Array, Float64Array]:
        """Convert pixel coordinates (col, row) to map coordinates (x, y) at pixel centers.

        Args:
            col: Horizontal pixel index or array.
            row: Vertical pixel index or array.

        Returns:
            Tuple of map coordinates (x, y).
        """
        if isinstance(col, (int, float)) and isinstance(row, (int, float)):
            x = self.x_origin + (float(col) + 0.5) * self.dx
            y = self.y_origin - (float(row) + 0.5) * self.dy
            return x, y
        x_arr = self.x_origin + (np.asarray(col, dtype=np.float64) + 0.5) * self.dx
        y_arr = self.y_origin - (np.asarray(row, dtype=np.float64) + 0.5) * self.dy
        return x_arr, y_arr

    @overload
    def map_to_pixel(self, x: float, y: float) -> tuple[float, float]: ...

    @overload
    def map_to_pixel(
        self, x: Float64Array, y: Float64Array
    ) -> tuple[Float64Array, Float64Array]: ...

    def map_to_pixel(
        self,
        x: float | Float64Array,
        y: float | Float64Array,
    ) -> tuple[float, float] | tuple[Float64Array, Float64Array]:
        """Convert map coordinates (x, y) to continuous pixel coordinates (col, row).

        Args:
            x: Map Easting/X coordinate or array.
            y: Map Northing/Y coordinate or array.

        Returns:
            Tuple of pixel coordinates (col, row).
        """
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            col = (float(x) - self.x_origin) / self.dx - 0.5
            row = (self.y_origin - float(y)) / self.dy - 0.5
            return col, row
        col_arr = (np.asarray(x, dtype=np.float64) - self.x_origin) / self.dx - 0.5
        row_arr = (self.y_origin - np.asarray(y, dtype=np.float64)) / self.dy - 0.5
        return col_arr, row_arr


def bilinear_sample_rgb(image: UInt8Image, uv: Points2D) -> UInt8Image:
    r"""Bilinearly sample RGB values at continuous pixel coordinates uv.

    Respects the COLMAP coordinate convention where the center of the top-left
    pixel is located at $(0.5, 0.5)$.

    Interpolation weights:

    $$
    w_x = (u - 0.5) - \\lfloor u - 0.5 \\rfloor, \\quad w_y = (v - 0.5) - \\lfloor v - 0.5 \\rfloor
    $$

    $$
    I(u, v) = (1 - w_x)(1 - w_y) I_{00} + w_x (1 - w_y) I_{01} + (1 - w_x) w_y I_{10} + w_x w_y I_{11}
    $$

    Args:
        image: (H, W, 3) uint8 image array.
        uv: (N, 2) continuous pixel coordinates.

    Returns:
        (N, 3) sampled RGB uint8 values.
    """
    h, w, _ = image.shape
    x = uv[:, 0] - 0.5
    y = uv[:, 1] - 0.5

    x0 = np.floor(x).astype(np.int64)
    x1 = x0 + 1
    y0 = np.floor(y).astype(np.int64)
    y1 = y0 + 1

    wx = (x - x0)[:, None]
    wy = (y - y0)[:, None]

    x0_c = np.clip(x0, 0, w - 1)
    x1_c = np.clip(x1, 0, w - 1)
    y0_c = np.clip(y0, 0, h - 1)
    y1_c = np.clip(y1, 0, h - 1)

    p00 = image[y0_c, x0_c].astype(np.float64)
    p01 = image[y0_c, x1_c].astype(np.float64)
    p10 = image[y1_c, x0_c].astype(np.float64)
    p11 = image[y1_c, x1_c].astype(np.float64)

    val = (
        (1.0 - wx) * (1.0 - wy) * p00
        + wx * (1.0 - wy) * p01
        + (1.0 - wx) * wy * p10
        + wx * wy * p11
    )
    return np.clip(np.round(val), 0, 255).astype(np.uint8)


def generate_orthomosaic(
    workspace: Path,
    output_tif: Path,
    resolution: float = 0.05,
    mesh_path: Path | None = None,
    sparse_dir: Path | None = None,
    images_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Generate a DSM and true orthophoto (COG GeoTIFF) from a mesh and camera views.

    1. Raycasts mesh vertices onto a GeoGrid to create dsm.tif.
    2. Casts vertical downward rays for each orthophoto pixel center.
    3. Finds the most-nadir unoccluded registered camera view for each surface point.
    4. Bilinearly samples camera colors and writes an RGBA Cloud-Optimized GeoTIFF.

    Args:
        workspace: Path to workspace root directory.
        output_tif: Destination path for orthophoto GeoTIFF.
        resolution: Ground sample distance (GSD) in meters per pixel.
        mesh_path: Optional explicit path to surface mesh PLY.
        sparse_dir: Optional explicit path to COLMAP sparse directory.
        images_dir: Optional explicit path to directory containing raw imagery.

    Returns:
        Tuple of (ortho_tif_path, dsm_tif_path).

    Raises:
        FileNotFoundError: If the mesh file cannot be found.
        ValueError: If no registered camera views are available.
    """
    mesh_p = mesh_path or (workspace / "mesh.ply")
    if not mesh_p.exists():
        raise FileNotFoundError(f"Mesh not found at {mesh_p}")

    sparse_p = sparse_dir or (
        workspace / "sparse" / "0"
        if (workspace / "sparse" / "0").exists()
        else (workspace / "sparse")
    )
    images_p = images_dir or (workspace / "images")

    # Load georef EPSG if available
    epsg = 32632
    georef_json = workspace / "georef.json"
    if georef_json.exists():
        try:
            epsg = int(json.loads(georef_json.read_text(encoding="utf-8")).get("epsg", 32632))
        except (ValueError, KeyError):
            epsg = 32632

    # Load 3D mesh scene
    scene = MeshScene(mesh_p)
    min_bound, max_bound = scene.bounds
    x_min, y_min = float(min_bound[0]), float(min_bound[1])
    x_max, y_max, z_max = (
        float(max_bound[0]),
        float(max_bound[1]),
        float(max_bound[2]),
    )

    width = max(1, int(np.ceil((x_max - x_min) / resolution)))
    height = max(1, int(np.ceil((y_max - y_min) / resolution)))
    grid = GeoGrid(
        x0=x_min,
        y0=y_max,
        res=resolution,
        width=width,
        height=height,
        epsg=epsg,
    )

    # 1. Generate DSM
    output_tif.parent.mkdir(parents=True, exist_ok=True)
    dsm_tif = output_tif.parent / "dsm.tif"
    if len(scene.vertices) > 0:
        grid_points(
            xyz=scene.vertices,
            grid=grid,
            out_path=dsm_tif,
            radius=max(resolution * 5.0, 1.0),
        )

    # 2. Load registered camera views
    rec = load_reconstruction(sparse_p)
    views: list[View] = list(rec.views.values())
    if not views:
        raise ValueError(f"No registered camera views found in {sparse_p}")

    image_cache: dict[str, UInt8Image] = {}

    def get_image(name: str) -> UInt8Image | None:
        if name not in image_cache:
            p = images_p / name
            if not p.exists():
                found = list(images_p.glob(f"{Path(name).stem}.*"))
                if found:
                    p = found[0]
                else:
                    return None
            with RasterReader(p) as reader:
                image_cache[name] = reader.read_rgb(0, 0, reader.width, reader.height)
        return image_cache.get(name)

    # 3. True Orthophoto chunked rendering
    writer = GeoTiffWriter(output_tif, grid=grid, bands=4, dtype="uint8")
    block_size = 256
    z_start = z_max + 10.0
    eps = 0.05  # Line of sight occlusion tolerance in metres

    for row0 in range(0, grid.height, block_size):
        bh = min(block_size, grid.height - row0)
        for col0 in range(0, grid.width, block_size):
            bw = min(block_size, grid.width - col0)

            gx, gy = grid.pixel_centers(col0, row0, bw, bh)
            px = gx.ravel()
            py = gy.ravel()
            num_pts = len(px)

            origins = np.column_stack([px, py, np.full_like(px, z_start)])
            directions = np.column_stack(
                [np.zeros_like(px), np.zeros_like(py), np.full_like(px, -1.0)]
            )

            t_hits: Float64Array = scene.cast_rays(origins, directions)
            hit_mask = np.isfinite(t_hits) & (t_hits > 0.0)
            rgba_block = np.zeros((num_pts, 4), dtype=np.uint8)

            if not hit_mask.any():
                writer.write_block(col0, row0, rgba_block.reshape(bh, bw, 4))
                continue

            hit_indices = np.flatnonzero(hit_mask)
            p_hits = origins[hit_mask].copy()
            p_hits[:, 2] = z_start - t_hits[hit_mask]
            m = len(p_hits)

            best_nadir = np.full(m, -np.inf, dtype=np.float64)
            best_view_idx = np.full(m, -1, dtype=np.int64)
            best_uv = np.full((m, 2), np.nan, dtype=np.float64)

            for v_idx, view in enumerate(views):
                c = view.center
                v_vec = c - p_hits
                dist = np.linalg.norm(v_vec, axis=1)
                nadir = v_vec[:, 2] / np.maximum(dist, 1e-9)

                cand_mask = nadir > best_nadir
                if not cand_mask.any():
                    continue

                p_cand = p_hits[cand_mask]
                uv, valid_proj = view.project(p_cand)
                in_img = view.in_image(uv, margin=1.0)
                valid_cands = valid_proj & in_img
                if not valid_cands.any():
                    continue

                cand_indices = np.flatnonzero(cand_mask)[valid_cands]
                p_test = p_hits[cand_indices]
                dist_test = dist[cand_indices]
                uv_test = uv[valid_cands]
                nadir_test = nadir[cand_indices]

                # LOS raycast from camera center to surface point
                dirs = (p_test - c) / dist_test[:, None]
                origs = np.broadcast_to(c, dirs.shape)
                t_los: Float64Array = scene.cast_rays(origs, dirs)

                visible = t_los >= (dist_test - eps)
                if visible.any():
                    vis_indices = cand_indices[visible]
                    best_nadir[vis_indices] = nadir_test[visible]
                    best_view_idx[vis_indices] = v_idx
                    best_uv[vis_indices] = uv_test[visible]

            # Sample RGB for visible surface points
            for v_idx in np.unique(best_view_idx):
                idx = int(v_idx)
                if idx < 0:
                    continue
                v_mask = best_view_idx == idx
                view = views[idx]
                img = get_image(view.name)
                if img is None:
                    continue
                pts_uv = best_uv[v_mask]
                sampled = bilinear_sample_rgb(img, pts_uv)
                orig_indices = hit_indices[v_mask]
                rgba_block[orig_indices, :3] = sampled
                rgba_block[orig_indices, 3] = 255

            writer.write_block(col0, row0, rgba_block.reshape(bh, bw, 4))

    writer.finalize(cog=True)
    return output_tif, dsm_tif
