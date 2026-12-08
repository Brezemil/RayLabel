# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
"""Labelme GUI and PySide6 Qt adapter.

Untyped imports and `# type: ignore` annotations are strictly isolated in this adapter.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from raylabel.annotation.sidecar import PolygonShape
from raylabel.types import as_points2d


def _can_load_qt() -> bool:
    import faulthandler
    import sys

    if sys.platform == "win32":
        import contextlib
        import ctypes
        import pathlib

        _sys32 = pathlib.Path(os.environ.get("SYSTEMROOT", "C:/Windows")) / "System32"
        for _dll in ("icu.dll", "icuuc.dll", "icuin.dll"):
            _p = _sys32 / _dll
            if _p.is_file():
                with contextlib.suppress(Exception):
                    ctypes.WinDLL(str(_p))

        _pyside_plugins = pathlib.Path(sys.prefix) / "Lib" / "site-packages" / "PySide6" / "plugins"
        if _pyside_plugins.is_dir() and "QT_PLUGIN_PATH" not in os.environ:
            os.environ["QT_PLUGIN_PATH"] = str(_pyside_plugins)

    was_enabled = faulthandler.is_enabled()
    if was_enabled:
        faulthandler.disable()
    try:
        import PySide6.QtCore  # noqa: F401 # type: ignore[import-untyped,import-not-found]

        return True
    except (ImportError, OSError):
        return False
    finally:
        if was_enabled:
            faulthandler.enable()


HAS_QT = _can_load_qt()
_HAS_QT = HAS_QT

if HAS_QT:
    try:
        from PySide6.QtWidgets import QApplication  # type: ignore[import-untyped,import-not-found]
    except Exception:  # pragma: no cover

        class QApplication:  # type: ignore[no-redef]
            """Fallback stub for headless execution when Qt cannot be loaded."""

            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

            @staticmethod
            def instance() -> QApplication | None:
                return None

            def exec(self) -> int:
                return 0

            def exec_(self) -> int:
                return 0
else:

    class QApplication:  # type: ignore[no-redef]
        """Fallback stub for headless execution when Qt cannot be loaded."""

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        @staticmethod
        def instance() -> QApplication | None:
            return None

        def exec(self) -> int:
            return 0

        def exec_(self) -> int:
            return 0


if _HAS_QT:
    import faulthandler as _fh

    _fh_was_enabled = _fh.is_enabled()
    if _fh_was_enabled:
        _fh.disable()
    try:
        os.environ.setdefault("QT_API", "pyside6")
        try:
            from labelme._app import MainWindow as _RawMainWindow  # type: ignore[import-untyped,import-not-found]
        except ImportError:
            from labelme.app import MainWindow as _RawMainWindow  # type: ignore[import-untyped,import-not-found]
    except Exception:  # pragma: no cover
        from PySide6.QtWidgets import QMainWindow  # type: ignore[import-untyped,import-not-found]

        class _RawMainWindow(QMainWindow):  # type: ignore[no-redef]
            """Fallback QMainWindow when Labelme cannot be loaded."""

            def __init__(
                self,
                *,
                config_file: Any = None,
                config_overrides: Any = None,
                file_or_dir: str | None = None,
                output_dir: str | None = None,
            ) -> None:
                super().__init__()
                self.menuBar().addMenu("&View")
                self._default_state = self.saveState()

            def _reset_layout(self) -> None:
                self.restoreState(self._default_state)

            def _load_file(self, *args: Any, **kwargs: Any) -> bool:
                return False

            def loadFile(self, *args: Any, **kwargs: Any) -> bool:  # noqa: N802
                return False
    finally:
        if _fh_was_enabled:
            _fh.enable()
else:

    class _RawMainWindow:  # type: ignore[no-redef]
        """Fallback stub when Labelme cannot be loaded."""

        def __init__(
            self,
            *,
            config_file: Any = None,
            config_overrides: Any = None,
            file_or_dir: str | None = None,
            output_dir: str | None = None,
        ) -> None:
            pass

        def show(self) -> None:
            pass

        def _load_file(self, *args: Any, **kwargs: Any) -> bool:
            return False

        def loadFile(self, *args: Any, **kwargs: Any) -> bool:  # noqa: N802
            return False


class LabelmeMainWindow(_RawMainWindow):  # type: ignore[misc]
    """Typed wrapper around Labelme MainWindow."""

    def __init__(
        self,
        *,
        config_file: Any = None,
        config_overrides: dict[str, Any] | None = None,
        file_or_dir: str | None = None,
        output_dir: str | None = None,
    ) -> None:
        super().__init__(  # type: ignore[misc]
            config_file=config_file,
            config_overrides=config_overrides,
            file_or_dir=file_or_dir,
            output_dir=output_dir,
        )

    def show(self) -> None:
        super().show()  # type: ignore[misc]

    def _load_file(self, *args: Any, **kwargs: Any) -> bool:
        fn = getattr(super(), "_load_file", None)
        if callable(fn):
            res: Any = fn(*args, **kwargs)  # type: ignore[misc]
            return bool(res)
        return False

    def loadFile(self, *args: Any, **kwargs: Any) -> bool:  # noqa: N802
        fn = getattr(super(), "loadFile", None)
        if callable(fn):
            res: Any = fn(*args, **kwargs)  # type: ignore[misc]
            return bool(res)
        return self._load_file(*args, **kwargs)

    def delete_selected_shapes(self) -> None:
        fn = getattr(super(), "delete_selected_shapes", None)
        if callable(fn):
            fn()  # type: ignore[misc]


def is_gui_available() -> bool:
    """Return True if Qt GUI and a display server are accessible."""
    if not _HAS_QT:
        return False
    if os.name != "nt" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    try:
        from PySide6.QtWidgets import QApplication as QApp  # type: ignore[import-untyped,import-not-found]

        app = QApp.instance()
        if app is None:
            _ = QApp([])
        return True
    except Exception:
        return False


def get_canvas(window: Any) -> Any:
    """Extract Canvas widget from a Labelme MainWindow instance."""
    canvas = getattr(window, "canvas", None)
    if canvas is None and hasattr(window, "_canvas_widgets"):
        canvas = getattr(window._canvas_widgets, "canvas", None)
    return canvas


def enable_raylabel_canvas_rendering() -> bool:
    """Patch Labelme Canvas render context so unaccepted propagated shapes are drawn dashed."""
    if not HAS_QT:
        return False
    try:
        import dataclasses

        import labelme._widgets._canvas as _c  # type: ignore[import-untyped,import-not-found]
        from PySide6.QtCore import Qt  # type: ignore[import-untyped,import-not-found]

        c_canvas: Any = _c.Canvas
        if getattr(c_canvas, "_raylabel_patched", False):
            return True

        _orig_render: Any = getattr(c_canvas, "_render_context", None)
        if not callable(_orig_render):
            return False

        def _custom_render_context(self: Any, *, shape: Any, highlighted: bool) -> Any:
            ctx = _orig_render(self, shape=shape, highlighted=highlighted)
            flags = getattr(shape, "flags", None)
            if isinstance(flags, dict):
                is_candidate = bool(flags.get("propagated"))
                if is_candidate and not bool(flags.get("accepted")):
                    return dataclasses.replace(cast(Any, ctx), line_style=Qt.PenStyle.DashLine)  # type: ignore[type-var]
            return ctx

        c_canvas._render_context = _custom_render_context
        c_canvas._raylabel_patched = True
        return True
    except Exception:
        return False


def connect_canvas_signals(
    window: Any,
    on_new_shape: Callable[[], None],
    on_shape_moved: Callable[[], None],
    on_selection_changed: Callable[[], None] | None = None,
) -> bool:
    """Connect newShape, shapeMoved, and selectionChanged signals on the window's Canvas."""
    canvas = get_canvas(window)
    if canvas is None:
        return False

    connected = False

    def _wrap_new_shape(*args: Any, **kwargs: Any) -> None:
        on_new_shape()

    def _wrap_shape_moved(*args: Any, **kwargs: Any) -> None:
        on_shape_moved()

    def _wrap_sel(*args: Any, **kwargs: Any) -> None:
        if on_selection_changed is not None:
            on_selection_changed(*args)

    # Connect new shape signal (supports both camelCase and snake_case variants)
    if hasattr(canvas, "new_shape"):
        try:
            canvas.new_shape.connect(_wrap_new_shape)
            connected = True
        except Exception:
            pass
    elif hasattr(canvas, "newShape"):
        try:
            canvas.newShape.connect(_wrap_new_shape)
            connected = True
        except Exception:
            pass

    # Connect shape moved signal
    if hasattr(canvas, "shape_moved"):
        try:
            canvas.shape_moved.connect(_wrap_shape_moved)
            connected = True
        except Exception:
            pass
    elif hasattr(canvas, "shapeMoved"):
        try:
            canvas.shapeMoved.connect(_wrap_shape_moved)
            connected = True
        except Exception:
            pass

    # Connect selection changed signal
    if on_selection_changed is not None:
        if hasattr(canvas, "selection_changed"):
            try:
                canvas.selection_changed.connect(_wrap_sel)
                connected = True
            except Exception:
                pass
        elif hasattr(canvas, "selectionChanged"):
            try:
                canvas.selectionChanged.connect(_wrap_sel)
                connected = True
            except Exception:
                pass

    return connected


