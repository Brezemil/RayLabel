"""Slice-direct 3D spatial dataset splitting and multi-format export CLI command."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from raylabel.annotation.sidecar import TaskType
from raylabel.cli._common import app, console, parse_xyz_offset, resolve_cli_odm_inputs
from raylabel.export import (
    BoundaryMode,
    ExportConfig,
    ExportFormat,
    export_dataset,
)

_VALID_EXPORT_FORMATS: dict[str, ExportFormat] = {
    "coco": "coco",
    "yolo": "yolo",
    "labelme": "labelme",
    "all": "all",
}


def _parse_export_formats(raw: list[str] | None) -> tuple[ExportFormat, ...]:
    """Validate and narrow repeatable ``--format`` CLI strings into ``ExportFormat``."""
    if not raw:
        return ("coco",)
    out: list[ExportFormat] = []
    for item in raw:
        val = item.strip().lower()
        matched = _VALID_EXPORT_FORMATS.get(val)
        if matched is None:
            valid = ", ".join(_VALID_EXPORT_FORMATS)
            raise typer.BadParameter(
                f"Invalid format '{item}'. Choose from: {valid}.", param_hint="--format"
            )
        out.append(matched)
    return tuple(out)


@app.command("export")
def export_cmd(
    odm_dir: Annotated[
        Path | None,
        typer.Option(
            "--project-dir",
            "--odm-dir",
            "-d",
            help="Path to ODM or Agisoft Metashape project directory (auto-resolves images, mesh, reconstruction, and ortho).",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of raw aerial survey images.",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (.ply / .obj).",
        ),
    ] = None,
    reconstruction: Annotated[
        Path | None,
        typer.Option(
            "--reconstruction",
            "--colmap-dir",
            "-c",
            help="Path to OpenSfM reconstruction.json, Agisoft Metashape .xml, or project directory.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Canonical directory for Labelme JSON sidecars (auto-resolved if omitted).",
        ),
    ] = None,
    ortho: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional georeferenced orthophoto backdrop for splits_map.png and CRS detection.",
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Destination root directory for exported images, labels, GeoJSON, and split map.",
        ),
    ] = Path("data/export"),
    fmt: Annotated[
        list[str] | None,
        typer.Option(
            "--format",
            "-f",
            help="Export annotation format(s): 'coco', 'yolo', 'labelme', or 'all' (repeatable).",
        ),
    ] = None,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Exported geometry type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    slice_size: Annotated[
        int,
        typer.Option(
            "--slice-size",
            "-s",
            help="Target square slice dimension in pixels (ignored when --full-frame is set).",
        ),
    ] = 1024,
    full_frame: Annotated[
        bool,
        typer.Option(
            "--full-frame",
            help="Export unsliced full-frame views instead of tiled slices.",
        ),
    ] = False,
    overlap: Annotated[
        float,
        typer.Option(
            "--overlap",
            help="Fractional tile overlap ratio in [0.0, 1.0).",
        ),
    ] = 0.2,
    boundary_mode: Annotated[
        BoundaryMode,
        typer.Option(
            "--boundary-mode",
            help="Edge tile handling: 'shiftback' (real-pixel inward shift) or 'pad' (uniform stride with black padding).",
        ),
    ] = "shiftback",
    train_ratio: Annotated[
        float,
        typer.Option(
            "--train-ratio",
            help="Fraction of valid slices allocated to train.",
        ),
    ] = 0.70,
    val_ratio: Annotated[
        float,
        typer.Option(
            "--val-ratio",
            help="Fraction of valid slices allocated to val.",
        ),
    ] = 0.15,
    test_ratio: Annotated[
        float,
        typer.Option(
            "--test-ratio",
            help="Fraction of valid slices allocated to test.",
        ),
    ] = 0.15,
    buffer_m: Annotated[
        float,
        typer.Option(
            "--buffer-m",
            help="3D spatial buffer margin (meters) along split boundaries.",
        ),
    ] = 2.0,
    max_footprint_overlap: Annotated[
        float,
        typer.Option(
            "--max-footprint-overlap",
            help="Maximum allowed cross-split ground footprint overlap IoMin ratio (default 0.0).",
        ),
    ] = 0.0,
    object_cluster_eps_m: Annotated[
        float,
        typer.Option(
            "--object-cluster-eps-m",
            help="3D clustering distance threshold (meters) for same-object cross-split isolation.",
        ),
    ] = 1.5,
    verified_only: Annotated[
        bool,
        typer.Option(
            "--verified-only/--include-unverified",
            help="Export only manual and accepted shapes (default) or include unaccepted propagated candidates.",
        ),
    ] = True,
    jpeg_quality: Annotated[
        int | None,
        typer.Option(
            "--jpeg-quality",
            help="Optional JPEG quality (1-100); defaults to lossless PNG.",
        ),
    ] = None,
    crs: Annotated[
        str | None,
        typer.Option(
            "--crs",
            help="Optional explicit projected CRS override (e.g., EPSG:32633) for Metashape XML exports.",
        ),
    ] = None,
    mesh_offset: Annotated[
        str | None,
        typer.Option(
            "--mesh-offset",
            help="Optional mesh shift offset 'ox,oy,oz' in meters (e.g., Metashape Shift X/Y/Z).",
        ),
    ] = None,
) -> None:
    """Slice raw UAV views, split cleanly in 3D UTM space, and export COCO / YOLO / Labelme."""
    res_images, res_mesh, res_rec, res_ann, res_ortho = resolve_cli_odm_inputs(
        odm_dir,
        images_dir,
        mesh,
        reconstruction,
        annotations_dir,
        ortho,
        require_existing_ortho=True,
    )
    offset_xyz = parse_xyz_offset(mesh_offset)

    formats_tuple = _parse_export_formats(fmt)
    eff_slice_size = None if full_frame else slice_size

    config = ExportConfig(
        output_dir=output_dir,
        odm_dir=odm_dir,
        images_dir=res_images,
        mesh_path=res_mesh,
        reconstruction_path=res_rec,
        annotations_dir=res_ann,
        ortho_path=res_ortho,
        formats=formats_tuple,
        task_type=task_type,
        slice_size=eff_slice_size,
        overlap=overlap,
        boundary_mode=boundary_mode,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        buffer_m=buffer_m,
        max_footprint_overlap=max_footprint_overlap,
        object_cluster_eps_m=object_cluster_eps_m,
        verified_only=verified_only,
        jpeg_quality=jpeg_quality,
        crs=crs,
        mesh_offset_xyz=offset_xyz,
    )

    try:
        summary = export_dataset(config)
    except ValueError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title="RayLabel 3D Spatial Export Summary")
    table.add_column("Split", style="cyan")
    table.add_column("Slices", style="green", justify="right")
    table.add_column("Annotations", style="magenta", justify="right")
    for folder in ("train", "val", "test", "buffer"):
        label = "buffer (overlap / excluded)" if folder == "buffer" else folder
        table.add_row(
            label,
            str(summary.slices_by_split.get(folder, 0)),
            str(summary.annotations_by_split.get(folder, 0)),
        )
    console.print(table)
    console.print(f"  Formats Written: [bold]{', '.join(summary.formats_written)}[/bold]")
    console.print(f"  Cross-Split Overlaps: [bold]{summary.cross_split_overlap_violations}[/bold]")
    console.print(f"  Leaked 3D Objects: [bold]{summary.leaked_objects_count}[/bold]")
    console.print(f"  QGIS Footprints: [bold]{summary.geojson_path}[/bold]")
    console.print(f"  Split Map: [bold]{summary.map_path}[/bold]")
    console.print(f"  Summary JSON: [bold]{summary.summary_path}[/bold]")
