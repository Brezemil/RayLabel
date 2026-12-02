"""Annotation, 3D raycast polygon propagation, and slicing CLI commands.

Provides commands for:
* Interactive Labelme annotation GUI with live raycasting (`annotate`)
* Batch headless polygon propagation across views (`propagate`)
* Offline multi-scale SAHI slicing and COCO dataset export (`slice`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from raylabel._typed.labelme_gui import is_gui_available
from raylabel._typed.o3d import MeshScene
from raylabel._typed.odm import load_reconstruction, resolve_odm_paths
from raylabel.annotation.app import AnnotateConfig, launch_annotator
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycastingEngine,
    RectifyMode,
    propagate_dataset,
)
from raylabel.annotation.sidecar import TaskType
from raylabel.cli._common import app, console
from raylabel.slicing.slicer import SliceConfig, list_images, slice_dataset
from raylabel.training import SplitName


@app.command("annotate")
def annotate(
    odm_dir: Annotated[
        Path | None,
        typer.Option(
            "--odm-dir",
            "-d",
            help="Path to ODM project directory (auto-resolves images, mesh, reconstruction, and ortho)",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of aerial survey images.",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--reconstruction",
            "--colmap-dir",
            "-c",
            help="Path to OpenSfM reconstruction.json or ODM directory.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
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
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Path to spatial_split.json to skip buffer-excluded images and prevent cross-split propagation.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Target split ('train', 'val', or 'test') to label/propagate.",
        ),
    ] = None,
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
            help="Oblique/sideways view rectification mode: 'none' (Off), 'depth' (foreground depth-core tangent plane), or 'depth+patch' (depth-core + local visual template snap).",
        ),
    ] = "none",
) -> None:
    """Launch Labelme GUI with real-time 3D raycast polygon propagation."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        colmap_dir = odm_paths.reconstruction_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir
        if ortho is None and odm_paths.ortho_path is not None and odm_paths.ortho_path.exists():
            ortho = odm_paths.ortho_path

    if images_dir is None or mesh is None or colmap_dir is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    if not is_gui_available() and not headless:
        console.print(
            "[yellow]Display server not available. Falling back to headless propagation mode.[/yellow]"
        )
        headless = True

    console.print(f"[bold]Loading mesh scene from {mesh}...[/bold]")
    config = AnnotateConfig(
        images_dir=images_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        annotations_dir=annotations_dir,
        headless=headless,
        task_type=task_type,
        split_file=split_file,
        split=split,
        odm_dir=odm_dir,
        ortho_path=ortho,
        rectify_mode=rectify_mode,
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
            "--odm-dir",
            "-d",
            help="Path to ODM project directory (auto-resolves images, mesh, reconstruction, and ortho)",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of aerial survey images.",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--reconstruction",
            "--colmap-dir",
            "-c",
            help="Path to OpenSfM reconstruction.json or ODM directory.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    ortho_path: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional georeferenced orthophoto.tif whose sidecar labels will be raycast onto the 3D mesh and propagated into all overlapping raw UAV views.",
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
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Path to spatial_split.json to skip buffer-excluded images and prevent cross-split propagation.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Target split ('train', 'val', or 'test') to label/propagate.",
        ),
    ] = None,
    rectify_mode: Annotated[
        RectifyMode,
        typer.Option(
            "--rectify-mode",
            "-r",
            help="Oblique/sideways view rectification mode: 'none' (Off), 'depth' (foreground depth-core tangent plane), or 'depth+patch' (depth-core + local visual template snap).",
        ),
    ] = "none",
) -> None:
    """Propagate 2D polygon annotations across camera views using 3D raycasting."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            ortho_path=ortho_path,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        colmap_dir = odm_paths.reconstruction_path
        if ortho_path is None and odm_paths.ortho_path is not None:
            ortho_path = odm_paths.ortho_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None or mesh is None or colmap_dir is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold]Propagating polygon annotations across views in {images_dir}...[/bold]")
    scene = MeshScene(mesh)
    rec = load_reconstruction(colmap_dir)
    config = PropagationConfig(
        densify_step_px=densify_step,
        simplify_tol_px=simplify_tol,
        min_visible_ratio=min_visible_ratio,
        task_type=task_type,
        split_file=split_file,
        split=split,
        rectify_mode=rectify_mode,
        images_dir=images_dir,
    )
    engine = RaycastingEngine(
        scene=scene, views=rec.views, config=config, project_frame=rec.project_frame
    )
    summary = propagate_dataset(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho_path,
        rectify_mode=rectify_mode,
    )

    table = Table(title="Polygon Propagation Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Source Polygons", str(summary["source_polygons"]))
    table.add_row("Propagated Shapes", str(summary["propagated_shapes"]))
    table.add_row("Updated Sidecars", str(summary["updated_sidecars"]))
    console.print(table)


@app.command("slice")
def slice_cmd(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images (orthophotos and DSM/DEM rasters are excluded).",
        ),
    ],
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory of Labelme sidecars (defaults to images_dir).",
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Destination directory for multi-scale tile pyramids.",
        ),
    ] = Path("data/slices"),
    slice_sizes: Annotated[
        list[int] | None,
        typer.Option(
            "--slice-sizes",
            "-s",
            help="Tile sizes in pixels (e.g. 512, 1024).",
        ),
    ] = None,
    overlap: Annotated[
        float,
        typer.Option(
            "--overlap",
            help="Fractional tile overlap ratio (0.0 - 0.5).",
        ),
    ] = 0.2,
    jpeg_quality: Annotated[
        int | None,
        typer.Option(
            "--jpeg-quality",
            help="Optional JPEG quality (1-100) for tiles; defaults to lossless PNG.",
        ),
    ] = None,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional path to spatial_split.json to partition dataset without spatial leakage.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Dataset partition to process ('train', 'val', or 'test').",
        ),
    ] = None,
) -> None:
    """Slice raw UAV aerial survey images into multi-scale tiles with polygon clipping for model training."""
    sizes = slice_sizes if slice_sizes is not None else [512, 1024]
    images = list_images(images_dir)
    if not images:
        all_rasters = list_images(images_dir, include_derived=True)
        if all_rasters:
            console.print(
                f"[bold red]Error: No valid raw UAV images found in {images_dir}. "
                f"Model training and slicing operate strictly on raw UAV perspective imagery; "
                f"orthophotos and DSMs are prohibited.[/bold red]"
            )
        else:
            console.print(f"[bold red]Error: No images found in {images_dir}[/bold red]")
        raise typer.Exit(code=1)

    console.print(
        f"[bold]Slicing {len(images)} images into resolutions {sizes} (overlap {overlap})...[/bold]"
    )
    config = SliceConfig(
        sizes=sizes,
        overlap=overlap,
        jpeg_quality=jpeg_quality,
        task_type=task_type,
        split_file=split_file,
        split=split,
    )
    stats = slice_dataset(
        images=images,
        annotations_dir=annotations_dir or images_dir,
        output_dir=output_dir,
        config=config,
    )

    table = Table(title="Multi-Scale Slicing Summary")
    table.add_column("Tile Size (px)", style="cyan", justify="right")
    table.add_column("Tiles Created", style="green", justify="right")
    table.add_column("Polygons Clipped", style="magenta", justify="right")

    for size in sizes:
        table.add_row(
            str(size),
            str(stats.tiles.get(size, 0)),
            str(stats.polygons.get(size, 0)),
        )

    console.print(table)
    console.print(f"  Total Images Processed: [bold]{stats.images}[/bold]")
    console.print(f"  Dropped Sub-threshold Parts: [bold]{stats.dropped_parts}[/bold]")
    console.print(f"  Output Directory: [bold]{output_dir}[/bold]")