def get_active_image_path(window: Any) -> str | None:
    """Extract current active image path from Labelme MainWindow."""
    for attr in ("_image_path", "imagePath", "filename", "_file_list_image_path"):
        val = getattr(window, attr, None)
        if val:
            return str(val)
    return None


def get_canvas_shapes(window: Any) -> list[Any]:
    """Retrieve all shape objects currently on canvas."""
    canvas = get_canvas(window)
    if canvas is not None and hasattr(canvas, "shapes"):
        shapes_val: Any = getattr(canvas, "shapes", [])
        if isinstance(shapes_val, (list, tuple)):
            res: list[Any] = list(cast(list[Any], shapes_val))
            return res
    return []


def _extract_shape_pts(shape: Any) -> list[list[float]]:
    """Extract float [x, y] coordinate pairs from a Labelme Canvas Shape or mock shape."""
    pts_raw: Any = getattr(shape, "points", None)
    if pts_raw is None:
        return []
    pts_list: list[list[float]] = []
    for p in cast(list[Any], pts_raw):
        if hasattr(p, "x") and hasattr(p, "y") and callable(p.x):
            pts_list.append([float(p.x()), float(p.y())])  # type: ignore[no-any-return,misc]
        else:
            try:
                p_item: Any = p
                pts_list.append([float(p_item[0]), float(p_item[1])])
            except (IndexError, TypeError, ValueError):
                continue
    return pts_list


