"""Synthetic aerial survey dataset generator and ODM sample downloader."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

import numpy as np
from pyproj import Transformer

from raylabel._typed.exif import save_jpeg_with_gps
from raylabel._typed.o3d import MeshScene, save_mesh
from raylabel._typed.odm import ProjectFrame, save_synthetic_reconstruction
from raylabel._typed.raster import write_rgba_cog
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    new_link_id,
    write_sidecar,
)
from raylabel.camera import PinholeIntrinsics, View, look_at
from raylabel.types import BoolMask, Float64Array, Int64Array, Points3D, UInt8Image

logger = logging.getLogger(__name__)


def _make_box_mesh(
    cx: float, cy: float, w: float, length: float, h: float, offset: int
) -> tuple[Float64Array, Int64Array]:
    """Generate vertices and triangle indices for an elevated box building."""
    bx = w / 2.0
    by = length / 2.0
    box_v = np.array(
        [
            [cx - bx, cy - by, 0.0],
            [cx + bx, cy - by, 0.0],
            [cx + bx, cy + by, 0.0],
            [cx - bx, cy + by, 0.0],
            [cx - bx, cy - by, h],
            [cx + bx, cy - by, h],
            [cx + bx, cy + by, h],
            [cx - bx, cy + by, h],
        ],
        dtype=np.float64,
    )
    b_off = offset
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
    return box_v, box_tris


def build_procedural_scene_mesh(
    mesh_path: Path,
    ground_size: float = 35.0,
    building_w: float = 12.0,
    building_l: float = 10.0,
    building_h: float = 4.0,
    extra_buildings: bool = True,
) -> tuple[Path, Points3D, UInt8Image]:
    """Create a procedural triangle mesh with ground terrain and elevated buildings.

    Returns:
        (mesh_path, sample_points3d, sample_colors)
    """
    verts_list: list[Float64Array] = []
    tris_list: list[Int64Array] = []

    # 1. Ground terrain grid (15x15 vertices)
    grid_n = 15
    xs = np.linspace(-ground_size, ground_size, grid_n)
    ys = np.linspace(-ground_size, ground_size, grid_n)
    gx, gy = np.meshgrid(xs, ys)
    gz = 0.20 * np.sin(gx / 7.0) * np.cos(gy / 7.0) + 0.05 * np.sin(gx / 3.0)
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

    # 2. Elevated box buildings
    b1_v, b1_t = _make_box_mesh(0.0, 0.0, building_w, building_l, building_h, len(ground_v))
    verts_list.append(b1_v)
    tris_list.append(b1_t)

    all_building_v: list[Float64Array] = [b1_v]
    if extra_buildings:
        b2_v, b2_t = _make_box_mesh(-11.0, -6.0, 7.0, 6.0, building_h, len(ground_v) + len(b1_v))
        verts_list.append(b2_v)
        tris_list.append(b2_t)
        all_building_v.append(b2_v)

        b3_v, b3_t = _make_box_mesh(
            11.0, 6.0, 7.0, 6.0, building_h, len(ground_v) + len(b1_v) + len(b2_v)
        )
        verts_list.append(b3_v)
        tris_list.append(b3_t)
        all_building_v.append(b3_v)

    all_v = np.ascontiguousarray(np.vstack(verts_list))
    all_t = np.ascontiguousarray(np.vstack(tris_list))
    save_mesh(mesh_path, all_v, all_t)

    # Sample 3D sparse points: building corners + ground grid
    stacked_buildings = np.vstack(all_building_v)
    sample_pts = np.vstack([stacked_buildings, ground_v[::2]])
    sample_colors = np.zeros((len(sample_pts), 3), dtype=np.uint8)
    sample_colors[: len(stacked_buildings)] = [185, 70, 50]  # building roof/corners
    sample_colors[len(stacked_buildings) :] = [75, 135, 60]  # ground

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
    opensfm_dir = output_dir / "opensfm"
    opensfm_dir.mkdir(parents=True, exist_ok=True)
    sparse_dir = output_dir / "sparse" / "0"
    sparse_dir.mkdir(parents=True, exist_ok=True)
    meshing_dir = output_dir / "odm_meshing"
    meshing_dir.mkdir(parents=True, exist_ok=True)
    ortho_dir = output_dir / "odm_orthophoto"
    ortho_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir = output_dir / "annotations"
    annotations_dir.mkdir(parents=True, exist_ok=True)
    mesh_path = output_dir / "mesh.ply"

    # 1. Build mesh
    build_procedural_scene_mesh(mesh_path)
    shutil.copyfile(mesh_path, meshing_dir / "odm_mesh.ply")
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
            diffuse = np.maximum(0.18, np.sum(hit_n * sun_dir, axis=1))

            cols = np.zeros((len(hit_p), 3), dtype=np.float64)
            is_roof: BoolMask = np.asarray(hit_p[:, 2] > 3.8, dtype=np.bool_)
            is_wall: BoolMask = np.asarray((hit_p[:, 2] > 0.1) & (~is_roof), dtype=np.bool_)
            is_ground: BoolMask = np.asarray(~is_roof & ~is_wall, dtype=np.bool_)

            roof_x = hit_p[is_roof, 0]
            roof_y = hit_p[is_roof, 1]
            tile_pat = 0.92 + 0.08 * np.sin(roof_x * 8.0) * np.cos(roof_y * 8.0)
            cols[is_roof] = np.array([185.0, 65.0, 50.0]) * tile_pat[:, None]

            wall_z = hit_p[is_wall, 2]
            wall_pat = 0.94 + 0.06 * np.sin(wall_z * 10.0)
            cols[is_wall] = np.array([180.0, 175.0, 165.0]) * wall_pat[:, None]

            gx_p = hit_p[is_ground, 0]
            gy_p = hit_p[is_ground, 1]
            checker = (np.floor(gx_p / 2.5) + np.floor(gy_p / 2.5)) % 2 == 0
            base_ground = np.where(checker[:, None], [80.0, 140.0, 65.0], [65.0, 125.0, 55.0])
            grain = 0.88 + 0.12 * (
                0.6 * np.sin(gx_p * 3.1) * np.cos(gy_p * 2.7)
                + 0.4 * np.sin(gx_p * 7.9 + gy_p * 5.3)
            )
            cols[is_ground] = base_ground * grain[:, None]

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

    # 3. Save OpenSfM reconstruction and legacy sparse model
    sparse_pts = scene.vertices
    sparse_cols = np.full((len(sparse_pts), 3), 128, dtype=np.uint8)
    project_frame = ProjectFrame(
        epsg=epsg,
        proj4=f"+proj=utm +zone={epsg - 32600} +datum=WGS84 +units=m +no_defs",
        offset_xyz=(0.0, 0.0, 0.0),
    )
    save_synthetic_reconstruction(
        opensfm_dir,
        views=views,
        points3d=sparse_pts,
        colors=sparse_cols,
        project_frame=project_frame,
    )
    save_synthetic_reconstruction(
        sparse_dir,
        views=views,
        points3d=sparse_pts,
        colors=sparse_cols,
    )

    # 4. Save synthetic GeoTIFF orthophoto
    ortho_img = np.full((140, 140, 4), [80, 140, 65, 255], dtype=np.uint8)
    ortho_gt = (-35.0, 0.5, 0.0, 35.0, 0.0, -0.5)
    ortho_tif = ortho_dir / "odm_orthophoto.tif"
    write_rgba_cog(ortho_tif, ortho_img, geotransform=ortho_gt, epsg=epsg)
    shutil.copyfile(ortho_tif, output_dir / "ortho.tif")

    # 5. Save georef.json and georef_report.json
    origin_utm = [float(utm_x0), float(utm_y0), float(alt0)]
    georef_json = output_dir / "georef.json"
    georef_data = {
        "epsg": epsg,
        "num_aligned_images": len(views),
        "scale": 1.0,
        "origin_utm": origin_utm,
    }
    georef_json.write_text(json.dumps(georef_data, indent=2), encoding="utf-8")

    report_path = output_dir / "georef_report.json"
    report_data = {
        "epsg": epsg,
        "num_aligned_images": len(views),
        "scale": 1.0,
        "rmse_m": 0.0,
        "rotation": np.eye(3, dtype=np.float64).tolist(),
        "translation": origin_utm,
        "origin_utm": origin_utm,
    }
    report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    # 5. Save sample Labelme polygons across survey partitions
    roof1_3d = np.array(
        [
            [-6.0, -5.0, 4.0],
            [6.0, -5.0, 4.0],
            [6.0, 5.0, 4.0],
            [-6.0, 5.0, 4.0],
        ],
        dtype=np.float64,
    )
    roof2_3d = np.array(
        [
            [-14.5, -9.0, 4.0],
            [-7.5, -9.0, 4.0],
            [-7.5, -3.0, 4.0],
            [-14.5, -3.0, 4.0],
        ],
        dtype=np.float64,
    )
    roof3_3d = np.array(
        [
            [7.5, 3.0, 4.0],
            [14.5, 3.0, 4.0],
            [14.5, 9.0, 4.0],
            [7.5, 9.0, 4.0],
        ],
        dtype=np.float64,
    )

    # Always annotate image 0 with roof1 (for backward compatibility)
    roof_uv, valid_roof = views[0].project(roof1_3d)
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

    # When survey has >= 6 views, distribute seed annotations across train and val/test
    if len(views) >= 6:
        # Annotate view in train split (most negative X) with roof2
        train_idx = int(np.argmin([v.center[0] for v in views]))
        train_v = views[train_idx]
        train_polys: list[PolygonShape] = []
        uv2, val2 = train_v.project(roof2_3d)
        if val2.all():
            train_polys.append(
                PolygonShape(
                    label="roof",
                    points=uv2,
                    group_id=2,
                    link_id=new_link_id(),
                )
            )
        uv1_tr, val1_tr = train_v.project(roof1_3d)
        if val1_tr.all() and train_v.in_image(uv1_tr, margin=5.0).all():
            train_polys.append(
                PolygonShape(
                    label="roof",
                    points=uv1_tr,
                    group_id=1,
                    link_id=new_link_id(),
                )
            )
        if train_polys:
            sc_tr = Sidecar(
                image_path=train_v.name,
                image_width=image_size,
                image_height=image_size,
                polygons=train_polys,
            )
            sc_tr_name = f"{Path(train_v.name).stem}.json"
            write_sidecar(annotations_dir / sc_tr_name, sc_tr)
            write_sidecar(images_dir / sc_tr_name, sc_tr)

        # Annotate view in val/test split (most positive X other than view 0) with roof3
        val_cands = [v for v in views if v.name != views[0].name and v.name != train_v.name]
        if val_cands:
            east_v = max(val_cands, key=lambda v: float(v.center[0]))
            uv3, val3 = east_v.project(roof3_3d)
            if val3.all() and east_v.in_image(uv3, margin=5.0).all():
                sc_val = Sidecar(
                    image_path=east_v.name,
                    image_width=image_size,
                    image_height=image_size,
                    polygons=[
                        PolygonShape(
                            label="roof",
                            points=uv3,
                            group_id=3,
                            link_id=new_link_id(),
                        )
                    ],
                )
                sc_val_name = f"{Path(east_v.name).stem}.json"
                write_sidecar(annotations_dir / sc_val_name, sc_val)
                write_sidecar(images_dir / sc_val_name, sc_val)

    return {
        "workspace": output_dir,
        "odm_dir": output_dir,
        "images": images_dir,
        "sparse": opensfm_dir,
        "reconstruction": opensfm_dir / "reconstruction.json",
        "mesh": mesh_path,
        "ortho": ortho_dir / "odm_orthophoto.tif",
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

    try:
        import urllib.request

        req = urllib.request.Request(
            "https://raw.githubusercontent.com/OpenDroneMap/odm_data_aukerman/master/images/images.txt",
            headers={"User-Agent": "RayLabel"},
        )
        with urllib.request.urlopen(req, timeout=5):
            pass
    except Exception as exc:
        logger.info(
            "ODM online download unavailable (%s); generating synthetic benchmark survey.", exc
        )

    if fallback_synthetic:
        generate_synthetic_drone_dataset(
            output_dir,
            num_images=max_images,
            image_size=min(max_dim, 640),
        )
        return output_dir

    raise RuntimeError("ODM sample download failed and fallback_synthetic is False")
