# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Typed matplotlib rendering adapter for slice-direct 3D spatial split maps."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib  # type: ignore[import-untyped]

matplotlib.use("Agg")
import matplotlib.patches as patches  # type: ignore[import-untyped]
import matplotlib.pyplot as plt  # type: ignore[import-untyped]
import numpy as np

from raylabel._typed.raster import load_ortho_backdrop

if TYPE_CHECKING:
    from raylabel.export.splitter import SpatialSplitResult

ZONE_COLORS: dict[str, dict[str, Any]] = {
    "train": {
        "fill": "#10b981",
        "edge": "#059669",
        "dot": "#10b981",
        "alpha_zone": 0.15,
        "alpha_dot": 0.72,
        "hatch": None,
    },
    "val": {
        "fill": "#3b82f6",
        "edge": "#2563eb",
        "dot": "#3b82f6",
        "alpha_zone": 0.15,
        "alpha_dot": 0.72,
        "hatch": None,
    },
    "test": {
        "fill": "#a855f7",
        "edge": "#9333ea",
        "dot": "#a855f7",
        "alpha_zone": 0.15,
        "alpha_dot": 0.72,
        "hatch": None,
    },
    "buffer": {
        "fill": "#f59e0b",
        "edge": "#d97706",
        "dot": "#94a3b8",
        "alpha_zone": 0.25,
        "alpha_dot": 0.30,
        "hatch": "//",
    },
}


def _compute_strip_corners(
    u_start: float,
    u_end: float,
    v_min: float,
    v_max: float,
    mu: tuple[float, float],
    axis_vec: tuple[float, float],
) -> list[tuple[float, float]]:
    r"""Convert $(u, v)$ strip bounds around exact PCA origin into 2D UTM corners."""
    ax, ay = axis_vec
    px, py = -ay, ax
    mx, my = mu
    uv_corners = [
        (u_start, v_min),
        (u_end, v_min),
        (u_end, v_max),
        (u_start, v_max),
    ]
    return [(float(mx + u * ax + v * px), float(my + u * ay + v * py)) for u, v in uv_corners]