def is_raw_polygon_or_rect(shape: Any) -> bool:
    """Return True if a live Canvas shape has shape_type 'polygon' or 'rectangle'."""
    shape_type = str(getattr(shape, "shape_type", "polygon") or "polygon")
    return shape_type in ("polygon", "rectangle")


def extract_polygon_shape(shape: Any) -> PolygonShape | None:
    """Convert a live Labelme Canvas Shape ('polygon', 'rectangle', or 'mask') into PolygonShape."""
    shape_type = str(getattr(shape, "shape_type", "polygon") or "polygon")
    if shape_type not in ("polygon", "rectangle", "mask"):
        return None

    pts_list = _extract_shape_pts(shape)
    if shape_type == "mask":
        if len(pts_list) < 2:
            return None
        mask_raw: Any = getattr(shape, "mask", None)
        if mask_raw is None:
            return None
        from raylabel._typed.shapes import mask_to_exterior_ring

        pts_arr = as_points2d(pts_list)
        origin_xy = (float(pts_arr[:, 0].min()), float(pts_arr[:, 1].min()))
        ring = mask_to_exterior_ring(mask_raw, origin_xy=origin_xy)
        if ring is None or len(ring) < 3:
            return None
        pts = ring
        resolved_st = "polygon"
    elif shape_type == "rectangle":
        if len(pts_list) < 2:
            return None
        pts = as_points2d(pts_list)
        resolved_st = "rectangle"
    else:
        if len(pts_list) < 3:
            return None
        pts = as_points2d(pts_list)
        resolved_st = "polygon"

    label = str(getattr(shape, "label", "") or "")
    group_val = getattr(shape, "group_id", None)
    group_id = int(group_val) if group_val is not None else None
    desc = str(getattr(shape, "description", "") or "")
    flags_raw: dict[str, Any] = dict(getattr(shape, "flags", {}) or {})
    flags = {str(k): bool(v) for k, v in flags_raw.items()}

    other_data: dict[str, Any] = dict(getattr(shape, "other_data", {}) or {})
    meta: dict[str, Any] = dict(other_data.get("raylabel", {}) or {})
    link_id = str(meta["link_id"]) if "link_id" in meta else None
    source_image = str(meta["source_image"]) if "source_image" in meta else None

    from raylabel.annotation.sidecar import PolygonShape, ShapeType

    st: ShapeType = "rectangle" if resolved_st == "rectangle" else "polygon"
    return PolygonShape(
        label=label,
        points=pts,
        group_id=group_id,
        description=desc,
        flags=flags,
        link_id=link_id,
        source_image=source_image,
        shape_type=st,
    )


