# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Typed scikit-learn clustering and matplotlib visualization adapter.

Isolates untyped third-party libraries (`sklearn`, `matplotlib`) for 3D DBSCAN consensus
evaluation and publication-grade chart generation.
All untyped calls and `# type: ignore` comments are restricted to this adapter.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

# Ensure matplotlib writable temp cache before importing
os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib  # type: ignore[import-untyped]

matplotlib.use("Agg")
import matplotlib.patches as patches  # type: ignore[import-untyped]
import matplotlib.pyplot as plt  # type: ignore[import-untyped]
import numpy as np
from shapely.geometry import MultiPoint, Polygon  # type: ignore[import-untyped]
from sklearn.cluster import DBSCAN  # type: ignore[import-untyped]

from raylabel.types import (
    Float64Array,
    Int64Array,
    Points2D,
    Points3D,
    UInt8Image,
    as_points2d,
    as_points3d,
)

# ---------------------------------------------------------------------------
# 1. 3D DBSCAN Clustering
# ---------------------------------------------------------------------------


def run_dbscan_3d(points_3d: Points3D, eps: float, min_samples: int) -> Int64Array:
    """Run Euclidean 3D DBSCAN clustering on spatial point coordinates.

    Args:
        points_3d: ``(N, 3)`` spatial coordinates.
        eps: Maximum distance between two samples for one to be considered in the neighborhood.
        min_samples: Number of samples in a neighborhood for a point to be considered a core point.

    Returns:
        ``(N,)`` int64 array of cluster labels (-1 for noise, 0..K-1 for clusters).
    """
    pts = as_points3d(points_3d)
    n = len(pts)
    if n == 0:
        return np.empty(0, dtype=np.int64)

    clustering = DBSCAN(eps=float(eps), min_samples=int(min_samples), metric="euclidean")
    clustering.fit(pts)
    labels = np.asarray(clustering.labels_, dtype=np.int64)
    return labels


# ---------------------------------------------------------------------------
# 2. Geometric & Metric Utilities
# ---------------------------------------------------------------------------


def compute_convex_hull_2d(points_xy: Points2D, buffer_radius: float = 0.5) -> Points2D:
    """Compute 2D convex hull polygon ring from XY points.

    If fewer than 3 points or collinear, returns a circular ring with ``buffer_radius``.
    """
    pts = as_points2d(points_xy)
    if len(pts) == 0:
        return np.empty((0, 2), dtype=np.float64)

    if len(pts) < 3:
        center = np.mean(pts, axis=0)
        t = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
        circle = np.column_stack(
            [
                center[0] + buffer_radius * np.cos(t),
                center[1] + buffer_radius * np.sin(t),
            ]
        )
        return as_points2d(circle)

    mp: Any = MultiPoint(pts)
    hull: Any = mp.convex_hull
    if not isinstance(hull, Polygon) or hull.area <= 0.0:
        center = np.mean(pts, axis=0)
        t = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
        circle = np.column_stack(
            [
                center[0] + buffer_radius * np.cos(t),
                center[1] + buffer_radius * np.sin(t),
            ]
        )
        return as_points2d(circle)

    coords = np.asarray(hull.exterior.coords, dtype=np.float64)
    return as_points2d(coords[:-1, :2])


def compute_ap_score(recall: Float64Array, precision: Float64Array) -> float:
    """Compute Average Precision (AP) using standard monotonically decreasing precision envelope."""
    r = np.asarray(recall, dtype=np.float64).ravel()
    p = np.asarray(precision, dtype=np.float64).ravel()
    if len(r) == 0 or len(p) == 0:
        return 0.0

    # Ensure monotonic recall
    order = np.argsort(r)
    r_sorted = r[order]
    p_sorted = p[order]

    # Prepend (0, p_max) and append (1, 0)
    mrec = np.concatenate(([0.0], r_sorted, [1.0]))
    mpre = np.concatenate(([p_sorted[0] if len(p_sorted) > 0 else 0.0], p_sorted, [0.0]))

    # Compute the precision envelope (running maximum backwards)
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])

    # Integrate area under curve
    i = np.where(mrec[1:] != mrec[:-1])[0]
    ap = float(np.sum((mrec[i + 1] - mrec[i]) * mpre[i + 1]))
    return max(0.0, min(1.0, ap))


# ---------------------------------------------------------------------------
# 3. Publication-Grade Matplotlib Chart Generators
# ---------------------------------------------------------------------------


