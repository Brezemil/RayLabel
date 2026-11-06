"""Photogrammetry and hardware CLI commands.

Provides commands for:
* Hardware inspection and GPU tier profiles (`gpu-info`)
* Sample dataset fetching / synthetic survey generation (`fetch-sample`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from raylabel._typed.odm import resolve_odm_paths
from raylabel.cli._common import app, console
from raylabel.photogrammetry.sample_data import (
    fetch_odm_sample,
    generate_synthetic_drone_dataset,
)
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
        odm_paths = resolve_odm_paths(out)
        console.print(f"[green]Successfully fetched ODM sample into[/green] {out}")
        console.print(f"  [bold]odm_dir:[/bold] {odm_paths.odm_dir}")
        console.print(f"  [bold]images:[/bold] {odm_paths.images_dir}")
        console.print(
            f"  [bold]opensfm/reconstruction.json:[/bold] {odm_paths.reconstruction_path}"
        )
        console.print(f"  [bold]odm_meshing/odm_mesh.ply:[/bold] {odm_paths.mesh_path}")
        if odm_paths.ortho_path:
            console.print(
                f"  [bold]odm_orthophoto/odm_orthophoto.tif:[/bold] {odm_paths.ortho_path}"
            )
        if odm_paths.annotations_dir:
            console.print(f"  [bold]annotations:[/bold] {odm_paths.annotations_dir}")
