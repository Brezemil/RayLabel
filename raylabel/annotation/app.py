"""Labelme GUI application integrated with RayLabel raycasting engine."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from raylabel._typed.labelme_gui import (
    LabelmeMainWindow,
    QApplication,
    connect_canvas_signals,
    extract_polygon_shape,
    get_active_image_path,
    get_canvas_shapes,
    is_gui_available,
    refresh_canvas_window,
    update_canvas_shape_metadata,
)
from raylabel.annotation.raycaster import (
    PropagationConfig,
    RaycastingEngine,
    SplitName,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    TaskType,
    load_or_create_sidecar,
    load_sidecar,
    merge_propagated,
    points_equal,
    resolve_sidecar_path,
    resolve_view_key,
    sync_save_sidecar,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class AnnotateConfig:
    """Configuration for interactive or headless annotation session."""

    images_dir: Path
    mesh_path: Path
    colmap_dir: Path
    annotations_dir: Path | None = None
    headless: bool = False
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: SplitName | None = None


class RayLabelMainWindow(LabelmeMainWindow):
    """Subclass of Labelme MainWindow providing automated raycast polygon propagation."""

    def __init__(
        self,
        engine: RaycastingEngine,
        images_dir: Path,
        annotations_dir: Path | None = None,
        config_file: Path | None = None,
        config_overrides: dict[str, Any] | None = None,
    ) -> None:
        self.engine = engine
        self.images_dir = images_dir
        self.annotations_dir = annotations_dir
        super().__init__(
            config_file=config_file,
            config_overrides=config_overrides,
            file_or_dir=str(images_dir),
            output_dir=str(annotations_dir) if annotations_dir is not None else None,
        )
        self._connected = connect_canvas_signals(
            self,
            on_new_shape=self._on_shape_action,
            on_shape_moved=self._on_shape_action,
        )

    def _resolve_view_name(self, image_path: Path) -> str | None:
        return resolve_view_key(self.engine.views, image_path)

    def _on_shape_action(self) -> None:
        """Handle canvas shape creation or modification."""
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
                return
            src_split = manifest.split_for_image(source_name)
            if src_split is None or src_split == "buffer":
                return

        canvas_shapes = get_canvas_shapes(self)
        for shape in canvas_shapes:
            poly = extract_polygon_shape(shape)
            if poly is None or poly.propagated:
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

            # Persist updated link_id and group_id on source sidecar if on disk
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

        refresh_canvas_window(self)


def launch_app(
    engine: RaycastingEngine,
    images_dir: Path,
    annotations_dir: Path | None = None,
    headless: bool = False,
) -> int:
    """Launch the RayLabel annotation GUI, or run batch propagation if headless.

    Args:
        engine: RaycastingEngine instance.
        images_dir: Directory containing input images.
        annotations_dir: Directory for sidecar JSONs (defaults to images_dir).
        headless: If True, bypass GUI and run offline batch dataset propagation.

    Returns:
        0 on success.
    """
    if headless or not is_gui_available():
        summary = propagate_dataset(
            engine=engine,
            images_dir=images_dir,
            annotations_dir=annotations_dir,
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
    )
    window.show()
    res = app.exec() if hasattr(app, "exec") and callable(app.exec) else app.exec_()
    return int(res)


def launch_annotator(config: AnnotateConfig) -> int:
    """Launch the RayLabel annotation GUI, or run batch propagation if headless.

    Constructs a PropagationConfig with task_type=config.task_type, builds the
    RaycastingEngine from the mesh and COLMAP reconstruction, and launches the app.

    Args:
        config: AnnotateConfig instance.

    Returns:
        0 on success, or non-zero exit code.
    """
    prop_config = PropagationConfig(
        task_type=config.task_type,
        split_file=config.split_file,
        split=config.split,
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
    )