def serialize_other_canvas_shape(shape: Any) -> dict[str, Any] | None:
    """Serialize a live non-polygon/non-rectangle Labelme shape ('mask', 'point', etc.) to JSON."""
    shape_type = str(getattr(shape, "shape_type", "polygon") or "polygon")
    if shape_type in ("polygon", "rectangle"):
        return None
    pts_list = _extract_shape_pts(shape)
    if not pts_list:
        return None

    other_data: dict[str, Any] = dict(getattr(shape, "other_data", {}) or {})
    group_val = getattr(shape, "group_id", None)
    flags_raw: dict[str, Any] = dict(getattr(shape, "flags", {}) or {})
    mask_val: Any = getattr(shape, "mask", None)
    mask_b64: str | None = None
    if mask_val is not None:
        if isinstance(mask_val, str):
            mask_b64 = mask_val
        else:
            from raylabel._typed.shapes import encode_mask_png_b64

            mask_b64 = encode_mask_png_b64(mask_val)

    data: dict[str, Any] = dict(other_data)
    data.update(
        {
            "label": str(getattr(shape, "label", "") or ""),
            "points": pts_list,
            "group_id": int(group_val) if group_val is not None else None,
            "description": str(getattr(shape, "description", "") or ""),
            "shape_type": shape_type,
            "flags": {str(k): bool(v) for k, v in flags_raw.items()},
            "mask": mask_b64,
        }
    )
    return data


def get_window_image_size(window: Any) -> tuple[int, int]:
    """Return (width, height) from the active Qt image loaded on window, or (0, 0)."""
    qimg = getattr(window, "image", None)
    if qimg is not None and hasattr(qimg, "isNull") and not qimg.isNull():
        with contextlib.suppress(Exception):
            return int(qimg.width()), int(qimg.height())
    return 0, 0


def update_canvas_shape_metadata(shape: Any, link_id: str, group_id: int) -> None:
    """Update link_id and group_id attributes on a live Canvas Shape."""
    shape.group_id = group_id
    raw_other: Any = getattr(shape, "other_data", None)
    other_dict: dict[str, Any] = (
        cast(dict[str, Any], raw_other) if isinstance(raw_other, dict) else {}
    )
    shape.other_data = other_dict
    meta: Any = other_dict.setdefault("raylabel", {})
    if isinstance(meta, dict):
        cast(dict[str, Any], meta)["link_id"] = link_id


def update_canvas_shape_points(shape: Any, points: Any) -> None:
    """Update shape.points in-place on a Labelme Shape or mock test shape.

    Supports PySide6 QPointF coordinates if existing shape.points elements
    have .x() and .y() methods, or [float(x), float(y)] lists for mock test shapes.
    """
    pts_raw = getattr(shape, "points", None)
    has_qpoint = False
    if isinstance(pts_raw, (list, tuple)) and len(pts_raw) > 0:
        first = pts_raw[0]
        if hasattr(first, "x") and hasattr(first, "y") and callable(first.x):
            has_qpoint = True

    if has_qpoint:
        try:
            from PySide6.QtCore import QPointF  # type: ignore[import-untyped,import-not-found]

            shape.points = [QPointF(float(p[0]), float(p[1])) for p in points]
            return
        except Exception:
            pass

    shape.points = [[float(p[0]), float(p[1])] for p in points]


def refresh_canvas_window(window: Any) -> None:
    """Request repaint on Canvas widget."""
    canvas = get_canvas(window)
    if canvas is not None and hasattr(canvas, "update") and callable(canvas.update):
        canvas.update()


def select_image_in_labelme(window: Any, image_name: str, images_dir: Path) -> None:
    """Navigate to a specific image in Labelme MainWindow."""
    file_list = None
    if hasattr(window, "_docks") and hasattr(window._docks, "file_list"):
        file_list = window._docks.file_list
    elif hasattr(window, "file_list"):
        file_list = window.file_list
    elif hasattr(window, "fileListWidget"):
        file_list = window.fileListWidget

    if file_list is not None and hasattr(file_list, "count"):
        for i in range(file_list.count()):
            item = file_list.item(i)
            if item is not None:
                txt = str(item.text())
                if txt == image_name or Path(txt).name == Path(image_name).name:
                    file_list.setCurrentItem(item)
                    return

    img_p = images_dir / image_name
    if img_p.exists():
        load_fn = getattr(window, "_load_file", None) or getattr(window, "loadFile", None)
        if callable(load_fn):
            load_fn(image_or_label_path=str(img_p))


def show_status_message(window: Any, msg: str, timeout_ms: int = 3500) -> None:
    """Show temporary notification in Labelme status bar."""
    if hasattr(window, "statusBar") and callable(window.statusBar):
        sb = window.statusBar()
        if sb is not None and hasattr(sb, "showMessage"):
            sb.showMessage(msg, timeout_ms)


def get_selected_canvas_shape(window: Any) -> Any:
    """Extract selected shape on Canvas."""
    canvas = get_canvas(window)
    if canvas is not None:
        if hasattr(canvas, "selectedShape") and canvas.selectedShape is not None:
            return canvas.selectedShape
        if hasattr(canvas, "selected_shapes") and canvas.selected_shapes:
            return canvas.selected_shapes[0]
    return None


