# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""OpenDroneMap (ODM) and OpenSfM typed adapters: reconstruction I/O, ProjectFrame, and path resolution."""

from __future__ import annotations

import contextlib
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pyproj

from raylabel.camera import (
    FisheyeIntrinsics,
    Intrinsics,
    OpenCVIntrinsics,
    PinholeIntrinsics,
    SimpleRadialIntrinsics,
    View,
    rodrigues_to_rotmat,
    rotmat_to_rodrigues,
)
from raylabel.types import (
    Float64Array,
    Int64Array,
    Points2D,
    Points3D,
    UInt8Image,
    as_points2d,
    as_points3d,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ProjectFrame:
    """Canonical geospatial coordinate reference frame for an ODM project.

    OpenDroneMap uses an explicit UTM offset stored in `odm_georeferencing/coords.txt`
    to keep topocentric vertex coordinates bounded and numerically stable while
    anchoring 3D models and orthophotos into a true projected coordinate system.

    Attributes:
        epsg: Projected Coordinate Reference System (CRS) EPSG integer code (e.g. 32632).
        crs_wkt: Well-Known Text (WKT) representation of the coordinate reference system.
        proj4: PROJ.4 projection definition string.
        offset_xyz: 3D origin translation $(X_0, Y_0, Z_0)$ added to local project coordinates
            to yield absolute UTM/projected coordinates.
    """

    epsg: int | None = None
    crs_wkt: str = ""
    proj4: str = ""
    offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def has_offset(self) -> bool:
        """Check whether local topocentric coordinates have a non-zero origin offset."""
        return any(abs(v) > 1e-9 for v in self.offset_xyz)

    def to_utm_xy(self, pts_xy: Points2D) -> Points2D:
        """Translate 2D points from local project coordinates to UTM coordinates."""
        pts = as_points2d(pts_xy)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        offset = np.array([self.offset_xyz[0], self.offset_xyz[1]], dtype=np.float64)
        return as_points2d(pts + offset)

    def to_utm_xyz(self, pts_xyz: Points3D) -> Points3D:
        """Translate 3D points from local project coordinates to UTM coordinates."""
        pts = as_points3d(pts_xyz)
        if len(pts) == 0:
            return np.zeros((0, 3), dtype=np.float64)
        offset = np.array(self.offset_xyz, dtype=np.float64)
        return as_points3d(pts + offset)

    def to_utm_vec3(
        self, pt: tuple[float, float, float] | Float64Array
    ) -> tuple[float, float, float]:
        """Translate a single 3D vector from local coordinates to UTM coordinates."""
        arr = np.asarray(pt, dtype=np.float64)
        return (
            float(arr[0] + self.offset_xyz[0]),
            float(arr[1] + self.offset_xyz[1]),
            float(arr[2] + self.offset_xyz[2]),
        )

    def to_utm_bounds_xy(
        self, bounds: tuple[float, float, float, float]
    ) -> tuple[float, float, float, float]:
        """Translate a 2D bounding box (min_x, min_y, max_x, max_y) to UTM coordinates."""
        ox, oy = self.offset_xyz[0], self.offset_xyz[1]
        return (bounds[0] + ox, bounds[1] + oy, bounds[2] + ox, bounds[3] + oy)

    def to_local_xy(self, pts_xy: Points2D) -> Points2D:
        """Translate 2D points from UTM coordinates to local project coordinates."""
        pts = as_points2d(pts_xy)
        if len(pts) == 0:
            return np.zeros((0, 2), dtype=np.float64)
        offset = np.array([self.offset_xyz[0], self.offset_xyz[1]], dtype=np.float64)
        return as_points2d(pts - offset)

    def to_local_xyz(self, pts_xyz: Points3D) -> Points3D:
        """Translate 3D points from UTM coordinates to local project coordinates."""
        pts = as_points3d(pts_xyz)
        if len(pts) == 0:
            return np.zeros((0, 3), dtype=np.float64)
        offset = np.array(self.offset_xyz, dtype=np.float64)
        return as_points3d(pts - offset)


@dataclass(frozen=True, slots=True)
class ODMProjectPaths:
    """Standard filesystem layout paths for an OpenDroneMap (ODM) project.

    Attributes:
        odm_dir: Root directory of the ODM project.
        images_dir: Directory containing raw perspective UAV frames.
        mesh_path: Path to the 3D surface mesh (typically `odm_meshing/odm_mesh.ply`).
        reconstruction_path: Path to the OpenSfM `reconstruction.json` file.
        ortho_path: Optional path to Cloud-Optimized GeoTIFF (COG) orthophoto.
        coords_path: Optional path to georeferencing coordinates file (`coords.txt`).
        proj_path: Optional path to PROJ.4 projection definition (`proj.txt`).
        annotations_dir: Optional path to directory containing Labelme JSON sidecars.
    """

    odm_dir: Path
    images_dir: Path
    mesh_path: Path
    reconstruction_path: Path
    ortho_path: Path | None = None
    coords_path: Path | None = None
    proj_path: Path | None = None
    annotations_dir: Path | None = None


def resolve_odm_paths(
    odm_dir: Path,
    *,
    images_dir: Path | None = None,
    mesh_path: Path | None = None,
    reconstruction_path: Path | None = None,
    ortho_path: Path | None = None,
    annotations_dir: Path | None = None,
) -> ODMProjectPaths:
    """Resolve standard OpenDroneMap (ODM) directories and artifact paths.

    Args:
        odm_dir: Root directory of the ODM project or dataset.
        images_dir: Optional override for images directory.
        mesh_path: Optional override for 3D surface mesh file.
        reconstruction_path: Optional override for OpenSfM reconstruction.json file.
        ortho_path: Optional override for GeoTIFF orthophoto.
        annotations_dir: Optional override for annotations directory.

    Returns:
        Resolved ODMProjectPaths dataclass.
    """
    base = Path(odm_dir).resolve()
    res_images = Path(images_dir).resolve() if images_dir is not None else base / "images"

    if mesh_path is not None:
        res_mesh = Path(mesh_path).resolve()
    elif (base / "odm_meshing" / "odm_mesh.ply").is_file():
        res_mesh = base / "odm_meshing" / "odm_mesh.ply"
    elif (base / "odm_meshing" / "odm_25dmesh.ply").is_file():
        logger.warning(
            "Full 3D mesh odm_mesh.ply not found; falling back to 2.5D mesh %s",
            base / "odm_meshing" / "odm_25dmesh.ply",
        )
        res_mesh = base / "odm_meshing" / "odm_25dmesh.ply"
    elif (base / "mesh.ply").is_file():
        res_mesh = base / "mesh.ply"
    else:
        mesh_cands = (
            sorted(
                p for p in base.iterdir() if p.is_file() and p.suffix.lower() in {".obj", ".ply"}
            )
            if base.is_dir()
            else []
        )
        if len(mesh_cands) == 1:
            res_mesh = mesh_cands[0]
        elif len(mesh_cands) > 1:
            names = ", ".join(p.name for p in mesh_cands)
            raise ValueError(
                f"Multiple mesh files found in {base}: {names}. Specify one explicitly with --mesh."
            )
        else:
            res_mesh = base / "odm_meshing" / "odm_mesh.ply"

    if reconstruction_path is not None:
        res_rec = Path(reconstruction_path).resolve()
    elif (base / "opensfm" / "reconstruction.json").is_file():
        res_rec = base / "opensfm" / "reconstruction.json"
    elif (base / "reconstruction.json").is_file():
        res_rec = base / "reconstruction.json"
    elif (base / "sparse" / "0" / "reconstruction.json").is_file():
        res_rec = base / "sparse" / "0" / "reconstruction.json"
    elif (base / "0" / "reconstruction.json").is_file():
        res_rec = base / "0" / "reconstruction.json"
    else:
        xml_cands = (
            sorted(p for p in base.iterdir() if p.is_file() and p.suffix.lower() == ".xml")
            if base.is_dir()
            else []
        )
        if len(xml_cands) == 1:
            res_rec = xml_cands[0]
        elif len(xml_cands) > 1:
            names = ", ".join(p.name for p in xml_cands)
            raise ValueError(
                f"Multiple Metashape XML files found in {base}: {names}. "
                "Specify one explicitly with --reconstruction."
            )
        else:
            res_rec = base / "opensfm" / "reconstruction.json"

    if ortho_path is not None:
        res_ortho: Path | None = Path(ortho_path).resolve()
    elif (base / "odm_orthophoto" / "odm_orthophoto.tif").is_file():
        res_ortho = base / "odm_orthophoto" / "odm_orthophoto.tif"
    elif (base / "ortho.tif").is_file():
        res_ortho = base / "ortho.tif"
    else:
        tif_cands = (
            sorted(
                p
                for p in base.iterdir()
                if p.is_file()
                and p.suffix.lower() in {".tif", ".tiff"}
                and not any(tok in p.stem.lower() for tok in ("dsm", "dem", "dtm"))
            )
            if base.is_dir()
            else []
        )
        if len(tif_cands) == 1:
            res_ortho = tif_cands[0]
        else:
            if len(tif_cands) > 1:
                logger.warning(
                    "Multiple GeoTIFF candidates found in %s (%s); specify one explicitly with --ortho.",
                    base,
                    ", ".join(p.name for p in tif_cands),
                )
            res_ortho = None

    if (base / "odm_georeferencing" / "coords.txt").is_file():
        res_coords: Path | None = base / "odm_georeferencing" / "coords.txt"
    elif (base / "odm_georeferencing" / "odm_georeferencing_model_geo.txt").is_file():
        res_coords = base / "odm_georeferencing" / "odm_georeferencing_model_geo.txt"
    elif (base / "coords.txt").is_file():
        res_coords = base / "coords.txt"
    else:
        res_coords = None

    if (base / "odm_georeferencing" / "proj.txt").is_file():
        res_proj: Path | None = base / "odm_georeferencing" / "proj.txt"
    elif (base / "proj.txt").is_file():
        res_proj = base / "proj.txt"
    else:
        res_proj = None

    if annotations_dir is not None:
        res_ann: Path | None = Path(annotations_dir).resolve()
    elif (base / "annotations").is_dir():
        res_ann = base / "annotations"
    else:
        res_ann = None

    return ODMProjectPaths(
        odm_dir=base,
        images_dir=res_images,
        mesh_path=res_mesh,
        reconstruction_path=res_rec,
        ortho_path=res_ortho,
        coords_path=res_coords,
        proj_path=res_proj,
        annotations_dir=res_ann,
    )


def load_project_frame(path: Path, ortho_path: Path | None = None) -> ProjectFrame:
    """Load and parse the project coordinate reference frame from ODM georeferencing artifacts.

    Searches `odm_georeferencing/coords.txt`, `odm_georeferencing/proj.txt`, legacy `georef.json`,
    or orthophoto metadata to determine the EPSG code, WKT string, and local topocentric offset.

    Args:
        path: Path to ODM project root, reconstruction file, or opensfm directory.
        ortho_path: Optional explicit path to orthophoto GeoTIFF.

    Returns:
        Populated ProjectFrame.
    """
    p = Path(path).resolve()
    candidate_roots: list[Path] = []
    if p.is_file():
        candidate_roots.extend([p.parent, p.parent.parent, p.parent.parent.parent])
    else:
        candidate_roots.extend([p, p.parent, p.parent.parent])

    epsg: int | None = None
    offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)
    coords_offset_found: bool = False
    proj4: str = ""
    crs_wkt: str = ""

    # 1. Parse coords.txt
    coords_file: Path | None = None
    if p.is_file() and p.suffix.lower() == ".txt" and p.name.lower() != "proj.txt":
        coords_file = p
    if coords_file is None:
        for r in candidate_roots:
            c1 = r / "odm_georeferencing" / "coords.txt"
            c2 = r / "odm_georeferencing" / "odm_georeferencing_model_geo.txt"
            c3 = r / "coords.txt"
            if c1.is_file():
                coords_file = c1
                break
            if c2.is_file():
                coords_file = c2
                break
            if c3.is_file():
                coords_file = c3
                break

    if coords_file is not None:
        try:
            raw_text = coords_file.read_text(encoding="utf-8")
            lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
            if len(lines) >= 1:
                line1 = lines[0]
                m = re.search(r"UTM\s+(?:zone\s+)?(\d+)\s*([NS])", line1, re.IGNORECASE)
                if m:
                    zone = int(m.group(1))
                    hemi = m.group(2).upper()
                    upper1 = line1.upper()
                    if (
                        ("ETRS89" in upper1 or "ETRF" in upper1)
                        and hemi == "N"
                        and 28 <= zone <= 38
                    ):
                        epsg = 25800 + zone
                    elif "NAD83" in upper1 and hemi == "N" and 1 <= zone <= 23:
                        epsg = 26900 + zone
                    else:
                        epsg = (32600 if hemi == "N" else 32700) + zone
                elif line1.upper().startswith("EPSG:"):
                    with contextlib.suppress(ValueError):
                        epsg = int(line1.split(":")[1].strip())
                elif line1.startswith("+proj"):
                    proj4 = line1
                    with contextlib.suppress(Exception):
                        crs_temp = pyproj.CRS.from_string(line1)
                        epsg = crs_temp.to_epsg()
            if len(lines) >= 2:
                parts = lines[1].split()
                if len(parts) >= 2:
                    ox = float(parts[0])
                    oy = float(parts[1])
                    oz = float(parts[2]) if len(parts) >= 3 else 0.0
                    offset_xyz = (ox, oy, oz)
                    coords_offset_found = True
        except Exception as exc:
            logger.warning("Error parsing coords file %s: %s", coords_file, exc)

    # 2. Parse proj.txt
    for r in candidate_roots:
        p_file = r / "odm_georeferencing" / "proj.txt"
        if not p_file.is_file():
            p_file = r / "proj.txt"
        if p_file.is_file():
            with contextlib.suppress(Exception):
                proj4_text = p_file.read_text(encoding="utf-8").strip()
                if proj4_text:
                    proj4 = proj4_text
                    if epsg is None:
                        crs_temp = pyproj.CRS.from_string(proj4_text)
                        epsg = crs_temp.to_epsg()
            break

    # 3. Check legacy georef.json
    for r in candidate_roots:
        gj = r / "georef.json"
        if gj.is_file():
            with contextlib.suppress(Exception):
                data: dict[str, Any] = json.loads(gj.read_text(encoding="utf-8"))
                if epsg is None and "epsg" in data:
                    epsg = int(data["epsg"])
                if not coords_offset_found and "origin_utm" in data:
                    orig = data["origin_utm"]
                    offset_xyz = (
                        float(orig[0]),
                        float(orig[1]),
                        float(orig[2]) if len(orig) >= 3 else 0.0,
                    )
            break

    # 4. Check orthophoto GeoTIFF metadata
    target_ortho: Path | None = None
    if ortho_path is not None and Path(ortho_path).is_file():
        target_ortho = Path(ortho_path).resolve()
    else:
        for r in candidate_roots:
            o1 = r / "odm_orthophoto" / "odm_orthophoto.tif"
            o2 = r / "ortho.tif"
            if o1.is_file():
                target_ortho = o1
                break
            if o2.is_file():
                target_ortho = o2
                break

    if target_ortho is not None:
        with contextlib.suppress(Exception):
            from osgeo import gdal  # type: ignore[import-untyped]

            ds = gdal.Open(str(target_ortho))
            if ds is not None:
                pwkt = str(ds.GetProjection() or "")
                if pwkt:
                    crs_wkt = pwkt
                    with contextlib.suppress(Exception):
                        crs_o = pyproj.CRS.from_wkt(pwkt)
                        if epsg is None:
                            epsg = crs_o.to_epsg()

    # 5. Populate crs_wkt and proj4 if epsg is resolved
    if epsg is not None:
        with contextlib.suppress(Exception):
            crs_final = pyproj.CRS.from_epsg(epsg)
            if not crs_wkt:
                crs_wkt = crs_final.to_wkt()
            if not proj4:
                proj4 = crs_final.to_proj4()

    return ProjectFrame(epsg=epsg, crs_wkt=crs_wkt, proj4=proj4, offset_xyz=offset_xyz)


