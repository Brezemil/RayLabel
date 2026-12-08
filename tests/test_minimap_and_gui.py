# pyright: reportPrivateUsage=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportAttributeAccessIssue=false
"""Unit tests for OrthophotoMiniMapWidget, Labelme GUI integration, and in-GUI propagation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from raylabel._typed.labelme_gui import HAS_QT, get_canvas
from raylabel._typed.minimap_widget import OrthophotoMiniMapWidget
from raylabel._typed.raster import write_image
from raylabel.annotation.app import AnnotateConfig, RayLabelMainWindow, launch_annotator
from raylabel.annotation.raycaster import RaycastingEngine
from raylabel.annotation.sidecar import (
    PolygonShape,
    load_or_create_sidecar,
    load_sidecar,
    resolve_sidecar_path,
    write_sidecar,
)
from tests.synthetic_odm import generate_synthetic_drone_dataset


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
    write_sidecar(sc_p, sc)

    # 3. Test clear unedited propagated
    window.clear_propagated_shapes_dataset(only_unedited=True)
    sc_after = load_sidecar(sc_p)
    assert len(sc_after.polygons) == 1
    assert sc_after.polygons[0].label == "roof"
    assert not sc_after.polygons[0].propagated

    # 4. Test delete linked shapes across dataset
    sc_after.polygons.append(prop_shape)
    write_sidecar(sc_p, sc_after)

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


def test_dashed_rendering_context_for_propagated_shapes() -> None:
    """Verify that unaccepted propagated shapes get DashLine and accepted shapes get SolidLine."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from raylabel._typed.labelme_gui import enable_raylabel_canvas_rendering

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    if not enable_raylabel_canvas_rendering():
        pytest.skip("Labelme canvas rendering could not be patched in this environment")

    try:
        import labelme._widgets._canvas as _c
        from labelme._shape import Shape
    except (ImportError, OSError):
        pytest.skip("Labelme widgets cannot be imported in this test process (DLL clash)")

    canvas = _c.Canvas()
    shape_prop = Shape(
        label="roof",
        points=np.array([[10.0, 10.0], [50.0, 50.0]]),
        shape_type="rectangle",
        flags={"propagated": True},
    )
    shape_accepted = Shape(
        label="roof",
        points=np.array([[10.0, 10.0], [50.0, 50.0]]),
        shape_type="rectangle",
        flags={"propagated": True, "accepted": True},
    )
    shape_manual = Shape(
        label="roof",
        points=np.array([[10.0, 10.0], [50.0, 50.0]]),
        shape_type="rectangle",
        flags={},
    )

    ctx_prop = canvas._render_context(shape=shape_prop, highlighted=False)
    ctx_acc = canvas._render_context(shape=shape_accepted, highlighted=False)
    ctx_man = canvas._render_context(shape=shape_manual, highlighted=False)

    assert ctx_prop.line_style == Qt.PenStyle.DashLine
    assert ctx_acc.line_style == Qt.PenStyle.SolidLine
    assert ctx_man.line_style == Qt.PenStyle.SolidLine


