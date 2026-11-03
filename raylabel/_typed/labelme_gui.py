"""Labelme GUI and PySide6 Qt adapter.

Untyped imports and `# type: ignore` annotations are strictly isolated in this adapter.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from raylabel.annotation.sidecar import PolygonShape
from raylabel.types import as_points2d


def _can_load_qt() -> bool:
    import faulthandler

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


_HAS_QT = _can_load_qt()

if _HAS_QT:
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


def connect_canvas_signals(
    window: Any,
    on_new_shape: Callable[[], None],
    on_shape_moved: Callable[[], None],
) -> bool:
    """Connect newShape and shapeMoved signals on the window's Canvas."""
    canvas = get_canvas(window)
    if canvas is None:
        return False

    connected = False

    def _wrap_new_shape(*args: Any, **kwargs: Any) -> None:
        on_new_shape()

    def _wrap_shape_moved(*args: Any, **kwargs: Any) -> None:
        on_shape_moved()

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
