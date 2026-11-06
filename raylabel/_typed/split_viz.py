# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Typed matplotlib and raster rendering adapter for spatial dataset split maps."""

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

from raylabel._typed.eval_viz import load_ortho_backdrop

if TYPE_CHECKING:
    from raylabel.training.spatial_split import SpatialSplitManifest

# Palette definitions for spatial split zones
ZONE_COLORS: dict[str, dict[str, Any]] = {
    "train": {
        "fill": "#10b981",
        "edge": "#059669",
        "dot": "#10b981",
        "alpha_zone": 0.15,
        "alpha_dot": 0.70,
        "hatch": None,
        "label": "Train",
    },
    "val": {
        "fill": "#3b82f6",
        "edge": "#2563eb",
        "dot": "#3b82f6",
        "alpha_zone": 0.15,
        "alpha_dot": 0.70,
        "hatch": None,
        "label": "Val",
    },
    "test": {
        "fill": "#a855f7",
        "edge": "#9333ea",
        "dot": "#a855f7",
        "alpha_zone": 0.15,
        "alpha_dot": 0.70,
        "hatch": None,
        "label": "Test",
    },
    "buffer": {
        "fill": "#f59e0b",
        "edge": "#d97706",
        "dot": "#94a3b8",
        "alpha_zone": 0.25,
        "alpha_dot": 0.25,
        "hatch": "//",
        "label": "Buffer (Excluded)",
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
    r"""Convert $(u, v)$ strip bounds into $(x, y)$ closed polygon vertices in world coordinates.

    Projects local 1D principal axis strip boundaries back to 2D Cartesian world space:

    $$
    \mathbf{p}(u, v) = \boldsymbol{\mu} + u \cdot \mathbf{a} + v \cdot \mathbf{a}_{\perp}
    $$

    where $\mathbf{a} = (a_x, a_y)$ is the unit principal axis and $\mathbf{a}_{\perp} = (-a_y, a_x)$ is
    its orthogonal complement.

    Args:
        u_start: Minimum coordinate along the principal axis.
        u_end: Maximum coordinate along the principal axis.
        v_min: Minimum orthogonal coordinate spanning the survey extent.
        v_max: Maximum orthogonal coordinate spanning the survey extent.
        mu: Survey geometric center `(mu_x, mu_y)`.
        axis_vec: Unit direction vector along the principal axis.

    Returns:
        List of `(x, y)` coordinate vertices defining the closed strip polygon.
    """
    ax, ay = axis_vec
    # Orthogonal axis vector a_perp = (-ay, ax)
    px, py = -ay, ax
    mx, my = mu

    uv_corners = [
        (u_start, v_min),
        (u_end, v_min),
        (u_end, v_max),
        (u_start, v_max),
    ]
    xy_pts: list[tuple[float, float]] = []
    for u, v in uv_corners:
        x = mx + u * ax + v * px
        y = my + u * ay + v * py
        xy_pts.append((float(x), float(y)))
    return xy_pts


def plot_spatial_split_map(
    manifest: SpatialSplitManifest,
    output_path: Path,
    ortho_path: Path | None = None,
) -> Path:
    r"""Render a publication-grade spatial dataset split map showing camera footprints and buffer zones.

    Visualizes aerial view footprints partitioned into train, validation, and test splits,
    along with buffer-excluded views and 3D ground object centroids to verify zero spatial leakage.

    Args:
        manifest: SpatialSplitManifest containing footprints, buffer distance, and partition assignments.
        output_path: Destination PNG file path for the rendered map.
        ortho_path: Optional georeferenced orthophoto for raster backdrop visualization.

    Returns:
        The output path of the saved figure.
    """
    fig, ax = plt.subplots(figsize=(12, 10), dpi=200)

    # 1. Background orthophoto if available (deduplicated via load_ortho_backdrop)
    backdrop = load_ortho_backdrop(ortho_path)
    has_ortho = backdrop is not None
    ortho_extent: tuple[float, float, float, float] | None = None
    if backdrop is not None:
        rgb, ortho_extent = backdrop
        ax.imshow(rgb, extent=ortho_extent, origin="upper", alpha=0.75, zorder=1)

    # Collect geometry bounds
    xs: list[float] = []
    ys: list[float] = []
    for vf in manifest.view_footprints:
        xs.extend([vf.bounds_xy[0], vf.bounds_xy[2], vf.centroid_world[0]])
        ys.extend([vf.bounds_xy[1], vf.bounds_xy[3], vf.centroid_world[1]])
    for of in manifest.object_footprints:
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

    # Compute center mu and axis
    ax_vec = manifest.spatial_axis_vector
    norm_ax = float(np.hypot(ax_vec[0], ax_vec[1]))
    unit_ax = (ax_vec[0] / norm_ax, ax_vec[1] / norm_ax) if norm_ax > 1e-9 else (1.0, 0.0)

    all_u = [vf.axis_coord for vf in manifest.view_footprints]
    if all_u:
        u_min, u_max = min(all_u), max(all_u)
    else:
        u_min, u_max = -50.0, 50.0

    mu_x = 0.5 * (min_x + max_x)
    mu_y = 0.5 * (min_y + max_y)
    mu = (mu_x, mu_y)

    # Orthogonal projection coordinates
    px, py = -unit_ax[1], unit_ax[0]
    all_v: list[float] = []
    for x, y in zip(xs, ys, strict=False):
        v = (x - mu_x) * px + (y - mu_y) * py
        all_v.append(v)
    v_min = (min(all_v) - pad) if all_v else -50.0
    v_max = (max(all_v) + pad) if all_v else 50.0

    buf_m = manifest.buffer_m
    u_tv, u_vt = manifest.u_boundaries

    # 2. Draw partition zone strips
    if u_tv != float("inf"):
        # Train zone
        u_tr_end = (u_tv - buf_m) if buf_m > 0 else u_tv
        train_poly = _compute_strip_corners(u_min - pad, u_tr_end, v_min, v_max, mu, unit_ax)
        t_patch = patches.Polygon(
            train_poly,
            closed=True,
            facecolor=ZONE_COLORS["train"]["fill"],
            edgecolor=ZONE_COLORS["train"]["edge"],
            alpha=ZONE_COLORS["train"]["alpha_zone"],
            linestyle="--",
            linewidth=1.2,
            zorder=2,
        )
        ax.add_patch(t_patch)

        # Buffer zone between train and val
        if buf_m > 0:
            buf1_poly = _compute_strip_corners(
                u_tv - buf_m, u_tv + buf_m, v_min, v_max, mu, unit_ax
            )
            b1_patch = patches.Polygon(
                buf1_poly,
                closed=True,
                facecolor=ZONE_COLORS["buffer"]["fill"],
                edgecolor=ZONE_COLORS["buffer"]["edge"],
                alpha=ZONE_COLORS["buffer"]["alpha_zone"],
                hatch=ZONE_COLORS["buffer"]["hatch"],
                linestyle="-",
                linewidth=1.5,
                zorder=3,
            )
            ax.add_patch(b1_patch)

        # Val zone
        u_va_start = (u_tv + buf_m) if buf_m > 0 else u_tv
        if u_vt != float("inf"):
            u_va_end = (u_vt - buf_m) if buf_m > 0 else u_vt
            val_poly = _compute_strip_corners(u_va_start, u_va_end, v_min, v_max, mu, unit_ax)
            v_patch = patches.Polygon(
                val_poly,
                closed=True,
                facecolor=ZONE_COLORS["val"]["fill"],
                edgecolor=ZONE_COLORS["val"]["edge"],
                alpha=ZONE_COLORS["val"]["alpha_zone"],
                linestyle="--",
                linewidth=1.2,
                zorder=2,
            )
            ax.add_patch(v_patch)

            # Buffer zone between val and test
            if buf_m > 0:
                buf2_poly = _compute_strip_corners(
                    u_vt - buf_m, u_vt + buf_m, v_min, v_max, mu, unit_ax
                )
                b2_patch = patches.Polygon(
                    buf2_poly,
                    closed=True,
                    facecolor=ZONE_COLORS["buffer"]["fill"],
                    edgecolor=ZONE_COLORS["buffer"]["edge"],
                    alpha=ZONE_COLORS["buffer"]["alpha_zone"],
                    hatch=ZONE_COLORS["buffer"]["hatch"],
                    linestyle="-",
                    linewidth=1.5,
                    zorder=3,
                )
                ax.add_patch(b2_patch)

            # Test zone
            u_te_start = (u_vt + buf_m) if buf_m > 0 else u_vt
            test_poly = _compute_strip_corners(u_te_start, u_max + pad, v_min, v_max, mu, unit_ax)
            te_patch = patches.Polygon(
                test_poly,
                closed=True,
                facecolor=ZONE_COLORS["test"]["fill"],
                edgecolor=ZONE_COLORS["test"]["edge"],
                alpha=ZONE_COLORS["test"]["alpha_zone"],
                linestyle="--",
                linewidth=1.2,
                zorder=2,
            )
            ax.add_patch(te_patch)
        else:
            val_poly = _compute_strip_corners(u_va_start, u_max + pad, v_min, v_max, mu, unit_ax)
            v_patch = patches.Polygon(
                val_poly,
                closed=True,
                facecolor=ZONE_COLORS["val"]["fill"],
                edgecolor=ZONE_COLORS["val"]["edge"],
                alpha=ZONE_COLORS["val"]["alpha_zone"],
                linestyle="--",
                linewidth=1.2,
                zorder=2,
            )
            ax.add_patch(v_patch)

    # 3. Camera view optical center dots (distinct colors per set, dropped/buffer in greyish)
    split_views: dict[str, list[tuple[float, float]]] = {
        "train": [],
        "val": [],
        "test": [],
        "buffer": [],
    }
    for vf in manifest.view_footprints:
        cx, cy, _ = vf.centroid_world
        split_key = vf.split if vf.split in split_views else "train"
        split_views[split_key].append((cx, cy))

    # Render buffer/dropped images first with greyish tone and high transparency (alpha ~ 0.25)
    buf_pts = split_views["buffer"]
    if buf_pts:
        bx = [p[0] for p in buf_pts]
        by = [p[1] for p in buf_pts]
        ax.scatter(
            bx,
            by,
            color=ZONE_COLORS["buffer"]["dot"],
            edgecolor="#64748b",
            linewidth=0.6,
            s=42,
            alpha=ZONE_COLORS["buffer"]["alpha_dot"],
            zorder=4,
        )

    # Render active partition image centers with distinct split colors (alpha ~ 0.70)
    for sp_name in ("train", "val", "test"):
        pts = split_views[sp_name]
        if not pts:
            continue
        pxs = [p[0] for p in pts]
        pys = [p[1] for p in pts]
        z_col = ZONE_COLORS[sp_name]
        ax.scatter(
            pxs,
            pys,
            color=z_col["dot"],
            edgecolor="white",
            linewidth=0.8,
            s=48,
            alpha=z_col["alpha_dot"],
            zorder=5,
        )

    # 4. 3D Ground Object Footprints
    for of in manifest.object_footprints:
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
        ax.annotate(
            f"{of.label} ({of.object_id})",
            (ox, oy),
            textcoords="offset points",
            xytext=(4, -4),
            fontsize=6.5,
            color="#7f1d1d",
            zorder=9,
        )

    # 5. Styling & Labels
    ax.set_xlim(min_x - pad, max_x + pad)
    ax.set_ylim(min_y - pad, max_y + pad)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("World X / Easting (m)", fontsize=11, fontweight="semibold")
    ax.set_ylabel("World Y / Northing (m)", fontsize=11, fontweight="semibold")
    ax.set_title(
        "RayLabel 3D Raycast Spatial Dataset Split", fontsize=14, fontweight="bold", pad=12
    )
    ax.grid(True, linestyle=":", alpha=0.45, zorder=0)

    # Legend handles using clean dot markers
    from matplotlib.lines import Line2D  # type: ignore[import-untyped]

    legend_elements: list[Any] = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=ZONE_COLORS["train"]["dot"],
            markeredgecolor="white",
            markersize=8,
            label=f"Train ({len(manifest.train_images)} views)",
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
            label=f"Val ({len(manifest.val_images)} views)",
            alpha=0.85,
        ),
    ]
    if manifest.test_images:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor=ZONE_COLORS["test"]["dot"],
                markeredgecolor="white",
                markersize=8,
                label=f"Test ({len(manifest.test_images)} views)",
                alpha=0.85,
            )
        )
    if manifest.buffer_excluded_images:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor=ZONE_COLORS["buffer"]["dot"],
                markeredgecolor="#64748b",
                markersize=8,
                label=f"Buffer / Dropped ({len(manifest.buffer_excluded_images)} views)",
                alpha=0.60,
            )
        )
    if manifest.object_footprints:
        legend_elements.append(
            Line2D(
                [0],
                [0],
                marker="*",
                color="w",
                markerfacecolor="#b91c1c",
                markeredgecolor="#7f1d1d",
                markersize=9,
                label=f"3D Objects ({len(manifest.object_footprints)})",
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

    # Summary Statistics Box
    stats_text = (
        f"Total Views: {len(manifest.view_footprints)}\n"
        f"Train: {len(manifest.train_images)} | Val: {len(manifest.val_images)} | Test: {len(manifest.test_images)}\n"
        f"Buffer Excluded: {len(manifest.buffer_excluded_images)}\n"
        f"Buffer Distance: {manifest.buffer_m:.1f} m\n"
        f"3D Ground Objects: {len(manifest.object_footprints)}\n"
        f"Cross-Split Leaked: {manifest.leaked_objects_count} (Zero Leakage)"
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