def test_raylabel_acceptance_and_filter_actions(tmp_path: Path) -> None:
    """Test 'V' accept selected, 'Shift+V' accept all, auto-accept toggle, and minimap view filter modes."""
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
    images = sorted(images_dir.glob("*.jpg"))

    window = RayLabelMainWindow(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=ann_dir,
        ortho_path=None,
        task_type="segmentation",
    )

    # 1. Test auto-accept toggle
    assert not window.auto_accept_on_edit
    window.toggle_auto_accept_on_edit(True)
    assert window.auto_accept_on_edit
    window.toggle_auto_accept_on_edit(False)
    assert not window.auto_accept_on_edit

    # 2. Add sample shapes into canvas and test accept actions
    class MockShapeLive:
        def __init__(self, label: str, propagated: bool) -> None:
            self.label = label
            self.shape_type = "polygon"
            self.points = [[10.0, 10.0], [40.0, 10.0], [40.0, 40.0], [10.0, 40.0]]
            self.flags = {"propagated": True} if propagated else {}
            self.other_data = {"raylabel": {"link_id": "test_link_123"}}

    s1 = MockShapeLive("roof", propagated=True)
    s2 = MockShapeLive("panel", propagated=True)
    s3 = MockShapeLive("chimney", propagated=False)

    canvas = getattr(window, "canvas", None)
    if canvas is not None:
        canvas.shapes = [s1, s2, s3]
        canvas.selectedShape = s1

        # Test accept selected shape ('V'): keeps propagated=True and marks accepted=True
        window.accept_selected_shape()
        assert s1.flags.get("propagated") is True
        assert s1.flags.get("accepted") is True

        # Test accept all candidate shapes ('Shift+V')
        window.accept_all_propagated_shapes()
        assert s2.flags.get("propagated") is True
        assert s2.flags.get("accepted") is True

    # 3. Test mini-map dropdown filter modes
    minimap = window._minimap_widget
    if minimap is not None:
        first_img = images[0].name
        minimap.set_active_image(first_img)

        # Write sidecars with known states
        # img 1: has propagated shape
        sc1 = load_or_create_sidecar(ann_dir / f"{images[1].stem}.json", images[1], 128, 128)
        sc1.polygons = [
            PolygonShape(
                label="roof",
                points=np.array([[20.0, 20.0], [50.0, 20.0], [50.0, 50.0], [20.0, 50.0]]),
                flags={"propagated": True},
                link_id="link_filter_abc",
            )
        ]
        write_sidecar(ann_dir / f"{images[1].stem}.json", sc1)

        # img 2: has accepted/manual shape
        sc2 = load_or_create_sidecar(ann_dir / f"{images[2].stem}.json", images[2], 128, 128)
        sc2.polygons = [
            PolygonShape(
                label="roof",
                points=np.array([[20.0, 20.0], [50.0, 20.0], [50.0, 50.0], [20.0, 50.0]]),
                flags={"accepted": True},
            )
        ]
        write_sidecar(ann_dir / f"{images[2].stem}.json", sc2)

        # Filter mode: All Views
        minimap.set_filter_mode("All Views")
        assert minimap.filter_mode == "All Views"
        n_all = len(minimap.overlapping_views)
        assert n_all >= 1

        # Filter mode: Has Propagated Labels
        minimap.set_filter_mode("Has Propagated Labels")
        assert minimap.filter_mode == "Has Propagated Labels"
        for vname, _ in minimap.overlapping_views:
            sc_path = resolve_sidecar_path(vname, images_dir, ann_dir)
            if sc_path.is_file():
                sc = load_sidecar(sc_path)
                assert any(p.propagated and not p.accepted for p in sc.polygons)

        # Filter mode: Has Any Labels
        minimap.set_filter_mode("Has Any Labels")
        assert minimap.filter_mode == "Has Any Labels"

        # Filter mode: Overlap With Selected Feature (matching link_id)
        minimap.update_selected_feature(points=None, link_id="link_filter_abc")
        minimap.set_filter_mode("Overlap With Selected Feature")
        assert minimap.filter_mode == "Overlap With Selected Feature"
        matching_names = [vname for vname, _ in minimap.overlapping_views]
        assert images[1].name in matching_names or images[1].stem in matching_names

        # Filter mode: Overlap With Selected Feature via 3D raycast points
        rect_pts = np.array([[20.0, 20.0], [60.0, 60.0]])
        minimap.update_selected_feature(points=rect_pts, link_id=None, label="roof")
        assert minimap.selected_feature_3d is not None
        assert minimap.selected_feature_utm is not None
        assert len(minimap.selected_feature_3d) >= 1
        assert len(minimap.selected_feature_utm) >= 1
        matching_raycast = [vname for vname, _ in minimap.overlapping_views]
        assert len(matching_raycast) >= 1

        # Test paintEvent execution with selected feature rendered
        from PySide6.QtGui import QImage

        img_target = QImage(300, 250, QImage.Format.Format_ARGB32)
        minimap.render(img_target)

        # Clear selected feature
        minimap.update_selected_feature(points=None, link_id=None)
        assert minimap.selected_feature_3d is None
        assert minimap.selected_feature_utm is None

    # 4. Test RayLabelMainWindow file filter dropdown and mode switching
    if window._file_filter_combo is not None:
        assert window._file_filter_combo.count() == 4
        window._on_file_filter_changed(1, "Unconfirmed Propagated")
        assert window._file_filter_mode == "unconfirmed"
        window._on_file_filter_changed(2, "Labelled")
        assert window._file_filter_mode == "labelled"
        window._on_file_filter_changed(3, "Unlabelled")
        assert window._file_filter_mode == "unlabelled"
        window._on_file_filter_changed(0, "All Images")
        assert window._file_filter_mode == "all"


