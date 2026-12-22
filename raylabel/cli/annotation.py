"""Interactive annotation GUI and batch 3D raycast propagation CLI commands."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from raylabel._typed.labelme_gui import is_gui_available
from raylabel._typed.o3d import MeshScene
from raylabel._typed.odm import load_reconstruction
from raylabel.annotation.app import AnnotateConfig, launch_annotator
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycastingEngine,
    RectifyMode,
    propagate_dataset,
)
from raylabel.annotation.sidecar import TaskMode
from raylabel.cli._common import app, console, parse_xyz_offset, resolve_cli_odm_inputs


@app.command("annotate")
def annotate(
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
    headless: Annotated[
        bool,
        typer.Option(
            "--headless/--gui",
            help="Run headless batch propagation or launch interactive Labelme GUI.",
        ),
    ] = False,
    task_type: Annotated[
        TaskMode,
        typer.Option(
            "--task-type",
            "-t",
            help="Propagated shape type: 'auto' (preserve source shape), 'segmentation' (polygon), or 'bbox' (rectangle).",
        ),
    ] = "auto",
    ortho: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Path to georeferenced orthophoto GeoTIFF (odm_orthophoto.tif).",
        ),
    ] = None,
    rectify_mode: Annotated[
        RectifyMode,
        typer.Option(
            "--rectify-mode",
            "-r",
            help="Oblique/sideways view rectification mode: 'none', 'depth', or 'depth+patch'.",
        ),
    ] = "none",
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
    """Launch Labelme GUI with real-time 3D raycast annotation propagation."""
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

    if not is_gui_available() and not headless:
        console.print(
            "[yellow]Display server not available. Falling back to headless propagation mode.[/yellow]"
        )
        headless = True

    console.print(f"[bold]Loading mesh scene from {res_mesh}...[/bold]")
    config = AnnotateConfig(
        images_dir=res_images,
        mesh_path=res_mesh,
        colmap_dir=res_rec,
        annotations_dir=res_ann,
        headless=headless,
        task_type=task_type,
        odm_dir=odm_dir,
        ortho_path=res_ortho,
        rectify_mode=rectify_mode,
        crs=crs,
        mesh_offset_xyz=offset_xyz,
    )
    exit_code = launch_annotator(config)
    if exit_code != 0:
        raise typer.Exit(code=exit_code)
    console.print("[green]Annotation session finished successfully.[/green]")


@app.command("propagate")
def propagate(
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
    ortho_path: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional georeferenced orthophoto whose sidecar labels are raycast onto the mesh and propagated.",
        ),
    ] = None,
    densify_step: Annotated[
        float,
        typer.Option(
            "--densify-step",
            help="Maximum polygon edge sampling spacing in pixels across 3D relief.",
        ),
    ] = 10.0,
    simplify_tol: Annotated[
        float,
        typer.Option(
            "--simplify-tol",
            help="Douglas-Peucker simplification tolerance in pixels.",
        ),
    ] = 1.0,
    min_visible_ratio: Annotated[
        float,
        typer.Option(
            "--min-visible-ratio",
            help="Minimum unoccluded visible area ratio required to retain a propagated shape.",
        ),
    ] = 0.30,
    task_type: Annotated[
        TaskMode,
        typer.Option(
            "--task-type",
            "-t",
            help="Propagated shape type: 'auto' (preserve source shape), 'segmentation' (polygon), or 'bbox' (rectangle).",
        ),
    ] = "auto",
    rectify_mode: Annotated[
        RectifyMode,
        typer.Option(
            "--rectify-mode",
            "-r",
            help="Oblique/sideways view rectification mode: 'none', 'depth', or 'depth+patch'.",
        ),
    ] = "none",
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
    """Propagate manual 2D annotations (polygons, rectangles, AI-Masks) across camera views via 3D raycasting."""
    res_images, res_mesh, res_rec, res_ann, res_ortho = resolve_cli_odm_inputs(
        odm_dir,
        images_dir,
        mesh,
        reconstruction,
        annotations_dir,
        ortho_path,
        require_existing_ortho=False,
    )
    offset_xyz = parse_xyz_offset(mesh_offset)

    console.print(f"[bold]Propagating annotations across views in {res_images}...[/bold]")
    scene = MeshScene(res_mesh)
    rec = load_reconstruction(
        res_rec,
        ortho_path=res_ortho,
        images_dir=res_images,
        crs=crs,
        mesh_offset_xyz=offset_xyz,
    )
    config = PropagationConfig(
        densify_step_px=densify_step,
        simplify_tol_px=simplify_tol,
        min_visible_ratio=min_visible_ratio,
        task_type=task_type,
        rectify_mode=rectify_mode,
        images_dir=res_images,
    )
    engine = RaycastingEngine(
        scene=scene, views=rec.views, config=config, project_frame=rec.project_frame
    )
    summary = propagate_dataset(
        engine=engine,
        images_dir=res_images,
        annotations_dir=res_ann,
        ortho_path=res_ortho,
        task_type=task_type,
        rectify_mode=rectify_mode,
    )

    table = Table(title="Propagation Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Source Shapes", str(summary["source_polygons"]))
    table.add_row("Propagated Shapes", str(summary["propagated_shapes"]))
    table.add_row("Updated Sidecars", str(summary["updated_sidecars"]))
    console.print(table)
