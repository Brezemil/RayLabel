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
    try:
        try:
            from labelme._app import MainWindow as _RawMainWindow  # type: ignore[import-untyped,import-not-found]
        except ImportError:
            from labelme.app import MainWindow as _RawMainWindow  # type: ignore[import-untyped,import-not-found]
    except Exception:  # pragma: no cover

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
                is_candidate = (
                    bool(flags.get("propagated"))
                    or bool(flags.get("prelabeled"))
                    or bool(flags.get("audit_fn_candidate"))
                )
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


def extract_polygon_shape(shape: Any) -> PolygonShape | None:
    """Convert an untyped Labelme Canvas Shape into a RayLabel PolygonShape."""
    shape_type = str(getattr(shape, "shape_type", "polygon") or "polygon")
    if shape_type not in ("polygon", "rectangle"):
        return None

    pts_raw: Any = getattr(shape, "points", None)
    if pts_raw is None:
        return None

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

    if shape_type == "rectangle":
        if len(pts_list) < 2:
            return None
    elif len(pts_list) < 3:
        return None

    pts = as_points2d(pts_list)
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

    st: ShapeType = "rectangle" if shape_type == "rectangle" else "polygon"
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

        # 2. Actions
        act_auto_prop = QtGui.QAction("Auto-Propagate Mode", window)
        act_auto_prop.setCheckable(True)
        act_auto_prop.setChecked(False)
        act_auto_prop.toggled.connect(on_toggle_auto_propagate)

        act_auto_accept = QtGui.QAction("Auto-Accept on Edit", window)
        act_auto_accept.setCheckable(True)
        act_auto_accept.setChecked(False)
        act_auto_accept.setToolTip(
            "Automatically accept propagated shapes when manually resized or moved"
        )
        if on_toggle_auto_accept_on_edit is not None:
            act_auto_accept.toggled.connect(on_toggle_auto_accept_on_edit)

        act_prop = QtGui.QAction("Propagate Labels to Other Views", window)
        act_prop.setShortcut(QtGui.QKeySequence(Qt.Key.Key_P))
        act_prop.setToolTip("Propagate current labels across overlapping camera views (P)")
        act_prop.triggered.connect(on_propagate)

        act_accept_sel = QtGui.QAction("Accept Propagated Shape (Verified)", window)
        act_accept_sel.setShortcut(QtGui.QKeySequence(Qt.Key.Key_A))
        act_accept_sel.setToolTip(
            "Accept selected propagated shape as verified solid annotation (A)"
        )
        if on_accept_selected is not None:
            act_accept_sel.triggered.connect(on_accept_selected)

        act_accept_all_shapes = QtGui.QAction("Accept All Propagated Shapes on Image", window)
        act_accept_all_shapes.setShortcut(QtGui.QKeySequence("Shift+A"))
        act_accept_all_shapes.setToolTip(
            "Accept all propagated shapes on current image as verified (Shift+A)"
        )
        if on_accept_all is not None:
            act_accept_all_shapes.triggered.connect(on_accept_all)

        act_del = QtGui.QAction("Delete Linked Propagated Shapes", window)
        act_del.setShortcut(QtGui.QKeySequence("Shift+Delete"))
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
                ray_menu.addAction(act_del)
                ray_menu.addSeparator()
                ray_menu.addAction(act_clr_uned)
                ray_menu.addAction(act_clr_all)

        # 4. Toolbar
        if hasattr(window, "addToolBar"):
            toolbar = window.addToolBar("RayLabel")
            toolbar.setObjectName("toolbar_raylabel")
            toolbar.addAction(act_auto_prop)
            toolbar.addAction(act_prop)
            toolbar.addAction(act_accept_sel)
            toolbar.addAction(act_accept_all_shapes)
            toolbar.addAction(act_del)

        # Initialize mini-map with active image if already loaded
        active_p = get_active_image_path(window)
        if active_p and hasattr(minimap_widget, "set_active_image"):
            minimap_widget.set_active_image(Path(active_p).name)

        return minimap_widget
    except Exception:
        return None


def notify_minimap_active_image(minimap_widget: Any, filename: str) -> None:
    """Notify mini-map widget of the current active image."""
    if minimap_widget is not None and hasattr(minimap_widget, "set_active_image") and filename:
        with contextlib.suppress(Exception):
            minimap_widget.set_active_image(Path(str(filename)).name)