def test_classify_sidecar_and_file_status(tmp_path: Path) -> None:
    """Test classification of sidecars and files into unlabelled, unconfirmed, and labelled."""
    from raylabel.annotation.sidecar import (
        PolygonShape,
        classify_image_file_status,
        classify_sidecar_status,
        load_or_create_sidecar,
        write_sidecar,
    )

    # 1. Empty sidecar or None -> unlabelled
    assert classify_sidecar_status(None) == "unlabelled"

    img_p = tmp_path / "img1.jpg"
    img_p.write_bytes(b"dummy")
    sc1 = load_or_create_sidecar(tmp_path / "img1.json", img_p, 100, 100)
    assert classify_sidecar_status(sc1) == "unlabelled"

    # Non-existent file on disk -> unlabelled
    assert classify_image_file_status("missing.jpg", images_dir=tmp_path) == "unlabelled"

    # 2. Sidecar with verified manual shape -> labelled
    manual_shape = PolygonShape(
        label="building",
        points=np.array([[10.0, 10.0], [20.0, 20.0], [10.0, 20.0]]),
        flags={},
    )
    sc1.polygons.append(manual_shape)
    assert classify_sidecar_status(sc1) == "labelled"
    write_sidecar(tmp_path / "img1.json", sc1)
    assert classify_image_file_status("img1.jpg", images_dir=tmp_path) == "labelled"

    # 3. Sidecar with unconfirmed propagated shape -> unconfirmed
    cand_prop = PolygonShape(
        label="roof",
        points=np.array([[30.0, 30.0], [40.0, 40.0], [30.0, 40.0]]),
        flags={"propagated": True},
    )
    sc1.polygons.append(cand_prop)
    assert classify_sidecar_status(sc1) == "unconfirmed"

    # 4. Accepted propagated shape -> labelled
    cand_prop.flags["accepted"] = True
    assert classify_sidecar_status(sc1) == "labelled"