@dataclass(frozen=True, slots=True)
class LoadedReconstruction:
    """Loaded aerial photogrammetry reconstruction containing registered camera views and 3D tie points.

    Attributes:
        views: Mapping from image identifier or filename to registered View instance.
        points3d: Array of 3D sparse surface tie points (N, 3) in local topocentric coordinates.
        point_ids: Array of unique integer IDs (N,) associated with each tie point.
        point_colors: Array of RGB color values (N, 3) for each tie point (uint8).
        project_frame: Canonical geospatial coordinate reference frame and UTM origin offset.
    """

    views: dict[str, View]
    points3d: Points3D
    point_ids: Int64Array
    point_colors: UInt8Image
    project_frame: ProjectFrame = field(default_factory=ProjectFrame)


def load_reconstruction(
    path: Path,
    *,
    ortho_path: Path | None = None,
    images_dir: Path | None = None,
    crs: str | None = None,
    mesh_offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> LoadedReconstruction:
    """Load an ODM/OpenSfM ``reconstruction.json`` or Agisoft Metashape ``.xml`` export.

    Args:
        path: Path to OpenSfM ``reconstruction.json``, Metashape ``.xml``, or project directory.
        ortho_path: Optional GeoTIFF orthophoto used for CRS fallback on Metashape exports.
        images_dir: Optional images directory used to match extensionless Metashape labels.
        crs: Optional explicit CRS override (e.g., ``"EPSG:32633"``).
        mesh_offset_xyz: Optional mesh shift ``(ox, oy, oz)`` subtracted from world camera poses.

    Returns:
        Populated LoadedReconstruction instance.

    Raises:
        FileNotFoundError: If no supported reconstruction file can be located.
        ValueError: If multiple ambiguous Metashape XML files exist in ``path``.
    """
    p = Path(path).resolve()
    if p.is_file() and p.suffix.lower() == ".xml":
        from raylabel._typed.metashape import load_metashape_reconstruction
        from raylabel._typed.raster import read_raster_crs

        return load_metashape_reconstruction(
            p,
            ortho_path=ortho_path,
            images_dir=images_dir,
            crs_override=crs,
            mesh_offset_xyz=mesh_offset_xyz,
            read_raster_crs_fn=read_raster_crs,
        )

    rec_file: Path | None = None
    if p.is_file() and p.suffix.lower() == ".json":
        rec_file = p
    elif (p / "reconstruction.json").is_file():
        rec_file = p / "reconstruction.json"
    elif (p / "opensfm" / "reconstruction.json").is_file():
        rec_file = p / "opensfm" / "reconstruction.json"
    elif (p / "sparse" / "0" / "reconstruction.json").is_file():
        rec_file = p / "sparse" / "0" / "reconstruction.json"
    elif (p / "0" / "reconstruction.json").is_file():
        rec_file = p / "0" / "reconstruction.json"
    elif p.is_dir():
        xml_cands = sorted(
            cand for cand in p.iterdir() if cand.is_file() and cand.suffix.lower() == ".xml"
        )
        if len(xml_cands) == 1:
            from raylabel._typed.metashape import load_metashape_reconstruction
            from raylabel._typed.raster import read_raster_crs

            return load_metashape_reconstruction(
                xml_cands[0],
                ortho_path=ortho_path,
                images_dir=images_dir,
                crs_override=crs,
                mesh_offset_xyz=mesh_offset_xyz,
                read_raster_crs_fn=read_raster_crs,
            )
        if len(xml_cands) > 1:
            names = ", ".join(cand.name for cand in xml_cands)
            raise ValueError(
                f"Multiple Metashape XML files found in {p}: {names}. "
                "Specify one explicitly with --reconstruction."
            )
    if rec_file is None and (p.parent / "reconstruction.json").is_file():
        rec_file = p.parent / "reconstruction.json"
    elif rec_file is None and (p.parent / "opensfm" / "reconstruction.json").is_file():
        rec_file = p.parent / "opensfm" / "reconstruction.json"

    if rec_file is None or not rec_file.is_file():
        raise FileNotFoundError(f"No reconstruction.json or Metashape .xml found in {path}")

    raw = json.loads(rec_file.read_text(encoding="utf-8"))
    rec_data: dict[str, Any]
    if isinstance(raw, list):
        if not raw:
            return LoadedReconstruction(
                views={},
                points3d=np.zeros((0, 3), dtype=np.float64),
                point_ids=np.zeros(0, dtype=np.int64),
                point_colors=np.zeros((0, 3), dtype=np.uint8),
                project_frame=load_project_frame(rec_file),
            )
        if len(raw) > 1:
            logger.warning(
                "Multiple (%d) sub-reconstructions in %s; selecting largest by shot count",
                len(raw),
                rec_file,
            )

            def _shot_count(item: dict[str, Any]) -> int:
                shots = item.get("shots", {})
                return len(shots) if isinstance(shots, dict) else 0

            rec_data = max(raw, key=_shot_count)
        else:
            rec_data = raw[0]
    elif isinstance(raw, dict):
        rec_data = raw
    else:
        raise ValueError(f"Unrecognized reconstruction.json format in {rec_file}")

    # 1. Parse Cameras
    cameras_dict: dict[str, Any] = rec_data.get("cameras", {})
    camera_models: dict[str, Intrinsics] = {}
    for cam_id, cam_d in cameras_dict.items():
        width = int(cam_d.get("width", 640))
        height = int(cam_d.get("height", 640))
        normalizer = float(max(width, height))
        cx = float(cam_d.get("c_x", 0.0)) * normalizer + float(width) * 0.5
        cy = float(cam_d.get("c_y", 0.0)) * normalizer + float(height) * 0.5
        focal_x_norm = float(cam_d.get("focal_x", cam_d.get("focal", 0.8)))
        aspect_ratio = float(cam_d.get("aspect_ratio", 1.0))
        focal_y_norm = float(cam_d.get("focal_y", focal_x_norm * aspect_ratio))
        focal_x = focal_x_norm * normalizer
        focal_y = focal_y_norm * normalizer
        proj_type = str(cam_d.get("projection_type", "perspective")).lower()
        k1 = float(cam_d.get("k1", 0.0))
        k2 = float(cam_d.get("k2", 0.0))
        k3 = float(cam_d.get("k3", 0.0))
        p1 = float(cam_d.get("p1", 0.0))
        p2 = float(cam_d.get("p2", 0.0))

        if proj_type == "pinhole" or (
            proj_type == "perspective"
            and abs(k1) < 1e-9
            and abs(k2) < 1e-9
            and abs(k3) < 1e-9
            and abs(p1) < 1e-9
            and abs(p2) < 1e-9
        ):
            intr: Intrinsics = PinholeIntrinsics(
                fx=focal_x, fy=focal_y, cx=cx, cy=cy, w=width, h=height
            )
        elif proj_type == "simple_radial":
            intr = SimpleRadialIntrinsics(
                focal=focal_x, cx=cx, cy=cy, k1=k1, width=width, height=height
            )
        elif proj_type in ("perspective", "radial", "brown"):
            intr = OpenCVIntrinsics(
                fx=focal_x,
                fy=focal_y,
                cx=cx,
                cy=cy,
                k1=k1,
                k2=k2,
                p1=p1,
                p2=p2,
                width=width,
                height=height,
                k3=k3,
            )
        elif proj_type == "fisheye":
            intr = FisheyeIntrinsics(
                fx=focal_x,
                fy=focal_y,
                cx=cx,
                cy=cy,
                k1=k1,
                k2=k2,
                width=width,
                height=height,
            )
        else:
            intr = OpenCVIntrinsics(
                fx=focal_x,
                fy=focal_y,
                cx=cx,
                cy=cy,
                k1=k1,
                k2=k2,
                p1=p1,
                p2=p2,
                width=width,
                height=height,
                k3=k3,
            )
        camera_models[cam_id] = intr

    # 2. Parse Shots (registered views)
    shots_dict: dict[str, Any] = rec_data.get("shots", {})
    views: dict[str, View] = {}
    default_intr: Intrinsics = PinholeIntrinsics(
        fx=500.0, fy=500.0, cx=320.0, cy=320.0, w=640, h=640
    )
    for idx, (shot_name, shot_d) in enumerate(shots_dict.items()):
        cam_id = str(shot_d.get("camera", ""))
        intr_cand = camera_models.get(cam_id)
        if intr_cand is None:
            logger.warning(
                "Shot '%s' references missing camera '%s'; using fallback intrinsics",
                shot_name,
                cam_id,
            )
            intr: Intrinsics = next(iter(camera_models.values()), default_intr)
        else:
            intr = intr_cand
        r_vec = np.asarray(shot_d.get("rotation", [0.0, 0.0, 0.0]), dtype=np.float64)
        t_vec = np.asarray(shot_d.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        R = rodrigues_to_rotmat(r_vec)
        t = np.ascontiguousarray(t_vec, dtype=np.float64)
        views[shot_name] = View(name=shot_name, R=R, t=t, intrinsics=intr, image_id=idx + 1)

    # 3. Parse 3D Points
    points_dict: dict[str, Any] = rec_data.get("points", {})
    pts_list: list[list[float]] = []
    ids_list: list[int] = []
    cols_list: list[list[int]] = []
    for pt_key, pt_d in points_dict.items():
        coords = pt_d.get("coordinates", [0.0, 0.0, 0.0])
        color = pt_d.get("color", [128, 128, 128])
        pts_list.append([float(c) for c in coords])
        cols_list.append([int(c) for c in color])
        try:
            ids_list.append(int(pt_key))
        except ValueError:
            ids_list.append(len(ids_list) + 1)

    points3d = (
        as_points3d(np.array(pts_list, dtype=np.float64))
        if pts_list
        else np.zeros((0, 3), dtype=np.float64)
    )
    point_ids = np.array(ids_list, dtype=np.int64) if ids_list else np.zeros(0, dtype=np.int64)
    point_colors = (
        np.array(cols_list, dtype=np.uint8) if cols_list else np.zeros((0, 3), dtype=np.uint8)
    )

    project_frame = load_project_frame(rec_file)
    return LoadedReconstruction(
        views=views,
        points3d=points3d,
        point_ids=point_ids,
        point_colors=point_colors,
        project_frame=project_frame,
    )


_CameraKey = tuple[int, int, str, float, float, float, float, float, float, float, float, float]


def _extract_camera_key_and_dict(
    intr: Intrinsics,
) -> tuple[_CameraKey, str, float, dict[str, Any]]:
    """Build OpenSfM camera JSON dictionary and full-parameter deduplication key."""
    w = int(intr.width)
    h = int(intr.height)
    normalizer = float(max(w, h))
    cx_val = float(getattr(intr, "cx", float(w) * 0.5))
    cy_val = float(getattr(intr, "cy", float(h) * 0.5))
    fx_val = float(getattr(intr, "fx", normalizer))
    fy_val = float(getattr(intr, "fy", normalizer))

    c_x = (cx_val - float(w) * 0.5) / normalizer
    c_y = (cy_val - float(h) * 0.5) / normalizer
    focal_x = fx_val / normalizer
    focal_y = fy_val / normalizer

    k1 = 0.0
    k2 = 0.0
    k3 = 0.0
    p1 = 0.0
    p2 = 0.0

    if isinstance(intr, SimpleRadialIntrinsics):
        proj_type = "simple_radial"
        k1 = float(intr.k1)
        cam_d: dict[str, Any] = {
            "projection_type": "simple_radial",
            "width": w,
            "height": h,
            "focal": focal_x,
            "focal_x": focal_x,
            "focal_y": focal_y,
            "c_x": c_x,
            "c_y": c_y,
            "k1": k1,
        }
    elif isinstance(intr, OpenCVIntrinsics):
        proj_type = "brown"
        k1 = float(intr.k1)
        k2 = float(intr.k2)
        k3 = float(intr.k3)
        p1 = float(intr.p1)
        p2 = float(intr.p2)
        cam_d = {
            "projection_type": "brown",
            "width": w,
            "height": h,
            "focal_x": focal_x,
            "focal_y": focal_y,
            "c_x": c_x,
            "c_y": c_y,
            "k1": k1,
            "k2": k2,
            "k3": k3,
            "p1": p1,
            "p2": p2,
        }
    elif isinstance(intr, FisheyeIntrinsics):
        proj_type = "fisheye"
        k1 = float(intr.k1)
        k2 = float(intr.k2)
        cam_d = {
            "projection_type": "fisheye",
            "width": w,
            "height": h,
            "focal_x": focal_x,
            "focal_y": focal_y,
            "c_x": c_x,
            "c_y": c_y,
            "k1": k1,
            "k2": k2,
        }
    else:
        proj_type = "perspective"
        cam_d = {
            "projection_type": "perspective",
            "width": w,
            "height": h,
            "focal": focal_x,
            "focal_x": focal_x,
            "focal_y": focal_y,
            "c_x": c_x,
            "c_y": c_y,
            "k1": 0.0,
            "k2": 0.0,
        }

    cam_key: _CameraKey = (
        w,
        h,
        proj_type,
        round(focal_x, 6),
        round(focal_y, 6),
        round(c_x, 6),
        round(c_y, 6),
        round(k1, 6),
        round(k2, 6),
        round(k3, 6),
        round(p1, 6),
        round(p2, 6),
    )
    return cam_key, proj_type, focal_x, cam_d


def save_synthetic_reconstruction(
    output_dir: Path,
    views: list[View],
    points3d: Points3D,
    colors: UInt8Image | None = None,
    project_frame: ProjectFrame | None = None,
) -> Path:
    """Save camera views and 3D points as a valid OpenSfM reconstruction.json file.

    Also writes `odm_georeferencing/coords.txt` and `odm_georeferencing/proj.txt`
    if a ProjectFrame with an EPSG code is provided.

    Args:
        output_dir: Directory where reconstruction.json (and optional odm_georeferencing) is written,
            or direct path to a destination .json file.
        views: List of registered View objects.
        points3d: Array of 3D tie points (N, 3).
        colors: Optional array of RGB colors (N, 3) for each tie point.
        project_frame: Optional ProjectFrame containing geospatial CRS and UTM origin offsets.

    Returns:
        Path to the saved reconstruction.json file.
    """
    out_path = Path(output_dir)
    if out_path.suffix.lower() == ".json":
        rec_file = out_path
        target_dir = out_path.parent
    else:
        target_dir = out_path
        rec_file = out_path / "reconstruction.json"

    target_dir.mkdir(parents=True, exist_ok=True)

    cameras_out: dict[str, dict[str, Any]] = {}
    cam_id_map: dict[_CameraKey, str] = {}
    next_cam_idx = 1

    for view in views:
        cam_key, proj_type, focal_x, cam_d = _extract_camera_key_and_dict(view.intrinsics)
        w = int(view.intrinsics.width)
        h = int(view.intrinsics.height)
        if cam_key not in cam_id_map:
            cid = f"v2 odm_{proj_type} {w} {h} {focal_x:.4f} {next_cam_idx}"
            cam_id_map[cam_key] = cid
            cameras_out[cid] = cam_d
            next_cam_idx += 1

    shots_out: dict[str, dict[str, Any]] = {}
    for view in views:
        cam_key, _, _, _ = _extract_camera_key_and_dict(view.intrinsics)
        cid = cam_id_map.get(cam_key, next(iter(cameras_out.keys())) if cameras_out else "camera_0")

        r_vec = rotmat_to_rodrigues(view.R)
        shots_out[view.name] = {
            "camera": cid,
            "rotation": [float(v) for v in r_vec],
            "translation": [float(v) for v in view.t],
        }

    pts = as_points3d(points3d)
    if colors is not None and len(colors) == len(pts):
        cols = np.asarray(colors, dtype=np.uint8)
    else:
        cols = np.full((len(pts), 3), 128, dtype=np.uint8)

    points_out: dict[str, dict[str, Any]] = {}
    for i in range(len(pts)):
        points_out[str(i + 1)] = {
            "coordinates": [float(c) for c in pts[i]],
            "color": [int(c) for c in cols[i]],
        }

    rec_data = [{"cameras": cameras_out, "shots": shots_out, "points": points_out}]
    rec_file.write_text(json.dumps(rec_data, indent=2), encoding="utf-8")

    # If project_frame is supplied with an EPSG code, write coords.txt and proj.txt
    if project_frame is not None and project_frame.epsg is not None:
        odm_root = target_dir
        if odm_root.name in ("opensfm", "0"):
            odm_root = odm_root.parent
        if odm_root.name == "sparse":
            odm_root = odm_root.parent

        georef_dir = odm_root / "odm_georeferencing"
        georef_dir.mkdir(parents=True, exist_ok=True)
        epsg = project_frame.epsg
        if 32601 <= epsg <= 32660:
            zone = epsg - 32600
            line1 = f"WGS84 UTM {zone}N"
        elif 32701 <= epsg <= 32760:
            zone = epsg - 32700
            line1 = f"WGS84 UTM {zone}S"
        else:
            line1 = f"EPSG:{epsg}"

        ox, oy, oz = project_frame.offset_xyz
        coords_file = georef_dir / "coords.txt"
        coords_file.write_text(f"{line1}\n{ox:.6f} {oy:.6f} {oz:.6f}\n", encoding="utf-8")

        if project_frame.proj4:
            proj_file = georef_dir / "proj.txt"
            proj_file.write_text(f"{project_frame.proj4}\n", encoding="utf-8")

    return rec_file


resolve_project_paths = resolve_odm_paths

__all__ = [
    "LoadedReconstruction",
    "ODMProjectPaths",
    "ProjectFrame",
    "load_project_frame",
    "load_reconstruction",
    "resolve_odm_paths",
    "resolve_project_paths",
    "save_synthetic_reconstruction",
]
