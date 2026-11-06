# pyright: reportPrivateUsage=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
"""Unit tests for OrthophotoMiniMapWidget, Labelme GUI integration, and in-GUI propagation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from raylabel._typed.labelme_gui import HAS_QT
from raylabel._typed.minimap_widget import OrthophotoMiniMapWidget
from raylabel._typed.raster import write_image
from raylabel.annotation.app import AnnotateConfig, RayLabelMainWindow, launch_annotator
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    PolygonShape,
    load_sidecar,
    sync_save_sidecar,
)
from raylabel.photogrammetry.sample_data import generate_synthetic_drone_dataset


def test_annotate_config_odm_ortho_resolution(tmp_path: Path) -> None:
    """Test AnnotateConfig auto-resolving ortho_path from odm_dir."""
    odm_dir = tmp_path / "odm_proj"
    images_dir = odm_dir / "images"
    images_dir.mkdir(parents=True)
    mesh_path = odm_dir / "odm_meshing" / "odm_mesh.ply"
    mesh_path.parent.mkdir(parents=True)
    mesh_path.write_bytes(b"ply\n")
    rec_path = odm_dir / "opensfm" / "reconstruction.json"
    rec_path.parent.mkdir(parents=True)
    rec_path.write_text("{}", encoding="utf-8")
    ortho_path = odm_dir / "odm_orthophoto" / "odm_orthophoto.tif"
    ortho_path.parent.mkdir(parents=True)
    ortho_path.write_bytes(b"fake_tif")

    config = AnnotateConfig(odm_dir=odm_dir)
    assert config.images_dir == images_dir
    assert config.mesh_path == mesh_path
    assert config.colmap_dir == rec_path
    assert config.ortho_path == ortho_path


def test_minimap_widget_geometry_and_cycle(tmp_path: Path) -> None:
    """Test OrthophotoMiniMapWidget footprint projection, viewport bounds, and layer cycling."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=4, image_size=128)

    engine = RaycastingEngine.from_files(
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
    )

    # Fake orthophoto
    ortho_p = tmp_path / "fake_ortho.png"
    fake_rgb = np.full((100, 100, 3), 120, dtype=np.uint8)
    write_image(ortho_p, fake_rgb)

    widget = OrthophotoMiniMapWidget(
        engine=engine,
        ortho_path=ortho_p,
    )
    assert widget.engine is engine
    assert len(widget.view_footprints) >= 4

    # Select active view
    first_view = next(iter(engine.views.keys()))
    widget.set_active_image(first_view)
    assert widget.active_image == first_view

    # Viewport bounds
    bounds = widget.get_viewport_bounds()
    assert len(bounds) == 4
    assert bounds[0] < bounds[2]
    assert bounds[1] < bounds[3]

    # Coordinate transform round-trip
    px, py = widget.utm_to_pixel(bounds[0], bounds[1], bounds)
    assert abs(px - 0.0) < 1.0
    assert abs(py - float(widget.height())) < 1.0

    # Layer cycling
    n_over = len(widget.overlapping_views)
    if n_over > 0:
        widget.cycle_layer_index = 1
        assert widget.cycle_layer_index == 1

        selected_events: list[str] = []

        def _on_image_selected(name: str) -> None:
            selected_events.append(str(name))

        if widget.image_selected is not None:
            widget.image_selected.connect(_on_image_selected)

        # Test key press (Enter) triggering layer selection
        from PySide6.QtGui import QKeyEvent

        key_event = QKeyEvent(
            QKeyEvent.Type.KeyPress,
            int(Qt.Key.Key_Return),
            Qt.KeyboardModifier.NoModifier,
        )
        widget.keyPressEvent(key_event)
        if widget.image_selected is not None:
            assert len(selected_events) == 1
            assert selected_events[0] == widget.overlapping_views[0][0]


def test_raylabel_main_window_propagation_actions(tmp_path: Path) -> None:
    """Test RayLabelMainWindow in-GUI propagation, toggle, delete linked, and clear methods."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=4, image_size=128)

    engine = RaycastingEngine.from_files(
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
    )

    images_dir = res["images"]
    ann_dir = res["annotations"]

    window = RayLabelMainWindow(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=ann_dir,
        ortho_path=None,
        task_type="segmentation",
    )

    # 1. Toggle auto-propagate
    assert not window.auto_propagate_enabled
    window.toggle_auto_propagate(True)
    assert window.auto_propagate_enabled
    window.toggle_auto_propagate(False)
    assert not window.auto_propagate_enabled

    # 2. Add sample propagated and manual sidecars
    first_img = next(iter(sorted(images_dir.glob("*.jpg"))))
    sc_p = ann_dir / f"{first_img.stem}.json"
    sc = load_sidecar(sc_p)

    manual_shape = PolygonShape(
        label="roof",
        points=np.array([[10.0, 10.0], [30.0, 10.0], [30.0, 30.0], [10.0, 30.0]], dtype=np.float64),
        flags={"manual": True},
    )
    prop_shape = PolygonShape(
        label="roof",
        points=np.array([[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]], dtype=np.float64),
        flags={"propagated": True},
        link_id="link_test_999",
    )
    sc.polygons = [manual_shape, prop_shape]
    sync_save_sidecar(sc, sc_p, images_dir=images_dir, annotations_dir=ann_dir)

    # 3. Test clear unedited propagated
    window.clear_propagated_shapes_dataset(only_unedited=True)
    sc_after = load_sidecar(sc_p)
    assert len(sc_after.polygons) == 1
    assert sc_after.polygons[0].label == "roof"
    assert not sc_after.polygons[0].propagated

    # 4. Test delete linked shapes across dataset
    sc_after.polygons.append(prop_shape)
    sync_save_sidecar(sc_after, sc_p, images_dir=images_dir, annotations_dir=ann_dir)

    # Mock selection of shape
    class MockShape:
        def __init__(self) -> None:
            self.label = "roof"
            self.shape_type = "polygon"
            self.points = [[40.0, 40.0], [60.0, 40.0], [60.0, 60.0], [40.0, 60.0]]
            self.flags = {"propagated": True}
            self.other_data = {"raylabel": {"link_id": "link_test_999"}}

    canvas = getattr(window, "canvas", None)
    if canvas is not None:
        canvas.selectedShape = MockShape()
        window.delete_selected_linked_shapes()
        sc_final = load_sidecar(sc_p)
        assert "link_test_999" not in [p.link_id for p in sc_final.polygons]


def test_launch_annotator_headless(tmp_path: Path) -> None:
    """Test launch_annotator runs batch propagation cleanly when headless=True."""
    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=4, image_size=128)

    config = AnnotateConfig(
        images_dir=res["images"],
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
        annotations_dir=res["annotations"],
        headless=True,
    )
    exit_code = launch_annotator(config)
    assert exit_code == 0