def test_file_list_filter_gui_and_navigation(tmp_path: Path) -> None:
    """Test QComboBox insertion, status filtering, count updates, and navigation skipping."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QApplication,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QVBoxLayout,
        QWidget,
    )

    from raylabel._typed.labelme_gui import (
        apply_file_list_visibility,
        find_neighbor_visible_image_path,
        setup_file_list_filter_widget,
        update_file_filter_combo_labels,
    )

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    # Mock MainWindow structure with _docks.file_list
    class MockDocks:
        def __init__(self, container: QWidget, file_list: QListWidget) -> None:
            self.file_list = file_list
            self.container = container

    class MockWindow:
        def __init__(self) -> None:
            self.container = QWidget()
            layout = QVBoxLayout(self.container)
            self.file_search = QLineEdit()
            self.file_search_error = QLabel()
            self.file_list = QListWidget()
            layout.addWidget(self.file_search)
            layout.addWidget(self.file_search_error)
            layout.addWidget(self.file_list)
            self._docks = MockDocks(self.container, self.file_list)

    window = MockWindow()
    changed_events: list[tuple[int, str]] = []

    def on_filter_changed(idx: int, text: str) -> None:
        changed_events.append((idx, text))

    combo = setup_file_list_filter_widget(window, on_filter_changed)
    assert combo is not None
    assert combo.count() == 4
    layout = window.container.layout()
    assert layout is not None
    assert layout.indexOf(combo) == 2

    # Add 4 image items
    names = ["img_001.jpg", "img_002.jpg", "img_003.jpg", "img_004.jpg"]
    for name in names:
        it = QListWidgetItem(name)
        it.setData(Qt.ItemDataRole.UserRole, str(tmp_path / name))
        window.file_list.addItem(it)

    # Setup status map:
    # img_001 -> labelled
    # img_002 -> unconfirmed
    # img_003 -> unlabelled
    # img_004 -> unconfirmed
    statuses = {
        "img_001.jpg": "labelled",
        "img_002.jpg": "unconfirmed",
        "img_003.jpg": "unlabelled",
        "img_004.jpg": "unconfirmed",
    }

    # Test filtering: Unconfirmed mode
    apply_file_list_visibility(
        window,
        is_visible_fn=lambda n: statuses.get(n) == "unconfirmed",
        active_image_name=None,
    )

    it0 = window.file_list.item(0)
    it1 = window.file_list.item(1)
    it2 = window.file_list.item(2)
    it3 = window.file_list.item(3)
    assert it0 is not None and it0.isHidden() is True
    assert it1 is not None and it1.isHidden() is False
    assert it2 is not None and it2.isHidden() is True
    assert it3 is not None and it3.isHidden() is False

    # Test active image visibility invariant:
    # If active image is img_001.jpg (labelled), it must remain visible in unconfirmed mode!
    apply_file_list_visibility(
        window,
        is_visible_fn=lambda n: statuses.get(n) == "unconfirmed",
        active_image_name="img_001.jpg",
    )
    assert it0.isHidden() is False  # Preserved!
    assert it1.isHidden() is False
    assert it2.isHidden() is True
    assert it3.isHidden() is False

    # Test next / prev navigation skipping hidden rows
    # Active row is 1 (img_002)
    window.file_list.setCurrentRow(1)
    next_path = find_neighbor_visible_image_path(window, step=1)
    assert next_path is not None
    assert Path(next_path).name == "img_004.jpg"  # Skips hidden img_003!

    prev_path = find_neighbor_visible_image_path(window, step=-1)
    assert prev_path is not None
    assert Path(prev_path).name == "img_001.jpg"  # Row 0 is visible

    # Test combo label count update
    titles = [
        "All Images (4)",
        "Unconfirmed Propagated (2)",
        "Labelled (1)",
        "Unlabelled (1)",
    ]
    update_file_filter_combo_labels(combo, titles)
    assert combo.itemText(0) == "All Images (4)"
    assert combo.itemText(1) == "Unconfirmed Propagated (2)"
    assert combo.itemText(2) == "Labelled (1)"
    assert combo.itemText(3) == "Unlabelled (1)"


def test_view_menu_minimap_toggle_and_dedicated_toolbar(tmp_path: Path) -> None:
    """Verify minimap toggle in View menu, dedicated toolbar row, and Delete/Clear dropdown."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication, QComboBox, QDockWidget, QToolBar, QToolButton

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=2, image_size=64)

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
    window.show()

    # 1. Mini-map dock and View menu toggle action
    dock = window.findChild(QDockWidget, "dock_orthophoto_minimap")
    assert dock is not None
    toggle_act = dock.toggleViewAction()
    assert "Orthophoto" in toggle_act.text()
    assert toggle_act.toolTip() == "Show or hide the Orthophoto & Overlapping Views mini-map pane"

    # View menu registration
    view_menu = getattr(getattr(window, "_menus", None), "view", None)
    if view_menu is None and hasattr(window, "menuBar") and callable(window.menuBar):
        menu_bar = window.menuBar()
        if menu_bar is not None and hasattr(menu_bar, "actions"):
            for m_act in menu_bar.actions():
                menu = m_act.menu()
                if menu is not None and menu.title().replace("&", "").strip().lower() == "view":
                    view_menu = menu
                    break
    assert view_menu is not None
    assert toggle_act in view_menu.actions()

    # Toggling toggle_act hides/shows dock_orthophoto_minimap
    assert dock.isVisible()
    toggle_act.trigger()
    assert not dock.isVisible()
    toggle_act.trigger()
    assert dock.isVisible()

    # 2. Dedicated toolbar and shorthand iconText labels
    toolbar = window.findChild(QToolBar, "toolbar_raylabel")
    assert toolbar is not None

    tb_icon_texts = [a.iconText() for a in toolbar.actions() if a.iconText()]
    expected_direct_actions = [
        "Auto-Prop",
        "Auto-Accept",
        "Propagate (P)",
        "Accept (V)",
        "Accept All (Shift+V)",
        "Rectify (R)",
    ]
    for exp_act in expected_direct_actions:
        assert exp_act in tb_icon_texts

    # Verify shortcut keys for Accept actions and Rectify action
    act_accept_v = next(a for a in toolbar.actions() if a.iconText() == "Accept (V)")
    assert act_accept_v.shortcut().toString() in ("V", "Key_V")
    assert "Accept selected" in act_accept_v.toolTip() and "(V)" in act_accept_v.toolTip()

    act_accept_all = next(a for a in toolbar.actions() if a.iconText() == "Accept All (Shift+V)")
    assert act_accept_all.shortcut().toString() == "Shift+V"
    assert "Accept all" in act_accept_all.toolTip() and "(Shift+V)" in act_accept_all.toolTip()

    act_rectify = next(a for a in toolbar.actions() if a.iconText() == "Rectify (R)")
    assert act_rectify.shortcut().toString() in ("R", "Key_R")
    assert "rectify" in act_rectify.toolTip().lower()

    # Verify Rectify Mode QComboBox on toolbar
    rectify_combo = toolbar.findChild(QComboBox, "combo_raylabel_rectify_mode")
    assert rectify_combo is not None
    assert rectify_combo.count() == 3
    assert rectify_combo.itemText(0) == "Rectify: Off"
    assert rectify_combo.itemText(1) == "Rectify: Depth-Core"
    assert rectify_combo.itemText(2) == "Rectify: Depth+Visual"

    rectify_combo.setCurrentIndex(1)
    assert window.engine.config.rectify_mode == "depth"
    rectify_combo.setCurrentIndex(2)
    assert window.engine.config.rectify_mode == "depth+patch"
    rectify_combo.setCurrentIndex(0)
    assert window.engine.config.rectify_mode == "none"

    # 3. Dropdown Delete/Clear button on toolbar
    del_btn = toolbar.findChild(QToolButton, "btn_raylabel_delete_menu")
    assert del_btn is not None
    assert del_btn.text() == "Delete / Clear ▾"
    assert del_btn.toolTip() == "Delete linked shapes or clear propagated shapes across all views"
    assert del_btn.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup

    del_menu = del_btn.menu()
    assert del_menu is not None
    assert del_menu.objectName() == "menu_raylabel_delete"

    del_menu_texts = [a.text() for a in del_menu.actions() if not a.isSeparator()]
    assert "Delete Linked Propagated Shapes" in del_menu_texts
    assert "Clear Unedited Propagated Shapes (All Views)" in del_menu_texts
    assert "Clear All Propagated Shapes (All Views)" in del_menu_texts

    # 4. View -> Reset Layout preserves dock and toolbar
    if hasattr(window, "_default_state"):
        assert not window._default_state.isEmpty()
        if hasattr(window, "_reset_layout"):
            window._reset_layout()
        assert window.findChild(QDockWidget, "dock_orthophoto_minimap") is not None
        assert window.findChild(QToolBar, "toolbar_raylabel") is not None


