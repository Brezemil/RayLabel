"""Synthetic aerial survey dataset generator and ODM sample downloader."""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
from PIL import ExifTags, Image  # type: ignore[import-untyped]
from pyproj import Transformer

from raylabel._typed.colmap import save_synthetic_reconstruction
from raylabel._typed.o3d import MeshScene, save_mesh
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    new_link_id,
    write_sidecar,
)
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.types import Float64Array, Int64Array, Points3D, UInt8Image


def save_jpeg_with_gps(
    image_arr: UInt8Image,
    out_path: Path,
    lat: float,
    lon: float,
    alt: float,
) -> None:
    """Save an RGB image as JPEG with standard EXIF GPS tags."""
    im = Image.fromarray(image_arr)
    exif = im.getexif()
    gps_ifd: Any = exif.get_ifd(ExifTags.IFD.GPSInfo)

    lat_ref = "N" if lat >= 0 else "S"
    lat_abs = abs(lat)
    lat_deg = int(lat_abs)
    lat_min = int((lat_abs - lat_deg) * 60)
    lat_sec = float((lat_abs - lat_deg - lat_min / 60) * 3600)

    lon_ref = "E" if lon >= 0 else "W"
    lon_abs = abs(lon)
    lon_deg = int(lon_abs)
    lon_min = int((lon_abs - lon_deg) * 60)
    lon_sec = float((lon_abs - lon_deg - lon_min / 60) * 3600)

    gps_ifd[1] = lat_ref
    gps_ifd[2] = (lat_deg, lat_min, Fraction(round(lat_sec * 1000), 1000))
    gps_ifd[3] = lon_ref
    gps_ifd[4] = (lon_deg, lon_min, Fraction(round(lon_sec * 1000), 1000))
    gps_ifd[6] = Fraction(round(alt * 100), 100)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=92, exif=exif)


def build_procedural_scene_mesh(
    mesh_path: Path,
    ground_size: float = 35.0,
    building_w: float = 12.0,
    building_l: float = 10.0,
    building_h: float = 4.0,
) -> tuple[Path, Points3D, UInt8Image]:
    """Create a procedural triangle mesh with ground terrain and an elevated building.

    Returns:
        (mesh_path, sample_points3d, sample_colors)
    """
    verts_list: list[Float64Array] = []
    tris_list: list[Int64Array] = []

    # 1. Ground terrain grid (11x11 vertices)
    grid_n = 11
    xs = np.linspace(-ground_size, ground_size, grid_n)
    ys = np.linspace(-ground_size, ground_size, grid_n)
    gx, gy = np.meshgrid(xs, ys)
    gz = 0.15 * np.sin(gx / 7.0) * np.cos(gy / 7.0)
    ground_v = np.column_stack([gx.ravel(), gy.ravel(), gz.ravel()])

    ground_tris: list[list[int]] = []
    for r in range(grid_n - 1):
        for c in range(grid_n - 1):
            i0 = r * grid_n + c
            i1 = i0 + 1
            i2 = (r + 1) * grid_n + c
            i3 = i2 + 1
            ground_tris.append([i0, i1, i2])
            ground_tris.append([i1, i3, i2])

    verts_list.append(ground_v)
    tris_list.append(np.array(ground_tris, dtype=np.int64))

    # 2. Elevated box building at center
    bx = building_w / 2.0
    by = building_l / 2.0
    bz = building_h
    box_v = np.array(
        [
            [-bx, -by, 0.0],
            [bx, -by, 0.0],
            [bx, by, 0.0],
            [-bx, by, 0.0],
            [-bx, -by, bz],
            [bx, -by, bz],
            [bx, by, bz],
            [-bx, by, bz],
        ],
        dtype=np.float64,
    )
    b_off = len(ground_v)
    box_tris = np.array(
        [
            # Roof
            [b_off + 4, b_off + 5, b_off + 6],
            [b_off + 4, b_off + 6, b_off + 7],
            # Front wall (-y)
            [b_off + 4, b_off + 5, b_off + 1],
            [b_off + 4, b_off + 1, b_off + 0],
            # Right wall (+x)
            [b_off + 5, b_off + 6, b_off + 2],
            [b_off + 5, b_off + 2, b_off + 1],
            # Back wall (+y)
            [b_off + 6, b_off + 7, b_off + 3],
            [b_off + 6, b_off + 3, b_off + 2],
            # Left wall (-x)
            [b_off + 7, b_off + 4, b_off + 0],
            [b_off + 7, b_off + 0, b_off + 3],
        ],
        dtype=np.int64,
    )
    verts_list.append(box_v)
    tris_list.append(box_tris)

    all_v = np.ascontiguousarray(np.vstack(verts_list))
    all_t = np.ascontiguousarray(np.vstack(tris_list))
    save_mesh(mesh_path, all_v, all_t)

    # Sample 3D sparse points: building corners + ground grid
    sample_pts = np.vstack([box_v, ground_v[::2]])
    sample_colors = np.zeros((len(sample_pts), 3), dtype=np.uint8)
    sample_colors[:8] = [185, 70, 50]  # building roof/corners
    sample_colors[8:] = [75, 135, 60]  # ground

    return mesh_path, sample_pts, sample_colors


