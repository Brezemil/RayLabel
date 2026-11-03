"""RayLabel Command Line Interface (CLI).

Provides commands for:
* Hardware inspection and GPU tier profiles (gpu-info)
* Sample dataset fetching / synthetic survey generation (fetch-sample)
* Incremental COLMAP SfM and Open3D Poisson meshing (reconstruct)
* GPS EXIF extraction and UTM similarity alignment (georef)
* True orthophoto and DSM generation (ortho)
* Interactive Labelme annotation GUI with live raycasting (annotate)
* Batch headless polygon propagation across views (propagate)
* Leakage-free 3D raycast spatial dataset partitioning (spatial-split)
* Offline multi-scale SAHI slicing and COCO dataset export (slice)
* DINOv3-first SSL distillation and training (train-ssl)
* Supervised segmentation model training (train-model)
* Semi-supervised pre-labeling with 3D consensus (prelabel)
* Label and FP/FN prediction auditing (audit-labels)
* 3D DBSCAN consensus model evaluation (eval-3d)
* Standalone map creation and spatial overlays (export-map)
* Frozen embedding extraction (embed)
* Cosine similarity nearest neighbor search (similar)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, cast

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from raylabel._typed.colmap import load_reconstruction
from raylabel._typed.labelme_gui import is_gui_available
from raylabel._typed.o3d import MeshScene
from raylabel.annotation.app import AnnotateConfig, launch_annotator
from raylabel.annotation.raycaster import PropagationConfig, RaycastingEngine, propagate_dataset
from raylabel.annotation.sidecar import TaskType
from raylabel.photogrammetry.georef import align_reconstruction_to_utm
from raylabel.photogrammetry.ortho import generate_orthomosaic
from raylabel.photogrammetry.pipeline import reconstruct_pipeline
from raylabel.photogrammetry.sample_data import (
    fetch_odm_sample,
    generate_synthetic_drone_dataset,
)
from raylabel.slicing.slicer import SliceConfig, list_images, slice_dataset
from raylabel.tiers import PROFILES, GpuTier, resolve_profile
from raylabel.training import (
    AuditConfig,
    ConsensusEvalConfig,
    ExportMapConfig,
    PrelabelConfig,
    SpatialSplitConfig,
    SplitName,
    SslConfig,
    SslMethod,
    SupervisedConfig,
    audit_dataset_labels,
    compute_spatial_split,
    evaluate_3d_consensus,
    export_prediction_map,
    prelabel_raw_images,
    query_similar,
    train_ssl,
    train_supervised_model,
)
from raylabel.training.trainer import (
    DINOV3_MODELS,
    download_dinov3_weights,
    read_hf_token,
    resolve_dinov3_variant,
)

app = typer.Typer(
    name="raylabel",
    help="RayLabel: Drone Photogrammetry, 3D Annotation Propagation & DINOv3 SSL",
    no_args_is_help=True,
)
console = Console()


@app.command("gpu-info")
def gpu_info() -> None:
    """Inspect GPU hardware and display RayLabel memory tier profiles."""
    profile, dev = resolve_profile()
    console.print("[bold cyan]RayLabel Hardware Profile[/bold cyan]")
    console.print(f"  Device Name:    [bold]{dev.name}[/bold]")
    console.print(f"  CUDA Available: [bold]{'Yes' if dev.cuda else 'No'}[/bold]")
    vram_str = (
        f"{dev.free_bytes / (1024**2):.1f} / {dev.total_bytes / (1024**2):.1f} MiB"
        if dev.cuda
        else "N/A"
    )
    console.print(f"  VRAM:           [bold]{vram_str}[/bold]")
    console.print(f"  Resolved Tier:  [bold green]{profile.tier.value}[/bold green]\n")

    table = Table(title="RayLabel GPU Tier Execution Profiles", show_lines=True)
    table.add_column("Tier", style="cyan", no_wrap=True)
    table.add_column("Mode", style="magenta")
    table.add_column("DINO Size", style="green")
    table.add_column("Frozen Blocks", justify="right")
    table.add_column("Batch Size", justify="right")
    table.add_column("Grad Accum", justify="right")
    table.add_column("Image Size", justify="right")
    table.add_column("Precision", style="yellow")
    table.add_column("Grad Ckpt", justify="center")
    table.add_column("COLMAP Max", justify="right")
    table.add_column("Workers", justify="right")
    table.add_column("Description", style="dim")

    for tier in GpuTier:
        prof = PROFILES[tier]
        table.add_row(
            prof.tier.value,
            prof.mode,
            prof.dino_size,
            str(prof.frozen_blocks),
            str(prof.batch_size),
            str(prof.grad_accum),
            str(prof.image_size),
            prof.precision,
            "Yes" if prof.grad_checkpointing else "No",
            str(prof.colmap_max_image_size),
            str(prof.num_workers),
            prof.description,
        )
    console.print(table)


@app.command("fetch-sample")
def fetch_sample(
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Workspace directory for downloaded or generated sample data.",
        ),
    ] = Path("data/sample"),
    num_images: Annotated[
        int,
        typer.Option(
            "--num-images",
            "-n",
            help="Number of aerial survey images to generate.",
        ),
    ] = 8,
    image_size: Annotated[
        int,
        typer.Option(
            "--image-size",
            "-s",
            help="Image width and height in pixels.",
        ),
    ] = 512,
    synthetic: Annotated[
        bool,
        typer.Option(
            "--synthetic/--odm",
            help="Generate synthetic drone survey or download ODM sample dataset.",
        ),
    ] = True,
    mode: Annotated[
        str | None,
        typer.Option(
            "--mode",
            "-m",
            help="Sample mode: 'download' (ODM real-world survey) or 'synthetic' (procedural scene).",
        ),
    ] = None,
    max_images: Annotated[
        int | None,
        typer.Option(
            "--max-images",
            help="Maximum number of survey images to fetch or generate (alias for --num-images).",
        ),
    ] = None,
) -> None:
    """Download an aerial survey sample dataset or generate synthetic survey data."""
    if mode is not None:
        synthetic = mode.strip().lower() not in ("download", "odm")
    if max_images is not None:
        num_images = max_images
    console.print(f"[bold]Fetching sample dataset into[/bold] {output_dir}...")
    if synthetic:
        paths = generate_synthetic_drone_dataset(
            output_dir=output_dir,
            num_images=num_images,
            image_size=image_size,
        )
        console.print("[green]Successfully generated synthetic drone dataset:[/green]")
        for k, v in paths.items():
            console.print(f"  [bold]{k}:[/bold] {v}")
    else:
        out = fetch_odm_sample(
            output_dir=output_dir,
            max_images=num_images,
            max_dim=image_size,
            fallback_synthetic=True,
        )
        console.print(f"[green]Successfully fetched ODM sample into[/green] {out}")


@app.command("reconstruct")
def reconstruct(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of aerial survey images.",
        ),
    ],
    workspace: Annotated[
        Path,
        typer.Option(
            "--workspace",
            "-w",
            help="Photogrammetry workspace directory.",
        ),
    ],
    matcher: Annotated[
        str,
        typer.Option(
            "--matcher",
            "-m",
            help="COLMAP feature matcher ('exhaustive' or 'sequential').",
        ),
    ] = "exhaustive",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier for max image size resolution.",
        ),
    ] = None,
    allow_sparse_mesh: Annotated[
        bool,
        typer.Option(
            "--allow-sparse-mesh/--no-allow-sparse-mesh",
            help="Fallback to Open3D Poisson meshing on sparse SfM points if dense stereo fails.",
        ),
    ] = True,
    synthetic_if_empty: Annotated[
        bool,
        typer.Option(
            "--synthetic-if-empty/--no-synthetic-if-empty",
            help="Generate synthetic dataset if images directory is empty or missing.",
        ),
    ] = False,
    dense: Annotated[
        bool,
        typer.Option(
            "--dense/--no-dense",
            help="Run COLMAP dense stereo matching and fusion before meshing.",
        ),
    ] = False,
) -> None:
    """Execute COLMAP SfM and Open3D Poisson meshing pipeline."""
    images_list = list_images(images_dir) if images_dir.exists() else []
    target_images_dir = images_dir
    if not images_list:
        if synthetic_if_empty:
            console.print(
                f"[yellow]No images found in {images_dir}. Generating synthetic dataset...[/yellow]"
            )
            synth_paths = generate_synthetic_drone_dataset(
                output_dir=workspace,
                num_images=8,
                image_size=512,
            )
            target_images_dir = synth_paths["images"]
        else:
            console.print(f"[bold red]Error: No images found in {images_dir}[/bold red]")
            raise typer.Exit(code=1)

    profile, _ = resolve_profile(override=gpu_tier)
    console.print(
        f"[bold]Reconstructing SfM with max image size {profile.colmap_max_image_size}...[/bold]"
    )
    sparse_dir, mesh_path = reconstruct_pipeline(
        images_dir=target_images_dir,
        workspace=workspace,
        max_image_size=profile.colmap_max_image_size,
        run_dense_step=dense,
        matcher=matcher,
        allow_sparse_mesh=allow_sparse_mesh,
    )
    console.print("[green]Reconstruction completed successfully:[/green]")
    console.print(f"  Sparse Model: [bold]{sparse_dir}[/bold]")
    console.print(f"  Mesh:         [bold]{mesh_path}[/bold]")


@app.command("georef")
def georef(
    sparse_dir: Annotated[
        Path,
        typer.Option(
            "--sparse-dir",
            "-s",
            help="Directory of COLMAP sparse model.",
        ),
    ],
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of images containing EXIF GPS metadata.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Output directory for georeferenced sparse model.",
        ),
    ],
    georef_json: Annotated[
        Path | None,
        typer.Option(
            "--georef-json",
            help="Optional destination path for georef.json summary file.",
        ),
    ] = None,
) -> None:
    """Align COLMAP sparse model to UTM coordinates using camera centers and EXIF GPS."""
    out_json = georef_json if georef_json is not None else (output_dir / "georef.json")
    console.print(f"[bold]Aligning sparse model at {sparse_dir} to UTM...[/bold]")
    aligned_count = align_reconstruction_to_utm(
        sparse_dir=sparse_dir,
        images_dir=images_dir,
        out_sparse_dir=output_dir,
        georef_json=out_json,
    )
    console.print(f"[green]Successfully aligned {aligned_count} camera views to UTM.[/green]")
    console.print(f"  Aligned Model: [bold]{output_dir}[/bold]")
    console.print(f"  Georef JSON:   [bold]{out_json}[/bold]")
    report_json = output_dir / "georef_report.json"
    if report_json.exists():
        console.print(f"  Georef Report: [bold]{report_json}[/bold]")


@app.command("ortho")
def ortho(
    workspace: Annotated[
        Path,
        typer.Option(
            "--workspace",
            "-w",
            help="Photogrammetry workspace containing mesh and sparse model.",
        ),
    ] = Path("workspace"),
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Output path for ortho COG GeoTIFF.",
        ),
    ] = Path("data/ortho/orthophoto.tif"),
    resolution: Annotated[
        float,
        typer.Option(
            "--resolution",
            "-r",
            help="Ground sampling distance resolution in metres per pixel.",
        ),
    ] = 0.05,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            help="Custom path to mesh.ply (defaults to workspace / mesh.ply).",
        ),
    ] = None,
    sparse_dir: Annotated[
        Path | None,
        typer.Option(
            "--sparse-dir",
            help="Custom path to sparse COLMAP model (defaults to workspace / sparse).",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            help="Custom path to survey images (defaults to workspace / images).",
        ),
    ] = None,
) -> None:
    """Generate a digital surface model (DSM) and true orthophoto (COG GeoTIFF)."""
    console.print(f"[bold]Generating orthophoto with {resolution} m/px GSD...[/bold]")
    ortho_path, dsm_path = generate_orthomosaic(
        workspace=workspace,
        output_tif=output,
        resolution=resolution,
        mesh_path=mesh,
        sparse_dir=sparse_dir,
        images_dir=images_dir,
    )
    console.print("[green]Orthophoto generated successfully:[/green]")
    console.print(f"  Orthophoto (COG): [bold]{ortho_path}[/bold]")
    console.print(f"  DSM:              [bold]{dsm_path}[/bold]")


@app.command("annotate")
def annotate(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of aerial survey images.",
        ),
    ],
    mesh: Annotated[
        Path,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ],
    colmap_dir: Annotated[
        Path,
        typer.Option(
            "--colmap-dir",
            "-c",
            help="Path to COLMAP sparse model directory.",
        ),
    ],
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
) -> None:
    """Launch Labelme GUI with real-time 3D raycast polygon propagation."""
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
    )
    exit_code = launch_annotator(config)
    if exit_code != 0:
        raise typer.Exit(code=exit_code)
    console.print("[green]Annotation session finished successfully.[/green]")


@app.command("propagate")
def propagate(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory of aerial survey images.",
        ),
    ],
    mesh: Annotated[
        Path,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ],
    colmap_dir: Annotated[
        Path,
        typer.Option(
            "--colmap-dir",
            "-c",
            help="Path to COLMAP sparse model directory.",
        ),
    ],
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
) -> None:
    """Propagate 2D polygon annotations across camera views using 3D raycasting."""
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
    )
    engine = RaycastingEngine(scene=scene, views=rec.views, config=config)
    summary = propagate_dataset(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho_path,
    )

    table = Table(title="Polygon Propagation Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Source Polygons", str(summary["source_polygons"]))
    table.add_row("Propagated Shapes", str(summary["propagated_shapes"]))
    table.add_row("Updated Sidecars", str(summary["updated_sidecars"]))
    console.print(table)


@app.command("spatial-split")
def spatial_split_cmd(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
        ),
    ],
    mesh: Annotated[
        Path,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ],
    colmap_dir: Annotated[
        Path,
        typer.Option(
            "--colmap-dir",
            "-c",
            help="Path to COLMAP sparse model directory.",
        ),
    ],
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


@app.command("train-ssl")
def train_ssl_cmd(
    data_dir: Annotated[
        Path,
        typer.Option(
            "--data-dir",
            "-d",
            help="Directory containing sliced drone tiles.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save model checkpoints and embeddings.",
        ),
    ] = Path("checkpoints/ssl"),
    method: Annotated[
        str | None,
        typer.Option(
            "--method",
            "-m",
            help="SSL method ('dino', 'simclr', 'dinov2', 'distill', 'embed'). Auto-selected from GPU tier if omitted.",
        ),
    ] = None,
    backbone: Annotated[
        str,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = "dinov3",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    epochs: Annotated[
        int,
        typer.Option(
            "--epochs",
            "-e",
            help="Number of training epochs.",
        ),
    ] = 10,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size (overrides tier profile default).",
        ),
    ] = None,
    lr: Annotated[
        float,
        typer.Option(
            "--lr",
            help="Learning rate for AdamW optimizer.",
        ),
    ] = 1e-4,
    image_size: Annotated[
        int | None,
        typer.Option(
            "--image-size",
            help="Input image resolution in pixels.",
        ),
    ] = None,
    max_samples: Annotated[
        int | None,
        typer.Option(
            "--max-samples",
            help="Limit number of tiles used for training or embedding extraction.",
        ),
    ] = None,
) -> None:
    """Train self-supervised representation or distil DINOv3 into lightweight student."""
    valid_methods = {"dino", "simclr", "dinov2", "distill", "embed"}
    if method is not None and method not in valid_methods:
        console.print(
            f"[bold red]Error: Invalid SSL method '{method}'. Valid options: {valid_methods}[/bold red]"
        )
        raise typer.Exit(code=1)

    ssl_method = cast(SslMethod | None, method)
    config = SslConfig(
        data_dir=data_dir,
        output_dir=output_dir,
        method=ssl_method,
        backbone=backbone,
        gpu_tier=gpu_tier,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        image_size=image_size,
        max_samples=max_samples,
    )
    console.print(f"[bold]Starting SSL training on {data_dir}...[/bold]")
    try:
        summary = train_ssl(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="SSL Training / Feature Extraction Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("GPU Tier", summary.tier.value)
    table.add_row("Training Mode", summary.mode)
    table.add_row("Backbone", summary.backbone)
    table.add_row("Epochs Completed", str(summary.epochs))
    table.add_row("Tile Count", str(summary.num_images))
    table.add_row("Final Loss", f"{summary.final_loss:.4f}")
    table.add_row("Backbone Checkpoint", str(summary.backbone_path))
    table.add_row("Embeddings", str(summary.embeddings_path))
    console.print(table)


@app.command("embed")
def embed_cmd(
    data_dir: Annotated[
        Path,
        typer.Option(
            "--data-dir",
            "-d",
            help="Directory containing sliced drone tiles.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save precomputed embeddings.pt.",
        ),
    ] = Path("checkpoints/ssl"),
    backbone: Annotated[
        str,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = "dinov3",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size for feature extraction.",
        ),
    ] = None,
    image_size: Annotated[
        int | None,
        typer.Option(
            "--image-size",
            help="Input image resolution.",
        ),
    ] = None,
    max_samples: Annotated[
        int | None,
        typer.Option(
            "--max-samples",
            help="Limit number of tiles to embed.",
        ),
    ] = None,
) -> None:
    """Extract L2-normalized feature embeddings from tiles and save embeddings.pt."""
    config = SslConfig(
        data_dir=data_dir,
        output_dir=output_dir,
        method="embed",
        backbone=backbone,
        gpu_tier=gpu_tier,
        epochs=1,
        batch_size=batch_size,
        image_size=image_size,
        max_samples=max_samples,
    )
    console.print(f"[bold]Extracting embeddings from {data_dir}...[/bold]")
    summary = train_ssl(config)
    console.print(f"[green]Successfully saved embeddings to[/green] {summary.embeddings_path}")


@app.command("similar")
def similar(
    embeddings: Annotated[
        Path,
        typer.Option(
            "--embeddings",
            "-e",
            help="Path to precomputed embeddings.pt file.",
        ),
    ],
    query: Annotated[
        Path,
        typer.Option(
            "--query",
            "-q",
            help="Path to query tile image.",
        ),
    ],
    top_k: Annotated[
        int,
        typer.Option(
            "--top-k",
            "-k",
            help="Number of nearest neighbor tiles to return.",
        ),
    ] = 5,
    backbone: Annotated[
        str | None,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = None,
) -> None:
    """Find the most similar tiles to a query image using precomputed embeddings."""
    if not embeddings.exists():
        console.print(f"[bold red]Error: Embeddings file not found at {embeddings}[/bold red]")
        raise typer.Exit(code=1)
    if not query.exists():
        console.print(f"[bold red]Error: Query image not found at {query}[/bold red]")
        raise typer.Exit(code=1)

    console.print(f"[bold]Querying top-{top_k} nearest tiles for[/bold] {query.name}...")
    results = query_similar(embeddings_path=embeddings, query_image=query, top_k=top_k)

    if not results:
        console.print("[yellow]No matching tiles found.[/yellow]")
        return

    table = Table(title=f"Top-{len(results)} Similar Tiles for {query.name}")
    table.add_column("Rank", style="cyan", justify="right")
    table.add_column("Tile Image Path", style="green")
    table.add_column("Cosine Similarity", style="magenta", justify="right")

    for rank, (tile_path, score) in enumerate(results, start=1):
        table.add_row(str(rank), tile_path, f"{score:.4f}")

    console.print(table)


@app.command("train-model")
def train_model(
    slices_dir: Annotated[
        Path,
        typer.Option(
            "--slices-dir",
            "-d",
            help="Directory containing sliced raw UAV tile pyramids.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save trained supervised segmentation model checkpoint.",
        ),
    ] = Path("checkpoints/model_v1"),
    ssl_checkpoint: Annotated[
        Path | None,
        typer.Option(
            "--ssl-checkpoint",
            help="Optional path to pre-trained SSL backbone checkpoint (backbone.pt).",
        ),
    ] = None,
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    epochs: Annotated[
        int,
        typer.Option(
            "--epochs",
            "-e",
            help="Number of supervised training epochs.",
        ),
    ] = 8,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size (overrides tier default if specified).",
        ),
    ] = None,
    lr: Annotated[
        float,
        typer.Option(
            "--lr",
            help="Learning rate for AdamW optimizer.",
        ),
    ] = 1e-3,
    image_size: Annotated[
        int,
        typer.Option(
            "--image-size",
            help="Tile training resolution in pixels.",
        ),
    ] = 224,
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
    """Train supervised segmentation model on sliced raw UAV tiles with polygon sidecars."""
    config = SupervisedConfig(
        slices_dir=slices_dir,
        output_dir=output_dir,
        ssl_checkpoint=ssl_checkpoint,
        gpu_tier=gpu_tier,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        image_size=image_size,
        task_type=task_type,
        split_file=split_file,
        split=split,
    )
    console.print(f"[bold]Training supervised segmentation model on {slices_dir}...[/bold]")
    try:
        summary = train_supervised_model(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Supervised Segmentation Model Training Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Model Path", str(summary.model_path))
    table.add_row("Total Raw UAV Tiles", str(summary.num_tiles))
    table.add_row("Labeled Tiles", str(summary.num_labeled_tiles))
    table.add_row("Classes", ", ".join(summary.classes))
    table.add_row("Epochs", str(summary.epochs))
    table.add_row("Final Loss", f"{summary.final_loss:.4f}")
    console.print(table)


@app.command("prelabel")
def prelabel(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
        ),
    ],
    model: Annotated[
        Path,
        typer.Option(
            "--model",
            "-m",
            help="Path to trained supervised segmentation model checkpoint (model.pt).",
        ),
    ],
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            help="Optional path to 3D surface mesh (mesh.ply) for 3D raycast multi-view consensus.",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--colmap-dir",
            help="Optional path to COLMAP sparse model directory for multi-view geometry.",
        ),
    ] = None,
    confidence_threshold: Annotated[
        float,
        typer.Option(
            "--confidence-threshold",
            help="Minimum prediction confidence threshold for polygon contour extraction.",
        ),
    ] = 0.50,
    min_area_px: Annotated[
        float,
        typer.Option(
            "--min-area-px",
            help="Minimum contour area in pixels to keep.",
        ),
    ] = 25.0,
    only_unlabeled: Annotated[
        bool,
        typer.Option(
            "--only-unlabeled/--all-images",
            help="Only generate predictions for images lacking manual polygon annotations.",
        ),
    ] = True,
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
    """Pre-label raw UAV images using model inference and optional 3D raycast consensus."""
    config = PrelabelConfig(
        images_dir=images_dir,
        model_path=model,
        annotations_dir=annotations_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        confidence_threshold=confidence_threshold,
        min_area_px=min_area_px,
        only_unlabeled=only_unlabeled,
        task_type=task_type,
        split_file=split_file,
        split=split,
    )
    console.print(f"[bold]Pre-labeling raw UAV images in {images_dir} with {model}...[/bold]")
    try:
        summary = prelabel_raw_images(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Model Pre-Labeling Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Processed Raw Images", str(summary.processed_images))
    table.add_row("Prelabeled Images", str(summary.prelabeled_images))
    table.add_row("Model Predicted Polygons", str(summary.predicted_polygons))
    table.add_row("3D Raycast Consensus Polygons", str(summary.raycast_propagated_polygons))
    console.print(table)


@app.command("audit-labels")
def audit_labels(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing raw UAV aerial survey images.",
        ),
    ],
    model: Annotated[
        Path,
        typer.Option(
            "--model",
            "-m",
            help="Path to trained segmentation model checkpoint (model.pt).",
        ),
    ],
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            help="Optional path to 3D surface mesh (mesh.ply) for 3D consensus verification.",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--colmap-dir",
            help="Optional path to COLMAP sparse model directory.",
        ),
    ] = None,
    fp_threshold: Annotated[
        float,
        typer.Option(
            "--fp-threshold",
            help="Model probability threshold below which a polygon without 3D consensus is flagged as FP.",
        ),
    ] = 0.35,
    fn_threshold: Annotated[
        float,
        typer.Option(
            "--fn-threshold",
            help="Model confidence threshold above which an unlabeled region is flagged as FN.",
        ),
    ] = 0.60,
    iou_threshold: Annotated[
        float,
        typer.Option(
            "--iou-threshold",
            help="IoU overlap threshold for matching annotations against model predictions or 3D consensus.",
        ),
    ] = 0.20,
    auto_correct: Annotated[
        bool,
        typer.Option(
            "--auto-correct/--flag-only",
            help="Automatically remove FP candidate shapes and accept FN / prelabeled shapes as verified.",
        ),
    ] = False,
    report_path: Annotated[
        Path | None,
        typer.Option(
            "--report-path",
            help="Custom path to save audit_report.json (defaults to images_dir/audit_report.json).",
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
    """Audit raw UAV images to flag and optionally correct False Positive and False Negative annotations."""
    config = AuditConfig(
        images_dir=images_dir,
        model_path=model,
        annotations_dir=annotations_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        fp_prob_threshold=fp_threshold,
        fn_prob_threshold=fn_threshold,
        iou_threshold=iou_threshold,
        auto_correct=auto_correct,
        report_path=report_path,
        task_type=task_type,
        split_file=split_file,
        split=split,
    )
    console.print(f"[bold]Auditing labels across raw UAV images in {images_dir}...[/bold]")
    try:
        summary = audit_dataset_labels(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Dataset Label Audit Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Audited Raw Images", str(summary.audited_images))
    table.add_row("False Positive (FP) Candidates", str(summary.fp_candidates))
    table.add_row("False Negative (FN) Candidates", str(summary.fn_candidates))
    table.add_row("Auto-Corrected Shapes", str(summary.corrected_shapes))
    table.add_row("Audit Report Path", str(summary.report_path))
    console.print(table)


@app.command("eval-3d")
def eval_3d_cmd(
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "--images",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
        ),
    ],
    mesh: Annotated[
        Path,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ],
    colmap_dir: Annotated[
        Path,
        typer.Option(
            "--colmap-dir",
            "--sparse",
            "-c",
            help="Path to COLMAP sparse model directory.",
        ),
    ],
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
    images_dir: Annotated[
        Path,
        typer.Option(
            "--images-dir",
            "--images",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
        ),
    ],
    mesh: Annotated[
        Path,
        typer.Option(
            "--mesh",
            "-m",
            help="Path to 3D surface mesh (mesh.ply).",
        ),
    ],
    colmap_dir: Annotated[
        Path,
        typer.Option(
            "--colmap-dir",
            "--sparse",
            "-c",
            help="Path to COLMAP sparse model directory.",
        ),
    ],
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


@app.command("download-weights")
def cmd_download_weights(
    variants: Annotated[
        list[str] | None,
        typer.Option(
            "--variant",
            "-v",
            help=(
                "DINOv3 model variant(s) or alias(es) to download "
                "(vits16, convnext-tiny, vitl16-lvd1689m, vitl16-sat493m, or 'all')."
            ),
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir", "-o", help="Root directory for downloaded DINOv3 checkpoints."
        ),
    ] = Path("checkpoints/dinov3"),
    env_file: Annotated[
        Path,
        typer.Option("--env-file", help="Path to .env file containing HF_TOKEN."),
    ] = Path(".env"),
) -> None:
    """Download official Meta DINOv3 weights (satellite, large, convnext-tiny, vits16) from Hugging Face."""
    token = read_hf_token(env_file)
    console.print(f"[bold]Downloading DINOv3 weights to {output_dir}...[/bold]")
    try:
        saved = download_dinov3_weights(variants=variants, output_root=output_dir, token=token)
    except Exception as exc:
        console.print(f"[bold red]Error downloading weights: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Downloaded DINOv3 Checkpoints")
    table.add_column("Variant", style="cyan")
    table.add_column("Hugging Face Repo", style="green")
    table.add_column("Local Path", style="magenta")

    for variant_name, local_p in saved.items():
        canonical = resolve_dinov3_variant(variant_name)
        repo = DINOV3_MODELS.get(canonical, "")
        table.add_row(canonical, repo, str(local_p))

    console.print(table)


if __name__ == "__main__":
    app()
