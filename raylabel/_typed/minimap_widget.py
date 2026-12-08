# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
"""Typed interactive orthophoto mini-map and overlapping view selector dock widget."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
import shapely  # type: ignore[import-untyped]
from shapely.geometry import Polygon as ShapelyPolygon  # type: ignore[import-untyped]

from raylabel._typed.labelme_gui import HAS_QT
from raylabel._typed.raster import load_ortho_backdrop
from raylabel.types import BoolMask, Points2D, Points3D, as_points2d, as_points3d

if TYPE_CHECKING:
    from raylabel._typed.odm import ProjectFrame
    from raylabel.annotation.raycaster import RaycastingEngine
    from raylabel.camera import View

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ViewFootprintInfo:
    """Ground footprint geometry and bounds for a single camera view."""

    image_name: str
    centroid_utm: tuple[float, float]
    polygon_utm: list[tuple[float, float]]
    bounds_utm: tuple[float, float, float, float]  # (xmin, ymin, xmax, ymax)


def _point_to_segment_dist(
    px: float,
    py: float,
    ax: float,
    ay: float,
    bx: float,
    by: float,
) -> float:
    """Euclidean distance from point (px, py) to segment [(ax, ay), (bx, by)]."""
    dx = bx - ax
    dy = by - ay
    denom = dx * dx + dy * dy
    if denom <= 1e-12:
        return float(np.hypot(px - ax, py - ay))
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return float(np.hypot(px - proj_x, py - proj_y))


def _extract_polygon_parts(geom: Any) -> list[ShapelyPolygon]:
    """Flatten any Shapely geometry into valid polygonal parts."""
    if geom is None or geom.is_empty:
        return []
    gtype: str = str(geom.geom_type)
    if gtype == "Polygon":
        return [geom]
    if gtype in ("MultiPolygon", "GeometryCollection"):
        parts: list[ShapelyPolygon] = []
        for sub in geom.geoms:
            parts.extend(_extract_polygon_parts(sub))
        return parts
    return []


def _compute_view_footprint_utm(
    engine: RaycastingEngine,
    name: str,
    view: View,
) -> tuple[ViewFootprintInfo, ShapelyPolygon | None]:
    """Raycast 16 perimeter samples plus optical center to compute a valid UTM view footprint."""
    w, h = float(view.width), float(view.height)
    x0, x1 = 0.5, max(0.5, w - 0.5)
    y0, y1 = 0.5, max(0.5, h - 0.5)
    ts = np.arange(4, dtype=np.float64) / 4.0

    top = np.column_stack([x0 + ts * (x1 - x0), np.full(4, y0, dtype=np.float64)])
    right = np.column_stack([np.full(4, x1, dtype=np.float64), y0 + ts * (y1 - y0)])
    bottom = np.column_stack([x1 - ts * (x1 - x0), np.full(4, y1, dtype=np.float64)])
    left = np.column_stack([np.full(4, x0, dtype=np.float64), y1 - ts * (y1 - y0)])
    center = np.array([[w * 0.5, h * 0.5]], dtype=np.float64)
    sample_px: Points2D = as_points2d(np.vstack([top, right, bottom, left, center]))

    pts_3d, hit = engine.raycast_pixels(view, sample_px)
    hit_mask = np.asarray(hit, dtype=np.bool_)
    b_hits = hit_mask[:-1]
    c_hit = bool(hit_mask[-1])

    if int(np.count_nonzero(b_hits)) >= 3:
        utm_pts = engine.project_frame.to_utm_xyz(pts_3d[:-1][b_hits])
        polygon_utm: list[tuple[float, float]] = [(float(p[0]), float(p[1])) for p in utm_pts]
        if c_hit:
            c_utm = engine.project_frame.to_utm_vec3(
                (float(pts_3d[-1, 0]), float(pts_3d[-1, 1]), float(pts_3d[-1, 2]))
            )
            cx, cy = float(c_utm[0]), float(c_utm[1])
        else:
            cx = float(np.median(utm_pts[:, 0]))
            cy = float(np.median(utm_pts[:, 1]))
        bounds = (
            float(np.min(utm_pts[:, 0])),
            float(np.min(utm_pts[:, 1])),
            float(np.max(utm_pts[:, 0])),
            float(np.max(utm_pts[:, 1])),
        )
    else:
        if c_hit:
            c_utm = engine.project_frame.to_utm_vec3(
                (float(pts_3d[-1, 0]), float(pts_3d[-1, 1]), float(pts_3d[-1, 2]))
            )
        else:
            c_utm = engine.project_frame.to_utm_vec3(
                (float(view.center[0]), float(view.center[1]), float(view.center[2]))
            )
        cx, cy = float(c_utm[0]), float(c_utm[1])
        d = 15.0
        polygon_utm = [
            (cx - d, cy - d),
            (cx + d, cy - d),
            (cx + d, cy + d),
            (cx - d, cy + d),
        ]
        bounds = (cx - d, cy - d, cx + d, cy + d)

    poly_geom: ShapelyPolygon | None = None
    try:
        raw_poly = ShapelyPolygon(polygon_utm)
        if not raw_poly.is_valid:
            repaired = shapely.make_valid(raw_poly)
            parts = _extract_polygon_parts(repaired)
            poly_geom = max(parts, key=lambda p: float(p.area)) if parts else raw_poly.buffer(0)
            if not poly_geom.is_empty and float(poly_geom.area) > 0.0:
                coords = list(poly_geom.exterior.coords)[:-1]
                if len(coords) >= 3:
                    polygon_utm = [(float(x), float(y)) for x, y in coords]
                    b = poly_geom.bounds
                    bounds = (float(b[0]), float(b[1]), float(b[2]), float(b[3]))
        else:
            poly_geom = raw_poly
    except Exception as exc:
        logger.warning("Failed to construct/repair footprint polygon for view '%s': %s", name, exc)
        poly_geom = None

    info = ViewFootprintInfo(
        image_name=name,
        centroid_utm=(cx, cy),
        polygon_utm=polygon_utm,
        bounds_utm=bounds,
    )
    return info, poly_geom


def _split_feature_raycast_utm(
    pts_3d: Points3D,
    hit_mask: BoolMask,
    project_frame: ProjectFrame,
) -> tuple[Points3D | None, Points3D | None, tuple[float, float] | None]:
    """Separate boundary-only UTM vertices from the centroid UTM marker."""
    mask = np.asarray(hit_mask, dtype=np.bool_)
    if len(mask) == 0 or not bool(mask.any()):
        return None, None, None

    feature_3d = as_points3d(pts_3d[mask])
    b_hits = mask[:-1]
    c_hit = bool(mask[-1])

    if bool(b_hits.any()):
        boundary_utm: Points3D | None = project_frame.to_utm_xyz(pts_3d[:-1][b_hits])
    else:
        boundary_utm = None

    if c_hit:
        c_utm = project_frame.to_utm_vec3(
            (float(pts_3d[-1, 0]), float(pts_3d[-1, 1]), float(pts_3d[-1, 2]))
        )
        centroid_utm: tuple[float, float] | None = (float(c_utm[0]), float(c_utm[1]))
    elif boundary_utm is not None and len(boundary_utm) >= 1:
        centroid_utm = (
            float(np.mean(boundary_utm[:, 0])),
            float(np.mean(boundary_utm[:, 1])),
        )
    else:
        centroid_utm = None

    return feature_3d, boundary_utm, centroid_utm


if HAS_QT:
    from PySide6 import QtGui  # type: ignore[import-untyped,import-not-found]
    from PySide6.QtCore import QPointF, QRectF, Qt, Signal  # type: ignore[import-untyped,import-not-found]
    from PySide6.QtGui import (  # type: ignore[import-untyped,import-not-found]
        QBrush,
        QColor,
        QFont,
        QImage,
        QPainter,
        QPen,
        QPixmap,
        QPolygonF,
    )
    from PySide6.QtWidgets import QComboBox, QWidget  # type: ignore[import-untyped,import-not-found]

    class OrthophotoMiniMapWidget(QWidget):  # type: ignore[misc]
        """Interactive dock widget displaying zoomed orthophoto and overlapping camera views."""

        image_selected = Signal(str)

        FILTER_MODES: ClassVar[list[str]] = [
            "All Views",
            "Has Propagated Labels",
            "Has Any Labels",
            "Has No Labels",
            "Overlap With Selected Feature",
        ]

        def __init__(
            self,
            engine: RaycastingEngine,
            ortho_path: Path | None = None,
            images_dir: Path | None = None,
            annotations_dir: Path | None = None,
            parent: QWidget | None = None,
        ) -> None:
            super().__init__(parent)
            self.engine = engine
            self.ortho_path = ortho_path
            self.images_dir = images_dir
            self.annotations_dir = annotations_dir
            self.active_image: str | None = None
            self.zoom_factor: float = 1.0
            self.pan_offset_utm: tuple[float, float] = (0.0, 0.0)
            self.cycle_layer_index: int = 0  # 0 = none selected, 1..N = overlapping layer index

            self._view_footprints: dict[str, ViewFootprintInfo] = {}
            self._shapely_polygons: dict[str, ShapelyPolygon] = {}
            self._sidecar_cache: dict[str, tuple[int, Any]] = {}
            self._all_overlapping_views: list[tuple[str, float]] = []
            self._overlapping_views: list[tuple[str, float]] = []  # filtered (name, overlap_pct)
            self._filter_mode: str = "All Views"
            self._selected_feature_points: np.ndarray | None = None
            self._selected_feature_link_id: str | None = None
            self._selected_feature_label: str | None = None
            self._selected_feature_3d: np.ndarray | None = None
            self._selected_feature_utm: np.ndarray | None = None
            self._selected_feature_centroid_utm: tuple[float, float] | None = None
            self._selected_feature_source_view: str | None = None

            self._ortho_pixmap: QPixmap | None = None
            self._ortho_extent: tuple[float, float, float, float] | None = None

            self._is_dragging: bool = False
            self._drag_start: QPointF = QPointF(0.0, 0.0)
            self._press_pos: QPointF | None = None
            self._drag_distance: float = 0.0
            self._banner_rect: QRectF | None = None

            self.setMinimumSize(280, 240)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.setMouseTracking(True)

            self.filter_combo = QComboBox(self)
            self.filter_combo.addItems(self.FILTER_MODES)
            self.filter_combo.setToolTip("Filter overlapping camera views shown on the mini-map")
            self.filter_combo.currentIndexChanged.connect(self._on_filter_changed)

            self._init_orthophoto()
            self._init_footprints()

        def resizeEvent(self, event: Any) -> None:  # noqa: N802
            super().resizeEvent(event)
            if hasattr(self, "filter_combo"):
                combo_w = min(260, max(self.width() - 16, 120))
                self.filter_combo.setGeometry(8, 8, combo_w, 26)

        def _init_orthophoto(self) -> None:
            """Load orthophoto backdrop into QPixmap if available."""
            if self.ortho_path is None or not self.ortho_path.exists():
                return
            try:
                backdrop = load_ortho_backdrop(self.ortho_path)
                if backdrop is not None:
                    rgb, extent = backdrop
                    h, w, c = rgb.shape
                    bytes_per_line = c * w
                    # Ensure contiguous buffer
                    contig_rgb = np.ascontiguousarray(rgb)
                    qimg = QImage(
                        contig_rgb.data,
                        w,
                        h,
                        bytes_per_line,
                        QImage.Format.Format_RGB888,
                    )
                    self._ortho_pixmap = QPixmap.fromImage(qimg)
                    self._ortho_extent = extent
                    logger.info("Loaded orthophoto mini-map backdrop with extent %s", extent)
            except Exception:
                logger.warning("Failed to load orthophoto backdrop for mini-map", exc_info=True)

        def _init_footprints(self) -> None:
            """Precompute 3D raycast ground footprints in UTM coordinates for all views."""
            for name, view in self.engine.views.items():
                info, poly_geom = _compute_view_footprint_utm(self.engine, name, view)
                self._view_footprints[name] = info
                if poly_geom is not None:
                    self._shapely_polygons[name] = poly_geom

        def set_active_image(self, image_name: str) -> None:
            """Update the active image, re-center mini-map, and compute overlapping views."""
            resolved = None
            for k in self._view_footprints:
                if k == image_name or Path(k).name == Path(image_name).name:
                    resolved = k
                    break
            if resolved is None:
                return

            self.active_image = resolved
            self.cycle_layer_index = 0
            self.pan_offset_utm = (0.0, 0.0)

            # Recompute all overlapping views
            self._all_overlapping_views.clear()
            act_geom = self._shapely_polygons.get(resolved)
            act_area = float(act_geom.area) if act_geom is not None else 0.0

            if act_geom is not None and act_area > 0:
                for other_name, other_geom in self._shapely_polygons.items():
                    if other_name == resolved:
                        continue
                    try:
                        if act_geom.intersects(other_geom):
                            inter_area = float(act_geom.intersection(other_geom).area)
                            pct = (inter_area / act_area) * 100.0
                            if pct >= 0.1:
                                self._all_overlapping_views.append((other_name, pct))
                    except Exception:
                        pass
                # Sort overlapping descending by overlap percentage
                self._all_overlapping_views.sort(key=lambda x: x[1], reverse=True)

            self._apply_filter()
            self.update()

        def _on_filter_changed(self, index: int) -> None:
            if 0 <= index < len(self.FILTER_MODES):
                self._filter_mode = self.FILTER_MODES[index]
                self._apply_filter()
                self.update()

        @property
        def filter_mode(self) -> str:
            return self._filter_mode

        def set_filter_mode(self, mode: str) -> None:
            """Programmatically change active view filter."""
            self._filter_mode = mode
            if hasattr(self, "filter_combo"):
                for idx in range(self.filter_combo.count()):
                    if self.filter_combo.itemText(idx) == mode:
                        self.filter_combo.setCurrentIndex(idx)
                        break
            self._apply_filter()
            self.update()

        def _get_sidecar(self, name: str) -> Any:
            if self.images_dir is None:
                return None
            try:
                from raylabel.annotation.sidecar import load_sidecar, resolve_sidecar_path

                p = resolve_sidecar_path(name, self.images_dir, self.annotations_dir)
                if p.is_file():
                    mtime_ns = p.stat().st_mtime_ns
                    cached = self._sidecar_cache.get(name)
                    if cached is not None and cached[0] == mtime_ns:
                        return cached[1]
                    sc = load_sidecar(p)
                    self._sidecar_cache[name] = (mtime_ns, sc)
                    return sc
            except Exception:
                pass
            return None

        def _view_has_propagated_labels(self, name: str) -> bool:
            sc = self._get_sidecar(name)
            if sc is None:
                return False
            for p in getattr(sc, "polygons", []):
                if getattr(p, "propagated", False) and not getattr(p, "accepted", False):
                    return True
            return False

        def _view_has_any_labels(self, name: str) -> bool:
            sc = self._get_sidecar(name)
            if sc is None:
                return False
            return bool(
                len(getattr(sc, "polygons", [])) > 0 or len(getattr(sc, "other_shapes", [])) > 0
            )

        def _compute_feature_overlapping_views(self) -> set[str]:
            matching: set[str] = set()
            # 1. Match views that already contain this shape's link_id
            if self._selected_feature_link_id:
                for name, _ in self._all_overlapping_views:
                    sc = self._get_sidecar(name)
                    if sc is not None:
                        for p in getattr(sc, "polygons", []):
                            if getattr(p, "link_id", None) == self._selected_feature_link_id:
                                matching.add(name)
                                break

            # 2. Match views that physically cover this feature via 3D raycasting
            if self._selected_feature_3d is not None and len(self._selected_feature_3d) >= 1:
                for name, _ in self._all_overlapping_views:
                    target_v = self.engine.views.get(name)
                    if target_v is None:
                        from raylabel.annotation.sidecar import resolve_view_key

                        vk = resolve_view_key(self.engine.views, Path(name))
                        if vk is not None:
                            target_v = self.engine.views.get(vk)

                    if target_v is not None:
                        try:
                            _, vis, _ = self.engine.project_and_test_visibility(
                                target_v, self._selected_feature_3d
                            )
                            if int(np.count_nonzero(vis)) >= 1:
                                matching.add(name)
                        except Exception:
                            pass
            return matching

        def _apply_filter(self) -> None:
            if self._filter_mode == "All Views":
                self._overlapping_views = list(self._all_overlapping_views)
            elif self._filter_mode == "Has Propagated Labels":
                filtered: list[tuple[str, float]] = []
                for name, pct in self._all_overlapping_views:
                    if self._view_has_propagated_labels(name):
                        filtered.append((name, pct))
                self._overlapping_views = filtered
            elif self._filter_mode == "Has Any Labels":
                filtered = []
                for name, pct in self._all_overlapping_views:
                    if self._view_has_any_labels(name):
                        filtered.append((name, pct))
                self._overlapping_views = filtered
            elif self._filter_mode == "Has No Labels":
                filtered = []
                for name, pct in self._all_overlapping_views:
                    if not self._view_has_any_labels(name):
                        filtered.append((name, pct))
                self._overlapping_views = filtered
            elif self._filter_mode == "Overlap With Selected Feature":
                filtered = []
                matching_names = self._compute_feature_overlapping_views()
                for name, pct in self._all_overlapping_views:
                    if name in matching_names:
                        filtered.append((name, pct))
                self._overlapping_views = filtered

            if self.cycle_layer_index > len(self._overlapping_views):
                self.cycle_layer_index = 0

        @property
        def selected_feature_link_id(self) -> str | None:
            """link_id of the currently selected feature."""
            return self._selected_feature_link_id

        @property
        def selected_feature_3d(self) -> np.ndarray | None:
            """ODM local frame 3D points of currently selected feature."""
            return self._selected_feature_3d

        @property
        def selected_feature_utm(self) -> np.ndarray | None:
            """UTM boundary coordinates of currently selected feature."""
            return self._selected_feature_utm

        @property
        def selected_feature_centroid_utm(self) -> tuple[float, float] | None:
            """UTM centroid coordinates of currently selected feature."""
            return self._selected_feature_centroid_utm

        def update_selected_feature(
            self,
            points: Any = None,
            link_id: str | None = None,
            label: str | None = None,
            source_view: str | None = None,
        ) -> None:
            """Update selected shape geometry for feature overlap filtering."""
            if points is not None or link_id is not None:
                self._selected_feature_link_id = link_id
                self._selected_feature_label = label

                if points is not None:
                    pts = np.asarray(points, dtype=np.float64)
                    self._selected_feature_points = pts
                    src_name = source_view or self.active_image
                    act_v = None
                    if src_name is not None:
                        if src_name in self.engine.views:
                            act_v = self.engine.views[src_name]
                        else:
                            from raylabel.annotation.sidecar import resolve_view_key

                            vk = resolve_view_key(self.engine.views, Path(src_name))
                            if vk is not None:
                                act_v = self.engine.views.get(vk)

                    if act_v is not None and len(pts) >= 2:
                        if len(pts) == 2:
                            x0, y0 = float(pts[0][0]), float(pts[0][1])
                            x1, y1 = float(pts[1][0]), float(pts[1][1])
                            min_x, max_x = min(x0, x1), max(x0, x1)
                            min_y, max_y = min(y0, y1), max(y0, y1)
                            boundary_pts = np.array(
                                [
                                    [min_x, min_y],
                                    [0.5 * (min_x + max_x), min_y],
                                    [max_x, min_y],
                                    [max_x, 0.5 * (min_y + max_y)],
                                    [max_x, max_y],
                                    [0.5 * (min_x + max_x), max_y],
                                    [min_x, max_y],
                                    [min_x, 0.5 * (min_y + max_y)],
                                ],
                                dtype=np.float64,
                            )
                        else:
                            boundary_pts = pts

                        centroid_pt = np.mean(boundary_pts, axis=0, keepdims=True)
                        all_sample_pts = as_points2d(np.vstack([boundary_pts, centroid_pt]))

                        try:
                            pts_3d, hit = self.engine.raycast_pixels(act_v, all_sample_pts)
                            hit_mask = np.asarray(hit, dtype=np.bool_)
                            feature_3d, boundary_utm, centroid_utm = _split_feature_raycast_utm(
                                pts_3d, hit_mask, self.engine.project_frame
                            )
                            if feature_3d is not None:
                                self._selected_feature_3d = feature_3d
                                self._selected_feature_utm = boundary_utm
                                self._selected_feature_centroid_utm = centroid_utm
                                self._selected_feature_source_view = src_name
                            else:
                                self._selected_feature_3d = None
                                self._selected_feature_utm = None
                                self._selected_feature_centroid_utm = None
                        except Exception as exc:
                            logger.debug("Failed to raycast selected feature: %s", exc)
                            self._selected_feature_3d = None
                            self._selected_feature_utm = None
                            self._selected_feature_centroid_utm = None
                    else:
                        self._selected_feature_3d = None
                        self._selected_feature_utm = None
                        self._selected_feature_centroid_utm = None
                else:
                    self._selected_feature_points = None
                    self._selected_feature_3d = None
                    self._selected_feature_utm = None
                    self._selected_feature_centroid_utm = None
                    self._selected_feature_source_view = None
            else:
                self._selected_feature_points = None
                self._selected_feature_link_id = None
                self._selected_feature_label = None
                self._selected_feature_3d = None
                self._selected_feature_utm = None
                self._selected_feature_centroid_utm = None
                self._selected_feature_source_view = None

            if self._filter_mode == "Overlap With Selected Feature":
                self._apply_filter()
            self.update()

        def refresh_filter(self) -> None:
            """Recompute filtered overlapping views when sidecar states change."""
            self._sidecar_cache.clear()
            self._apply_filter()
            self.update()

        def _viewport_center_and_spans(self) -> tuple[float, float, float, float, int, int]:
            """Return base UTM center (cx, cy), viewport spans (span_w, span_h), and widget dims."""
            if self.active_image is not None and self.active_image in self._view_footprints:
                fp = self._view_footprints[self.active_image]
                cx, cy = fp.centroid_utm
                bx0, by0, bx1, by1 = fp.bounds_utm
                half_w = max((bx1 - bx0) * 0.85, 20.0)
                half_h = max((by1 - by0) * 0.85, 20.0)
            elif self._ortho_extent is not None:
                ox0, ox1, oy0, oy1 = self._ortho_extent
                cx = 0.5 * (ox0 + ox1)
                cy = 0.5 * (oy0 + oy1)
                half_w = 0.5 * (ox1 - ox0)
                half_h = 0.5 * (oy1 - oy0)
            else:
                cx, cy = 0.0, 0.0
                half_w, half_h = 50.0, 50.0

            span_w = (half_w * 2.0) / max(self.zoom_factor, 0.05)
            span_h = (half_h * 2.0) / max(self.zoom_factor, 0.05)

            widget_w = max(self.width(), 10)
            widget_h = max(self.height(), 10)
            widget_aspect = float(widget_w) / float(widget_h)
            span_aspect = span_w / max(span_h, 1e-6)

            if span_aspect > widget_aspect:
                span_h = span_w / widget_aspect
            else:
                span_w = span_h * widget_aspect

            return cx, cy, span_w, span_h, widget_w, widget_h

        def _get_viewport_bounds(self) -> tuple[float, float, float, float]:
            """Compute current visible UTM bounding box (xmin, ymin, xmax, ymax) factoring pan and zoom."""
            cx, cy, span_w, span_h, _, _ = self._viewport_center_and_spans()
            utm_cx = cx + self.pan_offset_utm[0]
            utm_cy = cy + self.pan_offset_utm[1]
            return (
                utm_cx - 0.5 * span_w,
                utm_cy - 0.5 * span_h,
                utm_cx + 0.5 * span_w,
                utm_cy + 0.5 * span_h,
            )

        def _utm_to_pixel(
            self, x: float, y: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            """Convert UTM (x, y) to widget pixel coordinates (px, py)."""
            v_xmin, v_ymin, v_xmax, v_ymax = v_bounds
            w = float(self.width())
            h = float(self.height())
            px = ((x - v_xmin) / max(v_xmax - v_xmin, 1e-6)) * w
            py = ((v_ymax - y) / max(v_ymax - v_ymin, 1e-6)) * h
            return (px, py)

        def _pixel_to_utm(
            self, px: float, py: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            """Convert widget pixel coordinates (px, py) to UTM (x, y)."""
            v_xmin, v_ymin, v_xmax, v_ymax = v_bounds
            w = float(self.width())
            h = float(self.height())
            x = v_xmin + (px / max(w, 1.0)) * (v_xmax - v_xmin)
            y = v_ymax - (py / max(h, 1.0)) * (v_ymax - v_ymin)
            return (x, y)

        @property
        def view_footprints(self) -> dict[str, ViewFootprintInfo]:
            """Mapping of image name to ViewFootprintInfo."""
            return self._view_footprints

        @property
        def overlapping_views(self) -> list[tuple[str, float]]:
            """List of (image_name, overlap_pct) for current active view."""
            return self._overlapping_views

        def get_viewport_bounds(self) -> tuple[float, float, float, float]:
            """Compute current visible UTM bounding box (xmin, ymin, xmax, ymax)."""
            return self._get_viewport_bounds()

        def utm_to_pixel(
            self, x: float, y: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            """Convert UTM (x, y) to widget pixel coordinates (px, py)."""
            return self._utm_to_pixel(x, y, v_bounds)

        def pixel_to_utm(
            self, px: float, py: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            """Convert widget pixel coordinates (px, py) to UTM (x, y)."""
            return self._pixel_to_utm(px, py, v_bounds)

        def paintEvent(self, event: Any) -> None:  # noqa: N802
            """Render orthophoto backdrop, active camera footprint, overlapping views, and overlay HUD."""
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

            w = self.width()
            h = self.height()
            v_bounds = self._get_viewport_bounds()

            # 1. Background Fill
            painter.fillRect(0, 0, w, h, QColor(15, 23, 42))  # slate-900

            # 2. Draw Orthophoto Pixmap
            if self._ortho_pixmap is not None and self._ortho_extent is not None:
                ox0, ox1, oy0, oy1 = self._ortho_extent
                px_left, py_top = self._utm_to_pixel(ox0, oy1, v_bounds)
                px_right, py_bottom = self._utm_to_pixel(ox1, oy0, v_bounds)
                target_rect = QRectF(px_left, py_top, px_right - px_left, py_bottom - py_top)
                painter.drawPixmap(
                    target_rect, self._ortho_pixmap, QRectF(self._ortho_pixmap.rect())
                )
            else:
                # Draw subtle grid lines
                painter.setPen(QPen(QColor(51, 65, 85, 120), 1, Qt.PenStyle.DashLine))
                for step_x in np.linspace(0, w, 6):
                    painter.drawLine(int(step_x), 0, int(step_x), h)
                for step_y in np.linspace(0, h, 6):
                    painter.drawLine(0, int(step_y), w, int(step_y))

            # 3. Draw Overlapping Views (unselected: subtle blue; highlighted: bright amber)
            highlighted_name = None
            if self.cycle_layer_index > 0 and self.cycle_layer_index <= len(
                self._overlapping_views
            ):
                highlighted_name = self._overlapping_views[self.cycle_layer_index - 1][0]

            for other_name, _ in reversed(self._overlapping_views):
                if other_name == highlighted_name:
                    continue  # Draw highlighted on top
                fp = self._view_footprints.get(other_name)
                if fp is None or len(fp.polygon_utm) < 3:
                    continue

                poly_pts = [
                    QPointF(*self._utm_to_pixel(pt[0], pt[1], v_bounds)) for pt in fp.polygon_utm
                ]
                qpoly = QPolygonF(poly_pts)

                painter.setPen(QPen(QColor(59, 130, 246, 180), 1.2, Qt.PenStyle.DashLine))
                painter.setBrush(QBrush(QColor(59, 130, 246, 15)))
                painter.drawPolygon(qpoly)

                # Center dot
                cx_px, cy_px = self._utm_to_pixel(fp.centroid_utm[0], fp.centroid_utm[1], v_bounds)
                painter.setPen(QPen(QColor(255, 255, 255, 200), 1))
                painter.setBrush(QBrush(QColor(59, 130, 246, 220)))
                painter.drawEllipse(QPointF(cx_px, cy_px), 3.5, 3.5)

            # Draw Highlighted Overlapping Layer
            if highlighted_name is not None:
                h_fp = self._view_footprints.get(highlighted_name)
                if h_fp is not None and len(h_fp.polygon_utm) >= 3:
                    h_pts = [
                        QPointF(*self._utm_to_pixel(pt[0], pt[1], v_bounds))
                        for pt in h_fp.polygon_utm
                    ]
                    painter.setPen(QPen(QColor(245, 158, 11, 240), 2.5, Qt.PenStyle.SolidLine))
                    painter.setBrush(QBrush(QColor(245, 158, 11, 40)))
                    painter.drawPolygon(QPolygonF(h_pts))

                    hcx_px, hcy_px = self._utm_to_pixel(
                        h_fp.centroid_utm[0], h_fp.centroid_utm[1], v_bounds
                    )
                    painter.setPen(QPen(QColor(255, 255, 255), 1.5))
                    painter.setBrush(QBrush(QColor(245, 158, 11)))
                    painter.drawEllipse(QPointF(hcx_px, hcy_px), 6.0, 6.0)

            # 4. Draw Active View Footprint (bold green)
            if self.active_image is not None and self.active_image in self._view_footprints:
                act_fp = self._view_footprints[self.active_image]
                if len(act_fp.polygon_utm) >= 3:
                    act_pts = [
                        QPointF(*self._utm_to_pixel(pt[0], pt[1], v_bounds))
                        for pt in act_fp.polygon_utm
                    ]
                    painter.setPen(QPen(QColor(16, 185, 129, 250), 2.8, Qt.PenStyle.SolidLine))
                    painter.setBrush(QBrush(QColor(16, 185, 129, 35)))
                    painter.drawPolygon(QPolygonF(act_pts))

                    acx_px, acy_px = self._utm_to_pixel(
                        act_fp.centroid_utm[0], act_fp.centroid_utm[1], v_bounds
                    )
                    painter.setPen(QPen(QColor(255, 255, 255), 1.5))
                    painter.setBrush(QBrush(QColor(16, 185, 129)))
                    painter.drawEllipse(QPointF(acx_px, acy_px), 6.5, 6.5)

            # 4b. Draw Selected Feature Ground Footprint & Target Marker
            if (
                self._selected_feature_utm is not None and len(self._selected_feature_utm) >= 1
            ) or self._selected_feature_centroid_utm is not None:
                feat_pts_utm = self._selected_feature_utm
                if self._selected_feature_centroid_utm is not None:
                    fcx, fcy = self._selected_feature_centroid_utm
                elif feat_pts_utm is not None and len(feat_pts_utm) >= 1:
                    fcx = float(np.mean(feat_pts_utm[:, 0]))
                    fcy = float(np.mean(feat_pts_utm[:, 1]))
                else:
                    fcx, fcy = 0.0, 0.0
                fpx, fpy = self._utm_to_pixel(fcx, fcy, v_bounds)

                # If 3 or more boundary points, draw ground polygon outline
                if feat_pts_utm is not None and len(feat_pts_utm) >= 3:
                    f_poly_pts = [
                        QPointF(*self._utm_to_pixel(float(p[0]), float(p[1]), v_bounds))
                        for p in feat_pts_utm
                    ]
                    painter.setPen(QPen(QColor(236, 72, 153, 230), 2.0, Qt.PenStyle.SolidLine))
                    painter.setBrush(QBrush(QColor(236, 72, 153, 50)))
                    painter.drawPolygon(QPolygonF(f_poly_pts))

                # Glowing target marker
                painter.setPen(QPen(QColor(236, 72, 153, 240), 2.0))
                painter.setBrush(QBrush(QColor(236, 72, 153, 100)))
                painter.drawEllipse(QPointF(fpx, fpy), 7.0, 7.0)

                painter.setPen(QPen(QColor(255, 255, 255), 1.5))
                painter.setBrush(QBrush(QColor(236, 72, 153)))
                painter.drawEllipse(QPointF(fpx, fpy), 3.0, 3.0)

                # Floating badge with label
                lbl_text = self._selected_feature_label or "Selected Feature"
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QColor(255, 255, 255))
                painter.setBrush(QBrush(QColor(15, 23, 42, 200)))
                badge_w = max(len(lbl_text) * 6.5 + 8.0, 40.0)
                badge_rect = QRectF(fpx + 9.0, fpy - 8.0, badge_w, 15.0)
                painter.drawRoundedRect(badge_rect, 3.0, 3.0)
                painter.drawText(
                    badge_rect,
                    Qt.AlignmentFlag.AlignCenter,
                    lbl_text,
                )

            # 5. Top Overlay HUD Banner
            banner_h = 46.0
            banner_rect = QRectF(8.0, 38.0, float(w - 16), banner_h)
            self._banner_rect = banner_rect

            painter.setPen(QPen(QColor(100, 116, 139, 160), 1))
            painter.setBrush(QBrush(QColor(15, 23, 42, 220)))
            painter.drawRoundedRect(banner_rect, 6.0, 6.0)

            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            if highlighted_name is not None:
                pct = self._overlapping_views[self.cycle_layer_index - 1][1]
                painter.setPen(QColor(245, 158, 11))  # amber
                prefix = f"[{self._filter_mode}] " if self._filter_mode != "All Views" else ""
                line1 = f"{prefix}Layer [{self.cycle_layer_index}/{len(self._overlapping_views)}]: {Path(highlighted_name).name} ({pct:.1f}% overlap)"
                painter.drawText(
                    QRectF(16.0, 42.0, float(w - 32), 18.0),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    line1,
                )
                painter.setFont(QFont("Segoe UI", 8))
                painter.setPen(QColor(203, 213, 225))  # slate-300
                line2 = "Click banner, press Enter, or click dot to switch to this image"
                painter.drawText(
                    QRectF(16.0, 62.0, float(w - 32), 16.0),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    line2,
                )
            else:
                act_label = Path(self.active_image).name if self.active_image else "No active image"
                painter.setPen(QColor(16, 185, 129))  # green
                feat_suffix = (
                    f" | Feature: {self._selected_feature_label}"
                    if self._selected_feature_label
                    else ""
                )
                line1 = f"Active: {act_label}{feat_suffix}"
                painter.drawText(
                    QRectF(16.0, 42.0, float(w - 32), 18.0),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    line1,
                )
                painter.setFont(QFont("Segoe UI", 8))
                painter.setPen(QColor(148, 163, 184))  # slate-400
                n_over = len(self._overlapping_views)
                if self._filter_mode == "Overlap With Selected Feature":
                    if self._selected_feature_3d is None:
                        line2 = "Feature filter: select a shape on canvas to filter views"
                    elif n_over == 0:
                        line2 = "Feature filter: 0 other views observe this feature"
                    else:
                        line2 = f"Feature filter: {n_over} views observe selected feature | Scroll: cycle"
                elif self._filter_mode != "All Views":
                    line2 = f"Filter: {self._filter_mode} ({n_over} views) | Scroll: cycle"
                else:
                    line2 = f"{n_over} overlapping views | Scroll: cycle layers | Ctrl+Scroll: zoom"
                painter.drawText(
                    QRectF(16.0, 62.0, float(w - 32), 16.0),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    line2,
                )

        def wheelEvent(self, event: QtGui.QWheelEvent) -> None:  # noqa: N802
            """Handle mouse wheel: Ctrl+Wheel cursor-anchored zoom, plain Wheel cycles layers."""
            modifiers = event.modifiers()
            delta = event.angleDelta().y()

            if modifiers & Qt.KeyboardModifier.ControlModifier:
                pos = event.position() if hasattr(event, "position") else event.pos()
                v_before = self._get_viewport_bounds()
                cursor_x_utm, cursor_y_utm = self._pixel_to_utm(pos.x(), pos.y(), v_before)

                if delta > 0:
                    self.zoom_factor = min(self.zoom_factor * 1.20, 30.0)
                elif delta < 0:
                    self.zoom_factor = max(self.zoom_factor / 1.20, 0.10)

                v_after = self._get_viewport_bounds()
                after_x_utm, after_y_utm = self._pixel_to_utm(pos.x(), pos.y(), v_after)
                self.pan_offset_utm = (
                    self.pan_offset_utm[0] + (cursor_x_utm - after_x_utm),
                    self.pan_offset_utm[1] + (cursor_y_utm - after_y_utm),
                )
                self.update()
                event.accept()
            else:
                # Cycle overlapping layers
                n_over = len(self._overlapping_views)
                if n_over > 0:
                    if delta > 0:
                        self.cycle_layer_index = (self.cycle_layer_index + 1) % (n_over + 1)
                    elif delta < 0:
                        self.cycle_layer_index = (self.cycle_layer_index - 1) % (n_over + 1)
                    self.update()
                    event.accept()
                else:
                    super().wheelEvent(event)

        def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            """Handle click navigation or start pan gesture."""
            pos = event.position() if hasattr(event, "position") else event.pos()
            btn = event.button()

            if btn == Qt.MouseButton.LeftButton:
                # 1. Click on highlighted layer banner
                if (
                    self.cycle_layer_index > 0
                    and self._banner_rect is not None
                    and self._banner_rect.contains(pos)
                ):
                    target_name = self._overlapping_views[self.cycle_layer_index - 1][0]
                    self.image_selected.emit(target_name)
                    return

                # 2. Check if clicked near an image center dot
                v_bounds = self._get_viewport_bounds()
                for other_name, _ in self._overlapping_views:
                    fp = self._view_footprints.get(other_name)
                    if fp is None:
                        continue
                    cx_px, cy_px = self._utm_to_pixel(
                        fp.centroid_utm[0], fp.centroid_utm[1], v_bounds
                    )
                    dist = float(np.hypot(pos.x() - cx_px, pos.y() - cy_px))
                    if dist <= 12.0:
                        self.image_selected.emit(other_name)
                        return

                # Start dragging (pan); record click origin for release border hit-test
                self._is_dragging = True
                self._drag_start = QPointF(pos.x(), pos.y())
                self._press_pos = QPointF(pos.x(), pos.y())
                self._drag_distance = 0.0
            elif btn == Qt.MouseButton.MiddleButton:
                self._is_dragging = True
                self._drag_start = QPointF(pos.x(), pos.y())
                self._press_pos = None
                self._drag_distance = 0.0

        def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            """Pan the orthophoto mini-map viewport in UTM space when dragging."""
            if self._is_dragging:
                pos = event.position() if hasattr(event, "position") else event.pos()
                dx = pos.x() - self._drag_start.x()
                dy = pos.y() - self._drag_start.y()
                self._drag_start = QPointF(pos.x(), pos.y())
                self._drag_distance += float(np.hypot(dx, dy))
                _, _, span_w, span_h, widget_w, widget_h = self._viewport_center_and_spans()
                m_per_px_x = span_w / float(widget_w)
                m_per_px_y = span_h / float(widget_h)
                self.pan_offset_utm = (
                    self.pan_offset_utm[0] - dx * m_per_px_x,
                    self.pan_offset_utm[1] + dy * m_per_px_y,
                )
                self.update()

        def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            """Stop pan dragging; if click without drag, check footprint border click."""
            was_dragging = self._is_dragging
            self._is_dragging = False
            btn = event.button()
            if (
                was_dragging
                and btn == Qt.MouseButton.LeftButton
                and self._press_pos is not None
                and self._drag_distance < 4.0
                and self._overlapping_views
            ):
                pos = event.position() if hasattr(event, "position") else event.pos()
                v_bounds = self._get_viewport_bounds()
                candidates: list[str] = []
                if 0 < self.cycle_layer_index <= len(self._overlapping_views):
                    candidates.append(self._overlapping_views[self.cycle_layer_index - 1][0])
                for other_name, _ in self._overlapping_views:
                    if other_name not in candidates:
                        candidates.append(other_name)

                for cand_name in candidates:
                    fp = self._view_footprints.get(cand_name)
                    if fp is None or len(fp.polygon_utm) < 3:
                        continue
                    pts_px = [self._utm_to_pixel(pt[0], pt[1], v_bounds) for pt in fp.polygon_utm]
                    n_pts = len(pts_px)
                    for idx in range(n_pts):
                        ax, ay = pts_px[idx]
                        bx, by = pts_px[(idx + 1) % n_pts]
                        if _point_to_segment_dist(pos.x(), pos.y(), ax, ay, bx, by) <= 6.0:
                            self.image_selected.emit(cand_name)
                            self._press_pos = None
                            return
            self._press_pos = None

        def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:  # noqa: N802
            """Press Enter or Space to switch to highlighted layer."""
            if (
                event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
                and self.cycle_layer_index > 0
                and self.cycle_layer_index <= len(self._overlapping_views)
            ):
                target_name = self._overlapping_views[self.cycle_layer_index - 1][0]
                self.image_selected.emit(target_name)
                event.accept()
            else:
                super().keyPressEvent(event)

else:
    # Headless stub when Qt is not installed or display server is absent
    class OrthophotoMiniMapWidget:  # type: ignore[no-redef]
        """Headless fallback stub for OrthophotoMiniMapWidget."""

        image_selected: Any = None
        cycle_layer_index: int = 0
        active_image: str | None = None
        filter_mode: str = "All Views"
        filter_combo: Any = None

        selected_feature_link_id: str | None = None
        selected_feature_3d: Any = None
        selected_feature_utm: Any = None
        selected_feature_centroid_utm: tuple[float, float] | None = None

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def set_active_image(self, image_name: str) -> None:
            pass

        def set_filter_mode(self, mode: str) -> None:
            pass

        def update_selected_feature(
            self,
            points: Any = None,
            link_id: str | None = None,
            label: str | None = None,
            source_view: str | None = None,
        ) -> None:
            pass

        def refresh_filter(self) -> None:
            pass

        @property
        def view_footprints(self) -> dict[str, ViewFootprintInfo]:
            return {}

        @property
        def overlapping_views(self) -> list[tuple[str, float]]:
            return []

        def get_viewport_bounds(self) -> tuple[float, float, float, float]:
            return (0.0, 0.0, 100.0, 100.0)

        def utm_to_pixel(
            self, x: float, y: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            return (0.0, 0.0)

        def pixel_to_utm(
            self, px: float, py: float, v_bounds: tuple[float, float, float, float]
        ) -> tuple[float, float]:
            return (0.0, 0.0)

        def keyPressEvent(self, event: Any) -> None:  # noqa: N802
            pass