def get_selected_canvas_shapes(window: Any) -> list[Any]:
    """Extract all currently selected shapes on Canvas."""
    canvas = get_canvas(window)
    if canvas is not None:
        if hasattr(canvas, "selected_shapes") and canvas.selected_shapes:
            return list(canvas.selected_shapes)
        if hasattr(canvas, "selectedShape") and canvas.selectedShape is not None:
            return [canvas.selectedShape]
    return []


def remove_shapes_from_canvas(window: Any, shapes_to_remove: list[Any]) -> int:
    """Remove specified shape objects from the active Canvas and Label List."""
    if not shapes_to_remove:
        return 0
    remove_ids = {id(s) for s in shapes_to_remove}
    canvas = get_canvas(window)
    removed = 0
    if canvas is not None and hasattr(canvas, "shapes"):
        cur_shapes = list(getattr(canvas, "shapes", []) or [])
        kept = [s for s in cur_shapes if id(s) not in remove_ids]
        removed = len(cur_shapes) - len(kept)
        canvas.shapes = kept
        if hasattr(canvas, "selectedShape") and id(canvas.selectedShape) in remove_ids:
            canvas.selectedShape = None
        if hasattr(canvas, "selected_shapes") and isinstance(canvas.selected_shapes, list):
            canvas.selected_shapes = [s for s in canvas.selected_shapes if id(s) not in remove_ids]

    rem_labels_fn = getattr(window, "remove_labels", None)
    if callable(rem_labels_fn):
        with contextlib.suppress(Exception):
            rem_labels_fn(shapes=shapes_to_remove)

    refresh_canvas_window(window)
    return removed