def test_gui_rectify_dropdown_and_action(tmp_path: Path) -> None:
    """Verify Rectify (R) action, rectification dropdown mode switching, and sidecar update."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication, QComboBox, QToolBar

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=2, image_size=128)

    engine = RaycastingEngine.from_files(
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
    )

    images_dir = res["images"]
    ann_dir = res["annotations"]
    images = sorted(images_dir.glob("*.jpg"))
    img0 = images[0]

    window = RayLabelMainWindow(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=ann_dir,
        ortho_path=None,
        task_type="segmentation",
    )
    window.show()

    # 1. Verify toolbar controls
    toolbar = window.findChild(QToolBar, "toolbar_raylabel")
    assert toolbar is not None
    act_rectify = next(a for a in toolbar.actions() if a.iconText() == "Rectify (R)")
    assert act_rectify.shortcut().toString() in ("R", "Key_R")

    rectify_combo = toolbar.findChild(QComboBox, "combo_raylabel_rectify_mode")
    assert rectify_combo is not None
    assert rectify_combo.count() == 3
    rectify_combo.setCurrentIndex(1)
    assert window.engine.config.rectify_mode == "depth"
    rectify_combo.setCurrentIndex(2)
    assert window.engine.config.rectify_mode == "depth+patch"

    # 2. Test rectify_selected_shape updates canvas shape and persists sidecar
    class MockCanvasShape:
        def __init__(self) -> None:
            self.label = "roof"
            self.shape_type = "polygon"
            self.points = [[20.0, 20.0], [50.0, 20.0], [50.0, 50.0], [20.0, 50.0]]
            self.flags = {"propagated": True}
            self.other_data = {"raylabel": {"source_image": img0.name, "link_id": "link_rect_123"}}

    mock_shape = MockCanvasShape()
    canvas = getattr(window, "canvas", None)
    if canvas is not None:
        canvas.shapes = [mock_shape]
        canvas.selectedShape = mock_shape
        window._image_path = str(img0)

        # Call rectify_selected_shape
        window.rectify_selected_shape()

        # Canvas points were updated
        assert hasattr(mock_shape, "points")
        assert len(mock_shape.points) >= 3

        # Sidecar file was persisted
        sc_p = resolve_sidecar_path(img0.name, images_dir=images_dir, annotations_dir=ann_dir)
        assert sc_p.exists()
        sc = load_sidecar(sc_p)
        assert len(sc.polygons) >= 1


def test_delete_selected_shapes_auto_prop_and_minimap_refresh(tmp_path: Path) -> None:
    """Verify Delete cleans up unconfirmed propagated copies across overlapping views when Auto-Prop is on, preserves accepted/edited copies, and refreshes the mini-map."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication

    from raylabel.annotation.sidecar import LabelmeSidecar

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=3, image_size=128)

    engine = RaycastingEngine.from_files(
        mesh_path=res["mesh"],
        colmap_dir=res["sparse"],
    )

    images_dir = res["images"]
    ann_dir = res["annotations"]
    images = sorted(images_dir.glob("*.jpg"))
    img0, img1, img2 = images[0], images[1], images[2]

    window = RayLabelMainWindow(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=ann_dir,
        ortho_path=None,
        task_type="bbox",
    )
    window.show()
    window.auto_propagate_enabled = True

    link_id = "link_del_test_001"
    pts_bbox = np.array([[20.0, 20.0], [60.0, 60.0]], dtype=np.float64)

    # Seed img0 (source), img1 (unconfirmed propagated), and img2 (accepted propagated)
    sc0 = LabelmeSidecar(
        image_path=img0.name,
        image_width=128,
        image_height=128,
        polygons=[
            PolygonShape(
                label="car",
                points=pts_bbox,
                group_id=10,
                shape_type="rectangle",
                flags={},
                link_id=link_id,
            )
        ],
    )
    sc1 = LabelmeSidecar(
        image_path=img1.name,
        image_width=128,
        image_height=128,
        polygons=[
            PolygonShape(
                label="car",
                points=pts_bbox,
                group_id=10,
                shape_type="rectangle",
                flags={"propagated": True},
                source_image=img0.name,
                link_id=link_id,
            )
        ],
    )
    sc2 = LabelmeSidecar(
        image_path=img2.name,
        image_width=128,
        image_height=128,
        polygons=[
            PolygonShape(
                label="car",
                points=pts_bbox,
                group_id=10,
                shape_type="rectangle",
                flags={"propagated": True, "accepted": True},
                source_image=img0.name,
                link_id=link_id,
            )
        ],
    )
    sc0_p = resolve_sidecar_path(img0.name, images_dir=images_dir, annotations_dir=ann_dir)
    sc1_p = resolve_sidecar_path(img1.name, images_dir=images_dir, annotations_dir=ann_dir)
    sc2_p = resolve_sidecar_path(img2.name, images_dir=images_dir, annotations_dir=ann_dir)
    write_sidecar(sc0_p, sc0)
    write_sidecar(sc1_p, sc1)
    write_sidecar(sc2_p, sc2)

    class MockCanvasShape:
        def __init__(self) -> None:
            self.label = "car"
            self.shape_type = "rectangle"
            self.points = [[20.0, 20.0], [60.0, 60.0]]
            self.group_id = 10
            self.flags = {}
            self.locked = False
            self.other_data = {"raylabel": {"link_id": link_id}}

    mock_shape = MockCanvasShape()
    canvas = get_canvas(window)
    assert canvas is not None
    canvas.shapes = [mock_shape]
    canvas.selected_shapes = [mock_shape]
    canvas.selectedShapes = [mock_shape]
    canvas.selectedShape = mock_shape
    window._image_path = str(img0)

    # Set mini-map selected feature before deletion
    assert window._minimap_widget is not None
    window._minimap_widget.update_selected_feature([[20.0, 20.0], [60.0, 60.0]], link_id=link_id)
    assert window._minimap_widget.selected_feature_link_id == link_id

    # 1. Press normal Delete with Auto-Prop enabled
    window.delete_selected_shapes()

    # Active canvas and img0 sidecar should be empty
    assert len(canvas.shapes) == 0
    sc0_after = load_sidecar(
        resolve_sidecar_path(img0.name, images_dir=images_dir, annotations_dir=ann_dir)
    )
    assert len(sc0_after.polygons) == 0

    # img1 (unconfirmed propagated) should have the linked copy removed
    sc1_after = load_sidecar(
        resolve_sidecar_path(img1.name, images_dir=images_dir, annotations_dir=ann_dir)
    )
    assert len(sc1_after.polygons) == 0

    # img2 (accepted propagated) should be preserved!
    sc2_after = load_sidecar(
        resolve_sidecar_path(img2.name, images_dir=images_dir, annotations_dir=ann_dir)
    )
    assert len(sc2_after.polygons) == 1
    assert sc2_after.polygons[0].accepted is True

    # Mini-map selected feature should be cleared
    assert window._minimap_widget.selected_feature_link_id is None

    # 2. Now test Shift+Delete (delete_selected_linked_shapes) removes even accepted shapes
    mock_accepted = MockCanvasShape()
    mock_accepted.flags = {"propagated": True, "accepted": True}
    canvas.shapes = [mock_accepted]
    canvas.selected_shapes = [mock_accepted]
    canvas.selectedShapes = [mock_accepted]
    canvas.selectedShape = mock_accepted
    window._image_path = str(img2)

    window.delete_selected_linked_shapes()
    sc2_final = load_sidecar(
        resolve_sidecar_path(img2.name, images_dir=images_dir, annotations_dir=ann_dir)
    )
    assert len(sc2_final.polygons) == 0


