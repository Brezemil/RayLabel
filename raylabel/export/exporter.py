"""Unified leakage-free 3D spatial dataset exporter (COCO, YOLO, Labelme, QGIS GeoJSON)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from raylabel._typed.o3d import MeshScene
from raylabel._typed.odm import load_reconstruction, resolve_odm_paths
from raylabel._typed.raster import RasterReader, read_raster_crs, write_image
from raylabel._typed.split_viz import plot_spatial_split_map
from raylabel.annotation.raycaster import PropagationConfig, RaycastingEngine
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    TaskType,
    load_sidecar,
    resolve_annotations_dir,
    resolve_sidecar_path,
    write_sidecar,
)
from raylabel.camera import View
from raylabel.export.formats import (
    ExportFormat,
    build_coco_split_payload,
    export_footprints_geojson,
    resolve_export_formats,
    write_yolo_data_yaml,
    write_yolo_label_file,
)
from raylabel.export.grid import (
    BoundaryMode,
    SliceSpec,
    compute_slice_grid,
    validate_raw_uav_images,
)
from raylabel.export.splitter import (
    ExportFolder,
    SpatialSplitResult,
    compute_slice_spatial_split,
    match_view_for_image,
)

logger = logging.getLogger(__name__)

EXPORT_FOLDERS: tuple[ExportFolder, ...] = ("train", "val", "test", "buffer")


@dataclass(slots=True)
class ExportConfig:
    """Configuration for slice-direct 3D spatial dataset splitting and multi-format export."""

    output_dir: Path = Path("data/export")
    odm_dir: Path | None = None
    images_dir: Path | None = None
    mesh_path: Path | None = None
    reconstruction_path: Path | None = None
    annotations_dir: Path | None = None
    ortho_path: Path | None = None
    formats: tuple[ExportFormat, ...] = ("coco",)
    task_type: TaskType = "segmentation"
    slice_size: int | None = 1024
    overlap: float = 0.2
    boundary_mode: BoundaryMode = "shiftback"
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    buffer_m: float = 2.0
    max_footprint_overlap: float = 0.0
    object_cluster_eps_m: float = 1.5
    verified_only: bool = True
    min_area_fraction: float = 0.01
    min_area_px: float = 16.0
    jpeg_quality: int | None = None
    skip_empty_alpha: bool = True
    crs: str | None = None
    mesh_offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)
    engine: RaycastingEngine | None = None

    def __post_init__(self) -> None:
        if self.odm_dir is not None:
            paths = resolve_odm_paths(
                self.odm_dir,
                images_dir=self.images_dir,
                mesh_path=self.mesh_path,
                reconstruction_path=self.reconstruction_path,
                ortho_path=self.ortho_path,
                annotations_dir=self.annotations_dir,
            )
            if self.images_dir is None:
                self.images_dir = paths.images_dir
            if self.mesh_path is None:
                self.mesh_path = paths.mesh_path
            if self.reconstruction_path is None:
                self.reconstruction_path = paths.reconstruction_path
            if self.ortho_path is None:
                self.ortho_path = paths.ortho_path
            if self.annotations_dir is None and paths.annotations_dir is not None:
                self.annotations_dir = paths.annotations_dir

        if self.images_dir is None or self.mesh_path is None or self.reconstruction_path is None:
            raise ValueError(
                "ExportConfig requires 'images_dir', 'mesh_path', and 'reconstruction_path' "
                "(or 'odm_dir' resolving them)."
            )

        self.annotations_dir = resolve_annotations_dir(
            self.images_dir,
            annotations_dir=self.annotations_dir,
            odm_dir=self.odm_dir,
        )


@dataclass(frozen=True, slots=True)
class ExportSummary:
    """Summary metrics and artifact paths produced by ``export_dataset``."""

    output_dir: Path
    source_images: int
    slices_by_split: dict[str, int]
    annotations_by_split: dict[str, int]
    categories: tuple[str, ...]
    leaked_objects_count: int
    cross_split_overlap_violations: int
    geojson_path: Path
    map_path: Path
    summary_path: Path
    formats_written: tuple[str, ...]
    split_result: SpatialSplitResult = field(repr=False)


def _filter_source_polygons(
    image_path: Path,
    images_dir: Path,
    annotations_dir: Path | None,
    verified_only: bool,
) -> list[PolygonShape]:
    """Load polygons (and Labelme AI-Mask contours) filtering unaccepted candidates by default."""
    sc_p = resolve_sidecar_path(
        image_path.name,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
    )
    if not sc_p.is_file():
        return []
    sc = load_sidecar(sc_p)
    polys = sc.extractable_polygons()
    if verified_only:
        return [p for p in polys if not p.is_candidate]
    return polys


def extract_padded_tile(
    reader: RasterReader,
    spec: SliceSpec,
    *,
    jpeg_quality: int | None,
    skip_empty_alpha: bool,
) -> np.ndarray[Any, np.dtype[np.uint8]] | None:
    """Read tile window from ``reader`` and apply black right/bottom padding when needed."""
    x0, y0, read_w, read_h = spec.x0, spec.y0, spec.read_w, spec.read_h
    alpha = reader.read_alpha(x0, y0, read_w, read_h)
    if skip_empty_alpha and alpha is not None and not bool(alpha.any()):
        return None
    rgb = reader.read_rgb(x0, y0, read_w, read_h)

    if alpha is not None and jpeg_quality is None:
        if spec.is_padded:
            out = np.zeros((spec.out_h, spec.out_w, 4), dtype=np.uint8)
            out[:read_h, :read_w, :3] = rgb
            out[:read_h, :read_w, 3] = alpha
            return out
        return np.ascontiguousarray(np.dstack([rgb, alpha]), dtype=np.uint8)

    if spec.is_padded:
        out_rgb = np.zeros((spec.out_h, spec.out_w, 3), dtype=np.uint8)
        out_rgb[:read_h, :read_w] = rgb
        return out_rgb
    return rgb


def export_dataset(config: ExportConfig) -> ExportSummary:
    """Slice, 3D-raycast spatially split, and export a verified multi-format dataset.

    Guarantees:
    * Only manual and explicitly accepted (`V` / `Shift+V`, `flags.accepted=True`) shapes
      are exported when ``config.verified_only`` is ``True`` (the default).
    * Every slice is raycast onto the ODM 3D surface mesh; off-mesh sky/horizon slices,
      boundary-buffer slices, cross-split overlapping slices (`IoMin > max_footprint_overlap`),
      and 3D object conflicts are isolated into ``output_dir/images/buffer/``.
    * Tile images are written once in a shared layout across COCO, YOLO, and Labelme.
    """
    assert config.images_dir is not None
    assert config.mesh_path is not None
    assert config.reconstruction_path is not None

    raw_images = validate_raw_uav_images(config.images_dir)
    if config.engine is not None:
        engine = config.engine
    else:
        scene = MeshScene(config.mesh_path)
        rec = load_reconstruction(
            config.reconstruction_path,
            ortho_path=config.ortho_path,
            images_dir=config.images_dir,
            crs=config.crs,
            mesh_offset_xyz=config.mesh_offset_xyz,
        )
        engine = RaycastingEngine(
            scene=scene,
            views=rec.views,
            config=PropagationConfig(),
            project_frame=rec.project_frame,
        )

    crs_wkt = ""
    epsg = engine.project_frame.epsg
    if config.ortho_path is not None and config.ortho_path.exists():
        try:
            crs_wkt, ortho_epsg = read_raster_crs(config.ortho_path)
            if epsg is None:
                epsg = ortho_epsg
        except Exception:
            pass
    if not crs_wkt and engine.project_frame.crs_wkt:
        crs_wkt = engine.project_frame.crs_wkt

    out_ext = ".jpg" if config.jpeg_quality is not None else ".png"
    slice_inputs: list[tuple[Path, View, SliceSpec, list[PolygonShape], str]] = []

    for img_path in raw_images:
        view = match_view_for_image(engine.views, img_path)
        if view is None:
            raise ValueError(f"Image '{img_path.name}' not found in reconstruction views.")
        src_polys = _filter_source_polygons(
            img_path,
            config.images_dir,
            config.annotations_dir,
            verified_only=config.verified_only,
        )
        with RasterReader(img_path) as reader:
            specs = compute_slice_grid(
                reader.width,
                reader.height,
                slice_size=config.slice_size,
                overlap=config.overlap,
                boundary_mode=config.boundary_mode,
            )
            for spec in specs:
                if config.skip_empty_alpha:
                    alpha = reader.read_alpha(spec.x0, spec.y0, spec.read_w, spec.read_h)
                    if alpha is not None and not bool(alpha.any()):
                        continue
                slice_inputs.append((img_path, view, spec, src_polys, out_ext))

    split_result = compute_slice_spatial_split(
        engine=engine,
        slice_inputs=slice_inputs,
        slice_size=config.slice_size,
        train_ratio=config.train_ratio,
        val_ratio=config.val_ratio,
        test_ratio=config.test_ratio,
        buffer_m=config.buffer_m,
        max_footprint_overlap=config.max_footprint_overlap,
        object_cluster_eps_m=config.object_cluster_eps_m,
        task_type=config.task_type,
        min_area_fraction=config.min_area_fraction,
        min_area_px=config.min_area_px,
        crs_wkt=crs_wkt,
        epsg=epsg,
    )

    formats = resolve_export_formats(config.formats)
    out_dir = Path(config.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for folder in EXPORT_FOLDERS:
        (out_dir / "images" / folder).mkdir(parents=True, exist_ok=True)

    # Global deterministic class ordering across all formats and splits
    class_names = tuple(
        sorted({poly.label for sf in split_result.slices for poly in sf.annotations})
    )
    class_to_idx = {name: idx for idx, name in enumerate(class_names)}

    # Group slice footprints by source image to read each raster once
    src_path_map = {p.name: p for p in raw_images}
    by_source: dict[str, list[Any]] = {}
    for sf in split_result.slices:
        by_source.setdefault(sf.source_image, []).append(sf)

    for src_name, sf_list in by_source.items():
        with RasterReader(src_path_map[src_name]) as reader:
            for sf in sf_list:
                tile_arr = extract_padded_tile(
                    reader,
                    sf.spec,
                    jpeg_quality=config.jpeg_quality,
                    skip_empty_alpha=config.skip_empty_alpha,
                )
                if tile_arr is None:
                    continue
                tile_path = out_dir / "images" / sf.split / sf.tile_filename
                write_image(tile_path, tile_arr, jpeg_quality=config.jpeg_quality)

                if "labelme" in formats:
                    sc = Sidecar(
                        image_path=sf.tile_filename,
                        image_width=sf.spec.out_w,
                        image_height=sf.spec.out_h,
                        polygons=list(sf.annotations),
                    )
                    write_sidecar(out_dir / "images" / sf.split / f"{sf.tile_stem}.json", sc)

                if "yolo" in formats:
                    lbl_path = out_dir / "labels" / sf.split / f"{sf.tile_stem}.txt"
                    write_yolo_label_file(
                        lbl_path,
                        sf.annotations,
                        sf.spec.out_w,
                        sf.spec.out_h,
                        class_to_idx=class_to_idx,
                        task_type=config.task_type,
                    )

    if "coco" in formats:
        ann_out_dir = out_dir / "annotations"
        ann_out_dir.mkdir(parents=True, exist_ok=True)
        for folder in EXPORT_FOLDERS:
            folder_slices = split_result.slices_for(folder)
            coco_payload = build_coco_split_payload(
                folder_slices, folder, class_names=class_names, task_type=config.task_type
            )
            (ann_out_dir / f"instances_{folder}.json").write_text(
                json.dumps(coco_payload, indent=1),
                encoding="utf-8",
            )

    slices_by_split = {f: len(split_result.slices_for(f)) for f in EXPORT_FOLDERS}
    annotations_by_split = {
        f: sum(len(sf.annotations) for sf in split_result.slices_for(f)) for f in EXPORT_FOLDERS
    }

    if "yolo" in formats:
        write_yolo_data_yaml(
            out_dir,
            class_names=class_names,
            has_val=slices_by_split["val"] > 0,
            has_test=slices_by_split["test"] > 0,
        )

    geojson_path = out_dir / "footprints.geojson"
    export_footprints_geojson(split_result, geojson_path, ortho_path=config.ortho_path)

    map_path = out_dir / "splits_map.png"
    plot_spatial_split_map(split_result, map_path, ortho_path=config.ortho_path)

    summary_path = out_dir / "export_summary.json"
    summary_payload: dict[str, Any] = {
        "source_images": len(raw_images),
        "formats": list(formats),
        "task_type": config.task_type,
        "slice_size": config.slice_size,
        "overlap": config.overlap,
        "boundary_mode": config.boundary_mode,
        "verified_only": config.verified_only,
        "buffer_m": config.buffer_m,
        "max_footprint_overlap": config.max_footprint_overlap,
        "object_cluster_eps_m": config.object_cluster_eps_m,
        "slices_by_split": slices_by_split,
        "annotations_by_split": annotations_by_split,
        "categories": list(class_names),
        "cross_split_overlap_violations": split_result.cross_split_overlap_violations,
        "leaked_objects_count": split_result.leaked_objects_count,
        "footprints_geojson": str(geojson_path),
        "splits_map": str(map_path),
    }
    summary_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    return ExportSummary(
        output_dir=out_dir,
        source_images=len(raw_images),
        slices_by_split=slices_by_split,
        annotations_by_split=annotations_by_split,
        categories=class_names,
        leaked_objects_count=split_result.leaked_objects_count,
        cross_split_overlap_violations=split_result.cross_split_overlap_violations,
        geojson_path=geojson_path,
        map_path=map_path,
        summary_path=summary_path,
        formats_written=tuple(formats),
        split_result=split_result,
    )