def setup_raylabel_gui_widgets(
    window: Any,
    engine: Any,
    ortho_path: Path | None,
    on_select_view: Callable[[str], None],
    on_toggle_auto_propagate: Callable[[bool], None],
    on_propagate: Callable[[], None],
    on_delete_linked: Callable[[], None],
    on_clear_all: Callable[[], None],
    on_clear_unedited: Callable[[], None],
    images_dir: Path | None = None,
    annotations_dir: Path | None = None,
    on_accept_selected: Callable[[], None] | None = None,
    on_accept_all: Callable[[], None] | None = None,
    on_toggle_auto_accept_on_edit: Callable[[bool], None] | None = None,
    on_rectify_selected: Callable[[], None] | None = None,
    on_change_rectify_mode: Callable[[str], None] | None = None,
    initial_rectify_mode: str = "none",
) -> Any:
    """Initialize Mini-Map dock widget, RayLabel menu, toolbar, and shortcuts."""
    if not HAS_QT:
        return None
    try:
        from PySide6 import QtGui, QtWidgets  # type: ignore[import-untyped,import-not-found]
        from PySide6.QtCore import Qt  # type: ignore[import-untyped,import-not-found]

        from raylabel._typed.minimap_widget import OrthophotoMiniMapWidget

        # Ensure canvas render context draws unaccepted propagated shapes with dashed outlines
        enable_raylabel_canvas_rendering()

        # 1. Mini-map Dock Widget
        minimap_widget = OrthophotoMiniMapWidget(
            engine=engine,
            ortho_path=ortho_path,
            images_dir=images_dir,
            annotations_dir=annotations_dir,
            parent=window,
        )
        minimap_dock = QtWidgets.QDockWidget("Orthophoto & Overlapping Views", window)
        minimap_dock.setObjectName("dock_orthophoto_minimap")
        minimap_dock.setWidget(cast(Any, minimap_widget))
        if hasattr(window, "addDockWidget"):
            window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, minimap_dock)

        minimap_widget.image_selected.connect(on_select_view)

        # 1b. Orthophoto Mini-Map Toggle in Labelme's &View Menu
        toggle_act = minimap_dock.toggleViewAction()
        toggle_act.setText("Orthophoto && Overlapping Views")
        toggle_act.setToolTip("Show or hide the Orthophoto & Overlapping Views mini-map pane")

        view_menu = getattr(getattr(window, "_menus", None), "view", None)
        if view_menu is None and hasattr(window, "menuBar") and callable(window.menuBar):
            menu_bar = window.menuBar()
            if menu_bar is not None:
                if hasattr(menu_bar, "actions"):
                    for m_act in menu_bar.actions():
                        menu = m_act.menu()
                        if (
                            menu is not None
                            and menu.title().replace("&", "").strip().lower() == "view"
                        ):
                            view_menu = menu
                            break
                if view_menu is None and hasattr(menu_bar, "findChildren"):
                    for menu in menu_bar.findChildren(QtWidgets.QMenu):
                        if menu.title().replace("&", "").strip().lower() == "view":
                            view_menu = menu
                            break

        if view_menu is not None:
            inserted = False
            file_dock = getattr(getattr(window, "_docks", None), "file_dock", None) or getattr(
                window, "file_dock", None
            )
            file_act = (
                file_dock.toggleViewAction()
                if (file_dock is not None and hasattr(file_dock, "toggleViewAction"))
                else None
            )
            menu_actions = view_menu.actions() if hasattr(view_menu, "actions") else []
            if file_act is not None and file_act in menu_actions:
                idx = menu_actions.index(file_act)
                if idx + 1 < len(menu_actions):
                    view_menu.insertAction(menu_actions[idx + 1], toggle_act)
                else:
                    view_menu.addAction(toggle_act)
                inserted = True
            else:
                for act in menu_actions:
                    if hasattr(act, "isSeparator") and act.isSeparator():
                        view_menu.insertAction(act, toggle_act)
                        inserted = True
                        break
            if not inserted:
                view_menu.addAction(toggle_act)

        # 2. Actions
        act_auto_prop = QtGui.QAction("Auto-Propagate Mode", window)
        act_auto_prop.setCheckable(True)
        act_auto_prop.setChecked(False)
        act_auto_prop.setIconText("Auto-Prop")
        act_auto_prop.toggled.connect(on_toggle_auto_propagate)

        act_auto_accept = QtGui.QAction("Auto-Accept on Edit", window)
        act_auto_accept.setCheckable(True)
        act_auto_accept.setChecked(False)
        act_auto_accept.setIconText("Auto-Accept")
        act_auto_accept.setToolTip(
            "Automatically accept propagated shapes when manually resized or moved"
        )
        if on_toggle_auto_accept_on_edit is not None:
            act_auto_accept.toggled.connect(on_toggle_auto_accept_on_edit)

        act_prop = QtGui.QAction("Propagate Labels to Other Views", window)
        act_prop.setShortcut(QtGui.QKeySequence(Qt.Key.Key_P))
        act_prop.setIconText("Propagate (P)")
        act_prop.setToolTip("Propagate current labels across overlapping camera views (P)")
        act_prop.triggered.connect(on_propagate)

        act_accept_sel = QtGui.QAction("Accept Propagated Shape (Verified)", window)
        act_accept_sel.setShortcut(QtGui.QKeySequence(Qt.Key.Key_V))
        act_accept_sel.setIconText("Accept (V)")
        act_accept_sel.setToolTip(
            "Accept selected propagated/candidate shape as verified solid annotation (V)"
        )
        if on_accept_selected is not None:
            act_accept_sel.triggered.connect(on_accept_selected)

        act_accept_all_shapes = QtGui.QAction("Accept All Propagated Shapes on Image", window)
        act_accept_all_shapes.setShortcut(QtGui.QKeySequence("Shift+V"))
        act_accept_all_shapes.setIconText("Accept All (Shift+V)")
        act_accept_all_shapes.setToolTip(
            "Accept all propagated/candidate shapes on current image as verified (Shift+V)"
        )
        if on_accept_all is not None:
            act_accept_all_shapes.triggered.connect(on_accept_all)

        act_rectify_sel = QtGui.QAction("Rectify Selected Propagated Shape", window)
        act_rectify_sel.setShortcut(QtGui.QKeySequence(Qt.Key.Key_R))
        act_rectify_sel.setIconText("Rectify (R)")
        act_rectify_sel.setToolTip(
            "Rectify/snap selected propagated shape in oblique/sideways view using depth-core & visual patch alignment (R)"
        )
        if on_rectify_selected is not None:
            act_rectify_sel.triggered.connect(on_rectify_selected)

        rectify_combo = QtWidgets.QComboBox()
        rectify_combo.setObjectName("combo_raylabel_rectify_mode")
        rectify_combo.setToolTip(
            "Oblique/sideways view rectification mode: Off (none), Depth-Core (foreground plane), or Depth+Visual (depth-core + image patch ZNCC snap)"
        )
        rectify_combo.addItem("Rectify: Off", "none")
        rectify_combo.addItem("Rectify: Depth-Core", "depth")
        rectify_combo.addItem("Rectify: Depth+Visual", "depth+patch")

        mode_idx_map = {"none": 0, "depth": 1, "depth+patch": 2}
        rectify_combo.setCurrentIndex(mode_idx_map.get(initial_rectify_mode, 0))

        def _on_rectify_idx(idx: int) -> None:
            modes = ("none", "depth", "depth+patch")
            if 0 <= idx < len(modes):
                mode_str = modes[idx]
                if on_change_rectify_mode is not None:
                    on_change_rectify_mode(mode_str)

        rectify_combo.currentIndexChanged.connect(_on_rectify_idx)

        act_del = QtGui.QAction("Delete Linked Propagated Shapes", window)
        act_del.setShortcut(QtGui.QKeySequence("Shift+Delete"))
        act_del.setIconText("Delete Linked (Shift+Del)")
        act_del.setToolTip(
            "Delete selected shape and all linked copies across other views (Shift+Delete)"
        )
        act_del.triggered.connect(on_delete_linked)

        act_clr_all = QtGui.QAction("Clear All Propagated Shapes (All Views)", window)
        act_clr_all.triggered.connect(on_clear_all)

        act_clr_uned = QtGui.QAction("Clear Unedited Propagated Shapes (All Views)", window)
        act_clr_uned.triggered.connect(on_clear_unedited)

        # 3. RayLabel Menu
        if hasattr(window, "menuBar") and callable(window.menuBar):
            menu_bar = window.menuBar()
            if menu_bar is not None and hasattr(menu_bar, "addMenu"):
                ray_menu = menu_bar.addMenu("&RayLabel")
                ray_menu.addAction(act_auto_prop)
                ray_menu.addAction(act_auto_accept)
                ray_menu.addSeparator()
                ray_menu.addAction(act_prop)
                ray_menu.addAction(act_accept_sel)
                ray_menu.addAction(act_accept_all_shapes)
                ray_menu.addAction(act_rectify_sel)

                rect_menu = ray_menu.addMenu("Rectification Mode")
                act_m_none = QtGui.QAction("Off (none)", window)
                act_m_none.setCheckable(True)
                act_m_depth = QtGui.QAction("Depth-Core (foreground plane)", window)
                act_m_depth.setCheckable(True)
                act_m_patch = QtGui.QAction("Depth+Visual (depth-core + ZNCC)", window)
                act_m_patch.setCheckable(True)

                rect_group = QtGui.QActionGroup(window)
                rect_group.setExclusive(True)
                for act_item, m_key in (
                    (act_m_none, "none"),
                    (act_m_depth, "depth"),
                    (act_m_patch, "depth+patch"),
                ):
                    rect_group.addAction(act_item)
                    rect_menu.addAction(act_item)
                    if initial_rectify_mode == m_key:
                        act_item.setChecked(True)

                act_m_none.triggered.connect(lambda: rectify_combo.setCurrentIndex(0))
                act_m_depth.triggered.connect(lambda: rectify_combo.setCurrentIndex(1))
                act_m_patch.triggered.connect(lambda: rectify_combo.setCurrentIndex(2))

                ray_menu.addAction(act_del)
                ray_menu.addSeparator()
                ray_menu.addAction(act_clr_uned)
                ray_menu.addAction(act_clr_all)

        # 4. Toolbar
        if hasattr(window, "addToolBarBreak"):
            window.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)

        if hasattr(window, "addToolBar"):
            toolbar = window.addToolBar("RayLabel")
            toolbar.setObjectName("toolbar_raylabel")
            toolbar.addAction(act_auto_prop)
            toolbar.addAction(act_auto_accept)
            toolbar.addSeparator()
            toolbar.addAction(act_prop)
            toolbar.addAction(act_accept_sel)
            toolbar.addAction(act_accept_all_shapes)
            toolbar.addAction(act_rectify_sel)
            toolbar.addWidget(rectify_combo)
            toolbar.addSeparator()

            del_btn = QtWidgets.QToolButton(toolbar)
            del_btn.setObjectName("btn_raylabel_delete_menu")
            del_btn.setText("Delete / Clear ▾")
            del_btn.setToolTip("Delete linked shapes or clear propagated shapes across all views")
            del_btn.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)

            del_menu = QtWidgets.QMenu(del_btn)
            del_menu.setObjectName("menu_raylabel_delete")
            del_menu.addAction(act_del)
            del_menu.addSeparator()
            del_menu.addAction(act_clr_uned)
            del_menu.addAction(act_clr_all)
            del_btn.setMenu(del_menu)

            toolbar.addWidget(del_btn)

        # Initialize mini-map with active image if already loaded
        active_p = get_active_image_path(window)
        if active_p and hasattr(minimap_widget, "set_active_image"):
            minimap_widget.set_active_image(Path(active_p).name)

        if (
            hasattr(window, "saveState")
            and callable(window.saveState)
            and hasattr(window, "_default_state")
        ):
            window._default_state = window.saveState()

        return minimap_widget
    except Exception:
        return None


