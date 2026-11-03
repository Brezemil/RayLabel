r"""Georeferencing: EXIF GPS extraction, UTM projection, and reconstruction alignment.

This module extracts GPS positioning data from drone imagery EXIF metadata,
projects coordinates into standard WGS 84 Universal Transverse Mercator (UTM) zones,
and aligns unscaled COLMAP photogrammetric sparse reconstructions into metric
spatial reference systems using the Umeyama 7-DoF similarity transformation.

Mathematical Formulation:

UTM Zone Calculation:
For longitude $\\lambda \\in [-180^{\circ}, 180^{\circ}]$ and latitude $\\phi$:

$$
\\text{Zone} = \\left\\lfloor \\frac{\\lambda + 180^{\circ}}{6^{\circ}} \\right\\rfloor + 1
$$

$$
\\text{EPSG} = \\begin{cases} 32600 + \\text{Zone}, & \\phi \\ge 0 \\\\ 32700 + \\text{Zone}, & \\phi < 0 \\end{cases}
$$

Umeyama 7-DoF Similarity Transform:
Given $N \\ge 3$ point pairs $(\\mathbf{x}_i, \\mathbf{y}_i)$ representing reconstruction camera
centers and projected UTM GPS coordinates, the optimal scale $s$, 3D rotation $\\mathbf{R}$,
and 3D translation $\\mathbf{t}$ minimizing least-squares error:

$$
\\min_{s, \\mathbf{R}, \\mathbf{t}} \\frac{1}{N} \\sum_{i=1}^N \\| \\mathbf{y}_i - (s \\mathbf{R} \\mathbf{x}_i + \\mathbf{t}) \\|_2^2
$$

are solved via Singular Value Decomposition (SVD):

$$
\\mathbf{\\mu}_x = \\frac{1}{N} \\sum_{i=1}^N \\mathbf{x}_i, \\quad \\mathbf{\\mu}_y = \\frac{1}{N} \\sum_{i=1}^N \\mathbf{y}_i
$$

$$
\\mathbf{\\Sigma}_{yx} = \\frac{1}{N} \\sum_{i=1}^N (\\mathbf{y}_i - \\mathbf{\\mu}_y) (\\mathbf{x}_i - \\mathbf{\\mu}_x)^T = \\mathbf{U} \\mathbf{D} \\mathbf{V}^T
$$

$$
\\mathbf{S} = \\operatorname{diag}(1, 1, \\det(\\mathbf{U}) \\det(\\mathbf{V}))
$$

$$
\\mathbf{R} = \\mathbf{U} \\mathbf{S} \\mathbf{V}^T
$$

$$
s = \\frac{\\operatorname{tr}(\\mathbf{D} \\mathbf{S})}{\\sigma_x^2}
$$

$$
\\mathbf{t} = \\mathbf{\\mu}_y - s \\mathbf{R} \\mathbf{\\mu}_x
$$
"""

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

    Args:
        lat: Latitude in decimal degrees [-80.0, 84.0].
        lon: Longitude in decimal degrees [-180.0, 180.0].

    Returns:
        EPSG integer code for the corresponding UTM zone.

    Raises:
        ValueError: If latitude falls outside standard UTM coverage bounds.
    """
    if not -80.0 <= lat <= 84.0:
        raise ValueError(f"Latitude {lat} is outside standard UTM bounds (-80 to 84)")
    zone = int((lon + 180.0) / 6.0) + 1
    zone = max(1, min(60, zone))
    return 32600 + zone if lat >= 0.0 else 32700 + zone


wgs84_to_utm_epsg = utm_epsg_from_latlon


def extract_image_gps_utm(images_dir: Path) -> tuple[dict[str, Vec3], int]:
    """Read EXIF GPS tags from all images in images_dir and project to UTM.

    Args:
        images_dir: Path to directory containing drone images.

    Returns:
        Tuple of (coords_dict, epsg) where coords_dict maps image filename
        to projected UTM coordinates [Easting, Northing, Altitude].

    Raises:
        ValueError: If no valid EXIF GPS coordinates are found across the images.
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
    r"""Compute optimal 7-DoF similarity transform aligning source to target.

    Solves for scale $s$, rotation $\\mathbf{R}$, and translation $\\mathbf{t}$
    such that $\\mathbf{y}_i \\approx s \\mathbf{R} \\mathbf{x}_i + \\mathbf{t}$.

    Args:
        source: (N, 3) source 3D points.
        target: (N, 3) destination 3D points.

    Returns:
        Tuple of (scale, rotation_matrix, translation_vector).

    Raises:
        ValueError: If fewer than 3 correspondences are provided or points are degenerate.
    """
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

    Writes the aligned model to out_sparse_dir and georeferencing summary to georef_json.

    Args:
        sparse_dir: Directory containing input unaligned COLMAP reconstruction.
        images_dir: Directory containing input imagery with EXIF GPS metadata.
        out_sparse_dir: Destination directory for the aligned COLMAP model.
        georef_json: Destination path for georeferencing metadata JSON.

    Returns:
        Number of images successfully aligned to UTM GPS coordinates.

    Raises:
        ValueError: If fewer than 3 images have matching GPS fixes and reconstruction views.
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