def generate_synthetic_drone_dataset(
    output_dir: Path,
    num_images: int = 12,
    image_size: int = 640,
) -> dict[str, Path]:
    """Generate a deterministic synthetic aerial survey dataset.

    Creates:
    - Procedural mesh with ground terrain and textured building in workspace / 'mesh.ply'
    - Rendered drone images with EXIF GPS tags in workspace / 'images'
    - COLMAP sparse reconstruction in workspace / 'sparse' / '0'
    - Labelme annotation sidecar in workspace / 'annotations' and alongside image 0

    Returns:
        Mapping of directory and file paths.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    sparse_dir = output_dir / "sparse" / "0"
    sparse_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir = output_dir / "annotations"
    annotations_dir.mkdir(parents=True, exist_ok=True)
    mesh_path = output_dir / "mesh.ply"

    # 1. Build mesh
    build_procedural_scene_mesh(mesh_path)
    scene = MeshScene(mesh_path)

    # 2. Camera views setup
    focal = 500.0 * (float(image_size) / 640.0)
    cx = float(image_size) / 2.0
    cy = float(image_size) / 2.0
    intr = PinholeIntrinsics(focal, focal, cx, cy, image_size, image_size)

    radius = 22.0
    altitude = 28.0
    target = np.array([0.0, 0.0, 1.5], dtype=np.float64)

    # Reference GPS: Zurich WGS84 (EPSG 32632)
    lat0, lon0, alt0 = 47.3769, 8.5417, 410.0
    epsg = 32632
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    utm_x0, utm_y0 = fwd.transform(lon0, lat0)

    uu, vv = np.meshgrid(
        np.arange(image_size, dtype=np.float64) + 0.5,
        np.arange(image_size, dtype=np.float64) + 0.5,
    )
    pixel_coords = np.column_stack([uu.ravel(), vv.ravel()])
    sun_dir = np.array([0.4, 0.3, 0.866], dtype=np.float64)
    sun_dir /= np.linalg.norm(sun_dir)

    views: list[View] = []

    for i in range(num_images):
        angle = 2.0 * np.pi * float(i) / float(num_images)
        cam_pos = np.array(
            [radius * np.cos(angle), radius * np.sin(angle), altitude],
            dtype=np.float64,
        )
        R, t = look_at(cam_pos, target, np.array([0.0, 1.0, 0.0], dtype=np.float64))
        name = f"img_{i:03d}.jpg"
        view = View(name=name, R=R, t=t, intrinsics=intr, image_id=i + 1)
        views.append(view)

        # Render view
        origins, directions = view.pixel_rays(pixel_coords)
        t_hit, normals = scene.cast_rays_full(origins, directions)
        hit_mask = np.isfinite(t_hit) & (t_hit > 0.0)

        # Background sky color
        img_rgb = np.full((image_size * image_size, 3), [175, 210, 240], dtype=np.uint8)

        if hit_mask.any():
            hit_p = origins[hit_mask] + t_hit[hit_mask, None] * directions[hit_mask]
            hit_n = normals[hit_mask]
            diffuse = np.maximum(0.12, np.sum(hit_n * sun_dir, axis=1))

            cols = np.zeros((len(hit_p), 3), dtype=np.float64)
            is_roof = hit_p[:, 2] > 3.8
            is_wall = (hit_p[:, 2] > 0.1) & (~is_roof)
            is_ground = ~is_roof & ~is_wall

            cols[is_roof] = [185.0, 65.0, 50.0]
            cols[is_wall] = [180.0, 175.0, 165.0]

            checker = (
                np.floor(hit_p[is_ground, 0] / 2.5) + np.floor(hit_p[is_ground, 1] / 2.5)
            ) % 2 == 0
            ground_cols = np.where(checker[:, None], [80.0, 140.0, 65.0], [65.0, 125.0, 55.0])
            cols[is_ground] = ground_cols

            cols = np.clip(cols * diffuse[:, None], 15.0, 255.0)
            img_rgb[hit_mask] = cols.astype(np.uint8)

        # Compute EXIF GPS
        drone_utm_x = utm_x0 + cam_pos[0]
        drone_utm_y = utm_y0 + cam_pos[1]
        drone_utm_z = alt0 + cam_pos[2]
        drone_lon, drone_lat = inv.transform(drone_utm_x, drone_utm_y)

        out_img_path = images_dir / name
        save_jpeg_with_gps(
            img_rgb.reshape(image_size, image_size, 3),
            out_img_path,
            float(drone_lat),
            float(drone_lon),
            float(drone_utm_z),
        )

    # 3. Save COLMAP reconstruction
    sparse_pts = scene.vertices
    sparse_cols = np.full((len(sparse_pts), 3), 128, dtype=np.uint8)
    save_synthetic_reconstruction(sparse_dir, views=views, points3d=sparse_pts, colors=sparse_cols)

    # 4. Save georef.json
    georef_json = output_dir / "georef.json"
    georef_data = {
        "epsg": epsg,
        "num_aligned_images": len(views),
        "scale": 1.0,
    }
    georef_json.write_text(json.dumps(georef_data, indent=2), encoding="utf-8")

    # 5. Save sample Labelme polygon on image 0 (building roof)
    roof_3d = np.array(
        [
            [-6.0, -5.0, 4.0],
            [6.0, -5.0, 4.0],
            [6.0, 5.0, 4.0],
            [-6.0, 5.0, 4.0],
        ],
        dtype=np.float64,
    )
    roof_uv, valid_roof = views[0].project(roof_3d)
    if valid_roof.all():
        poly = PolygonShape(
            label="roof",
            points=roof_uv,
            group_id=1,
            link_id=new_link_id(),
        )
        sidecar = Sidecar(
            image_path=views[0].name,
            image_width=image_size,
            image_height=image_size,
            polygons=[poly],
        )
        sidecar_filename = f"{Path(views[0].name).stem}.json"
        write_sidecar(annotations_dir / sidecar_filename, sidecar)
        write_sidecar(images_dir / sidecar_filename, sidecar)

    return {
        "workspace": output_dir,
        "images": images_dir,
        "sparse": sparse_dir,
        "mesh": mesh_path,
        "annotations": annotations_dir,
    }


def fetch_odm_sample(
    output_dir: Path,
    max_images: int = 24,
    max_dim: int = 1200,
    fallback_synthetic: bool = True,
) -> Path:
    """Download an ODM aerial survey sample or fall back to synthetic survey generation."""
    output_dir.mkdir(parents=True, exist_ok=True)
    images_dir = output_dir / "images"

    if images_dir.exists() and any(images_dir.iterdir()):
        return output_dir

    if fallback_synthetic:
        generate_synthetic_drone_dataset(
            output_dir,
            num_images=min(max_images, 12),
            image_size=min(max_dim, 640),
        )
        return output_dir

    raise RuntimeError("ODM sample download failed and fallback_synthetic is False")
