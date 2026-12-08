"""Shared Typer application instance, Rich console, and ODM input resolution helper."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from raylabel._typed.odm import resolve_odm_paths
from raylabel.annotation.sidecar import resolve_annotations_dir

app = typer.Typer(
    name="raylabel",
    help="RayLabel: 3D Multi-View Photogrammetry Annotation & Leakage-Free Dataset Export",
    no_args_is_help=True,
)

console = Console()


def resolve_cli_odm_inputs(
    odm_dir: Path | None,
    images_dir: Path | None,
    mesh: Path | None,
    reconstruction: Path | None,
    annotations_dir: Path | None,
    ortho: Path | None,
    *,
    require_existing_ortho: bool = False,
) -> tuple[Path, Path, Path, Path, Path | None]:
    """Resolve explicit or ODM-derived photogrammetry paths and canonical annotations dir."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=reconstruction,
            ortho_path=ortho,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        mesh = odm_paths.mesh_path
        reconstruction = odm_paths.reconstruction_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir
        if (
            ortho is None
            and odm_paths.ortho_path is not None
            and (not require_existing_ortho or odm_paths.ortho_path.exists())
        ):
            ortho = odm_paths.ortho_path

    if images_dir is None or mesh is None or reconstruction is None:
        console.print(
            "[red]Error:[/red] Provide --odm-dir or explicit --images-dir, --mesh, and --reconstruction."
        )
        raise typer.Exit(code=1)

    canonical_ann = resolve_annotations_dir(
        images_dir, annotations_dir=annotations_dir, odm_dir=odm_dir
    )
    return images_dir, mesh, reconstruction, canonical_ann, ortho