def test_single_shape_edit_isolation_and_ai_mask_preservation(tmp_path: Path) -> None:
    """Verify _on_shape_action marks only moved shapes and _save preserves Labelme masks/points."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=2, image_size=64)
    engine = RaycastingEngine.from_files(mesh_path=res["mesh"], colmap_dir=res["sparse"])
    images_dir = res["images"]
    ann_dir = res["annotations"]
    img0 = sorted(images_dir.glob("*.jpg"))[0]

    window = RayLabelMainWindow(
        engine=engine, images_dir=images_dir, annotations_dir=ann_dir, task_type="auto"
    )
    window.auto_accept_on_edit = True
    window.auto_propagate_enabled = False

    class MockShape:
        def __init__(self, shape_type: str, pts: list[list[float]], *, prop: bool = False) -> None:
            self.label = "roof"
            self.shape_type = shape_type
            self.points = pts
            self.flags = {"propagated": True} if prop else {}
            self.mask = None
            self.other_data: dict[str, object] = {}

    shape_a = MockShape("polygon", [[10.0, 10.0], [30.0, 10.0], [30.0, 30.0]], prop=True)
    shape_b = MockShape("polygon", [[40.0, 40.0], [55.0, 40.0], [55.0, 55.0]], prop=True)
    point_c = MockShape("point", [[5.0, 5.0]])
    mask_d = MockShape("mask", [[12.0, 12.0], [31.0, 31.0]])
    mask_arr = np.zeros((20, 20), dtype=np.uint8)
    mask_arr[2:18, 2:18] = 255
    mask_d.mask = mask_arr

    canvas = get_canvas(window)
    assert canvas is not None
    canvas.shapes = [shape_a, shape_b, point_c, mask_d]
    window._image_path = str(img0)
    window._refresh_shape_snapshot()

    # Move only shape_a
    shape_a.points = [[12.0, 10.0], [32.0, 10.0], [32.0, 30.0]]
    window._on_shape_action()

    # Only shape_a becomes edited & accepted; shape_b stays untouched unconfirmed propagated!
    assert shape_a.flags.get("edited") is True
    assert shape_a.flags.get("accepted") is True
    assert shape_a.flags.get("propagated") is True
    assert not shape_b.flags.get("edited")
    assert not shape_b.flags.get("accepted")

    # Mask and point must be preserved in sidecar.other_shapes after save!
    saved = load_sidecar(
        resolve_sidecar_path(img0.name, images_dir=images_dir, annotations_dir=ann_dir)
    )
    assert any(s.get("shape_type") == "point" for s in saved.other_shapes)
    assert any(s.get("shape_type") == "mask" and s.get("mask") for s in saved.other_shapes)
    assert len(saved.extractable_polygons()) >= 3


def test_minimap_pan_utm_stability_on_zoom(tmp_path: Path) -> None:
    """Panning in UTM meters keeps viewport center invariant when zoom_factor changes."""
    if not HAS_QT:
        pytest.skip("Qt not available in this test environment")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    survey_dir = tmp_path / "survey"
    res = generate_synthetic_drone_dataset(survey_dir, num_images=2, image_size=64)
    engine = RaycastingEngine.from_files(mesh_path=res["mesh"], colmap_dir=res["sparse"])
    widget = OrthophotoMiniMapWidget(engine=engine)
    widget.resize(300, 300)
    first_view = next(iter(engine.views.keys()))
    widget.set_active_image(first_view)

    widget.pan_offset_utm = (12.5, -7.5)
    b1 = widget.get_viewport_bounds()
    c1 = (0.5 * (b1[0] + b1[2]), 0.5 * (b1[1] + b1[3]))

    widget.zoom_factor = 2.5
    b2 = widget.get_viewport_bounds()
    c2 = (0.5 * (b2[0] + b2[2]), 0.5 * (b2[1] + b2[3]))

    assert np.allclose(c1, c2, atol=1e-6)