def plot_f1_confidence_curves(
    conf_grid: Float64Array,
    f1_3d: Float64Array,
    precision_3d: Float64Array,
    recall_3d: Float64Array,
    f1_2d: Float64Array,
    best_conf: float,
    best_f1: float,
    min_samples: int,
    out_path: Path,
) -> Path:
    """Plot Precision (3D), Recall (3D), F1 (3D Consensus), and F1 (2D Raw Baseline) across confidence."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.5, 5.5), dpi=200)

    ax.plot(
        conf_grid,
        f1_3d,
        label=f"3D Consensus F1 (minpts={min_samples})",
        color="#0d9488",
        linewidth=2.6,
        zorder=4,
    )
    ax.plot(
        conf_grid,
        precision_3d,
        label="3D Consensus Precision",
        color="#2563eb",
        linewidth=1.8,
        linestyle="--",
        zorder=3,
    )
    ax.plot(
        conf_grid,
        recall_3d,
        label="3D Consensus Recall",
        color="#f43f5e",
        linewidth=1.8,
        linestyle="-.",
        zorder=3,
    )
    ax.plot(
        conf_grid,
        f1_2d,
        label="2D Raw Baseline F1",
        color="#64748b",
        linewidth=1.8,
        linestyle=":",
        zorder=2,
    )

    # Highlight optimal peak
    ax.axvline(best_conf, color="#0d9488", linestyle=":", linewidth=1.5, alpha=0.7)
    ax.plot(
        [best_conf],
        [best_f1],
        marker="*",
        markersize=14,
        color="#d97706",
        markeredgecolor="#78350f",
        markeredgewidth=1.2,
        zorder=5,
    )

    offset_x = 0.05 if best_conf < 0.65 else -0.32
    offset_y = -0.15 if best_f1 > 0.4 else 0.12
    ax.annotate(
        f"Optimal Operating Point\nconf = {best_conf:.2f}, F1 = {best_f1:.3f}",
        xy=(best_conf, best_f1),
        xytext=(best_conf + offset_x, max(0.05, min(0.95, best_f1 + offset_y))),
        arrowprops=dict(arrowstyle="->", color="#0f766e", lw=1.5),
        bbox=dict(boxstyle="round,pad=0.4", fc="#f8fafc", ec="#0d9488", lw=1.2, alpha=0.95),
        fontsize=9,
        fontweight="semibold",
        color="#0f766e",
    )

    ax.set_title(
        f"3D Consensus Evaluation: F1-Confidence Curve (minpts={min_samples})",
        fontsize=12,
        fontweight="bold",
        pad=12,
        color="#0f172a",
    )
    ax.set_xlabel("Confidence Threshold", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_ylabel("Metric Score", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.02, 1.02)
    ax.grid(True, linestyle="--", alpha=0.3, color="#94a3b8")
    ax.legend(
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        fontsize=9,
        loc="lower left",
    )

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["left", "bottom"]:
        ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_precision_recall_curve(
    recall_curve: Float64Array,
    precision_curve: Float64Array,
    ap_score: float,
    min_samples: int,
    out_path: Path,
) -> Path:
    """Plot 3D Consensus Precision-Recall curve with shaded area under the curve and iso-F1 curves."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 6.0), dpi=200)

    # Background iso-F1 curves
    for f in [0.2, 0.4, 0.6, 0.8]:
        r_iso = np.linspace(f / 2.0 + 0.01, 1.0, 100)
        p_iso = (f * r_iso) / (2.0 * r_iso - f)
        valid = (p_iso >= 0.0) & (p_iso <= 1.0)
        if bool(np.any(valid)):
            ax.plot(r_iso[valid], p_iso[valid], color="#cbd5e1", linestyle="--", linewidth=0.9)
            idx_label = int(np.flatnonzero(valid)[-1])
            ax.text(
                float(r_iso[idx_label]) - 0.02,
                float(p_iso[idx_label]) + 0.02,
                f"F1={f:.1f}",
                color="#94a3b8",
                fontsize=8,
                ha="right",
            )

    r_plot = np.asarray(recall_curve, dtype=np.float64)
    p_plot = np.asarray(precision_curve, dtype=np.float64)

    ax.plot(
        r_plot,
        p_plot,
        color="#0d9488",
        linewidth=2.5,
        label=f"3D Consensus (minpts={min_samples}, AP = {ap_score:.3f})",
        zorder=4,
    )
    ax.fill_between(r_plot, p_plot, alpha=0.15, color="#14b8a6", zorder=2)

    # Highlight best operating F1 point
    denom = p_plot + r_plot
    valid_f1 = denom > 1e-6
    if bool(np.any(valid_f1)):
        f1_vals = np.zeros_like(p_plot)
        f1_vals[valid_f1] = 2.0 * (p_plot[valid_f1] * r_plot[valid_f1]) / denom[valid_f1]
        best_idx = int(np.argmax(f1_vals))
        ax.plot(
            [r_plot[best_idx]],
            [p_plot[best_idx]],
            marker="*",
            markersize=14,
            color="#d97706",
            markeredgecolor="#78350f",
            markeredgewidth=1.2,
            zorder=5,
            label=f"Max F1 = {f1_vals[best_idx]:.3f}",
        )

    ax.set_title(
        f"3D Consensus Precision-Recall Curve (minpts={min_samples}, AP = {ap_score:.3f})",
        fontsize=12,
        fontweight="bold",
        pad=12,
        color="#0f172a",
    )
    ax.set_xlabel("Recall", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_ylabel("Precision", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(0.0, 1.02)
    ax.grid(True, linestyle="--", alpha=0.3, color="#94a3b8")
    ax.legend(
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        fontsize=9,
        loc="lower left",
    )

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["left", "bottom"]:
        ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_grid_search_heatmap(
    eps_values: Float64Array,
    iou_values: Float64Array,
    f1_matrix: Float64Array,
    best_eps: float,
    best_iou: float,
    min_samples: int,
    out_path: Path,
) -> Path:
    """Plot 2D annotated heatmap of best F1 score across eps (meters) x iou_threshold."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.0, 5.5), dpi=200)

    mat = np.asarray(f1_matrix, dtype=np.float64)
    vmax = max(1.0, float(np.max(mat))) if mat.size > 0 else 1.0
    im = ax.imshow(mat, cmap="viridis", aspect="auto", vmin=0.0, vmax=vmax)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("3D Consensus F1 Score", fontsize=10, color="#1e293b")

    # Annotate numeric values inside cells
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            val = mat[r, c]
            txt_color = "white" if val < (vmax * 0.6) else "black"
            ax.text(c, r, f"{val:.3f}", ha="center", va="center", color=txt_color, fontsize=9)

    # Highlight best grid cell
    r_matches = np.flatnonzero(np.isclose(eps_values, best_eps, atol=1e-3))
    c_matches = np.flatnonzero(np.isclose(iou_values, best_iou, atol=1e-3))
    if len(r_matches) > 0 and len(c_matches) > 0:
        r_best = int(r_matches[0])
        c_best = int(c_matches[0])
        rect = patches.Rectangle(
            (c_best - 0.49, r_best - 0.49),
            0.98,
            0.98,
            fill=False,
            edgecolor="#ef4444",
            linewidth=3.0,
            zorder=5,
        )
        ax.add_patch(rect)

    ax.set_xticks(range(len(iou_values)))
    ax.set_xticklabels([f"{v:.2f}" for v in iou_values], fontsize=9)
    ax.set_yticks(range(len(eps_values)))
    ax.set_yticklabels([f"{v:.1f} m" for v in eps_values], fontsize=9)
    ax.set_xlabel("3D IoU Matching Threshold", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_ylabel("DBSCAN eps Distance (m)", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_title(
        f"Hyperparameter Grid Search Heatmap (minpts={min_samples})",
        fontsize=12,
        fontweight="bold",
        pad=12,
        color="#0f172a",
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_3d_spatial_clusters(
    gt_points: Points3D,
    cluster_points: Points3D,
    cluster_confidences: Float64Array,
    noise_points: Points3D,
    min_samples: int,
    eps: float,
    out_path: Path,
) -> Path:
    """Plot top-down XY + Z-elevation side-by-side spatial map showing GT, consensus clusters, and noise."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax_xy, ax_xz) = plt.subplots(1, 2, figsize=(12.0, 5.5), dpi=200)

    gt = as_points3d(gt_points)
    clusters = as_points3d(cluster_points)
    confs = np.asarray(cluster_confidences, dtype=np.float64).ravel()
    noise = as_points3d(noise_points)

    # 1. Top-Down XY View
    if len(gt) > 0:
        ax_xy.scatter(
            gt[:, 0],
            gt[:, 1],
            c="#1e293b",
            marker="s",
            s=80,
            label="Ground-Truth 3D",
            zorder=3,
        )
    if len(noise) > 0:
        ax_xy.scatter(
            noise[:, 0],
            noise[:, 1],
            c="#ef4444",
            marker="x",
            s=50,
            alpha=0.6,
            label="Rejected Noise (DBSCAN)",
            zorder=2,
        )
    if len(clusters) > 0:
        sizes = 50.0 + 100.0 * np.clip(confs, 0.0, 1.0)
        sc = ax_xy.scatter(
            clusters[:, 0],
            clusters[:, 1],
            c=confs,
            cmap="viridis",
            vmin=0.0,
            vmax=1.0,
            marker="o",
            s=sizes,
            edgecolors="#0f766e",
            linewidth=1.2,
            label=f"3D Consensus (minpts={min_samples})",
            zorder=4,
        )
        cbar = fig.colorbar(sc, ax=ax_xy, fraction=0.046, pad=0.04)
        cbar.set_label("Consensus Confidence", fontsize=9)

    ax_xy.set_title("Top-Down View (XY Plane)", fontsize=11, fontweight="bold", color="#0f172a")
    ax_xy.set_xlabel("X (meters)", fontsize=10, fontweight="medium")
    ax_xy.set_ylabel("Y (meters)", fontsize=10, fontweight="medium")
    ax_xy.grid(True, linestyle="--", alpha=0.3, color="#94a3b8")
    ax_xy.legend(frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8, loc="best")

    # 2. Elevation Profile XZ View
    if len(gt) > 0:
        ax_xz.scatter(
            gt[:, 0],
            gt[:, 2],
            c="#1e293b",
            marker="s",
            s=80,
            label="Ground-Truth 3D",
            zorder=3,
        )
    if len(noise) > 0:
        ax_xz.scatter(
            noise[:, 0],
            noise[:, 2],
            c="#ef4444",
            marker="x",
            s=50,
            alpha=0.6,
            label="Rejected Noise (DBSCAN)",
            zorder=2,
        )
    if len(clusters) > 0:
        sizes = 50.0 + 100.0 * np.clip(confs, 0.0, 1.0)
        sc2 = ax_xz.scatter(
            clusters[:, 0],
            clusters[:, 2],
            c=confs,
            cmap="viridis",
            vmin=0.0,
            vmax=1.0,
            marker="o",
            s=sizes,
            edgecolors="#0f766e",
            linewidth=1.2,
            label=f"3D Consensus (minpts={min_samples})",
            zorder=4,
        )
        cbar2 = fig.colorbar(sc2, ax=ax_xz, fraction=0.046, pad=0.04)
        cbar2.set_label("Consensus Confidence", fontsize=9)

    ax_xz.set_title("Elevation Profile (XZ Plane)", fontsize=11, fontweight="bold", color="#0f172a")
    ax_xz.set_xlabel("X (meters)", fontsize=10, fontweight="medium")
    ax_xz.set_ylabel("Z (meters Elevation)", fontsize=10, fontweight="medium")
    ax_xz.grid(True, linestyle="--", alpha=0.3, color="#94a3b8")
    ax_xz.legend(frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8, loc="best")

    fig.suptitle(
        f"3D Spatial Clustering & Consensus Filtering (minpts={min_samples}, eps={eps:.1f} m)",
        fontsize=13,
        fontweight="bold",
        color="#0f172a",
        y=1.02,
    )

    for ax in (ax_xy, ax_xz):
        for spine in ["top", "right"]:
            ax.spines[spine].set_visible(False)
        for spine in ["left", "bottom"]:
            ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_minpts_comparison_summary(
    minpts_metrics: Mapping[int, Mapping[str, float]],
    conf_grid: Float64Array,
    f1_curves_by_minpts: Mapping[int, Float64Array],
    f1_2d_curve: Float64Array,
    out_path: Path,
) -> Path:
    """Plot side-by-side comparison summary of minpts=1, 2, 3 against 2D baseline."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax_curve, ax_bar) = plt.subplots(1, 2, figsize=(14.0, 5.5), dpi=200)

    # Left Panel: F1-Confidence curves
    ax_curve.plot(
        conf_grid,
        f1_2d_curve,
        label="2D Raw Baseline",
        color="#64748b",
        linewidth=2.0,
        linestyle=":",
        zorder=2,
    )

    colors = {1: "#3b82f6", 2: "#10b981", 3: "#f59e0b"}
    for minpts, curve in sorted(f1_curves_by_minpts.items()):
        c = colors.get(minpts, "#8b5cf6")
        best_idx = int(np.argmax(curve)) if len(curve) > 0 else 0
        best_f1 = float(curve[best_idx]) if len(curve) > 0 else 0.0
        best_conf = float(conf_grid[best_idx]) if len(conf_grid) > 0 else 0.5
        ax_curve.plot(
            conf_grid,
            curve,
            label=f"3D DBSCAN (minpts={minpts}) [peak={best_f1:.3f}]",
            color=c,
            linewidth=2.2,
            zorder=3,
        )
        ax_curve.plot([best_conf], [best_f1], marker="o", markersize=7, color=c, zorder=4)

    ax_curve.set_title(
        "F1 vs. Confidence Threshold by min_samples",
        fontsize=11,
        fontweight="bold",
        pad=10,
        color="#0f172a",
    )
    ax_curve.set_xlabel("Confidence Threshold", fontsize=10, fontweight="medium")
    ax_curve.set_ylabel("F1 Score", fontsize=10, fontweight="medium")
    ax_curve.set_xlim(0.0, 1.0)
    ax_curve.set_ylim(-0.02, 1.02)
    ax_curve.grid(True, linestyle="--", alpha=0.3, color="#94a3b8")
    ax_curve.legend(
        frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8.5, loc="lower left"
    )

    # Right Panel: Grouped Bar Chart
    metrics_names = ["Precision", "Recall", "F1", "Mean IoU"]
    metric_keys = ["precision_3d", "recall_3d", "f1_3d", "mean_iou_3d"]
    x = np.arange(len(metrics_names))
    width = 0.20

    # 2D baseline values
    b2d_p = minpts_metrics.get(1, {}).get("baseline_2d_precision", 0.0)
    b2d_r = minpts_metrics.get(1, {}).get("baseline_2d_recall", 0.0)
    b2d_f1 = minpts_metrics.get(1, {}).get("baseline_2d_f1", 0.0)
    b2d_vals = [b2d_p, b2d_r, b2d_f1, 0.0]

    rects0 = ax_bar.bar(
        x - 1.5 * width,
        b2d_vals,
        width,
        label="2D Baseline",
        color="#94a3b8",
        edgecolor="#64748b",
        linewidth=0.8,
    )
    for rect in rects0:
        h = rect.get_height()
        if h > 0.0:
            ax_bar.annotate(
                f"{h:.2f}",
                xy=(rect.get_x() + rect.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
                color="#475569",
            )

    sorted_minpts = sorted(minpts_metrics.keys())
    for idx_m, minpts in enumerate(sorted_minpts):
        m_dict = minpts_metrics[minpts]
        vals = [float(m_dict.get(k, 0.0)) for k in metric_keys]
        pos = x + (idx_m - 0.5) * width
        c = colors.get(minpts, "#8b5cf6")
        rects = ax_bar.bar(
            pos,
            vals,
            width,
            label=f"3D DBSCAN (minpts={minpts})",
            color=c,
            edgecolor="#1e293b",
            linewidth=0.8,
        )
        for rect in rects:
            h = rect.get_height()
            if h > 0.0:
                ax_bar.annotate(
                    f"{h:.2f}",
                    xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    fontweight="semibold",
                    color="#0f172a",
                )

    ax_bar.set_title(
        "Performance Across Consensus Tiers",
        fontsize=11,
        fontweight="bold",
        pad=10,
        color="#0f172a",
    )
    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(metrics_names, fontsize=9.5, fontweight="medium")
    ax_bar.set_ylabel("Score", fontsize=10, fontweight="medium")
    ax_bar.set_ylim(0.0, 1.15)
    ax_bar.grid(True, linestyle="--", alpha=0.3, color="#94a3b8", axis="y")
    ax_bar.legend(
        frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8.5, loc="upper right"
    )

    fig.suptitle(
        "3D DBSCAN Multi-View Consensus Evaluation Summary",
        fontsize=13,
        fontweight="bold",
        color="#0f172a",
        y=1.02,
    )

    for ax in (ax_curve, ax_bar):
        for spine in ["top", "right"]:
            ax.spines[spine].set_visible(False)
        for spine in ["left", "bottom"]:
            ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 4. Map-Space Consensus Overlays & Standalone Map Creation
# ---------------------------------------------------------------------------


def load_ortho_backdrop(
    ortho_path: Path | None,
) -> tuple[UInt8Image, tuple[float, float, float, float]] | None:
    """Load an orthophoto raster as an RGB image and its bounding box extent (xmin, xmax, ymin, ymax).

    Returns None if ortho_path is None, does not exist, or cannot be read.
    """
    if ortho_path is None or not ortho_path.exists():
        return None
    try:
        from raylabel._typed.raster import RasterReader, read_geotransform

        gt = read_geotransform(ortho_path)
        with RasterReader(ortho_path) as reader:
            w, h = reader.width, reader.height
            if w <= 0 or h <= 0:
                return None
            step = max(1, max(w // 2048, h // 2048))
            rgb = reader.read_rgb(0, 0, w, h)
            if step > 1:
                rgb = np.ascontiguousarray(rgb[::step, ::step])

        x0, dx, _rx, y0, _ry, dy = gt
        width = float(w)
        height = float(h)
        xmin = float(x0)
        xmax = float(x0 + width * dx)
        ymin = float(y0 - height * abs(dy))
        ymax = float(y0)
        if xmin > xmax:
            xmin, xmax = xmax, xmin
        if ymin > ymax:
            ymin, ymax = ymax, ymin
        return rgb, (xmin, xmax, ymin, ymax)
    except Exception:
        return None


def plot_map_predictions_vs_gt(
    gt_footprints: Sequence[Points2D],
    gt_labels: Sequence[str],
    gt_matched: Sequence[bool],
    pred_footprints: Sequence[Points2D],
    pred_labels: Sequence[str],
    pred_confidences: Sequence[float],
    pred_support_views: Sequence[int],
    pred_is_tp: Sequence[bool],
    out_path: Path,
    ortho_path: Path | None = None,
    title: str = "Map-Space Consensus Predictions vs. Ground Truth",
) -> Path:
    """Render Ground Truth footprints vs. 3D Consensus predictions in map coordinates."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10.0, 9.0), dpi=200)

    backdrop = load_ortho_backdrop(ortho_path)

    all_x: list[float] = []
    all_y: list[float] = []
    for fp in gt_footprints:
        if len(fp) > 0:
            all_x.extend(float(pt[0]) for pt in fp)
            all_y.extend(float(pt[1]) for pt in fp)
    for fp in pred_footprints:
        if len(fp) > 0:
            all_x.extend(float(pt[0]) for pt in fp)
            all_y.extend(float(pt[1]) for pt in fp)

    if backdrop is not None:
        rgb, (b_xmin, b_xmax, b_ymin, b_ymax) = backdrop
        ax.imshow(
            rgb, extent=(b_xmin, b_xmax, b_ymin, b_ymax), origin="upper", alpha=0.88, zorder=1
        )
        if all_x:
            fp_xmin, fp_xmax = min(all_x), max(all_x)
            fp_ymin, fp_ymax = min(all_y), max(all_y)
            span_x = max(fp_xmax - fp_xmin, 10.0)
            span_y = max(fp_ymax - fp_ymin, 10.0)
            pad_x = span_x * 0.15
            pad_y = span_y * 0.15
            view_xmin = max(b_xmin, fp_xmin - pad_x)
            view_xmax = min(b_xmax, fp_xmax + pad_x)
            view_ymin = max(b_ymin, fp_ymin - pad_y)
            view_ymax = min(b_ymax, fp_ymax + pad_y)
            if view_xmax <= view_xmin:
                view_xmin, view_xmax = b_xmin, b_xmax
            if view_ymax <= view_ymin:
                view_ymin, view_ymax = b_ymin, b_ymax
            ax.set_xlim(view_xmin, view_xmax)
            ax.set_ylim(view_ymin, view_ymax)
        else:
            ax.set_xlim(b_xmin, b_xmax)
            ax.set_ylim(b_ymin, b_ymax)
    else:
        ax.set_facecolor("#f8fafc")
        ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8", zorder=1)
        if all_x:
            fp_xmin, fp_xmax = min(all_x), max(all_x)
            fp_ymin, fp_ymax = min(all_y), max(all_y)
            span_x = max(fp_xmax - fp_xmin, 10.0)
            span_y = max(fp_ymax - fp_ymin, 10.0)
            pad_x = span_x * 0.15
            pad_y = span_y * 0.15
            ax.set_xlim(fp_xmin - pad_x, fp_xmax + pad_x)
            ax.set_ylim(fp_ymin - pad_y, fp_ymax + pad_y)
        else:
            ax.set_xlim(0.0, 100.0)
            ax.set_ylim(0.0, 100.0)

    # 1. Ground Truth footprints
    for fp, _lbl, matched in zip(gt_footprints, gt_labels, gt_matched, strict=False):
        pts = as_points2d(fp)
        if len(pts) < 3:
            pts = compute_convex_hull_2d(pts, buffer_radius=0.5)
        if len(pts) < 3:
            continue
        if matched:
            poly = patches.Polygon(
                pts,
                closed=True,
                facecolor="#10b981",
                edgecolor="#059669",
                linewidth=2.0,
                alpha=0.25,
                zorder=3,
            )
        else:
            poly = patches.Polygon(
                pts,
                closed=True,
                facecolor="#f59e0b",
                edgecolor="#d97706",
                linewidth=2.2,
                linestyle="--",
                hatch="//",
                alpha=0.20,
                zorder=3,
            )
        ax.add_patch(poly)

    # 2. Consensus Prediction footprints
    for fp, lbl, conf, views, is_tp in zip(
        pred_footprints, pred_labels, pred_confidences, pred_support_views, pred_is_tp, strict=False
    ):
        pts = as_points2d(fp)
        if len(pts) < 3:
            pts = compute_convex_hull_2d(pts, buffer_radius=0.5)
        if len(pts) < 3:
            continue
        if is_tp:
            poly = patches.Polygon(
                pts,
                closed=True,
                facecolor="#06b6d4",
                edgecolor="#0891b2",
                linewidth=2.2,
                alpha=0.30,
                zorder=4,
            )
            badge_color = "#0e7490"
            badge_bg = "#ecfeff"
        else:
            poly = patches.Polygon(
                pts,
                closed=True,
                facecolor="#ef4444",
                edgecolor="#dc2626",
                linewidth=2.2,
                alpha=0.28,
                zorder=4,
            )
            badge_color = "#b91c1c"
            badge_bg = "#fef2f2"
        ax.add_patch(poly)

        cx = float(np.mean(pts[:, 0]))
        cy = float(np.mean(pts[:, 1]))
        badge_txt = f"{lbl} {conf:.2f} ({views}v)"
        ax.annotate(
            badge_txt,
            xy=(cx, cy),
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="semibold",
            color=badge_color,
            bbox=dict(
                boxstyle="round,pad=0.25",
                fc=badge_bg,
                ec=badge_color,
                lw=0.9,
                alpha=0.90,
            ),
            zorder=6,
        )

    # 3. Metrics banner
    tp_count = sum(1 for tp in pred_is_tp if tp)
    fp_count = len(pred_is_tp) - tp_count
    fn_count = sum(1 for m in gt_matched if not m)
    map_prec = tp_count / (tp_count + fp_count) if (tp_count + fp_count) > 0 else 0.0
    map_rec = tp_count / (tp_count + fn_count) if (tp_count + fn_count) > 0 else 0.0
    denom_f1 = map_prec + map_rec
    map_f1 = (2.0 * map_prec * map_rec / denom_f1) if denom_f1 > 0 else 0.0

    banner_txt = (
        f"Map Prec: {map_prec:.3f} | Map Rec: {map_rec:.3f} | "
        f"Map F1: {map_f1:.3f}  [TP: {tp_count}, FP: {fp_count}, FN: {fn_count}]"
    )

    # 4. North arrow indicator
    ax.annotate(
        "",
        xy=(0.96, 0.94),
        xytext=(0.96, 0.86),
        arrowprops=dict(
            facecolor="#0f172a",
            edgecolor="#0f172a",
            width=2.5,
            headwidth=8.0,
            headlength=8.0,
        ),
        xycoords="axes fraction",
        zorder=10,
    )
    ax.text(
        0.96,
        0.955,
        "N",
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color="#0f172a",
        transform=ax.transAxes,
        zorder=10,
    )

    # 5. Legend
    legend_elements = [
        patches.Patch(
            facecolor="#10b981",
            edgecolor="#059669",
            alpha=0.35,
            label=f"GT Matched TP ({sum(1 for m in gt_matched if m)})",
        ),
        patches.Patch(
            facecolor="#f59e0b",
            edgecolor="#d97706",
            hatch="//",
            alpha=0.30,
            label=f"GT Missed FN ({fn_count})",
        ),
        patches.Patch(
            facecolor="#06b6d4",
            edgecolor="#0891b2",
            alpha=0.40,
            label=f"Consensus Pred TP ({tp_count})",
        ),
        patches.Patch(
            facecolor="#ef4444",
            edgecolor="#dc2626",
            alpha=0.38,
            label=f"Consensus Pred FP ({fp_count})",
        ),
    ]
    ax.legend(
        handles=legend_elements,
        loc="lower left",
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        fontsize=8.5,
    )

    ax.set_aspect("equal")
    ax.set_xlabel("Map X (meters)", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_ylabel("Map Y (meters)", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_title(f"{title}\n{banner_txt}", fontsize=11, fontweight="bold", color="#0f172a", pad=10)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["left", "bottom"]:
        ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_map_predictions_only(
    pred_footprints: Sequence[Points2D],
    pred_labels: Sequence[str],
    pred_confidences: Sequence[float],
    pred_support_views: Sequence[int],
    out_path: Path,
    ortho_path: Path | None = None,
    title: str = "Map-Space Multi-View Consensus Predictions",
) -> Path:
    """Render 3D Consensus predictions colored by class in map coordinates."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10.0, 9.0), dpi=200)

    backdrop = load_ortho_backdrop(ortho_path)

    all_x: list[float] = []
    all_y: list[float] = []
    for fp in pred_footprints:
        if len(fp) > 0:
            all_x.extend(float(pt[0]) for pt in fp)
            all_y.extend(float(pt[1]) for pt in fp)

    if backdrop is not None:
        rgb, (b_xmin, b_xmax, b_ymin, b_ymax) = backdrop
        ax.imshow(
            rgb, extent=(b_xmin, b_xmax, b_ymin, b_ymax), origin="upper", alpha=0.88, zorder=1
        )
        if all_x:
            fp_xmin, fp_xmax = min(all_x), max(all_x)
            fp_ymin, fp_ymax = min(all_y), max(all_y)
            span_x = max(fp_xmax - fp_xmin, 10.0)
            span_y = max(fp_ymax - fp_ymin, 10.0)
            pad_x = span_x * 0.15
            pad_y = span_y * 0.15
            view_xmin = max(b_xmin, fp_xmin - pad_x)
            view_xmax = min(b_xmax, fp_xmax + pad_x)
            view_ymin = max(b_ymin, fp_ymin - pad_y)
            view_ymax = min(b_ymax, fp_ymax + pad_y)
            if view_xmax <= view_xmin:
                view_xmin, view_xmax = b_xmin, b_xmax
            if view_ymax <= view_ymin:
                view_ymin, view_ymax = b_ymin, b_ymax
            ax.set_xlim(view_xmin, view_xmax)
            ax.set_ylim(view_ymin, view_ymax)
        else:
            ax.set_xlim(b_xmin, b_xmax)
            ax.set_ylim(b_ymin, b_ymax)
    else:
        ax.set_facecolor("#f8fafc")
        ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8", zorder=1)
        if all_x:
            fp_xmin, fp_xmax = min(all_x), max(all_x)
            fp_ymin, fp_ymax = min(all_y), max(all_y)
            span_x = max(fp_xmax - fp_xmin, 10.0)
            span_y = max(fp_ymax - fp_ymin, 10.0)
            pad_x = span_x * 0.15
            pad_y = span_y * 0.15
            ax.set_xlim(fp_xmin - pad_x, fp_xmax + pad_x)
            ax.set_ylim(fp_ymin - pad_y, fp_ymax + pad_y)
        else:
            ax.set_xlim(0.0, 100.0)
            ax.set_ylim(0.0, 100.0)

    palette = [
        "#0284c7",  # Sky blue
        "#10b981",  # Emerald
        "#f59e0b",  # Amber
        "#8b5cf6",  # Purple
        "#ec4899",  # Pink
        "#06b6d4",  # Cyan
        "#f97316",  # Orange
        "#14b8a6",  # Teal
    ]
    unique_labels = sorted(set(pred_labels))
    label_to_color = {lbl: palette[i % len(palette)] for i, lbl in enumerate(unique_labels)}

    for fp, lbl, conf, views in zip(
        pred_footprints, pred_labels, pred_confidences, pred_support_views, strict=False
    ):
        pts = as_points2d(fp)
        if len(pts) < 3:
            pts = compute_convex_hull_2d(pts, buffer_radius=0.5)
        if len(pts) < 3:
            continue
        c = label_to_color.get(lbl, "#0284c7")
        poly = patches.Polygon(
            pts,
            closed=True,
            facecolor=c,
            edgecolor=c,
            linewidth=2.0,
            alpha=0.35,
            zorder=4,
        )
        ax.add_patch(poly)

        cx = float(np.mean(pts[:, 0]))
        cy = float(np.mean(pts[:, 1]))
        badge_txt = f"{lbl} {conf:.2f} ({views}v)"
        ax.annotate(
            badge_txt,
            xy=(cx, cy),
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="semibold",
            color="#0f172a",
            bbox=dict(
                boxstyle="round,pad=0.25",
                fc="#ffffff",
                ec=c,
                lw=1.0,
                alpha=0.90,
            ),
            zorder=6,
        )

    # North arrow indicator
    ax.annotate(
        "",
        xy=(0.96, 0.94),
        xytext=(0.96, 0.86),
        arrowprops=dict(
            facecolor="#0f172a",
            edgecolor="#0f172a",
            width=2.5,
            headwidth=8.0,
            headlength=8.0,
        ),
        xycoords="axes fraction",
        zorder=10,
    )
    ax.text(
        0.96,
        0.955,
        "N",
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color="#0f172a",
        transform=ax.transAxes,
        zorder=10,
    )

    legend_elements = [
        patches.Patch(
            facecolor=label_to_color.get(lbl, "#0284c7"),
            edgecolor=label_to_color.get(lbl, "#0284c7"),
            alpha=0.40,
            label=f"{lbl} (n={sum(1 for pl in pred_labels if pl == lbl)})",
        )
        for lbl in unique_labels
    ]
    if legend_elements:
        ax.legend(
            handles=legend_elements,
            loc="lower left",
            frameon=True,
            facecolor="#ffffff",
            edgecolor="#cbd5e1",
            fontsize=8.5,
        )

    subtitle = (
        f"Total 3D Consensus Predictions: {len(pred_footprints)} | Classes: {len(unique_labels)}"
    )
    ax.set_aspect("equal")
    ax.set_xlabel("Map X (meters)", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_ylabel("Map Y (meters)", fontsize=10, fontweight="medium", color="#1e293b")
    ax.set_title(f"{title}\n{subtitle}", fontsize=11, fontweight="bold", color="#0f172a", pad=10)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["left", "bottom"]:
        ax.spines[spine].set_color("#64748b")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out_path
