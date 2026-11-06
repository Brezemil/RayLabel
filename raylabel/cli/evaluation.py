"""Evaluation, spatial dataset splitting, and map export CLI commands.

Provides commands for:
* Leakage-free 3D raycast spatial dataset partitioning (`spatial-split`)
* 3D DBSCAN consensus model evaluation across minpts 1, 2, 3 (`eval-3d`)
* Standalone map creation and spatial overlays (`export-map`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.panel import Panel
from rich.table import Table

from raylabel._typed.odm import resolve_odm_paths
from raylabel.annotation.sidecar import TaskType
from raylabel.cli._common import app, console
from raylabel.tiers import GpuTier
from raylabel.training import (
    ConsensusEvalConfig,
    ExportMapConfig,
    SpatialSplitConfig,
    SplitName,
    compute_spatial_split,
    evaluate_3d_consensus,
    export_prediction_map,
)


@app.command("spatial-split")
def spatial_split_cmd(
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
            help="Directory containing full-resolution raw UAV aerial survey images.",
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
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Destination path for spatial_split.json manifest.",
        ),
    ] = Path("data/spatial_split.json"),
    train_ratio: Annotated[
        float,
        typer.Option(
            "--train-ratio",
            help="Target proportion of survey views allocated to train split.",
        ),
    ] = 0.70,
    val_ratio: Annotated[
        float,
        typer.Option(
            "--val-ratio",
            help="Target proportion of survey views allocated to val split.",
        ),
    ] = 0.15,
    test_ratio: Annotated[
        float,
        typer.Option(
            "--test-ratio",
            help="Target proportion of survey views allocated to test split.",
        ),
    ] = 0.15,
    buffer_m: Annotated[
        float,
        typer.Option(
            "--buffer-m",
            help="3D safety buffer in meters between splits to prevent data leakage.",
        ),
    ] = 2.0,
    object_cluster_eps_m: Annotated[
        float,
        typer.Option(
            "--object-cluster-eps-m",
            help="Clustering distance in meters for grouping 2D annotations into unique 3D objects.",
        ),
    ] = 1.5,
    ortho: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional orthophoto GeoTIFF backdrop for the spatial split visual map and CRS extraction.",
        ),
    ] = None,
    map_output: Annotated[
        Path | None,
        typer.Option(
            "--map-output",
            help="Output PNG path for the spatial split map (default: <stem>_map.png).",
        ),
    ] = None,
    geojson_output: Annotated[
        Path | None,
        typer.Option(
            "--geojson-output",
            help="Output QGIS GeoJSON path (default: <stem>_qgis.geojson).",
        ),
    ] = None,
) -> None:
    """Compute a leakage-free 3D raycast spatial dataset split for multi-view UAV aerial photogrammetry."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            ortho_path=ortho,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        colmap_dir = odm_paths.reconstruction_path
        if ortho is None and odm_paths.ortho_path is not None:
            ortho = odm_paths.ortho_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None or mesh is None or colmap_dir is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold]Computing leakage-free 3D spatial split for {images_dir}...[/bold]")
    config = SpatialSplitConfig(
        images_dir=images_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        annotations_dir=annotations_dir,
        output_path=output,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        buffer_m=buffer_m,
        object_cluster_eps_m=object_cluster_eps_m,
        ortho_path=ortho,
        map_output_path=map_output,
        geojson_output_path=geojson_output,
        odm_dir=odm_dir,
    )
    try:
        manifest = compute_spatial_split(config)
    except Exception as exc:
        console.print(f"[bold red]Error computing spatial split: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="3D Raycast Spatial Dataset Split Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Train Views", str(len(manifest.train_images)))
    table.add_row("Val Views", str(len(manifest.val_images)))
    table.add_row("Test Views", str(len(manifest.test_images)))
    table.add_row("Buffer-Excluded Views", str(len(manifest.buffer_excluded_images)))
    table.add_row("3D Objects Tracked", str(len(manifest.object_footprints)))
    table.add_row("Buffer (m)", f"{manifest.buffer_m:.1f} m")
    table.add_row("Cross-Split Leaked Objects", str(manifest.leaked_objects_count))
    table.add_row("Manifest Path", str(manifest.output_path))
    table.add_row("Visual Split Map", str(manifest.map_path) if manifest.map_path else "N/A")
    table.add_row(
        "QGIS GeoJSON Overlay", str(manifest.geojson_path) if manifest.geojson_path else "N/A"
    )
    console.print(table)


@app.command("eval-3d")
def eval_3d_cmd(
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
            "--images",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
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
            "--sparse",
            "-c",
            help="Path to OpenSfM reconstruction.json or ODM directory.",
        ),
    ] = None,
    model: Annotated[
        Path | None,
        typer.Option(
            "--model",
            "--checkpoint",
            help="Trained model.pt checkpoint for sliding-window confidence evaluation.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "--annotations",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    predictions_dir: Annotated[
        Path | None,
        typer.Option(
            "--predictions-dir",
            "-p",
            help="Directory containing candidate prediction JSON sidecars.",
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Dedicated 3D model performance evaluation folder.",
        ),
    ] = Path("eval_3d"),
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional spatial_split.json for leakage-free train/val parameter fitting.",
        ),
    ] = None,
    eps: Annotated[
        list[float] | None,
        typer.Option(
            "--eps",
            help="DBSCAN 3D radius grid in meters (default: 0.5 1.0 1.5 2.0 3.0 5.0).",
        ),
    ] = None,
    iou: Annotated[
        list[float] | None,
        typer.Option(
            "--iou",
            help="IoU threshold grid (default: 0.25 0.50 0.75).",
        ),
    ] = None,
    num_conf_steps: Annotated[
        int,
        typer.Option(
            "--num-conf-steps",
            help="Number of confidence steps on the F1-Confidence curve.",
        ),
    ] = 19,
    slice_size: Annotated[
        int,
        typer.Option(
            "--slice-size",
            help="Tile resolution for sliding-window model inference.",
        ),
    ] = 512,
    overlap: Annotated[
        float,
        typer.Option(
            "--overlap",
            help="Sliding-window overlap ratio.",
        ),
    ] = 0.2,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    ortho: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional orthophoto GeoTIFF backdrop for map-space prediction vs. GT overlays.",
        ),
    ] = None,
    georef: Annotated[
        Path | None,
        typer.Option(
            "--georef",
            help="Optional georef.json metadata.",
        ),
    ] = None,
) -> None:
    """Evaluate 2D detections vs 3D DBSCAN consensus and run hyperparameter grid search across minpts 1, 2, 3."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            ortho_path=ortho,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        colmap_dir = odm_paths.reconstruction_path
        if ortho is None and odm_paths.ortho_path is not None:
            ortho = odm_paths.ortho_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None or mesh is None or colmap_dir is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold]Evaluating 3D consensus performance on {images_dir}...[/bold]")
    eps_grid = tuple(eps) if eps is not None else (0.5, 1.0, 1.5, 2.0, 3.0, 5.0)
    iou_grid = tuple(iou) if iou is not None else (0.25, 0.50, 0.75)
    config = ConsensusEvalConfig(
        images_dir=images_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        model_path=model,
        annotations_dir=annotations_dir,
        predictions_dir=predictions_dir,
        output_dir=output_dir,
        split_file=split_file,
        eps_grid=eps_grid,
        iou_grid=iou_grid,
        num_conf_steps=num_conf_steps,
        slice_size=slice_size,
        overlap=overlap,
        task_type=task_type,
        gpu_tier=gpu_tier,
        ortho_path=ortho,
        odm_dir=odm_dir,
    )
    try:
        summary = evaluate_3d_consensus(config)
    except Exception as exc:
        console.print(f"[bold red]Error running 3D consensus evaluation: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    # Table 1: 2D Baseline vs. 3D DBSCAN Consensus Performance (minpts = 1, 2, 3)
    table = Table(
        title="2D Baseline vs. 3D DBSCAN Consensus Performance (minpts = 1, 2, 3)",
        show_lines=True,
    )
    table.add_column("Mode / MinPts", style="cyan", no_wrap=True)
    table.add_column("Best Eps (m)", justify="right")
    table.add_column("Best Conf", justify="right")
    table.add_column("Best IoU", justify="right")
    table.add_column("3D Precision", style="green", justify="right")
    table.add_column("3D Recall", style="green", justify="right")
    table.add_column("3D F1", style="bold green", justify="right")
    table.add_column("3D Mean IoU", justify="right")
    table.add_column("3D AP", justify="right")
    table.add_column("2D Consensus F1", style="magenta", justify="right")
    table.add_column("Subfolder", style="dim")

    table.add_row(
        "2D Baseline",
        "-",
        "-",
        "-",
        f"{summary.baseline_2d_precision:.4f}",
        f"{summary.baseline_2d_recall:.4f}",
        f"{summary.baseline_2d_f1:.4f}",
        "-",
        "-",
        f"{summary.baseline_2d_f1:.4f}",
        "-",
    )

    for minpts, res in sorted(summary.results_by_minpts.items()):
        table.add_row(
            f"minpts = {minpts}",
            f"{res.best_eps:.2f}",
            f"{res.best_conf_threshold:.2f}",
            f"{res.best_iou_threshold:.2f}",
            f"{res.precision_3d:.4f}",
            f"{res.recall_3d:.4f}",
            f"{res.f1_3d:.4f}",
            f"{res.mean_iou_3d:.4f}",
            f"{res.ap_3d:.4f}",
            f"{res.f1_2d_consensus:.4f}",
            str(res.subfolder),
        )

    console.print(table)

    summary_text = (
        f"[bold]Overall Best Setting:[/bold] "
        f"minpts={summary.overall_best_min_samples}, "
        f"eps={summary.overall_best_eps:.2f} m, "
        f"conf={summary.overall_best_conf:.2f}, "
        f"iou={summary.overall_best_iou:.2f} "
        f"(3D F1 = [bold green]{summary.overall_best_f1_3d:.4f}[/bold green])\n"
        f"[bold]Baseline 2D F1:[/bold] {summary.baseline_2d_f1:.4f}\n"
        f"[bold]Map-Space F1:[/bold] {summary.map_space_f1:.4f}\n"
        f"[bold]Map Predictions vs. GT Overlay:[/bold] {summary.map_predictions_vs_gt_path}\n"
        f"[bold]Map Predictions-Only Overlay:[/bold] {summary.map_predictions_only_path}\n"
        f"[bold]QGIS GeoJSON Path:[/bold] {summary.geojson_predictions_vs_gt_path}\n"
        f"[bold]Summary Report Path:[/bold] {summary.report_path}\n"
        f"[bold]Summary Report & Plots Path:[/bold] {summary.summary_plot_path}"
    )
    console.print(
        Panel(
            summary_text,
            title="3D Consensus Evaluation Overall Summary",
            border_style="green",
        )
    )


@app.command("export-map")
def export_map_cmd(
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
            "--images",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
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
            "--sparse",
            "-c",
            help="Path to OpenSfM reconstruction.json or ODM directory.",
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Output directory for generated prediction maps and GeoJSON overlays.",
        ),
    ] = Path("eval_3d/map"),
    model: Annotated[
        Path | None,
        typer.Option(
            "--model",
            "--checkpoint",
            help="Trained model.pt checkpoint for sliding-window inference.",
        ),
    ] = None,
    predictions_dir: Annotated[
        Path | None,
        typer.Option(
            "--predictions-dir",
            "-p",
            help="Optional directory containing candidate prediction JSON sidecars.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "--annotations",
            "-a",
            help="Directory for Ground Truth Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    ortho: Annotated[
        Path | None,
        typer.Option(
            "--ortho",
            help="Optional orthophoto GeoTIFF backdrop.",
        ),
    ] = None,
    georef: Annotated[
        Path | None,
        typer.Option(
            "--georef",
            help="Optional georef.json metadata.",
        ),
    ] = None,
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional path to spatial_split.json to filter views.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Dataset partition to process ('train', 'val', or 'test').",
        ),
    ] = None,
    min_samples: Annotated[
        int,
        typer.Option(
            "--min-samples",
            help="DBSCAN min_samples (minpts) for multi-view 3D consensus.",
        ),
    ] = 2,
    eps: Annotated[
        float,
        typer.Option(
            "--eps",
            help="DBSCAN 3D clustering radius in meters.",
        ),
    ] = 1.5,
    confidence_threshold: Annotated[
        float,
        typer.Option(
            "--confidence-threshold",
            "--conf-thresh",
            help="Confidence threshold for candidate detections.",
        ),
    ] = 0.45,
    iou_threshold: Annotated[
        float,
        typer.Option(
            "--iou-threshold",
            "--iou-thresh",
            help="IoU match threshold for map-space consensus vs Ground Truth.",
        ),
    ] = 0.25,
    predictions_only: Annotated[
        bool,
        typer.Option(
            "--predictions-only",
            help="Generate only the predictions map without Ground Truth comparison.",
        ),
    ] = False,
    slice_size: Annotated[
        int,
        typer.Option(
            "--slice-size",
            help="Tile resolution for sliding-window model inference.",
        ),
    ] = 512,
    overlap: Annotated[
        float,
        typer.Option(
            "--overlap",
            help="Sliding-window overlap ratio.",
        ),
    ] = 0.2,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
) -> None:
    """Generate map-space consensus predictions and optional predictions vs. GT map overlays."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            ortho_path=ortho,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        colmap_dir = odm_paths.reconstruction_path
        if ortho is None and odm_paths.ortho_path is not None:
            ortho = odm_paths.ortho_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None or mesh is None or colmap_dir is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold]Generating map-space prediction map for {images_dir}...[/bold]")
    config = ExportMapConfig(
        images_dir=images_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        output_dir=output_dir,
        model_path=model,
        predictions_dir=predictions_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho,
        split_file=split_file,
        split=split,
        min_samples=min_samples,
        eps=eps,
        confidence_threshold=confidence_threshold,
        iou_threshold=iou_threshold,
        predictions_only=predictions_only,
        slice_size=slice_size,
        overlap=overlap,
        task_type=task_type,
        gpu_tier=gpu_tier,
        odm_dir=odm_dir,
    )
    try:
        summary = export_prediction_map(config)
    except Exception as exc:
        console.print(f"[bold red]Error generating prediction map: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Map-Space Prediction Map Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Consensus Predictions", str(summary.num_consensus_predictions))
    table.add_row("Ground Truth Objects", str(summary.num_gt_objects))
    if summary.f1_map is not None:
        prec_str = f"{summary.precision_map:.4f}" if summary.precision_map is not None else "N/A"
        rec_str = f"{summary.recall_map:.4f}" if summary.recall_map is not None else "N/A"
        f1_str = f"{summary.f1_map:.4f}"
        iou_str = f"{summary.mean_iou_map:.4f}" if summary.mean_iou_map is not None else "N/A"
        table.add_row(
            "Map-Space Precision / Recall / F1 / IoU",
            f"{prec_str} / {rec_str} / {f1_str} / {iou_str}",
        )
    table.add_row(
        "Predictions vs. GT Map (PNG & GeoJSON)",
        f"{summary.map_predictions_vs_gt_png} & {summary.predictions_vs_gt_geojson}"
        if summary.map_predictions_vs_gt_png and summary.predictions_vs_gt_geojson
        else "N/A",
    )
    table.add_row(
        "Predictions-Only Map (PNG & GeoJSON)",
        f"{summary.map_predictions_only_png} & {summary.predictions_only_geojson}",
    )
    console.print(table)
