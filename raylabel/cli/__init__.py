"""RayLabel Command Line Interface (CLI) modular package.

Provides exactly 3 commands:
* Interactive Labelme annotation GUI with live 3D raycast propagation (`annotate`)
* Batch headless 3D polygon/rectangle/mask propagation across views (`propagate`)
* Leakage-free slice-direct 3D spatial splitting & multi-format export (`export`)
"""

from __future__ import annotations

from raylabel.cli._common import app, console
from raylabel.cli.annotation import annotate, propagate
from raylabel.cli.export import export_cmd

__all__ = [
    "annotate",
    "app",
    "console",
    "export_cmd",
    "propagate",
]
