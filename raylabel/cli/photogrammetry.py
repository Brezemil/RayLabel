"""Photogrammetry and hardware CLI commands.

Provides commands for:
* Hardware inspection and GPU tier profiles (`gpu-info`)
* Sample dataset fetching / synthetic survey generation (`fetch-sample`)
* Incremental COLMAP SfM and Open3D Poisson meshing (`reconstruct`)
* GPS EXIF extraction and UTM similarity alignment (`georef`)
* True orthophoto and DSM generation (`ortho`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from raylabel.cli._common import app, console
from raylabel.photogrammetry.georef import align_reconstruction_to_utm
from raylabel.photogrammetry.ortho import generate_orthomosaic
from raylabel.photogrammetry.pipeline import reconstruct_pipeline
from raylabel.photogrammetry.sample_data import (
    fetch_odm_sample,
    generate_synthetic_drone_dataset,
)
from raylabel.slicing.slicer import list_images
from raylabel.tiers import PROFILES, GpuTier, resolve_profile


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
