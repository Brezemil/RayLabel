"""Labelme GUI application integrated with RayLabel raycasting engine."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import numpy as np

from raylabel._typed.labelme_gui import (
    LabelmeMainWindow,
    QApplication,
    apply_file_list_visibility,
    connect_canvas_signals,
    extract_polygon_shape,
    find_neighbor_visible_image_path,
    get_active_image_path,
    get_canvas,
    get_canvas_shapes,
    get_selected_canvas_shape,
    get_selected_canvas_shapes,
    is_gui_available,
    notify_minimap_active_image,
    refresh_canvas_window,
    remove_shapes_from_canvas,
    select_image_in_labelme,
    setup_file_list_filter_widget,
    setup_raylabel_gui_widgets,
    show_status_message,
    update_canvas_shape_metadata,
    update_canvas_shape_points,
    update_file_filter_combo_labels,
)
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycastingEngine,
    RectifyMode,
    SplitName,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    ImageStatus,
    PolygonShape,
    Sidecar,
    TaskType,
    classify_image_file_status,
    classify_sidecar_status,
    clear_propagated_shapes,
    discover_sidecar_paths,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    points_equal,
    remove_linked_shapes,
    resolve_sidecar_path,
    resolve_view_key,
    sync_save_sidecar,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class AnnotateConfig:
    """Configuration for interactive or headless annotation session."""

    images_dir: Path | None = None
    mesh_path: Path | None = None
    colmap_dir: Path | None = None
    annotations_dir: Path | None = None
    headless: bool = False
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: SplitName | None = None
    odm_dir: Path | None = None
    reconstruction_path: Path | None = None
    ortho_path: Path | None = None
    rectify_mode: RectifyMode = "none"

    def __post_init__(self) -> None:
        if self.odm_dir is not None:
            from raylabel._typed.odm import resolve_odm_paths

            paths = resolve_odm_paths(
                self.odm_dir,
                images_dir=self.images_dir,
                mesh_path=self.mesh_path,
                reconstruction_path=(
                    self.reconstruction_path
                    if self.reconstruction_path is not None
                    else self.colmap_dir
                ),
                annotations_dir=self.annotations_dir,
            )
            if self.images_dir is None:
                self.images_dir = paths.images_dir
            if self.mesh_path is None:
                self.mesh_path = paths.mesh_path
            if self.colmap_dir is None:
                self.colmap_dir = paths.reconstruction_path
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                self.annotations_dir = paths.annotations_dir
            if (
                self.ortho_path is None
                and paths.ortho_path is not None
                and paths.ortho_path.exists()
            ):
                self.ortho_path = paths.ortho_path

        if self.reconstruction_path is not None and self.colmap_dir is None:
            self.colmap_dir = self.reconstruction_path

        if self.images_dir is None or self.mesh_path is None or self.colmap_dir is None:
            raise ValueError(
                "AnnotateConfig requires 'images_dir', 'mesh_path', and 'colmap_dir' "
                "(or 'odm_dir' resolving them)."
            )


class RayLabelMainWindow(LabelmeMainWindow):
    """Subclass of Labelme MainWindow providing automated raycast polygon propagation."""

    def __init__(
        self,
        engine: RaycastingEngine,
        images_dir: Path,
        annotations_dir: Path | None = None,
        config_file: Path | None = None,
        config_overrides: dict[str, Any] | None = None,
        ortho_path: Path | None = None,
        task_type: TaskType = "segmentation",
    ) -> None:
        self.engine = engine
        self.images_dir = images_dir
        self.annotations_dir = annotations_dir
        self.ortho_path = ortho_path
        self.task_type = task_type
        self.engine.config.images_dir = images_dir
        self.auto_propagate_enabled: bool = False
        self.auto_accept_on_edit: bool = False
        self._is_loading_image: bool = False
        self._minimap_widget: Any = None
        self._file_filter_combo: Any = None
        self._file_filter_mode: str = "all"
        self._image_status_cache: dict[str, ImageStatus] = {}

        super().__init__(
            config_file=config_file,
            config_overrides=config_overrides,
            file_or_dir=str(images_dir),
            output_dir=str(annotations_dir) if annotations_dir is not None else None,
        )

        self._setup_raylabel_ui()

        self._connected = connect_canvas_signals(
            self,
            on_new_shape=self._on_shape_action,
            on_shape_moved=self._on_shape_action,
            on_selection_changed=self._on_selection_changed,
        )

    def _setup_raylabel_ui(self) -> None:
        """Initialize RayLabel interactive widgets, menus, and keyboard shortcuts."""
        init_mode = (
            str(getattr(self.engine.config, "rectify_mode", "none"))
            if hasattr(self.engine, "config")
            else "none"
        )
        self._minimap_widget = setup_raylabel_gui_widgets(
            window=self,
            engine=self.engine,
            ortho_path=self.ortho_path,
            on_select_view=self._select_image_by_name,
            on_toggle_auto_propagate=self.toggle_auto_propagate,
            on_propagate=self.propagate_active_labels,
            on_delete_linked=self.delete_selected_linked_shapes,
            on_clear_all=lambda: self.clear_propagated_shapes_dataset(only_unedited=False),
            on_clear_unedited=lambda: self.clear_propagated_shapes_dataset(only_unedited=True),
            images_dir=self.images_dir,
            annotations_dir=self.annotations_dir,
            on_accept_selected=self.accept_selected_shape,
            on_accept_all=self.accept_all_propagated_shapes,
            on_toggle_auto_accept_on_edit=self.toggle_auto_accept_on_edit,
            on_rectify_selected=self.rectify_selected_shape,
            on_change_rectify_mode=self.set_rectify_mode,
            initial_rectify_mode=init_mode,
        )
        self._file_filter_combo = setup_file_list_filter_widget(
            window=self,
            on_filter_changed=self._on_file_filter_changed,
        )
        self._build_image_status_cache()
        self._apply_file_list_filter()

    def _build_image_status_cache(self) -> None:
        """Scan sidecars and cache status for all loaded images."""
        self._image_status_cache.clear()
        loaded_raw: Any = getattr(self, "_loaded_image_paths", None)
        loaded: list[str] = []
        if isinstance(loaded_raw, Sequence):
            loaded = [str(x) for x in cast(Sequence[Any], loaded_raw)]
        elif self.images_dir and self.images_dir.exists():
            loaded = [p.name for p in self.images_dir.iterdir() if p.is_file()]

        for p_str in loaded:
            name = Path(p_str).name
            status = classify_image_file_status(
                name,
                images_dir=self.images_dir,
                annotations_dir=self.annotations_dir,
            )
            self._image_status_cache[name] = status
            self._image_status_cache[p_str] = status

    def _update_image_status(self, image_name: str, sidecar: Sidecar | None = None) -> None:
        """Update cached status for a single image."""
        name = Path(image_name).name
        if sidecar is not None:
            st = classify_sidecar_status(sidecar)
        else:
            st = classify_image_file_status(
                name,
                images_dir=self.images_dir,
                annotations_dir=self.annotations_dir,
            )
        self._image_status_cache[name] = st
        if self.images_dir:
            self._image_status_cache[str(self.images_dir / name)] = st

    def _update_file_filter_combo_counts(self) -> None:
        """Update dropdown menu labels with current category counts."""
        if self._file_filter_combo is None:
            return

        loaded_raw: Any = getattr(self, "_loaded_image_paths", None)
        if isinstance(loaded_raw, Sequence):
            names = [Path(str(x)).name for x in cast(Sequence[Any], loaded_raw)]
        else:
            names = list({Path(k).name for k in self._image_status_cache})

        total = len(names)
        unconf = sum(1 for n in names if self._image_status_cache.get(n) == "unconfirmed")
        lab = sum(1 for n in names if self._image_status_cache.get(n) == "labelled")
        unlab = sum(
            1 for n in names if self._image_status_cache.get(n, "unlabelled") == "unlabelled"
        )

        titles = [
            f"All Images ({total})",
            f"Unconfirmed Propagated / AI ({unconf})",
            f"Labelled ({lab})",
            f"Unlabelled ({unlab})",
        ]
        update_file_filter_combo_labels(self._file_filter_combo, titles)

    def _apply_file_list_filter(self, active_image_path: str | None = None) -> None:
        """Filter items in file_list QListWidget based on active status filter."""
        active_norm: str | None = None
        if active_image_path:
            active_norm = Path(active_image_path).name
        else:
            cur = get_active_image_path(self)
            if cur:
                active_norm = Path(cur).name

        mode = getattr(self, "_file_filter_mode", "all")

        def _is_visible(name: str) -> bool:
            st = self._image_status_cache.get(name, "unlabelled")
            if mode == "all":
                return True
            if mode == "unconfirmed":
                return st == "unconfirmed"
            if mode == "labelled":
                return st == "labelled"
            if mode == "unlabelled":
                return st == "unlabelled"
            return True

        apply_file_list_visibility(self, _is_visible, active_image_name=active_norm)
        self._update_file_filter_combo_counts()
        sync_fn = getattr(self, "_sync_navigation_actions", None)
        if callable(sync_fn):
            sync_fn()

    def _on_file_filter_changed(self, index: int, text: str) -> None:
        """Handle dropdown selection change."""
        modes = ["all", "unconfirmed", "labelled", "unlabelled"]
        if 0 <= index < len(modes):
            self._file_filter_mode = modes[index]
        else:
            self._file_filter_mode = "all"
        self._apply_file_list_filter()

    def _refresh_file_list(self) -> None:
        """Intercept Labelme _refresh_file_list to re-apply RayLabel status filters."""
        super_fn = getattr(super(), "_refresh_file_list", None)
        if callable(super_fn):
            super_fn()
        if hasattr(self, "_image_status_cache"):
            self._build_image_status_cache()
            self._apply_file_list_filter()

    def _get_neighbor_image_path(self, *, step: int) -> str | None:
        """Return next or previous visible non-hidden image in the file list."""
        match_fn: Any = getattr(self, "_matches_file_search", None)
        search_filter: Callable[[str], bool] | None = (
            (lambda p: bool(match_fn(p))) if callable(match_fn) else None
        )
        res = find_neighbor_visible_image_path(
            self,
            step=step,
            matches_search_fn=search_filter,
        )
        if res is not None:
            return res
        super_fn = getattr(super(), "_get_neighbor_image_path", None)
        if callable(super_fn):
            ret: Any = super_fn(step=step)  # type: ignore[misc]
            return cast(str | None, ret)
        return None

    def _select_image_by_name(self, image_name: str) -> None:
        """Switch active image in Labelme to the chosen view."""
        select_image_in_labelme(self, image_name, self.images_dir)

    def _load_file(self, *args: Any, **kwargs: Any) -> bool:
        """Intercept Labelme _load_file to notify mini-map and refresh file list filters."""
        filename = kwargs.get("image_or_label_path")
        if not filename and args:
            filename = str(args[0])
            kwargs["image_or_label_path"] = filename
            args = ()

        self._is_loading_image = True
        try:
            res: bool = super()._load_file(**kwargs)
        finally:
            self._is_loading_image = False

        fn_str: str = f"{filename}" if filename is not None else ""
        if fn_str:
            notify_minimap_active_image(self._minimap_widget, fn_str)
            self._reselect_linked_shape_if_present()
            self._apply_file_list_filter(active_image_path=fn_str)
        return res

    def loadFile(self, *args: Any, **kwargs: Any) -> bool:  # noqa: N802
        """Intercept Labelme loadFile to notify mini-map and refresh file list filters."""
        filename = kwargs.get("image_or_label_path")
        if not filename and args:
            filename = str(args[0])
            kwargs["image_or_label_path"] = filename
            args = ()

        self._is_loading_image = True
        try:
            res: bool = super().loadFile(*args, **kwargs)
        finally:
            self._is_loading_image = False

        fn_str: str = f"{filename}" if filename is not None else ""
        if fn_str:
            notify_minimap_active_image(self._minimap_widget, fn_str)
            self._reselect_linked_shape_if_present()
            self._apply_file_list_filter(active_image_path=fn_str)
        return res

    def _reselect_linked_shape_if_present(self) -> None:
        """If a feature with link_id was selected on a previous view, re-select it on new view."""
        if self._minimap_widget is None:
            return
        link_id = getattr(self._minimap_widget, "selected_feature_link_id", None)
        if not link_id:
            return
        canvas: Any = get_canvas(self)
        if canvas is None:
            return
        shapes: list[Any] = get_canvas_shapes(self)
        for s in shapes:
            poly = extract_polygon_shape(s)
            if poly is not None and poly.link_id == link_id:
                if hasattr(canvas, "select_shapes") and callable(canvas.select_shapes):
                    canvas.select_shapes(shapes=[s])
                elif hasattr(canvas, "selected_shapes"):
                    canvas.selected_shapes = [s]
                    if hasattr(canvas, "update") and callable(canvas.update):
                        canvas.update()
                break

    def _resolve_view_name(self, image_path: Path) -> str | None:
        return resolve_view_key(self.engine.views, image_path)

    def toggle_auto_propagate(self, enabled: bool) -> None:
        self.auto_propagate_enabled = bool(enabled)
        msg = f"RayLabel: Auto-propagate {'ON' if enabled else 'OFF'}"
        self._show_status(msg)

    def toggle_auto_accept_on_edit(self, enabled: bool) -> None:
        self.auto_accept_on_edit = bool(enabled)
        msg = f"RayLabel: Auto-accept on edit {'ON' if enabled else 'OFF'}"
        self._show_status(msg)

    def accept_selected_shape(self) -> None:
        """Accept currently selected propagated shape as verified (shortcut 'V')."""
        shape = get_selected_canvas_shape(self)
        if shape is None:
            self._show_status(
                "RayLabel: No shape selected to accept (select a shape or press Shift+V)"
            )
            return

        flags_raw: Any = getattr(shape, "flags", None)
        if not isinstance(flags_raw, dict):
            flags_raw = {}
            shape.flags = flags_raw

        flags_dict = cast(dict[str, Any], flags_raw)
        label = str(getattr(shape, "label", "shape"))
        flags_dict["propagated"] = False
        flags_dict["prelabeled"] = False
        flags_dict["audit_fn_candidate"] = False
        flags_dict["accepted"] = True
        flags_dict["edited"] = True

        refresh_canvas_window(self)
        self._save_active_canvas_to_sidecar()
        self._show_status(f"RayLabel: Accepted shape '{label}' as verified solid annotation")
        if self._minimap_widget is not None and hasattr(self._minimap_widget, "refresh_filter"):
            self._minimap_widget.refresh_filter()

    def accept_all_propagated_shapes(self) -> None:
        """Accept all propagated shapes on the current image as verified (shortcut 'Shift+V')."""
        shapes = get_canvas_shapes(self)
        count = 0
        for s in shapes:
            flags_raw: Any = getattr(s, "flags", None)
            if isinstance(flags_raw, dict):
                flags_dict = cast(dict[str, Any], flags_raw)
                is_candidate = (
                    bool(flags_dict.get("propagated"))
                    or bool(flags_dict.get("prelabeled"))
                    or bool(flags_dict.get("audit_fn_candidate"))
                )
                if is_candidate and not bool(flags_dict.get("accepted")):
                    flags_dict["propagated"] = False
                    flags_dict["prelabeled"] = False
                    flags_dict["audit_fn_candidate"] = False
                    flags_dict["accepted"] = True
                    flags_dict["edited"] = True
                    count += 1

        if count > 0:
            refresh_canvas_window(self)
            self._save_active_canvas_to_sidecar()
            self._show_status(
                f"RayLabel: Accepted {count} candidate/propagated shape(s) on active image"
            )
            if self._minimap_widget is not None and hasattr(self._minimap_widget, "refresh_filter"):
                self._minimap_widget.refresh_filter()
        else:
            self._show_status("RayLabel: No unaccepted candidate shapes on current image")

    def set_rectify_mode(self, mode: str) -> None:
        """Update rectification mode for oblique/sideways bounding box propagation."""
        mode_typed: RectifyMode = "none"
        if mode in ("none", "depth", "depth+patch"):
            mode_typed = mode
        self.engine.config.rectify_mode = mode_typed
        self._show_status(f"Oblique rectification mode set to: {mode_typed}")

    def rectify_selected_shape(self) -> None:
        """Rectify / snap selected propagated shape on active view (shortcut 'R')."""
        selected_shape = get_selected_canvas_shape(self)
        if selected_shape is None:
            self._show_status("No shape selected to rectify (select a shape and press R)")
            return

        poly = extract_polygon_shape(selected_shape)
        if poly is None:
            return

        active_path_str = get_active_image_path(self)
        if not active_path_str:
            return
        target_name = self._resolve_view_name(Path(active_path_str))
        if target_name is None:
            return

        source_name: str | None = poly.source_image
        source_poly: PolygonShape | None = None

        if source_name is not None:
            source_sc_p = resolve_sidecar_path(
                source_name,
                images_dir=self.images_dir,
                annotations_dir=self.annotations_dir,
            )
            if source_sc_p.is_file():
                try:
                    source_sc = load_sidecar(source_sc_p)
                    for p in source_sc.polygons:
                        if (poly.link_id and p.link_id == poly.link_id) or (
                            not p.propagated and p.label == poly.label
                        ):
                            source_poly = p
                            break
                except Exception:
                    pass
        elif poly.link_id is not None:
            for sc_p in discover_sidecar_paths(self.images_dir, self.annotations_dir):
                try:
                    sc = load_sidecar(sc_p)
                    for p in sc.polygons:
                        if p.link_id == poly.link_id and (not p.propagated or source_poly is None):
                            source_poly = p
                            v_key = resolve_view_key(self.engine.views, Path(sc.image_path))
                            if v_key is not None:
                                source_name = v_key
                            if not p.propagated:
                                break
                except Exception:
                    continue
                if source_poly is not None and not source_poly.propagated:
                    break

        if source_name is not None:
            resolved_source = resolve_view_key(self.engine.views, Path(source_name))
            if resolved_source is not None:
                source_name = resolved_source

        rectified_poly, (dx, dy) = self.engine.rectify_shape_on_target(
            target_name=target_name,
            target_poly=poly,
            source_name=source_name,
            source_poly=source_poly,
            images_dir=self.images_dir,
        )

        update_canvas_shape_points(selected_shape, rectified_poly.points)
        if hasattr(selected_shape, "flags") and isinstance(
            getattr(selected_shape, "flags", None), dict
        ):
            cast(dict[str, Any], selected_shape.flags)["edited"] = True

        self._save_active_canvas_to_sidecar()
        refresh_canvas_window(self)
        self._show_status(
            f"Rectified shape '{poly.label}' on {target_name} (shift dx={dx:+.1f}px, dy={dy:+.1f}px)"
        )

    def _on_selection_changed(self, *args: Any) -> None:
        if getattr(self, "_is_loading_image", False):
            # Ignore transient shape de-selection events during image loading/file switching
            return

        # Check if selected shapes were passed directly via args[0]
        shape: Any = None
        if len(args) > 0:
            first_arg: Any = args[0]
            if isinstance(first_arg, (list, tuple)):
                items = cast(Sequence[Any], first_arg)
                if len(items) > 0:
                    shape = items[0]
        if shape is None:
            shape = get_selected_canvas_shape(self)

        if shape is not None and self._minimap_widget is not None:
            poly = extract_polygon_shape(shape)
            if poly is not None and hasattr(self._minimap_widget, "update_selected_feature"):
                pts = np.asarray(poly.points, dtype=np.float64)
                active_p = get_active_image_path(self)
                v_key = resolve_view_key(self.engine.views, Path(active_p)) if active_p else None
                self._minimap_widget.update_selected_feature(
                    points=pts,
                    link_id=poly.link_id,
                    label=poly.label,
                    source_view=v_key,
                )
        elif self._minimap_widget is not None and hasattr(
            self._minimap_widget, "update_selected_feature"
        ):
            self._minimap_widget.update_selected_feature(points=None, link_id=None)

    def _save_active_canvas_to_sidecar(self) -> None:
        """Persist current canvas shapes to disk."""
        active_path_str = get_active_image_path(self)
        if not active_path_str:
            return
        active_path = Path(active_path_str)
        sidecar_path = resolve_sidecar_path(
            active_path.name,
            images_dir=self.images_dir,
            annotations_dir=self.annotations_dir,
        )
        save_writer = getattr(self, "_save_writer", None)
        if save_writer is not None and hasattr(save_writer, "discard_pending"):
            with contextlib.suppress(Exception):
                save_writer.discard_pending()
        wait_fn = getattr(self, "_wait_for_save", None)
        if callable(wait_fn):
            with contextlib.suppress(Exception):
                wait_fn()

        canvas_shapes = get_canvas_shapes(self)
        poly_shapes: list[PolygonShape] = []
        for s in canvas_shapes:
            p = extract_polygon_shape(s)
            if p is not None:
                poly_shapes.append(p)

        width, height = 0, 0
        view_name = self._resolve_view_name(active_path)
        if view_name is not None and view_name in self.engine.views:
            v = self.engine.views[view_name]
            width, height = v.intrinsics.width, v.intrinsics.height
        sidecar_data = load_or_create_sidecar(sidecar_path, active_path, width, height)
        sidecar_data.polygons = poly_shapes
        sync_save_sidecar(
            sidecar=sidecar_data,
            primary_path=sidecar_path,
            images_dir=self.images_dir,
            annotations_dir=self.annotations_dir,
        )
        if hasattr(self, "_label_file_path"):
            with contextlib.suppress(Exception):
                self._label_file_path = str(sidecar_path)
        mark_clean_fn = getattr(self, "mark_clean", None)
        if callable(mark_clean_fn):
            with contextlib.suppress(Exception):
                mark_clean_fn()
        self._update_image_status(active_path.name, sidecar=sidecar_data)
        self._update_file_filter_combo_counts()

    def _reload_active_image(self) -> None:
        """Reload the currently active image in Labelme without unsaved-change prompts."""
        active_p = get_active_image_path(self)
        if not active_p:
            return
        save_writer = getattr(self, "_save_writer", None)
        if save_writer is not None and hasattr(save_writer, "discard_pending"):
            with contextlib.suppress(Exception):
                save_writer.discard_pending()
        mark_clean_fn = getattr(self, "mark_clean", None)
        if callable(mark_clean_fn):
            with contextlib.suppress(Exception):
                mark_clean_fn()
        load_fn = getattr(self, "_load_file", None) or getattr(self, "loadFile", None)
        if callable(load_fn):
            try:
                load_fn(image_or_label_path=active_p)
            except TypeError:
                with contextlib.suppress(Exception):
                    load_fn(active_p)

    def _refresh_minimap_after_mutation(self, clear_selected: bool = False) -> None:
        """Clear selected feature if requested and refresh the Orthophoto Mini-Map."""
        if self._minimap_widget is None:
            return
        if clear_selected and hasattr(self._minimap_widget, "update_selected_feature"):
            with contextlib.suppress(Exception):
                self._minimap_widget.update_selected_feature(points=None, link_id=None)
        if hasattr(self._minimap_widget, "refresh_filter"):
            with contextlib.suppress(Exception):
                self._minimap_widget.refresh_filter()

    def _show_status(self, msg: str) -> None:
        show_status_message(self, msg)
        logger.info(msg)

    def _on_shape_action(self) -> None:
        """Handle canvas shape creation or movement."""
        canvas_shapes = get_canvas_shapes(self)
        for shape in canvas_shapes:
            poly = extract_polygon_shape(shape)
            if (
                poly is not None
                and poly.propagated
                and hasattr(shape, "flags")
                and isinstance(getattr(shape, "flags", None), dict)
            ):
                flags_dict = cast(dict[str, bool], shape.flags)
                flags_dict["edited"] = True
                if self.auto_accept_on_edit:
                    flags_dict["propagated"] = False
                    flags_dict["accepted"] = True

        if self.auto_accept_on_edit:
            refresh_canvas_window(self)
            self._save_active_canvas_to_sidecar()

        if not self.auto_propagate_enabled:
            return

        self._propagate_current_view(force=False)

    def propagate_active_labels(self) -> None:
        """On-demand propagation of current view labels to overlapping views (shortcut 'P')."""
        self._propagate_current_view(force=True)

    def _propagate_current_view(self, force: bool = False) -> None:
        active_path_str = get_active_image_path(self)
        if not active_path_str:
            return
        active_path = Path(active_path_str)
        source_name = self._resolve_view_name(active_path)
        if source_name is None:
            return

        manifest = None
        allowed_images = None
        src_split = None
        if self.engine.config.split_file is not None:
            from raylabel.training.spatial_split import load_spatial_split

            manifest = load_spatial_split(self.engine.config.split_file)
            allowed_images = manifest.active_images(self.engine.config.split)
            if source_name in manifest.buffer_excluded_images or source_name not in allowed_images:
                self._show_status(
                    f"Skipping propagation: {source_name} is in buffer or excluded split"
                )
                return
            src_split = manifest.split_for_image(source_name)
            if src_split is None or src_split == "buffer":
                return

        canvas_shapes = get_canvas_shapes(self)
        propagated_count = 0
        target_views_updated: set[str] = set()

        for shape in canvas_shapes:
            poly = extract_polygon_shape(shape)
            if poly is None:
                continue
            if poly.propagated and not force:
                continue
            if poly.propagated and not poly.edited:
                continue

            propagated = self.engine.propagate_polygon(source_name, poly)
            if poly.link_id is not None and poly.group_id is not None:
                update_canvas_shape_metadata(shape, poly.link_id, poly.group_id)

            # Atomically update target JSON sidecars
            for target_name, target_shapes in propagated.items():
                if not target_shapes:
                    continue
                if manifest is not None and src_split is not None:
                    tgt_split = manifest.split_for_image(target_name)
                    if tgt_split != src_split:
                        continue
                target_view = self.engine.views[target_name]
                target_img_p = self.images_dir / target_name
                target_sc_p = resolve_sidecar_path(
                    target_name,
                    images_dir=self.images_dir,
                    annotations_dir=self.annotations_dir,
                )
                target_sc = load_or_create_sidecar(
                    target_sc_p,
                    target_img_p,
                    width=target_view.width,
                    height=target_view.height,
                )
                assert poly.link_id is not None
                merge_propagated(target_sc, poly.link_id, target_shapes)
                sync_save_sidecar(
                    target_sc,
                    target_sc_p,
                    images_dir=self.images_dir,
                    annotations_dir=self.annotations_dir,
                )
                self._update_image_status(target_name, sidecar=target_sc)
                target_views_updated.add(target_name)
                propagated_count += len(target_shapes)

            # Persist updated link_id and group_id on source sidecar
            source_sc_p = resolve_sidecar_path(
                active_path.name,
                images_dir=self.images_dir,
                annotations_dir=self.annotations_dir,
            )
            if source_sc_p.exists():
                try:
                    source_sc = load_sidecar(source_sc_p)
                    updated = False
                    for p in source_sc.polygons:
                        if (
                            not p.propagated
                            and p.link_id is None
                            and points_equal(p.points, poly.points, tol=1.0)
                        ):
                            p.link_id = poly.link_id
                            p.group_id = poly.group_id
                            updated = True
                    if updated:
                        sync_save_sidecar(
                            source_sc,
                            source_sc_p,
                            images_dir=self.images_dir,
                            annotations_dir=self.annotations_dir,
                        )
                except Exception:
                    logger.debug("Could not sync source sidecar %s", source_sc_p, exc_info=True)

        if canvas_shapes:
            self._save_active_canvas_to_sidecar()

        refresh_canvas_window(self)
        self._refresh_minimap_after_mutation(clear_selected=False)
        if target_views_updated:
            self._apply_file_list_filter()
            self._show_status(
                f"Propagated {propagated_count} shape(s) across {len(target_views_updated)} view(s)"
            )

    def delete_selected_shapes(self) -> None:
        """Delete selected shape(s) on active canvas; if Auto-Prop is on, remove unaccepted linked copies."""
        selected = get_selected_canvas_shapes(self)
        deleted_polys: list[PolygonShape] = []
        for s in selected:
            p = extract_polygon_shape(s)
            if p is not None:
                deleted_polys.append(p)

        with contextlib.suppress(Exception):
            super().delete_selected_shapes()
        remove_shapes_from_canvas(self, selected)
        self._save_active_canvas_to_sidecar()

        linked_removed = 0
        views_modified = 0
        if self.auto_propagate_enabled and deleted_polys:
            active_path_str = get_active_image_path(self)
            active_sc_p: Path | None = None
            if active_path_str:
                active_sc_p = resolve_sidecar_path(
                    Path(active_path_str).name,
                    images_dir=self.images_dir,
                    annotations_dir=self.annotations_dir,
                )
            sidecar_paths = discover_sidecar_paths(self.images_dir, self.annotations_dir)
            for sc_p in sidecar_paths:
                if active_sc_p is not None and sc_p.resolve() == active_sc_p.resolve():
                    continue
                try:
                    sc = load_sidecar(sc_p)
                    sc_removed = 0
                    for dp in deleted_polys:
                        if dp.link_id is not None or dp.group_id is not None:
                            sc_removed += remove_linked_shapes(
                                sc,
                                dp.link_id,
                                preserve_accepted_or_edited=True,
                                group_id=dp.group_id,
                            )
                    if sc_removed > 0:
                        linked_removed += sc_removed
                        views_modified += 1
                        sync_save_sidecar(
                            sc,
                            sc_p,
                            images_dir=self.images_dir,
                            annotations_dir=self.annotations_dir,
                        )
                        self._update_image_status(sc_p.name, sidecar=sc)
                except Exception:
                    logger.debug(
                        "Failed removing auto-propagated shape from %s", sc_p, exc_info=True
                    )

        self._refresh_minimap_after_mutation(clear_selected=True)
        self._build_image_status_cache()
        self._apply_file_list_filter()
        if linked_removed > 0:
            self._show_status(
                f"Deleted shape and {linked_removed} unconfirmed propagated copy/copies across {views_modified} view(s)"
            )

    def delete_selected_linked_shapes(self) -> None:
        """Delete the selected shape and all linked copies across views (Shift+Delete)."""
        selected_shape = get_selected_canvas_shape(self)
        if selected_shape is None:
            self._show_status("No shape selected to delete linked copies")
            return

        poly = extract_polygon_shape(selected_shape)
        if poly is None or (poly.link_id is None and poly.group_id is None):
            self._show_status("Selected shape has no raylabel link_id")
            return

        link_id = poly.link_id
        group_id = poly.group_id

        # Also remove matching shapes from the live active canvas
        canvas_shapes = get_canvas_shapes(self)
        matching_canvas_shapes: list[Any] = [selected_shape]
        for s in canvas_shapes:
            p = extract_polygon_shape(s)
            if p is not None and (
                (link_id is not None and p.link_id == link_id)
                or (group_id is not None and p.group_id == group_id)
            ):
                matching_canvas_shapes.append(s)
        remove_shapes_from_canvas(self, matching_canvas_shapes)

        sidecar_paths = discover_sidecar_paths(self.images_dir, self.annotations_dir)
        total_deleted = 0
        for sc_p in sidecar_paths:
            try:
                sc = load_sidecar(sc_p)
                removed = remove_linked_shapes(
                    sc,
                    link_id,
                    preserve_accepted_or_edited=False,
                    group_id=group_id,
                )
                if removed > 0:
                    total_deleted += removed
                    sync_save_sidecar(
                        sc,
                        sc_p,
                        images_dir=self.images_dir,
                        annotations_dir=self.annotations_dir,
                    )
            except Exception:
                logger.debug("Failed removing linked shape from %s", sc_p, exc_info=True)

        self._reload_active_image()
        self._refresh_minimap_after_mutation(clear_selected=True)
        self._build_image_status_cache()
        self._apply_file_list_filter()
        link_label = link_id[:8] if link_id else str(group_id)
        self._show_status(f"Deleted {total_deleted} linked shape(s) for link {link_label}")

    def clear_propagated_shapes_dataset(self, only_unedited: bool = False) -> None:
        """Clear all propagated shapes (or only unedited ones) across the entire dataset."""
        # Remove matching propagated shapes from live active canvas
        canvas_shapes = get_canvas_shapes(self)
        to_remove: list[Any] = []
        for s in canvas_shapes:
            p = extract_polygon_shape(s)
            if p is not None and p.propagated:
                if p.accepted or (only_unedited and p.edited):
                    continue
                to_remove.append(s)
        if to_remove:
            remove_shapes_from_canvas(self, to_remove)

        sidecar_paths = discover_sidecar_paths(self.images_dir, self.annotations_dir)
        total_removed = 0
        views_modified = 0
        for sc_p in sidecar_paths:
            try:
                sc = load_sidecar(sc_p)
                removed = clear_propagated_shapes(sc, only_unedited=only_unedited)
                if removed > 0:
                    total_removed += removed
                    views_modified += 1
                    sync_save_sidecar(
                        sc,
                        sc_p,
                        images_dir=self.images_dir,
                        annotations_dir=self.annotations_dir,
                    )
            except Exception:
                logger.debug("Failed clearing propagated shapes from %s", sc_p, exc_info=True)

        self._reload_active_image()
        self._refresh_minimap_after_mutation(clear_selected=True)
        self._build_image_status_cache()
        self._apply_file_list_filter()
        mode_str = "unedited" if only_unedited else "all"
        self._show_status(
            f"Cleared {total_removed} {mode_str} propagated shape(s) across {views_modified} views"
        )


def launch_app(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None = None,
    headless: bool = False,
    ortho_path: Path | None = None,
    task_type: TaskType = "segmentation",
    rectify_mode: RectifyMode = "none",
) -> int:
    """Launch the RayLabel annotation GUI, or run batch propagation if headless.

    Args:
        engine: RaycastingEngine instance.
        images_dir: Directory containing input images.
        annotations_dir: Directory for sidecar JSONs (defaults to images_dir).
        headless: If True, bypass GUI and run offline batch dataset propagation.
        ortho_path: Optional path to georeferenced orthophoto for mini-map view.
        task_type: Annotation task type ('segmentation' or 'bbox').
        rectify_mode: Oblique/sideways rectification mode ('none', 'depth', 'depth+patch').

    Returns:
        0 on success.
    """
    engine.config.rectify_mode = rectify_mode
    engine.config.images_dir = images_dir

    if headless or not is_gui_available():
        summary = propagate_dataset(
            engine=engine,
            images_dir=images_dir,
            annotations_dir=annotations_dir,
            ortho_path=ortho_path,
            task_type=task_type,
            rectify_mode=engine.config.rectify_mode,
        )
        logger.info("Propagated dataset in headless mode: %s", summary)
        return 0

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    window = RayLabelMainWindow(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho_path,
        task_type=task_type,
    )
    window.show()
    res = app.exec() if hasattr(app, "exec") and callable(app.exec) else app.exec_()
    return int(res)


def launch_annotator(config: AnnotateConfig) -> int:
    """Launch the RayLabel annotation GUI, or run batch propagation if headless.

    Constructs a PropagationConfig with task_type=config.task_type, builds the
    RaycastingEngine from the mesh and reconstruction, and launches the app.

    Args:
        config: AnnotateConfig instance.

    Returns:
        0 on success, or non-zero exit code.
    """
    assert config.images_dir is not None
    assert config.mesh_path is not None
    assert config.colmap_dir is not None

    prop_config = PropagationConfig(
        task_type=config.task_type,
        split_file=config.split_file,
        split=config.split,
        rectify_mode=config.rectify_mode,
        images_dir=config.images_dir,
    )

    engine = RaycastingEngine.from_files(
        mesh_path=config.mesh_path,
        colmap_dir=config.colmap_dir,
        config=prop_config,
    )
    return launch_app(
        engine=engine,
        images_dir=config.images_dir,
        annotations_dir=config.annotations_dir,
        headless=config.headless,
        ortho_path=config.ortho_path,
        task_type=config.task_type,
        rectify_mode=config.rectify_mode,
    )
