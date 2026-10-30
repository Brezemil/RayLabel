"""Georeferencing: EXIF GPS extraction, UTM projection, and reconstruction alignment."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from pyproj import Transformer

from raylabel._typed.colmap import load_reconstruction, transform_reconstruction
from raylabel._typed.exif import read_gps
from raylabel.types import Mat3, Points3D, Vec3, as_points3d


def utm_epsg_from_latlon(lat: float, lon: float) -> int:
    """Compute the WGS 84 UTM EPSG code for a given latitude and longitude.

    Standard UTM zones are 6 degrees wide, numbered 1 to 60.
    Northern hemisphere: EPSG 32601-32660.
    Southern hemisphere: EPSG 32701-32760.
    """
    if not -80.0 <= lat <= 84.0:
        raise ValueError(f"Latitude {lat} is outside standard UTM bounds (-80 to 84)")
    zone = int((lon + 180.0) / 6.0) + 1
    zone = max(1, min(60, zone))
    return 32600 + zone if lat >= 0.0 else 32700 + zone


wgs84_to_utm_epsg = utm_epsg_from_latlon


def extract_image_gps_utm(images_dir: Path) -> tuple[dict[str, Vec3], int]:
    """Read EXIF GPS tags from all images in images_dir and project to UTM.

    Returns:
        (coords_dict, epsg) where coords_dict maps image filename to UTM (X, Y, Z).
    """
    valid_exts = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
    candidates = sorted([p for p in images_dir.iterdir() if p.suffix.lower() in valid_exts])

    fixes: dict[str, tuple[float, float, float]] = {}
    first_fix: tuple[float, float] | None = None

    for img_path in candidates:
        gps = read_gps(img_path)
        if gps is not None and gps.latitude != 0.0 and gps.longitude != 0.0:
            alt = gps.altitude if gps.altitude is not None else 0.0
            fixes[img_path.name] = (gps.latitude, gps.longitude, alt)
            if first_fix is None:
                first_fix = (gps.latitude, gps.longitude)

    if not fixes or first_fix is None:
        raise ValueError(f"No valid EXIF GPS coordinates found in {images_dir}")

    epsg = utm_epsg_from_latlon(first_fix[0], first_fix[1])
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)

    coords: dict[str, Vec3] = {}
    for name, (lat, lon, alt) in fixes.items():
        x, y, z = transformer.transform(lon, lat, alt)
        coords[name] = np.array([float(x), float(y), float(z)], dtype=np.float64)

    return coords, epsg


def umeyama_similarity_transform(
    source: Points3D,
    target: Points3D,
) -> tuple[float, Mat3, Vec3]:
    """Compute scale, rotation, translation aligning source to target: target ~ s * R @ source + t."""
    X = as_points3d(source)
    Y = as_points3d(target)
    n = len(X)
    if n < 3:
        raise ValueError(f"At least 3 point correspondences required for 3D alignment, got {n}")

    mu_x = np.mean(X, axis=0)
    mu_y = np.mean(Y, axis=0)

    x_c = X - mu_x
    y_c = Y - mu_y

    var_x = float(np.mean(np.sum(x_c**2, axis=1)))
    if var_x < 1e-12:
        raise ValueError("Source points are degenerate (zero variance)")

    cov = (y_c.T @ x_c) / n
    u, d, vt = np.linalg.svd(cov)

    s_mat = np.eye(3, dtype=np.float64)
    if np.linalg.det(u) * np.linalg.det(vt) < 0.0:
        s_mat[2, 2] = -1.0

    R: Mat3 = np.ascontiguousarray(u @ s_mat @ vt)
    s = float(np.sum(d * np.diag(s_mat)) / var_x)
    t: Vec3 = np.ascontiguousarray(mu_y - s * (R @ mu_x))
    return s, R, t


def align_reconstruction_to_utm(
    sparse_dir: Path,
    images_dir: Path,
    out_sparse_dir: Path,
    georef_json: Path,
) -> int:
    """Align a COLMAP sparse reconstruction to UTM coordinates using camera centers and GPS fixes.

    Writes the aligned model to out_sparse_dir and summary to georef_json.

    Returns:
        The number of aligned images.
    """
    gps_utm, epsg = extract_image_gps_utm(images_dir)
    rec = load_reconstruction(sparse_dir)

    common = [name for name in rec.views if name in gps_utm]
    if len(common) < 3:
        raise ValueError(
            f"Need at least 3 matching images between reconstruction and GPS, got {len(common)}"
        )

    src_list: list[Vec3] = [rec.views[name].center for name in common]
    dst_list: list[Vec3] = [gps_utm[name] for name in common]

    src_pts = np.ascontiguousarray(np.array(src_list, dtype=np.float64))
    dst_pts = np.ascontiguousarray(np.array(dst_list, dtype=np.float64))

    s, R, t = umeyama_similarity_transform(src_pts, dst_pts)

    pred_dst = s * (src_pts @ R.T) + t
    rmse_m = float(np.sqrt(np.mean(np.sum((pred_dst - dst_pts) ** 2, axis=1))))
    origin_utm = [
        float(np.mean(dst_pts[:, 0])),
        float(np.mean(dst_pts[:, 1])),
        float(np.mean(dst_pts[:, 2])),
    ]

    transform_reconstruction(sparse_dir, out_sparse_dir, s, R, t)

    georef_json.parent.mkdir(parents=True, exist_ok=True)
    georef_data = {
        "epsg": epsg,
        "num_aligned_images": len(common),
        "scale": float(s),
        "rmse_m": float(rmse_m),
        "rotation": R.tolist(),
        "translation": t.tolist(),
        "origin_utm": origin_utm,
    }
    dumped = json.dumps(georef_data, indent=2)
    georef_json.write_text(dumped, encoding="utf-8")

    out_sparse_dir.mkdir(parents=True, exist_ok=True)
    (out_sparse_dir / "georef.json").write_text(dumped, encoding="utf-8")
    (out_sparse_dir / "georef_report.json").write_text(dumped, encoding="utf-8")

    workspace = out_sparse_dir.parent
    if workspace.exists():
        (workspace / "georef_report.json").write_text(dumped, encoding="utf-8")
        (workspace / "georef.json").write_text(dumped, encoding="utf-8")

    return len(common)