def notify_minimap_active_image(minimap_widget: Any, filename: str) -> None:
    """Notify mini-map widget of the current active image."""
    if minimap_widget is not None and hasattr(minimap_widget, "set_active_image") and filename:
        with contextlib.suppress(Exception):
            minimap_widget.set_active_image(Path(str(filename)).name)


def get_file_list_widget(window: Any) -> Any:
    """Extract the file list QListWidget from Labelme MainWindow."""
    if hasattr(window, "_docks") and hasattr(window._docks, "file_list"):
        return window._docks.file_list
    if hasattr(window, "file_list"):
        return window.file_list
    if hasattr(window, "fileListWidget"):
        return window.fileListWidget
    return None


def setup_file_list_filter_widget(
    window: Any,
    on_filter_changed: Callable[[int, str], None],
) -> Any:
    """Insert a QComboBox into the file list dock directly above the QListWidget."""
    if not HAS_QT:
        return None
    try:
        from PySide6 import QtWidgets  # type: ignore[import-untyped,import-not-found]

        file_list = get_file_list_widget(window)
        if file_list is None:
            return None

        container = file_list.parentWidget()
        if container is None or container.layout() is None:
            return None

        layout = container.layout()
        existing = container.findChild(QtWidgets.QComboBox, "raylabel_file_filter_combo")
        if existing is not None:
            return existing

        combo = QtWidgets.QComboBox(container)
        combo.setObjectName("raylabel_file_filter_combo")
        combo.setToolTip("Filter image list by annotation / verification status")
        combo.addItems(
            [
                "All Images",
                "Unconfirmed Propagated",
                "Labelled",
                "Unlabelled",
            ]
        )

        def _on_filter_idx(idx: int) -> None:
            on_filter_changed(idx, str(combo.itemText(idx)))

        combo.currentIndexChanged.connect(_on_filter_idx)

        insert_idx = layout.indexOf(file_list)
        if insert_idx < 0:
            insert_idx = 2
        layout.insertWidget(insert_idx, combo)
        return combo
    except Exception:
        return None


