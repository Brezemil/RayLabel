"""Shared Typer application instance, Rich console, and common CLI utilities.

This module provides the central `typer.Typer` application instance and
the shared `rich.console.Console` used across all RayLabel subcommands.
"""

from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(
    name="raylabel",
    help="RayLabel: Drone Photogrammetry, 3D Annotation Propagation & DINOv3 SSL",
    no_args_is_help=True,
)

console = Console()