def plot_spatial_split_map(
    result: SpatialSplitResult,
    output_path: Path,
    ortho_path: Path | None = None,
) -> Path:
    """Render publication-grade slice spatial split map over an optional orthophoto backdrop."""
    fig, ax = plt.subplots(figsize=(12, 10), dpi=200)

    backdrop = load_ortho_backdrop(ortho_path)
    has_ortho = backdrop is not None
    ortho_extent: tuple[float, float, float, float] | None = None
    if backdrop is not None:
        rgb, ortho_extent = backdrop
        ax.imshow(rgb, extent=ortho_extent, origin="upper", alpha=0.75, zorder=1)

    xs: list[float] = []
    ys: list[float] = []
    for sf in result.slices:
        if not sf.has_ground_footprint:
            continue
        xs.extend([sf.bounds_xy[0], sf.bounds_xy[2], sf.centroid_world[0]])
        ys.extend([sf.bounds_xy[1], sf.bounds_xy[3], sf.centroid_world[1]])
    for of in result.objects:
        xs.append(of.centroid_world[0])
        ys.append(of.centroid_world[1])

    if not xs and ortho_extent:
        xs = [ortho_extent[0], ortho_extent[1]]
        ys = [ortho_extent[2], ortho_extent[3]]
    elif not xs:
        xs = [0.0, 100.0]
        ys = [0.0, 100.0]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    pad = max(5.0, 0.10 * max(max_x - min_x, max_y - min_y, 10.0))

    ax_vec = result.axis_vector
    norm_ax = float(np.hypot(ax_vec[0], ax_vec[1]))
    unit_ax = (ax_vec[0] / norm_ax, ax_vec[1] / norm_ax) if norm_ax > 1e-9 else (1.0, 0.0)
    mu = result.axis_origin
    mu_x, mu_y = mu

    all_u = [sf.axis_coord for sf in result.slices if sf.has_ground_footprint]
    u_min, u_max = (min(all_u), max(all_u)) if all_u else (-50.0, 50.0)

    px, py = -unit_ax[1], unit_ax[0]
    all_v = [(x - mu_x) * px + (y - mu_y) * py for x, y in zip(xs, ys, strict=False)]
    v_min = (min(all_v) - pad) if all_v else -50.0
    v_max = (max(all_v) + pad) if all_v else 50.0

    buf_m = result.buffer_m
    u_tv, u_vt = result.u_boundaries

    def _draw_zone(
        name: str, u1: float, u2: float, *, hatch: bool = False, zorder: int = 2
    ) -> None:
        col = ZONE_COLORS[name]
        poly = _compute_strip_corners(u1, u2, v_min, v_max, mu, unit_ax)
        patch = patches.Polygon(
            poly,
            closed=True,
            facecolor=col["fill"],
            edgecolor=col["edge"],
            alpha=col["alpha_zone"],
            hatch=col["hatch"] if hatch else None,
            linestyle="-" if hatch else "--",
            linewidth=1.5 if hatch else 1.2,
            zorder=zorder,
        )
        ax.add_patch(patch)

    if u_tv != float("inf"):
        u_tr_end = (u_tv - buf_m) if buf_m > 0 else u_tv
        _draw_zone("train", u_min - pad, u_tr_end)
        if buf_m > 0:
            _draw_zone("buffer", u_tv - buf_m, u_tv + buf_m, hatch=True, zorder=3)
        u_va_start = (u_tv + buf_m) if buf_m > 0 else u_tv
        if u_vt != float("inf"):
            u_va_end = (u_vt - buf_m) if buf_m > 0 else u_vt
            _draw_zone("val", u_va_start, u_va_end)
            if buf_m > 0:
                _draw_zone("buffer", u_vt - buf_m, u_vt + buf_m, hatch=True, zorder=3)
            _draw_zone("test", u_vt + buf_m if buf_m > 0 else u_vt, u_max + pad)
        else:
            _draw_zone("val", u_va_start, u_max + pad)

    split_pts: dict[str, list[tuple[float, float]]] = {
        "train": [],
        "val": [],
        "test": [],
        "buffer": [],
    }
    for sf in result.slices:
        if not sf.has_ground_footprint:
            continue
        split_pts.get(sf.split, split_pts["buffer"]).append(
            (sf.centroid_world[0], sf.centroid_world[1])
        )

    if split_pts["buffer"]:
        bx = [p[0] for p in split_pts["buffer"]]
        by = [p[1] for p in split_pts["buffer"]]
        ax.scatter(
            bx,
            by,
            color=ZONE_COLORS["buffer"]["dot"],
            edgecolor="#64748b",
            linewidth=0.6,
            s=36,
            alpha=ZONE_COLORS["buffer"]["alpha_dot"],
            zorder=4,
        )

    for sp_name in ("train", "val", "test"):
        pts = split_pts[sp_name]
        if not pts:
            continue
        z_col = ZONE_COLORS[sp_name]
        ax.scatter(
            [p[0] for p in pts],
            [p[1] for p in pts],
            color=z_col["dot"],
            edgecolor="white",
            linewidth=0.8,
            s=42,
            alpha=z_col["alpha_dot"],
            zorder=5,
        )

    for of in result.objects:
        ox, oy, _ = of.centroid_world
        rad = max(of.radius_m, 0.5)
        circle = patches.Circle(
            (ox, oy),
            rad,
            facecolor="#ef4444",
            edgecolor="#b91c1c",
            alpha=0.45,
            linewidth=1.2,
            linestyle=":",
            zorder=7,
        )
        ax.add_patch(circle)
        ax.scatter([ox], [oy], color="#b91c1c", marker="*", s=50, zorder=8)

    ax.set_xlim(min_x - pad, max_x + pad)
    ax.set_ylim(min_y - pad, max_y + pad)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("World X / Easting (m)", fontsize=11, fontweight="semibold")
    ax.set_ylabel("World Y / Northing (m)", fontsize=11, fontweight="semibold")
    ax.set_title(
        "RayLabel Slice-Direct 3D Spatial Dataset Split", fontsize=14, fontweight="bold", pad=12
    )
    ax.grid(True, linestyle=":", alpha=0.45, zorder=0)

    from matplotlib.lines import Line2D  # type: ignore[import-untyped]

    n_tr = len(result.slices_for("train"))
    n_va = len(result.slices_for("val"))
    n_te = len(result.slices_for("test"))
    n_buf = len(result.slices_for("buffer"))

    legend_elements: list[Any] = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=ZONE_COLORS["train"]["dot"],
            markeredgecolor="white",
            markersize=8,
            label=f"Train ({n_tr} slices)",
            alpha=0.85,
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=ZONE_COLORS["val"]["dot"],
            markeredgecolor="white",
            markersize=8,
            label=f"Val ({n_va} slices)",
            alpha=0.85,
        ),
    ]
    if n_te > 0:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor=ZONE_COLORS["test"]["dot"],
                markeredgecolor="white",
                markersize=8,
                label=f"Test ({n_te} slices)",
                alpha=0.85,
            )
        )
    if n_buf > 0:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor=ZONE_COLORS["buffer"]["dot"],
                markeredgecolor="#64748b",
                markersize=8,
                label=f"Buffer / Overlap ({n_buf} slices)",
                alpha=0.60,
            )
        )
    if result.objects:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="*",
                color="w",
                markerfacecolor="#b91c1c",
                markeredgecolor="#7f1d1d",
                markersize=9,
                label=f"3D Objects ({len(result.objects)})",
            )
        )
    if has_ortho:
        legend_elements.append(
            patches.Patch(
                facecolor="#94a3b8",
                edgecolor="#64748b",
                label="Orthophoto Background",
                alpha=0.6,
            )
        )

    ax.legend(handles=legend_elements, loc="upper right", framealpha=0.92, fontsize=8.5)

    stats_text = (
        f"Total Slices: {len(result.slices)}\n"
        f"Train: {n_tr} | Val: {n_va} | Test: {n_te} | Buffer: {n_buf}\n"
        f"Buffer: {result.buffer_m:.1f} m | Max IoMin: {result.max_footprint_overlap:.2f}\n"
        f"Cross-Split Overlaps: {result.cross_split_overlap_violations} | "
        f"Leaked Objects: {result.leaked_objects_count}"
    )
    ax.text(
        0.02,
        0.02,
        stats_text,
        transform=ax.transAxes,
        fontsize=8.5,
        verticalalignment="bottom",
        bbox={
            "boxstyle": "round,pad=0.5",
            "facecolor": "white",
            "edgecolor": "#cbd5e1",
            "alpha": 0.92,
        },
        zorder=10,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return output_path