def update_file_filter_combo_labels(combo: Any, titles: list[str]) -> None:
    """Update dropdown menu labels with category counts while blocking signals."""
    if combo is None or not HAS_QT:
        return
    try:
        from PySide6.QtCore import QSignalBlocker  # type: ignore[import-untyped,import-not-found]

        with QSignalBlocker(combo):
            curr_idx = combo.currentIndex()
            for idx, text in enumerate(titles):
                if idx < combo.count():
                    combo.setItemText(idx, text)
                else:
                    combo.addItem(text)
            if 0 <= curr_idx < combo.count():
                combo.setCurrentIndex(curr_idx)
    except Exception:
        pass


def apply_file_list_visibility(
    window: Any,
    is_visible_fn: Callable[[str], bool],
    active_image_name: str | None = None,
) -> None:
    """Update visibility of QListWidget items according to filter and active image."""
    file_list = get_file_list_widget(window)
    if file_list is None or not hasattr(file_list, "count"):
        return

    active_norm = Path(active_image_name).name if active_image_name else None

    for i in range(file_list.count()):
        item = file_list.item(i)
        if item is None:
            continue
        try:
            from PySide6.QtCore import Qt  # type: ignore[import-untyped,import-not-found]

            raw_path = item.data(Qt.ItemDataRole.UserRole)
        except Exception:
            raw_path = None
        if not raw_path and hasattr(item, "text"):
            raw_path = item.text()
        item_name = Path(str(raw_path or "")).name

        should_show = (
            True if (active_norm and item_name == active_norm) else is_visible_fn(item_name)
        )
        if hasattr(item, "setHidden"):
            item.setHidden(not should_show)


def find_neighbor_visible_image_path(
    window: Any,
    step: int,
    matches_search_fn: Callable[[str], bool] | None = None,
) -> str | None:
    """Find the next or previous non-hidden item path in the file list."""
    file_list = get_file_list_widget(window)
    if file_list is None or not hasattr(file_list, "count"):
        return None

    count = file_list.count()
    if count == 0:
        return None

    current_row = file_list.currentRow()
    start_row = (0 if step > 0 else count - 1) if current_row < 0 else current_row + step

    row_range = range(start_row, count) if step > 0 else range(start_row, -1, -1)

    for row in row_range:
        item = file_list.item(row)
        if item is not None and hasattr(item, "isHidden") and not item.isHidden():
            try:
                from PySide6.QtCore import Qt  # type: ignore[import-untyped,import-not-found]

                p_val = item.data(Qt.ItemDataRole.UserRole)
            except Exception:
                p_val = None
            if not p_val and hasattr(item, "text"):
                p_val = item.text()
            p_str = str(p_val or "")
            if matches_search_fn is not None and not matches_search_fn(p_str):
                continue
            return p_str

    return None
