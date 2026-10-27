# labelme — local API reference


<a id="ps-raw-githubusercontent-com-wkentaro-labelme-main-readme-md"></a>

## Source: https://raw.githubusercontent.com/wkentaro/labelme/main/README.md

<h1 align="center">
  <img src="labelme/icons/icon-256.png" width="200" height="200"><br/>labelme
</h1>

<h4 align="center">
  Image annotation with Python.
</h4>

<div align="center">
  <a href="https://pypi.python.org/pypi/labelme"><img src="https://img.shields.io/pypi/v/labelme.svg"></a>
  <!-- <a href="https://pypi.org/project/labelme"><img src="https://img.shields.io/pypi/pyversions/labelme.svg"></a> -->
  <a href="https://github.com/wkentaro/labelme/actions"><img src="https://github.com/wkentaro/labelme/actions/workflows/test.yml/badge.svg?branch=main&event=push"></a>
  <a href="https://discord.com/invite/uAjxGcJm83"><img src="https://dcbadge.limes.pink/api/server/uAjxGcJm83?style=flat"></a>
</div>

<div align="center">
  <a href="#installation"><b>Installation</b></a>
  | <a href="#usage"><b>Usage</b></a>
  | <a href="#examples"><b>Examples</b></a>
  | <a href="https://labelme.io"><b>labelme.io ↗</b></a>
  <!-- | <a href="https://github.com/wkentaro/labelme/discussions"><b>Community</b></a> -->
  <!-- | <a href="https://www.youtube.com/playlist?list=PLI6LvFw0iflh3o33YYnVIfOpaO0hc5Dzw"><b>Youtube FAQ</b></a> -->
</div>

<br/>

<div align="center">
  <img src="examples/instance_segmentation/.readme/annotation.jpg" width="70%">
</div>

## Description

Labelme is a graphical image annotation tool inspired by <http://labelme.csail.mit.edu>.\
It is written in Python and uses Qt for its graphical interface.

> Looking for a simple install without Python or Qt? Get the standalone app at **[labelme.io](https://labelme.io)**.

<img src="examples/instance_segmentation/data_dataset_voc/JPEGImages/2011_000006.jpg" width="19%" /> <img src="examples/instance_segmentation/data_dataset_voc/SegmentationClass/2011_000006.png" width="19%" /> <img src="examples/instance_segmentation/data_dataset_voc/SegmentationClassVisualization/2011_000006.jpg" width="19%" /> <img src="examples/instance_segmentation/data_dataset_voc/SegmentationObject/2011_000006.png" width="19%" /> <img src="examples/instance_segmentation/data_dataset_voc/SegmentationObjectVisualization/2011_000006.jpg" width="19%" />\
<i>VOC dataset example of instance segmentation.</i>

<img src="examples/semantic_segmentation/.readme/annotation.jpg" width="30%" /> <img src="examples/bbox_detection/.readme/annotation.jpg" width="30%" /> <img src="examples/classification/.readme/annotation_cat.jpg" width="35%" />\
<i>Other examples (semantic segmentation, bbox detection, and classification).</i>

<img src="https://user-images.githubusercontent.com/4310419/47907116-85667800-de82-11e8-83d0-b9f4eb33268f.gif" width="30%" /> <img src="https://user-images.githubusercontent.com/4310419/47922172-57972880-deae-11e8-84f8-e4324a7c856a.gif" width="30%" /> <img src="https://user-images.githubusercontent.com/14256482/46932075-92145f00-d080-11e8-8d09-2162070ae57c.png" width="32%" />\
<i>Various primitives (polygon, rectangle, circle, line, and point).</i>

<img src="https://github.com/user-attachments/assets/53bf09db-b097-48b7-9f32-ab490da5ac53" width="32%" />
<p><i>Multi-language support (English, 中文, 日本語, 한국어, Deutsch, Français, and more).</i></p>

## Features

- [x] Image annotation for polygon, rectangle, circle, line and point ([tutorial](examples/tutorial))
- [x] Image flag annotation for classification and cleaning ([#166](https://github.com/wkentaro/labelme/pull/166))
- [x] Video annotation ([video annotation](examples/video_annotation))
- [x] GUI customization (predefined labels / flags, auto-saving, label validation, etc) ([#144](https://github.com/wkentaro/labelme/pull/144))
- [x] Exporting VOC-format dataset for [semantic segmentation](examples/semantic_segmentation), [instance segmentation](examples/instance_segmentation)
- [x] Exporting COCO-format dataset for [instance segmentation](examples/instance_segmentation)
- [x] AI-assisted point-to-polygon/mask annotation by SAM, EfficientSAM models
- [x] AI text-to-annotation by YOLO-world, SAM3 models

**🌏 Available in 20 languages** - English · 日本語 · 한국어 · 简体中文 · 繁體中文 · Deutsch · Ελληνικά · Français · Español · Italiano · Português · Nederlands · Magyar · Русский · ไทย · Tiếng Việt · Türkçe · Українська · Polski · فارسی (`LANG=ja_JP.UTF-8 labelme`)

## Installation

There are 3 options to install labelme:

### Option 1: Using pip

For more detail, check ["Install Labelme using Terminal"](https://www.labelme.io/docs/install-labelme-terminal)

```bash
pip install labelme

# To install the latest version from GitHub:
# pip install git+https://github.com/wkentaro/labelme.git
```

### Option 2: Using standalone executable (Easiest)

If you're willing to invest in the convenience of simple installation without any dependencies (Python, Qt),
you can download the standalone executable from ["Install Labelme as App"](https://www.labelme.io/docs/install-labelme-app).

It's a one-time payment for lifetime access, and it helps us to maintain this project.

### Option 3: Linux distribution packages

On some Linux distributions, labelme is also packaged in the system's native repository and can be installed with the distribution's standard package tooling. The badge below tracks which distributions currently ship labelme and which version each one provides:

[![Packaging status](https://repology.org/badge/vertical-allrepos/labelme.svg)](https://repology.org/project/labelme/versions)

### Supported Python and platforms

| | Supported (v7.x) | Maintenance (v6.3.x) |
| ------ | ------------------------------ | -------------------- |
| Python | 3.12 - 3.14 | 3.10 - 3.11 |
| Qt | Qt6 (PySide6) | Qt5 |
| OS | 64-bit macOS / Windows / Linux | older OSes |

labelme follows [SPEC 0](https://scientific-python.org/specs/spec-0000/) (the successor to [NEP 29](https://numpy.org/neps/nep-0029-deprecation_policy.html)) for dropping Python versions, in step with its core scientific dependencies (numpy, scipy, scikit-image). v6.3.x is the maintenance line for Qt5 and Python 3.10 / 3.11 stragglers.

v6.3.x receives critical fixes only, on a best-effort basis with no release cadence or SLA. "Critical" is limited to:

- security vulnerabilities,
- data-loss or annotation-corruption bugs,
- install or launch breakage caused by upstream dependency drift.

Feature backports and non-critical bugs are out of scope; all new development happens on v7.x.

### Upgrading from v6.x to v7

v7.0.0 raises the platform floor:

- **Qt binding:** the GUI moved from PyQt5 (Qt5) to PySide6 (Qt6). `pip install labelme` now pulls PySide6 instead of PyQt5.
- **Python:** the minimum is now Python 3.12 (3.10 and 3.11 are dropped).
- **OS:** Qt6 requires a 64-bit macOS, Windows, or Linux; older OSes that only Qt5 supported are no longer covered.
- **No public Python API:** labelme is an application, not a library, and exposes no stable Python API. Its internal modules were privatized in v7 (renamed to underscore-prefixed names), so `import labelme.app`, `labelme.utils`, `labelme.widgets`, and similar imports no longer work. If you previously imported labelme internals, pin `labelme<7` and vendor the code you need; see [`examples/utils.py`](examples/utils.py) for copy-and-adapt reference code that reads the JSON annotation format without depending on labelme.

If you need to stay on PyQt5/Qt5, Python 3.10 or 3.11, or an older OS, pin to the v6.3.x maintenance line:

```bash
pip install 'labelme<7'
```

All previous releases remain installable from [PyPI](https://pypi.org/project/labelme/#history), so existing pins keep working.

v7.0.0 also changes config parsing:

- **Config booleans:** `~/.labelmerc` is now parsed with ruamel.yaml (YAML 1.2), so the boolean spellings `yes`/`no`/`on`/`off` (in any capitalization) are read as strings rather than booleans. If you set any boolean option this way, switch it to `true`/`false`.

### Public interface

labelme is an application. The interfaces you can build on and that we keep stable are:

- the **command-line interface** (`labelme ...`),
- the **on-disk JSON annotation format**, and
- the **`~/.labelmerc` config format**.

Everything else, including the Python import surface, is internal and may change or be renamed without notice. To consume annotations from your own code, read the JSON format directly (see [`examples/utils.py`](examples/utils.py)).

## Usage

Run `labelme --help` for detail.\
The annotations are saved as a [JSON](http://www.json.org/) file.

```bash
labelme  # just open gui

# tutorial (single image example)
cd examples/tutorial
labelme apc2016_obj3.jpg  # specify image file
labelme apc2016_obj3.jpg --output annotations/  # read and save annotation files in an annotation folder
labelme apc2016_obj3.jpg --with-image-data  # include image data in JSON file
labelme apc2016_obj3.jpg \
  --labels highland_6539_self_stick_notes,mead_index_cards,kong_air_dog_squeakair_tennis_ball  # specify label list

# semantic segmentation example
cd examples/semantic_segmentation
labelme data_annotated/  # Open a folder to annotate all images in it
labelme data_annotated/ --labels labels.txt  # specify label list with a file
```

### Command Line Arguments

Run `labelme --help` for the full list.

### FAQ

- **How to convert JSON file to numpy array?** See [examples/tutorial](examples/tutorial#convert-to-dataset).
- **How to load label PNG file?** See [examples/tutorial](examples/tutorial#how-to-load-label-png-file).
- **How to get annotations for semantic segmentation?** See [examples/semantic_segmentation](examples/semantic_segmentation).
- **How to get annotations for instance segmentation?** See [examples/instance_segmentation](examples/instance_segmentation).

## Examples

- [Image Classification](examples/classification)
- [Bounding Box Detection](examples/bbox_detection)
- [Semantic Segmentation](examples/semantic_segmentation)
- [Instance Segmentation](examples/instance_segmentation)
- [Video Annotation](examples/video_annotation)

## How to build standalone executable

```bash
LABELME_PATH=./labelme
OSAM_PATH=$(python -c 'import os, osam; print(os.path.dirname(osam.__file__))')
pyinstaller labelme/labelme/__main__.py \
  --name=Labelme \
  --windowed \
  --noconfirm \
  --specpath=build \
  --add-data=$(OSAM_PATH)/_models/yoloworld/clip/bpe_simple_vocab_16e6.txt.gz:osam/_models/yoloworld/clip \
  --add-data=$(LABELME_PATH)/_config/default_config.yaml:labelme/_config \
  --add-data=$(LABELME_PATH)/icons/*:labelme/icons \
  --add-data=$(LABELME_PATH)/translate/*:translate \
  --icon=$(LABELME_PATH)/icons/icon-256.png \
  --onedir
```

## Development

Install [just](https://just.systems/man/en/packages.html) 1.58.0 or newer and
[uv](https://docs.astral.sh/uv/getting-started/installation/). Recipes use Bash;
on Windows, install Git for Windows and make its Bash available on `PATH`.

Run `just` to list commands and their arguments. Common commands are
`just setup`, `just lint`, and `just test`.

## Acknowledgement

This repo is the fork of [mpitid/pylabelme](https://github.com/mpitid/pylabelme).


<a id="rcontent-com-wkentaro-labelme-main-labelme-widgets-canvas-py"></a>

## Source: https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/_widgets/_canvas.py

```python
from __future__ import annotations

import collections
import dataclasses
import enum
import typing
from collections.abc import Callable
from collections.abc import Sequence
from typing import Any
from typing import Final
from typing import Literal
from typing import cast

import numpy as np
from loguru import logger
from PySide6 import QtCore
from PySide6 import QtGui
from PySide6 import QtWidgets
from PySide6.QtCore import QPoint
from PySide6.QtCore import QPointF
from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt

from .. import _ai_models
from .. import _automation
from .. import _shape
from .. import _utils
from .._shape import CIRCLE_POINT_COUNT
from .._shape import MIN_LINESTRIP_POINT_COUNT
from .._shape import MIN_POLYGON_POINT_COUNT
from .._shape import ORIENTED_RECTANGLE_POINT_COUNT
from .._shape import POLYLINE_SHAPE_TYPES
from .._shape import RECTANGLE_POINT_COUNT
from .._shape import Shape
from .._shape import ShapeType
from . import _canvas_interaction
from ._canvas_interaction import CursorRole
from ._canvas_interaction import HitKind
from ._shape_render import Palette
from ._shape_render import ShapeRenderContext
from ._shape_render import VertexHighlight
from ._shape_render import bounds as _shape_bounds
from ._shape_render import intersects_rect
from ._shape_render import render_shape

_DEFAULT_SHAPE_RGB: Final[tuple[int, int, int]] = (0, 255, 0)
_DEFAULT_PALETTE: Final[Palette] = Palette.from_rgb(_DEFAULT_SHAPE_RGB)


@dataclasses.dataclass
class _DragAnchor:
    rel_tl: QPointF
    bounds: QRectF
    origin: QPointF
    last_cursor: QPointF
    sources: dict[Shape, np.ndarray]
    limits: tuple[QtCore.QSize, bool]
    requested_cursor: tuple[float, float] | None = None

    def is_current(self, *, shapes: list[Shape], cursor: QPointF) -> bool:
        if self.sources.keys() != set(shapes):
            return False
        if (cursor.x(), cursor.y()) != (self.last_cursor.x(), self.last_cursor.y()):
            return False
        offset = self.last_cursor - self.origin
        # Bounds alone miss interior vertex edits and replacement geometry.
        return all(
            np.array_equal(shape.points, source + (offset.x(), offset.y()))
            for shape, source in self.sources.items()
        )

    def place(self, *, cursor: QPointF) -> None:
        offset = cursor - self.origin
        for shape, source in self.sources.items():
            points = source + (offset.x(), offset.y())
            if not np.array_equal(shape.points, points):
                shape.points = points
        self.last_cursor = QPointF(cursor)


@dataclasses.dataclass(frozen=True)
class _DraftShape:
    """In-progress shape held in QPointF while drawing, before it is committed
    to a Qt-free numpy `Shape` at finalize time. Immutable so each edit returns a
    new draft and the canvas reassigns ``self._line`` / ``self._current`` as a
    whole: state changes happen at assignment boundaries that are easy to follow,
    rather than in-place mutation threaded through the drawing methods."""

    shape_type: ShapeType = "polygon"
    points: tuple[QPointF, ...] = ()
    point_labels: tuple[int, ...] = ()
    closed: bool = False

    def close(self) -> _DraftShape:
        return dataclasses.replace(self, closed=True)

    def open(self) -> _DraftShape:
        return dataclasses.replace(self, closed=False)

    def add_point(
        self, point: QPointF, /, *, label: int = 1, autoclose: bool = False
    ) -> _DraftShape:
        if autoclose and self.points and self.points[0] == point:
            return dataclasses.replace(self, closed=True)
        return dataclasses.replace(
            self,
            points=self.points + (point,),
            point_labels=self.point_labels + (label,),
        )

    def pop_point(self) -> _DraftShape:
        if not self.points:
            return self
        return dataclasses.replace(
            self, points=self.points[:-1], point_labels=self.point_labels[:-1]
        )


def _draft_to_shape(draft: _DraftShape, /) -> Shape:
    return Shape(
        shape_type=draft.shape_type,
        points=np.array([[p.x(), p.y()] for p in draft.points], dtype=np.float64),
        point_labels=np.array(draft.point_labels, dtype=np.int_),
        closed=draft.closed,
    )


def _shape_to_draft(shape: Shape, /) -> _DraftShape:
    return _DraftShape(
        shape_type=shape.shape_type,
        points=tuple(QPointF(*point) for point in shape.points),
        point_labels=tuple(int(label) for label in shape.point_labels),
        closed=shape.closed,
    )


MOVE_SPEED: Final[float] = 5.0

_ARROW_KEY_TO_DIRECTION: Final[dict[Qt.Key, QPointF]] = {
    Qt.Key.Key_Up: QPointF(0.0, -1.0),
    Qt.Key.Key_Down: QPointF(0.0, 1.0),
    Qt.Key.Key_Left: QPointF(-1.0, 0.0),
    Qt.Key.Key_Right: QPointF(1.0, 0.0),
}

_CreateMode = Literal[
    "polygon",
    "rectangle",
    "oriented_rectangle",
    "circle",
    "line",
    "point",
    "linestrip",
    "ai_points_to_shape",
    "ai_box_to_shape",
]

_AI_CREATE_MODES: Final[tuple[_CreateMode, ...]] = (
    "ai_points_to_shape",
    "ai_box_to_shape",
)


_CREATE_MODE_TO_SHAPE_TYPE: Final[dict[_CreateMode, ShapeType]] = {
    "polygon": "polygon",
    "rectangle": "rectangle",
    "oriented_rectangle": "oriented_rectangle",
    "circle": "circle",
    "line": "line",
    "point": "point",
    "linestrip": "linestrip",
    "ai_points_to_shape": "points",
    "ai_box_to_shape": "rectangle",
}


class _CanvasMode(enum.Enum):
    CREATE = enum.auto()
    EDIT = enum.auto()


class Canvas(QtWidgets.QWidget):
    ensure_ai_model_ready: Callable[[str], bool]

    pixmap: QtGui.QPixmap
    _pixmap_hash: int | None
    _cursor: CursorRole
    shapes: list[Shape]
    context_menu: QtWidgets.QMenu
    context_menu_origin: QtCore.QPoint | None
    shape_backups: collections.deque[list[Shape]]
    _is_moving_shape: bool
    selected_shapes: list[Shape]
    _current: _DraftShape | None
    hovered_shape: Shape | None
    _last_hovered_shape: Shape | None
    _hovered_vertex: int | None
    _last_hovered_vertex: int | None
    _hovered_edge: int | None
    _last_hovered_edge: int | None
    _hovered_rotation: int | None

    zoom_request = QtCore.Signal(int, QPointF)
    scroll_request = QtCore.Signal(int, Qt.Orientation)
    pan_request = QtCore.Signal(QPoint)
    new_shape = QtCore.Signal()
    inference_produced_no_shapes = QtCore.Signal()
    inference_failed = QtCore.Signal(str)
    point_prompt_rejected = QtCore.Signal(str)
    degenerate_shape_rejected = QtCore.Signal()
    selection_changed = QtCore.Signal(list)
    shape_double_clicked = QtCore.Signal()
    shape_moved = QtCore.Signal()
    drawing_polygon = QtCore.Signal(bool)
    vertex_selected = QtCore.Signal(bool)
    edge_selected = QtCore.Signal(bool)
    mouse_moved = QtCore.Signal(QPointF)
    status_updated = QtCore.Signal(str)

    mode: _CanvasMode = _CanvasMode.EDIT

    _create_mode: _CreateMode = "polygon"

    _fill_drawing = False

    _show_labels = False

    _prev_point: QPointF
    _prev_move_point: QPointF
    _drag_anchor: _DragAnchor | None
    _rotation_center: np.ndarray
    _rotation_initial_angle: float
    _rotation_original_points: np.ndarray

    _pan_anchor: QPointF | None

    _highlight: VertexHighlight | None
    _rotation_highlight: VertexHighlight | None
    _color_resolver: Callable[[str], tuple[int, int, int]] | None
    _point_size: int
    _point_type: Literal["square", "round"]
    _draft_palette: Palette
    _palette_cache: dict[str, Palette]

    _ai_assist_session: _automation.AiAssistSession
    _ai_suppress_existing_shape_matches: bool
    _ai_existing_shape_highlights: list[Shape]
    _ai_points_preview: list[Shape]
    _ai_points_preview_key: tuple[object, ...] | None

    def __init__(self, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401
        self._epsilon: float = kwargs.pop("epsilon", 10.0)
        self._double_click = kwargs.pop("double_click", "close")
        if self._double_click not in [None, "close"]:
            raise ValueError(
                f"Unexpected value for double_click event: {self._double_click}"
            )
        self._num_backups: int = kwargs.pop("num_backups", 10)
        self._allow_out_of_bounds_points: bool = kwargs.pop(
            "allow_out_of_bounds_points", False
        )
        self._crosshair = kwargs.pop(
            "crosshair",
            {
                "polygon": False,
                "rectangle": True,
                "oriented_rectangle": False,
                "circle": False,
                "line": False,
                "point": False,
                "linestrip": False,
                "ai_points_to_shape": False,
                "ai_box_to_shape": True,
            },
        )
        super().__init__(*args, **kwargs)

        self._ai_preview_timer = QtCore.QTimer(self)
        self._ai_preview_timer.setSingleShot(True)
        self._ai_preview_timer.timeout.connect(self._refresh_ai_points_preview)
        self._cursor = CursorRole.DEFAULT
        self.reset_state()

        # self._line represents:
        #   - create_mode == 'polygon': edge from last point to current
        #   - create_mode == 'rectangle': diagonal line of the rectangle
        #   - create_mode == 'line': the line
        #   - create_mode == 'point': the point
        self._line = _DraftShape()
        self._prev_point = QPointF()
        self._prev_move_point = QPointF()
        self._rotation_center = np.zeros(2)
        self._rotation_initial_angle = 0.0
        self._rotation_original_points = np.empty((0, 2))
        self._scale: float = 1.0
        self._ai_assist_session = _automation.AiAssistSession()
        self.ensure_ai_model_ready = lambda _model_name: False
        self._ai_inference_failed = False
        self._ai_suppress_existing_shape_matches = False
        self._ai_existing_shape_highlights = []
        self._snapping = True
        self._hovered_shape_is_selected: bool = False
        self._painter = QtGui.QPainter()
        self._pan_anchor = None
        self._color_resolver: Callable[[str], tuple[int, int, int]] | None = None
        self._point_size: int = 8
        self._point_type: Literal["square", "round"] = "round"
        self._draft_palette = _DEFAULT_PALETTE
        self._palette_cache = {}
        self.context_menu = QtWidgets.QMenu()
        self.context_menu_origin = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.WheelFocus)

    def set_fill_drawing(self, *, value: bool) -> None:
        self._fill_drawing = value

    def set_show_labels(self, *, value: bool) -> None:
        self._show_labels = value

    def set_allow_out_of_bounds_points(self, *, value: bool) -> None:
        self._allow_out_of_bounds_points = value
        self.update()

    def pan_view(self, *, step: QPointF, constrain_to_center: bool = True) -> None:
        viewport = self._scroll_viewport()
        if viewport is None:
            return
        target = self._view_offset + step
        if constrain_to_center:
            # A focal zoom can leave the image away from the center. Manual
            # panning may bring it back but must not move it farther away.
            x_limit = max(
                min(self.pixmap.width() * self.scale, viewport.width()) / 2,
                abs(self._view_offset.x()),
            )
            y_limit = max(
                min(self.pixmap.height() * self.scale, viewport.height()) / 2,
                abs(self._view_offset.y()),
            )
            target = QPointF(
                max(-x_limit, min(x_limit, target.x())),
                max(-y_limit, min(y_limit, target.y())),
            )
        self._view_offset = target
        self.update()

    def reset_view_offset(self) -> None:
        self._view_offset = QPointF()
        self.update()

    def get_view_offset(self) -> QPointF:
        return QPointF(self._view_offset)

    def get_selected_shapes_bounds(self) -> QtCore.QRectF | None:
        if not self.selected_shapes:
            return None
        return _compute_shapes_bounds(shapes=self.selected_shapes)

    def set_color_resolver(
        self, *, resolver: Callable[[str], tuple[int, int, int]]
    ) -> None:
        self._color_resolver = resolver

    def set_point_size(self, *, point_size: int) -> None:
        self._point_size = point_size

    def _resolve_palette(self, label: str | None, /) -> Palette:
        if label is None or self._color_resolver is None:
            return _DEFAULT_PALETTE
        # Auto colors depend on the live label ordering, so the palette cannot
        # be cached on the shape. Memoize within a single paint pass instead:
        # many shapes share a few labels, so this collapses the per-shape
        # resolution into one lookup per distinct label per frame.
        palette = self._palette_cache.get(label)
        if palette is None:
            palette = Palette.from_rgb(self._color_resolver(label))
            self._palette_cache[label] = palette
        return palette

    def set_draft_palette(self, *, palette: Palette) -> None:
        self._draft_palette = palette

    def _highlight_vertex(self, *, index: int, mode: Literal["move", "near"]) -> None:
        self._highlight = VertexHighlight(index=index, mode=mode)
        self._rotation_highlight = None

    def _highlight_rotation_point(
        self, *, index: int, mode: Literal["move", "near"]
    ) -> None:
        self._rotation_highlight = VertexHighlight(index=index, mode=mode)
        self._highlight = None

    def _clear_highlight_state(self) -> None:
        self._highlight = None
        self._rotation_highlight = None

    def _render_context(self, *, shape: Shape, highlighted: bool) -> ShapeRenderContext:
        selected = shape in self.selected_shapes
        return ShapeRenderContext(
            scale=self.scale,
            palette=self._resolve_palette(shape.label),
            point_size=self._point_size,
            point_type=self._point_type,
            selected=selected,
            fill=selected or shape is self.hovered_shape,
            highlight=self._highlight if highlighted else None,
            rotation_highlight=self._rotation_highlight if highlighted else None,
            show_label=self._show_labels,
        )

    def _draft_render_context(
        self,
        *,
        selected: bool,
        fill: bool,
        highlight: VertexHighlight | None,
        rotation_highlight: VertexHighlight | None,
    ) -> ShapeRenderContext:
        return ShapeRenderContext(
            scale=self.scale,
            palette=self._draft_palette,
            point_size=self._point_size,
            point_type=self._point_type,
            selected=selected,
            fill=fill,
            highlight=highlight,
            rotation_highlight=rotation_highlight,
        )

    @property
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, value: float, /) -> None:
        self._scale = value
        # Callers read the scroll range right after assigning, so resize
        # synchronously instead of waiting for a layout pass.
        self.adjustSize()
        self.update()

    @property
    def is_drawing(self) -> bool:
        return self._current is not None

    @property
    def create_mode(self) -> _CreateMode:
        return self._create_mode

    @create_mode.setter
    def create_mode(self, value: str, /) -> None:
        if not self._set_create_mode(value=value):
            return
        self._update_status(extra_messages=None)

    def _set_create_mode(self, *, value: str) -> bool:
        if value not in typing.get_args(_CreateMode):
            raise ValueError(f"Unsupported create_mode: {value}")
        new_mode = cast(_CreateMode, value)
        if new_mode == self._create_mode:
            return False
        old_mode = self._create_mode
        # Update the mode before reconciling so any signals fired from a cancel
        # observe the new mode rather than the one being left behind.
        self._create_mode = new_mode
        self._clear_ai_existing_shape_highlights()
        self._reconcile_partial_shape_on_mode_switch(
            old_mode=old_mode, new_mode=new_mode
        )
        return True

    def _reconcile_partial_shape_on_mode_switch(
        self, *, old_mode: _CreateMode, new_mode: _CreateMode
    ) -> None:
        # Point mode finalizes on click, while AI modes carry per-point labels;
        # their seed points cannot start another shape type.
        SEED_INCOMPATIBLE_CREATE_MODES: Final[tuple[_CreateMode, ...]] = (
            "point",
            "ai_points_to_shape",
            "ai_box_to_shape",
        )

        if self._current is None:
            return
        if not (
            len(self._current.points) == 1
            and old_mode not in SEED_INCOMPATIBLE_CREATE_MODES
            and new_mode not in SEED_INCOMPATIBLE_CREATE_MODES
        ):
            self._cancel_current_shape()
            return
        # Shape type is identity, not state: construct fresh shapes rather than
        # mutating in place. The prior mode's _update_drawing_line left
        # _line.points as a valid [seed, cursor] pair — carry it forward so a
        # click before the next mouseMoveEvent extends at the real cursor.
        seed_point = self._current.points[0]
        seed_label = self._current.point_labels[0]
        self._current = _DraftShape(shape_type=new_mode).add_point(
            seed_point, label=seed_label
        )
        self._line = dataclasses.replace(self._line, shape_type=new_mode)
        self.update()

    def get_ai_model_name(self) -> str:
        return self._ai_assist_session.model_name

    def set_ai_model_name(self, *, model_name: str) -> None:
        if self._ai_assist_session.model_name == model_name:
            return
        self._ai_assist_session.set_model_name(model_name)
        self._clear_ai_existing_shape_highlights()

    def set_ai_output_format(
        self, output_format: _automation.AiOutputFormat, /
    ) -> None:
        if self._ai_assist_session.output_format == output_format:
            return
        self._ai_assist_session.output_format = output_format
        self._clear_ai_existing_shape_highlights()

    def set_ai_polygon_detail(self, *, detail: int) -> None:
        if self._ai_assist_session.polygon_detail == detail:
            return
        self._ai_assist_session.polygon_detail = detail
        self._clear_ai_existing_shape_highlights()

    def set_ai_existing_shape_suppression(self, *, enabled: bool) -> None:
        if self._ai_suppress_existing_shape_matches == enabled:
            return
        self._ai_suppress_existing_shape_matches = enabled
        self._clear_ai_existing_shape_highlights()

    def _propose_ai_shapes(
        self,
        *,
        prompt_kind: _automation.AiPromptKind,
        points: Sequence[QPointF],
        point_labels: Sequence[int],
    ) -> _automation.AiAssistProposal:
        image: np.ndarray = _utils.img_qt_to_rgb_arr(self.pixmap.toImage())
        if self._pixmap_hash is None:
            self._pixmap_hash = hash((image.shape, image.tobytes()))
        proposal = self._ai_assist_session.propose_shapes(
            image=image,
            image_id=str(self._pixmap_hash),
            prompt_kind=prompt_kind,
            points=np.array([[p.x(), p.y()] for p in points]),
            point_labels=np.array(point_labels),
            existing_shapes=(
                self.shapes if self._ai_suppress_existing_shape_matches else []
            ),
            image_size=(
                None
                if self._allow_out_of_bounds_points
                else (image.shape[1], image.shape[0])
            ),
        )
        _automation.assign_available_group_ids(
            shapes=proposal.new_shapes,
            existing_shapes=self.shapes,
        )
        return proposal

    def _report_inference_failure(self, *, error: Exception) -> None:
        self._ai_inference_failed = True
        logger.opt(exception=error).error("AI inference failed")
        self.inference_failed.emit(f"{type(error).__name__}: {error}")

    def backup_shapes(self) -> None:
        self.shape_backups.append([s.copy() for s in self.shapes])

    @property
    def can_restore_shape(self) -> bool:
        MIN_SHAPE_BACKUPS_FOR_UNDO: Final = 2

        return len(self.shape_backups) >= MIN_SHAPE_BACKUPS_FOR_UNDO

    def restore_last_shape(self) -> None:
        if not self.can_restore_shape:
            return
        # Label rebuilding completes [..., A, B] -> [...] -> [..., A].
        self.shape_backups.pop()  # discard current state
        self.shapes = self.shape_backups.pop()
        self.selected_shapes.clear()
        self._drag_anchor = None
        self.update()

    def enterEvent(self, _a0: QtCore.QEvent, /) -> None:
        self._apply_cursor(self._cursor)
        self._update_status(extra_messages=None)

    def leaveEvent(self, _a0: QtCore.QEvent, /) -> None:
        self._set_highlight(
            hovered_shape=None,
            hovered_edge=None,
            hovered_vertex=None,
            hovered_rotation=None,
        )
        self._release_cursor()
        self._update_status(extra_messages=None)

    def focusOutEvent(self, _a0: QtGui.QFocusEvent, /) -> None:
        self._drag_anchor = None
        self._release_cursor()
        self._update_status(extra_messages=None)

    def set_editing(
        self, *, value: bool = True, create_mode: str | None = None
    ) -> None:
        if create_mode is not None:
            self._set_create_mode(value=create_mode)
        new_mode = _CanvasMode.EDIT if value else _CanvasMode.CREATE
        if new_mode is not self.mode:
            self._clear_ai_existing_shape_highlights()
        self.mode = new_mode
        if self.mode == _CanvasMode.EDIT:
            # CREATE -> EDIT
            self.update()  # clear crosshair
        else:
            # EDIT -> CREATE
            self._set_highlight(
                hovered_shape=None,
                hovered_edge=None,
                hovered_vertex=None,
                hovered_rotation=None,
            )
            self.deselect_shape()
        self._update_status(extra_messages=None)

    def _set_highlight(
        self,
        *,
        hovered_shape: Shape | None,
        hovered_edge: int | None,
        hovered_vertex: int | None,
        hovered_rotation: int | None,
    ) -> None:
        previous_shape: Shape | None = self.hovered_shape
        if previous_shape is not None:
            self._clear_highlight_state()
        # NOTE: Store last highlighted for adding/removing points.
        self._last_hovered_shape = (
            previous_shape if hovered_shape is None else hovered_shape
        )
        self._last_hovered_vertex = (
            self._hovered_vertex if hovered_vertex is None else hovered_vertex
        )
        self._last_hovered_edge = (
            self._hovered_edge if hovered_edge is None else hovered_edge
        )
        self.hovered_shape = hovered_shape
        self._hovered_vertex = hovered_vertex
        self._hovered_edge = hovered_edge
        self._hovered_rotation = hovered_rotation
        if previous_shape is not None or hovered_shape is not None:
            self.update()

    def _is_vertex_selected(self) -> bool:
        return self._hovered_vertex is not None

    def _is_edge_selected(self) -> bool:
        return self._hovered_edge is not None

    def _is_rotation_point_selected(self) -> bool:
        return self._hovered_rotation is not None

    def _update_status(self, *, extra_messages: list[str] | None) -> None:
        messages: list[str] = []
        if self.mode == _CanvasMode.CREATE:
            messages.append(self.tr("Creating %r") % self.create_mode)
            messages.append(self._get_create_mode_message())
            if self._current is not None:
                messages.append(self.tr("ESC to cancel"))
            if self._can_close_shape():
                messages.append(self.tr("Enter or Space to finalize"))
        else:
            assert self.mode == _CanvasMode.EDIT
            messages.append(self.tr("Editing shapes"))
        if extra_messages:
            messages.extend(extra_messages)
        self.status_updated.emit(" • ".join(messages))

    def _get_create_mode_message(self) -> str:
        assert self.mode == _CanvasMode.CREATE
        is_new: bool = self._current is None
        if self.create_mode == "ai_points_to_shape":
            return self.tr(
                "Click points to include, or hold %s and click to exclude."
                " Hold %s and click to finish."
            ) % (
                _utils.modifier_text(Qt.KeyboardModifier.ShiftModifier),
                _utils.modifier_text(Qt.KeyboardModifier.ControlModifier),
            )
        if self.create_mode == "ai_box_to_shape":
            if is_new:
                return self.tr("Click first corner of bbox for AI segmentation")
            else:
                return self.tr("Click opposite corner to segment object")
        if self.create_mode == "line":
            if is_new:
                return self.tr("Click start point for line")
            else:
                return self.tr("Click end point for line")
        if self.create_mode == "linestrip":
            if is_new:
                return self.tr("Click start point for linestrip")
            else:
                return self.tr(
                    "Click the next point, or hold %s and click to finish the LineStrip"
                ) % _utils.modifier_text(Qt.KeyboardModifier.ControlModifier)
        if self.create_mode == "circle":
            if is_new:
                return self.tr("Click center point for circle")
            else:
                return self.tr("Click point on circumference for circle")
        if self.create_mode == "rectangle":
            if is_new:
                return self.tr("Click first corner for rectangle")
            else:
                return self.tr("Choose the other corner. Hold Shift for a square.")
        if self.create_mode == "oriented_rectangle":
            if is_new:
                return self.tr("Click first corner for oriented rectangle")
            assert self._current is not None
            if len(self._current.points) == 1:
                return self.tr("Click second corner to set orientation")
            return self.tr("Click third corner to close oriented rectangle")
        return self.tr("Click to add point")

    def mouseMoveEvent(self, a0: QtGui.QMouseEvent, /) -> None:
        try:
            pos = self.transform_widget_point_to_image(a0.position())
        except AttributeError:
            return
        self.mouse_moved.emit(pos)
        self._prev_move_point = pos
        self._dispatch_pointer_move(pos=pos, event=a0)

    def _dispatch_pointer_move(self, *, pos: QPointF, event: QtGui.QMouseEvent) -> None:
        if self._pan_anchor is not None:
            self._advance_pan(event=event)
            return
        if self.mode == _CanvasMode.CREATE:
            self._track_drawing_cursor(pos=pos, event=event)
            return
        buttons = event.buttons()
        if buttons & Qt.MouseButton.RightButton:
            # Freeze the hover state while the right button is down so the
            # context menu opened on release targets the pressed shape.
            return
        if buttons & Qt.MouseButton.LeftButton:
            self._continue_left_button_drag(pos=pos, event=event)
            return
        self._refresh_hover_state(pos=pos)

    def _advance_pan(self, *, event: QtGui.QMouseEvent) -> None:
        assert self._pan_anchor is not None
        # Use screen coordinates so the anchor does not drift when our own
        # pan emit shifts the canvas widget under the scroll area — a
        # widget-local frame would oscillate and cause juggling.
        cursor: QPointF = QPointF(self.mapToGlobal(event.position().toPoint()))
        step: QPointF = cursor - self._pan_anchor
        self._pan_anchor = cursor
        self.pan_request.emit(QPoint(int(step.x()), int(step.y())))

    def _track_drawing_cursor(self, *, pos: QPointF, event: QtGui.QMouseEvent) -> None:
        desired_line_shape_type = _CREATE_MODE_TO_SHAPE_TYPE[self.create_mode]
        if self._line.shape_type != desired_line_shape_type:
            self._line = dataclasses.replace(
                self._line, shape_type=desired_line_shape_type
            )
        self._apply_cursor(CursorRole.DRAW)
        if self._current is None:
            self.update()
            self._update_status(extra_messages=None)
            return
        is_shift_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        pos = self._project_drawing_pos_into_image(pos=pos)
        self._update_drawing_line(pos=pos, is_shift_pressed=is_shift_pressed)
        assert len(self._line.points) == len(self._line.point_labels)
        self.update()
        self._update_status(extra_messages=None)

    def _project_drawing_pos_into_image(self, *, pos: QPointF) -> QPointF:
        current = self._current
        assert current is not None
        if (
            self.create_mode == "oriented_rectangle"
            and len(current.points) == ORIENTED_RECTANGLE_POINT_COUNT
        ):
            # The second click only locks the orientation of the first edge,
            # not its length. The third-corner cursor drives parallelogram
            # completion through the diagonal anchor at points[0], so the
            # clicked points[1] slides along the locked axis as the cursor
            # changes the rectangle's extent in that direction.
            MOVING_CORNER_INDEX: Final[int] = 2
            new_corners = _reproject_oriented_rectangle_corners(
                corners=current.points,
                vertex_index=MOVING_CORNER_INDEX,
                pos=pos,
                image_size=self.pixmap.size(),
                allow_out_of_bounds=self._allow_out_of_bounds_points,
            )
            self._current = dataclasses.replace(current, points=new_corners)
            return self._current.points[MOVING_CORNER_INDEX]
        if self._should_constrain_to_pixmap(pos):
            return _compute_intersection_edges_image(
                p1=current.points[-1], p2=pos, image_size=self.pixmap.size()
            )
        if not self._cursor_should_snap_to_polygon_origin(pos=pos):
            return pos
        self._apply_cursor(CursorRole.HANDLE)
        self._highlight_vertex(index=0, mode="near")
        return current.points[0]

    def _cursor_should_snap_to_polygon_origin(self, *, pos: QPointF) -> bool:
        if not self._snapping:
            return False
        if self.create_mode != "polygon":
            return False
        current = self._current
        if current is None or len(current.points) <= 1:
            return False
        origin = current.points[0]
        return _canvas_interaction.is_within_pick_threshold(
            a=np.array([pos.x(), pos.y()]),
            b=np.array([origin.x(), origin.y()]),
            scale=self.scale,
            epsilon=self._epsilon,
        )

    def _refresh_hover_state(self, *, pos: QPointF) -> None:
        status_messages: list[str] = []
        self._highlight_hover_shape(pos=pos, status_messages=status_messages)
        self.vertex_selected.emit(self._hovered_vertex is not None)
        self.edge_selected.emit(self._hovered_edge is not None)
        self._update_status(extra_messages=status_messages)

    def _update_drawing_line(self, *, pos: QPointF, is_shift_pressed: bool) -> QPointF:
        current = self._current
        assert current is not None
        mode = self.create_mode
        if mode in POLYLINE_SHAPE_TYPES:
            self._line = dataclasses.replace(
                self._line, points=(current.points[-1], pos), point_labels=(1, 1)
            )
        elif mode == "ai_points_to_shape":
            self._line = dataclasses.replace(
                self._line,
                points=(current.points[-1], pos),
                point_labels=(current.point_labels[-1], 0 if is_shift_pressed else 1),
            )
        elif mode in ("rectangle", "ai_box_to_shape"):
            if is_shift_pressed:
                pos = _snap_cursor_pos_for_square(
                    pos=pos, opposite_vertex=current.points[0]
                )
                self._prev_move_point = pos
            self._line = dataclasses.replace(
                self._line,
                points=(current.points[0], pos),
                point_labels=(1, 1),
                closed=True,
            )
        elif mode == "oriented_rectangle":
            origin = (
                current.points[0] if len(current.points) == 1 else current.points[1]
            )
            self._line = dataclasses.replace(
                self._line, points=(origin, pos), point_labels=(1, 1)
            )
        elif mode == "circle":
            self._line = dataclasses.replace(
                self._line, points=(current.points[0], pos), point_labels=(1, 1)
            )
        elif mode == "line":
            self._line = dataclasses.replace(
                self._line,
                points=(current.points[0], pos),
                point_labels=(1, 1),
                closed=True,
            )
        elif mode == "point":
            self._line = dataclasses.replace(
                self._line, points=(current.points[0],), point_labels=(1,), closed=True
            )
        return pos

    def _continue_left_button_drag(
        self, *, pos: QPointF, event: QtGui.QMouseEvent
    ) -> None:
        is_shift_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if self.hovered_shape is not None and self.hovered_shape.locked:
            # Hovering already hides a locked shape's handles; never drag one.
            self._drag_selected_shapes(pos=pos)
            return
        if self._is_vertex_selected():
            self._drag_hovered_vertex(pos=pos, is_shift_pressed=is_shift_pressed)
            return
        if self._is_rotation_point_selected():
            self._drag_hovered_rotation_point(pos=pos)
            return
        self._drag_selected_shapes(pos=pos)

    def _drag_hovered_vertex(self, *, pos: QPointF, is_shift_pressed: bool) -> None:
        assert self._hovered_vertex is not None
        assert self.hovered_shape is not None
        self._bounded_move_vertex(
            shape=self.hovered_shape,
            vertex_index=self._hovered_vertex,
            pos=pos,
            is_shift_pressed=is_shift_pressed,
        )
        self.update()
        self._is_moving_shape = True

    def _drag_hovered_rotation_point(self, *, pos: QPointF) -> None:
        assert self.hovered_shape is not None
        assert len(self._rotation_original_points) > 0, (
            "_capture_rotation_anchors must be called before dragging"
        )
        current_angle = _utils.direction_angle(
            start=self._rotation_center, end=(pos.x(), pos.y())
        )
        _shape.rotate(
            shape=self.hovered_shape,
            center=self._rotation_center,
            angle=current_angle - self._rotation_initial_angle,
            source_points=self._rotation_original_points,
        )
        self.update()
        self._is_moving_shape = True

    def _capture_rotation_anchors(self) -> None:
        assert self.hovered_shape is not None
        assert self._hovered_rotation is not None
        handle = _shape.get_rotation_handle(
            shape=self.hovered_shape, index=self._hovered_rotation
        )
        self._rotation_center = _shape.oriented_rectangle_center(
            shape=self.hovered_shape
        )
        self._rotation_initial_angle = _utils.direction_angle(
            start=self._rotation_center, end=handle
        )
        self._rotation_original_points = self.hovered_shape.points.copy()

    def _movable_selected_shapes(self) -> list[Shape]:
        return [shape for shape in self.selected_shapes if not shape.locked]

    def _drag_selected_shapes(self, *, pos: QPointF) -> None:
        shapes = self._movable_selected_shapes()
        if not shapes:
            return
        self._apply_cursor(CursorRole.MOVE)
        self._drag_shapes(shapes=shapes, cursor=pos, constrain_cursor=True)
        self.update()
        self._is_moving_shape = True

    def _highlight_hover_shape(
        self, *, pos: QPointF, status_messages: list[str]
    ) -> None:
        target = _canvas_interaction.find_hover_target(
            shapes=self.shapes,
            point=np.array([pos.x(), pos.y()]),
            scale=self.scale,
            epsilon=self._epsilon,
            point_size=self._point_size,
            priority_shape=self.hovered_shape,
        )

        if target is None:
            self._release_cursor()
            self._set_highlight(
                hovered_shape=None,
                hovered_edge=None,
                hovered_vertex=None,
                hovered_rotation=None,
            )
            return

        if target.kind is HitKind.VERTEX:
            assert target.index is not None
            self._set_highlight(
                hovered_shape=target.shape,
                hovered_edge=None,
                hovered_vertex=target.index,
                hovered_rotation=None,
            )
            self._highlight_vertex(index=target.index, mode="move")
            self._apply_cursor(CursorRole.HANDLE)
            status_messages.append(self.tr("Click & drag to move point"))
            if target.shape.can_remove_point():
                status_messages.append(
                    self.tr("Hold %s and click to delete the point")
                    % _utils.modifier_text(
                        Qt.KeyboardModifier.AltModifier
                        | Qt.KeyboardModifier.ShiftModifier
                    )
                )
            return

        if target.kind is HitKind.ROTATION_HANDLE:
            assert target.index is not None
            self._set_highlight(
                hovered_shape=target.shape,
                hovered_edge=None,
                hovered_vertex=None,
                hovered_rotation=target.index,
            )
            self._highlight_rotation_point(index=target.index, mode="move")
            self._apply_cursor(CursorRole.HANDLE)
            status_messages.append(self.tr("Click & drag to rotate the shape"))
            return

        if target.kind is HitKind.EDGE:
            assert target.index is not None
            self._set_highlight(
                hovered_shape=target.shape,
                hovered_edge=target.index,
                hovered_vertex=None,
                hovered_rotation=None,
            )
            self._apply_cursor(CursorRole.HANDLE)
            status_messages.append(
                self.tr("Hold %s and click to add a point on the edge")
                % _utils.modifier_text(Qt.KeyboardModifier.AltModifier)
            )
            return

        if target.kind is HitKind.BODY:
            self._set_highlight(
                hovered_shape=target.shape,
                hovered_edge=None,
                hovered_vertex=None,
                hovered_rotation=None,
            )
            if target.shape.locked:
                status_messages.append(self.tr("Shape is locked"))
                self._release_cursor()
                return
            status_messages.append(self.tr("Click & drag to move shape"))
            self._apply_cursor(CursorRole.GRAB)
            return

        typing.assert_never(target.kind)

    def add_point_to_edge(self) -> None:
        shape = self._last_hovered_shape
        index = self._last_hovered_edge
        point = self._prev_move_point
        if shape is None or index is None or point is None or shape.locked:
            return
        shape.insert_point(i=index, point=(point.x(), point.y()))
        self._highlight_vertex(index=index, mode="move")
        self.hovered_shape = shape
        self._hovered_vertex = index
        self._hovered_edge = None
        self._is_moving_shape = True
        # Repaint now; otherwise the edit is invisible until the next mouse move.
        self.update()

    def remove_selected_point(self) -> bool:
        shape = self._last_hovered_shape
        index = self._last_hovered_vertex
        if (
            shape is None
            or index is None
            or shape.locked
            or not shape.can_remove_point()
        ):
            return False
        shape.remove_point(i=index)
        self._clear_highlight_state()
        # Drop the hovered vertex and selection so the press that deleted the
        # point cannot also drag the adjacent vertex (#968) or the whole shape.
        self.deselect_shape()
        self.hovered_shape = shape
        self._hovered_vertex = None
        self._last_hovered_vertex = None
        self._is_moving_shape = True  # commit the removal on release
        # Repaint now; otherwise the edit is invisible until the next mouse move.
        self.update()
        return True

    def mousePressEvent(self, a0: QtGui.QMouseEvent, /) -> None:
        pos: QPointF = self.transform_widget_point_to_image(a0.position())
        self._dispatch_pointer_press(pos=pos, event=a0)
        self._update_status(extra_messages=None)

    def _dispatch_pointer_press(
        self, *, pos: QPointF, event: QtGui.QMouseEvent
    ) -> None:
        self._clear_ai_existing_shape_highlights()
        button = event.button()
        if button == Qt.MouseButton.LeftButton:
            self._press_left(pos=pos, event=event)
            return
        if button == Qt.MouseButton.RightButton and self.mode == _CanvasMode.EDIT:
            self._press_right(pos=pos, event=event)
            return
        if button == Qt.MouseButton.MiddleButton and (
            self._is_image_overflowing_viewport() or not self._view_offset.isNull()
        ):
            self._begin_pan(event=event)

    def _press_left(self, *, pos: QPointF, event: QtGui.QMouseEvent) -> None:
        is_shift_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if self.mode == _CanvasMode.CREATE:
            self._press_left_while_drawing(
                pos=pos, event=event, is_shift_pressed=is_shift_pressed
            )
            return
        if self.mode == _CanvasMode.EDIT:
            self._press_left_while_editing(pos=pos, event=event)

    def _press_left_while_drawing(
        self,
        *,
        pos: QPointF,
        event: QtGui.QMouseEvent,
        is_shift_pressed: bool,
    ) -> None:
        if self._current is None and self._should_constrain_to_pixmap(pos):
            return
        if self._reject_incompatible_point_prompt():
            return
        if self._current is not None:
            self._extend_current_shape(current=self._current, event=event)
            return
        self._start_new_shape(pos=pos, event=event, is_shift_pressed=is_shift_pressed)

    def _reject_incompatible_point_prompt(self) -> bool:
        if self.create_mode != "ai_points_to_shape":
            return False
        model_name = self.get_ai_model_name()
        if _ai_models.supports_point_prompts(model_name=model_name):
            return False
        self.point_prompt_rejected.emit(model_name)
        return True

    def _extend_current_shape(
        self, *, current: _DraftShape, event: QtGui.QMouseEvent
    ) -> None:
        mode = self.create_mode
        if mode in ("polygon", "linestrip", "ai_points_to_shape"):
            self._commit_preview_vertex(current=current, event=event)
        elif mode == "oriented_rectangle":
            if len(current.points) == ORIENTED_RECTANGLE_POINT_COUNT:
                self._finalize()
            else:
                assert len(current.points) == 1
                self._lock_oriented_rectangle_first_edge(current=current)
        else:
            assert mode in ("rectangle", "circle", "line", "ai_box_to_shape")
            assert len(current.points) == 1
            self._current = dataclasses.replace(current, points=self._line.points)
            self._finalize()

    def _commit_preview_vertex(
        self, *, current: _DraftShape, event: QtGui.QMouseEvent
    ) -> None:
        # The preview segment runs from the last committed vertex to the cursor.
        # A click promotes its cursor end into the draft, and the next preview
        # segment collapses onto that vertex until the cursor moves again.
        vertex = self._line.points[1]
        label = self._line.point_labels[1]
        current = current.add_point(
            vertex, label=label, autoclose=self.create_mode == "polygon"
        )
        self._current = current
        if current.closed or self._is_final_open_path_click(event=event):
            self._finalize()
            return
        self._line = dataclasses.replace(
            self._line, points=(vertex, vertex), point_labels=(label, label)
        )

    def _is_final_open_path_click(self, *, event: QtGui.QMouseEvent) -> bool:
        # A polygon ends by returning to its first vertex; the modes with no
        # natural end let Ctrl mark the last click instead.
        if self.create_mode == "polygon":
            return False
        return bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)

    def _lock_oriented_rectangle_first_edge(self, *, current: _DraftShape) -> None:
        first_corner = self._line.points[0]
        second_corner = self._line.points[1]
        self._current = dataclasses.replace(
            current,
            points=(
                first_corner,
                second_corner,
                QPointF(second_corner),
                QPointF(first_corner),
            ),
            point_labels=(1, 1, 1, 1),
        )
        self._line = dataclasses.replace(
            self._line, points=(second_corner,) + self._line.points[1:]
        )

    def _unlock_oriented_rectangle_first_edge(self, *, current: _DraftShape) -> None:
        anchor = current.points[0]
        self._current = dataclasses.replace(
            current, points=(anchor,), point_labels=(current.point_labels[0],)
        )
        self._line = dataclasses.replace(self._line, points=(anchor, anchor))

    def _start_new_shape(
        self,
        *,
        pos: QPointF,
        event: QtGui.QMouseEvent,
        is_shift_pressed: bool,
    ) -> None:
        mode = self.create_mode
        if mode in _AI_CREATE_MODES:
            model_name = self.get_ai_model_name()
            if not self.ensure_ai_model_ready(model_name):
                return

        self._current = _DraftShape(
            shape_type=_CREATE_MODE_TO_SHAPE_TYPE[mode]
        ).add_point(pos, label=0 if is_shift_pressed else 1)

        if mode == "point":
            self._finalize()
            return
        if (
            mode == "ai_points_to_shape"
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self._finalize()
            return

        self._line = dataclasses.replace(
            self._line,
            points=(pos, pos),
            point_labels=(
                (0, 0) if mode == "ai_points_to_shape" and is_shift_pressed else (1, 1)
            ),
        )
        self.drawing_polygon.emit(True)  # noqa: FBT003 -- Qt signal payload is positional
        self.update()

    def _press_left_while_editing(
        self, *, pos: QPointF, event: QtGui.QMouseEvent
    ) -> None:
        modifiers = event.modifiers()
        if self._maybe_modify_polygon_topology(modifiers=modifiers):
            # remove_selected_point already repainted; just consume the press.
            return
        if self._is_rotation_point_selected():
            self._capture_rotation_anchors()
        self._select_shape_point(
            pos,
            multiple_selection_mode=modifiers == Qt.KeyboardModifier.ControlModifier,
        )
        self._prev_point = pos
        self.update()

    def _maybe_modify_polygon_topology(self, *, modifiers: Qt.KeyboardModifier) -> bool:
        # Returns True only when the press is consumed as a terminal edit (a point
        # removal), so the caller skips point selection and starts no drag. Adding
        # a point intentionally falls through so the new vertex can be dragged.
        if self._is_edge_selected() and modifiers == Qt.KeyboardModifier.AltModifier:
            self.add_point_to_edge()
            return False
        if self._is_vertex_selected() and modifiers == (
            Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier
        ):
            return self.remove_selected_point()
        return False

    def _press_right(self, *, pos: QPointF, event: QtGui.QMouseEvent) -> None:
        if _should_reselect_on_right_press(
            selected_shapes=self.selected_shapes, hovered_shape=self.hovered_shape
        ):
            self._select_shape_point(
                pos,
                multiple_selection_mode=event.modifiers()
                == Qt.KeyboardModifier.ControlModifier,
            )
            self.update()
        self._prev_point = pos

    def _begin_pan(self, *, event: QtGui.QMouseEvent) -> None:
        self._apply_cursor(CursorRole.GRAB)
        self._pan_anchor = QPointF(self.mapToGlobal(event.position().toPoint()))

    def mouseReleaseEvent(self, a0: QtGui.QMouseEvent, /) -> None:
        self._dispatch_pointer_release(event=a0)
        self._commit_pending_shape_move()
        self._drag_anchor = None
        self._update_status(extra_messages=None)

    def _dispatch_pointer_release(self, *, event: QtGui.QMouseEvent) -> None:
        button = event.button()
        if button == Qt.MouseButton.RightButton:
            self._release_right(event=event)
            return
        if button == Qt.MouseButton.LeftButton:
            self._release_left()
            return
        if button == Qt.MouseButton.MiddleButton:
            self._finish_pan()

    def _release_right(self, *, event: QtGui.QMouseEvent) -> None:
        self._release_cursor()
        self.context_menu_origin = self.mapToGlobal(event.position().toPoint())
        try:
            self.context_menu.exec(self.context_menu_origin)  # type: ignore
        finally:
            self.context_menu_origin = None

    def _release_left(self) -> None:
        if self.mode != _CanvasMode.EDIT:
            return
        if self.hovered_shape is None:
            return
        if not self._hovered_shape_is_selected:
            return
        if self._is_moving_shape:
            return
        self.selection_changed.emit(
            [s for s in self.selected_shapes if s != self.hovered_shape]
        )

    def _finish_pan(self) -> None:
        # Reset state and cursor unconditionally so a stray middle-button
        # release can never leave a grab cursor stuck on screen.
        self._pan_anchor = None
        self._release_cursor()

    def _is_image_overflowing_viewport(self) -> bool:
        if self.pixmap.isNull():
            return False
        viewport = self._scroll_viewport()
        if viewport is None:
            return False
        scaled_w = self.pixmap.width() * self.scale
        scaled_h = self.pixmap.height() * self.scale
        return scaled_w > viewport.width() or scaled_h > viewport.height()

    def _scroll_viewport(self) -> QtWidgets.QWidget | None:
        scroll_area = self._find_scroll_area()
        return scroll_area.viewport() if scroll_area is not None else None

    def _find_scroll_area(self) -> QtWidgets.QAbstractScrollArea | None:
        # Parentage can include viewport chrome, so do not assume the direct
        # parent owns scrolling.
        node: QtWidgets.QWidget | None = self.parentWidget()
        while node is not None:
            if isinstance(node, QtWidgets.QAbstractScrollArea):
                return node
            node = node.parentWidget()
        return None

    def _commit_pending_shape_move(self) -> None:
        if not self._is_moving_shape:
            return
        self._is_moving_shape = False
        # Compare every shape: the hovered shape can differ from the dragged
        # one, e.g. a point shape inside a box leaves the box hovered (#2844).
        backup = self.shape_backups[-1]
        if len(backup) != len(self.shapes) or any(
            not np.array_equal(before.points, after.points)
            for before, after in zip(backup, self.shapes)
        ):
            self.backup_shapes()
            self.shape_moved.emit()

    def _can_close_shape(self) -> bool:
        if self.mode != _CanvasMode.CREATE:
            return False
        if self._current is None:
            return False
        if self.create_mode == "oriented_rectangle":
            # Points 2 and 3 are seeded as duplicates of points 1 and 0 after
            # the first edge is locked; mouse movement reprojects them. Treat
            # the shape as closeable only once the third corner has moved.
            return (
                len(self._current.points) == ORIENTED_RECTANGLE_POINT_COUNT
                and self._current.points[2] != self._current.points[1]
            )
        minimum_points = {
            "ai_points_to_shape": 0,
            "linestrip": MIN_LINESTRIP_POINT_COUNT,
        }.get(self.create_mode, MIN_POLYGON_POINT_COUNT)
        return len(self._current.points) >= minimum_points

    def mouseDoubleClickEvent(self, a0: QtGui.QMouseEvent, /) -> None:
        if self.mode == _CanvasMode.CREATE:
            if self._double_click == "close" and self._can_close_shape():
                self._finalize()
            return
        if a0.button() != Qt.MouseButton.LeftButton:
            return
        pos: QPointF = self.transform_widget_point_to_image(a0.position())
        shape = self._find_pointed_shape(pos)
        if shape is None:
            return
        self.select_shapes(shapes=[shape])
        # The first click may have armed deselect-on-release for this shape.
        self._hovered_shape_is_selected = False
        self.shape_double_clicked.emit()

    def select_shapes(self, *, shapes: list[Shape]) -> None:
        self.selection_changed.emit(shapes)
        self.update()

    def select_neighbor_shape(self, *, key: Qt.Key) -> None:
        # Picks the nearest visible shape within the 90-degree cone opening in
        # the arrow key's direction, and leaves the selection as it is when
        # none lies there. With nothing selected, the shape closest to the
        # image's top-left corner is selected instead.
        candidates = [
            shape
            for shape in self.shapes
            if shape.visible and shape not in self.selected_shapes
        ]
        if not self.selected_shapes:
            if candidates:
                self.select_shapes(
                    shapes=[
                        min(
                            candidates,
                            key=lambda s: _shape_bounds(shape=s)
                            .center()
                            .manhattanLength(),
                        )
                    ]
                )
            return
        origin = _compute_shapes_bounds(shapes=self.selected_shapes).center()
        vector = _ARROW_KEY_TO_DIRECTION[key]
        scored: list[tuple[float, Shape]] = []
        for shape in candidates:
            delta = _shape_bounds(shape=shape).center() - origin
            along = delta.x() * vector.x() + delta.y() * vector.y()
            sideways = abs(delta.x() * vector.y() - delta.y() * vector.x())
            # Only the 90-degree cone counts as "that way", and sideways drift
            # costs double so a same-row neighbor beats a nearer diagonal one.
            if 0 < along and sideways <= along:
                scored.append((along + 2 * sideways, shape))
        if scored:
            self.select_shapes(shapes=[min(scored, key=lambda t: t[0])[1]])

    def _select_shape_point(
        self, point: QPointF, /, *, multiple_selection_mode: bool
    ) -> None:
        if self._hovered_vertex is not None:
            assert self.hovered_shape is not None
            self._highlight_vertex(index=self._hovered_vertex, mode="move")
            if self.deselect_shape():
                self.update()
            return

        clicked_shape = self._find_pointed_shape(point)
        if clicked_shape is None:
            if self.deselect_shape():
                self.update()
            return

        already_selected = clicked_shape in self.selected_shapes
        if already_selected:
            self._hovered_shape_is_selected = True
        else:
            new_selection = (
                self.selected_shapes + [clicked_shape]
                if multiple_selection_mode
                else [clicked_shape]
            )
            self.selection_changed.emit(new_selection)
            self._hovered_shape_is_selected = False
        self._record_drag_anchor(shapes=self._movable_selected_shapes(), click=point)

    def _find_pointed_shape(self, point: QPointF, /) -> Shape | None:
        # A hovered vertex or rotation handle acts on its own shape, so it wins
        # over a body lying under it.
        if self._hovered_vertex is not None or self._hovered_rotation is not None:
            return self.hovered_shape
        return _canvas_interaction.find_shape_at(
            shapes=self.shapes,
            point=np.array([point.x(), point.y()]),
            scale=self.scale,
            point_size=self._point_size,
            epsilon=self._epsilon,
        )

    def _record_drag_anchor(self, *, shapes: list[Shape], click: QPointF) -> None:
        if not shapes:
            self._drag_anchor = None
            return
        bounds = _compute_shapes_bounds(shapes=shapes)
        sources = {shape: shape.points.copy() for shape in shapes}
        for source in sources.values():
            source.setflags(write=False)
        self._drag_anchor = _DragAnchor(
            rel_tl=bounds.topLeft() - click,
            bounds=bounds,
            origin=QPointF(click),
            last_cursor=QPointF(click),
            sources=sources,
            limits=(self.pixmap.size(), self._allow_out_of_bounds_points),
        )

    def _bounded_move_vertex(
        self,
        *,
        shape: Shape,
        vertex_index: int,
        pos: QPointF,
        is_shift_pressed: bool,
    ) -> None:
        if vertex_index >= len(shape.points):
            logger.warning(
                "vertex_index is out of range: vertex_index={:d}, len(points)={:d}",
                vertex_index,
                len(shape.points),
            )
            return

        if shape.shape_type == "oriented_rectangle":
            self._bounded_move_oriented_rectangle_vertex(
                shape=shape, vertex_index=vertex_index, pos=pos
            )
            return

        if self._should_constrain_to_pixmap(pos):
            pos = _compute_intersection_edges_image(
                p1=QPointF(*shape.points[vertex_index]),
                p2=pos,
                image_size=self.pixmap.size(),
            )

        if is_shift_pressed and shape.shape_type == "rectangle":
            pos = _snap_cursor_pos_for_square(
                pos=pos, opposite_vertex=QPointF(*shape.points[1 - vertex_index])
            )

        shape.move_vertex(i=vertex_index, pos=(pos.x(), pos.y()))

    def _bounded_move_oriented_rectangle_vertex(
        self, *, shape: Shape, vertex_index: int, pos: QPointF
    ) -> None:
        assert len(shape.points) == ORIENTED_RECTANGLE_POINT_COUNT
        corners = tuple(QPointF(*point) for point in shape.points)
        new_corners = _reproject_oriented_rectangle_corners(
            corners=corners,
            vertex_index=vertex_index,
            pos=pos,
            image_size=self.pixmap.size(),
            allow_out_of_bounds=self._allow_out_of_bounds_points,
        )
        for i, corner in enumerate(new_corners):
            shape.move_vertex(i=i, pos=(corner.x(), corner.y()))

    def _drag_shapes(
        self, *, shapes: list[Shape], cursor: QPointF, constrain_cursor: bool
    ) -> None:
        if constrain_cursor and self._should_constrain_to_pixmap(cursor):
            return

        current_bounds = _compute_shapes_bounds(shapes=shapes)
        if (
            self._drag_anchor is None
            or self._drag_anchor.limits
            != (self.pixmap.size(), self._allow_out_of_bounds_points)
            or not self._drag_anchor.is_current(shapes=shapes, cursor=self._prev_point)
        ):
            self._record_drag_anchor(shapes=shapes, click=self._prev_point)
        anchor = self._drag_anchor
        assert anchor is not None
        # Re-clamping an identical request can introduce a rounding-only move.
        if anchor.requested_cursor == (cursor.x(), cursor.y()):
            return
        rel_tl, bounds = anchor.rel_tl, anchor.bounds

        target = cursor + rel_tl
        if not self._allow_out_of_bounds_points:
            pw = float(self.pixmap.width())
            ph = float(self.pixmap.height())
            min_x = min(0.0, pw - bounds.width(), current_bounds.left())
            max_x = max(0.0, pw - bounds.width(), current_bounds.left())
            min_y = min(0.0, ph - bounds.height(), current_bounds.top())
            max_y = max(0.0, ph - bounds.height(), current_bounds.top())
            target.setX(min(max(target.x(), min_x), max_x))
            target.setY(min(max(target.y(), min_y), max_y))

        self._prev_point = target - rel_tl
        anchor.place(cursor=self._prev_point)
        anchor.requested_cursor = (cursor.x(), cursor.y())

    def deselect_shape(self) -> bool:
        if not self.selected_shapes:
            return False
        self.selection_changed.emit([])
        self._hovered_shape_is_selected = False
        return True

    def delete_selected(self) -> list[Shape]:
        removed = self._movable_selected_shapes()
        if not removed:
            return []
        self.shapes = [s for s in self.shapes if s not in removed]
        self.backup_shapes()
        self.selected_shapes = [s for s in self.selected_shapes if s.locked]
        self._set_ai_existing_shape_highlights(shapes=[])
        self.update()
        return removed

    def delete_shape(self, *, shape: Shape) -> None:
        if shape in self.selected_shapes:
            self.selected_shapes.remove(shape)
        self.shapes = [s for s in self.shapes if s is not shape]
        self.backup_shapes()
        self._set_ai_existing_shape_highlights(shapes=[])
        self.update()

    def paintEvent(self, a0: QtGui.QPaintEvent, /) -> None:
        if self.pixmap.isNull():
            super().paintEvent(a0)
            return
        self._render_canvas()
        if self._current is not None:
            self._clear_highlight_state()

    def _render_canvas(self) -> None:
        self._palette_cache.clear()
        painter: QtGui.QPainter = self._painter
        painter.begin(self)
        try:
            self._setup_world_transform(painter=painter)
            for layer in self._render_layers():
                layer(painter)
        finally:
            painter.end()

    def _setup_world_transform(self, *, painter: QtGui.QPainter) -> None:
        for hint in (
            QtGui.QPainter.RenderHint.Antialiasing,
            QtGui.QPainter.RenderHint.SmoothPixmapTransform,
        ):
            painter.setRenderHint(hint)
        painter.translate(self._compute_image_origin_offset(area=None) * self.scale)

    def _render_layers(self) -> tuple[Callable[[QtGui.QPainter], None], ...]:
        # Order is z-order, back-to-front.
        return (
            self._draw_pixmap_layer,
            self._draw_crosshair_layer,
            self._draw_committed_shapes_layer,
            self._draw_active_shape_layer,
            self._draw_preview_overlay_layer,
            self._draw_ai_existing_match_layer,
        )

    def _draw_pixmap_layer(self, painter: QtGui.QPainter, /) -> None:
        target = QtCore.QRectF(
            0.0,
            0.0,
            self.pixmap.width() * self.scale,
            self.pixmap.height() * self.scale,
        )
        painter.drawPixmap(target, self.pixmap, QtCore.QRectF(self.pixmap.rect()))

    def _draw_crosshair_layer(self, painter: QtGui.QPainter, /) -> None:
        cursor: QPointF | None = self._prev_move_point
        if not self._should_draw_crosshair(cursor=cursor):
            return
        assert cursor is not None
        painter.setPen(self.palette().color(QtGui.QPalette.ColorRole.WindowText))
        cx = int(cursor.x() * self.scale)
        cy = int(cursor.y() * self.scale)
        if self._allow_out_of_bounds_points:
            # The cursor may be in the margin around the image, so span the whole
            # viewport instead of stopping the lines at the image edge.
            offset = self._compute_image_origin_offset(area=None) * self.scale
            area = super().size()
            left = int(-offset.x())
            top = int(-offset.y())
            right = int(-offset.x() + area.width())
            bottom = int(-offset.y() + area.height())
        else:
            left = top = 0
            right = int(self.pixmap.width() * self.scale) - 1
            bottom = int(self.pixmap.height() * self.scale) - 1
        painter.drawLine(left, cy, right, cy)
        painter.drawLine(cx, top, cx, bottom)

    def _should_draw_crosshair(self, *, cursor: QPointF | None) -> bool:
        if self.mode != _CanvasMode.CREATE:
            return False
        if not self._crosshair[self._create_mode]:
            return False
        if cursor is None:
            return False
        return not self._should_constrain_to_pixmap(cursor)

    def _draw_committed_shapes_layer(self, painter: QtGui.QPainter, /) -> None:
        # Zoomed in, the scroll area shows a small part of the canvas; skip the
        # shapes outside it. An unshown canvas (offscreen render) has no visible
        # region, so it paints everything.
        visible = self.visibleRegion().boundingRect()
        visible_rect = (
            None
            if visible.isEmpty()
            else painter.transform().inverted()[0].mapRect(QRectF(visible))
        )
        for shape in self.shapes:
            if not shape.visible:
                continue
            context = self._render_context(
                shape=shape, highlighted=shape is self.hovered_shape
            )
            if visible_rect is not None and not intersects_rect(
                painter=painter, shape=shape, context=context, rect=visible_rect
            ):
                continue
            render_shape(painter=painter, shape=shape, context=context)

    def _draw_active_shape_layer(self, painter: QtGui.QPainter, /) -> None:
        if self._current is None:
            return
        assert len(self._line.points) == len(self._line.point_labels)
        self._render_draft(painter=painter, draft=self._current, highlighted=True)
        self._render_draft(painter=painter, draft=self._line, highlighted=False)

    def _draw_preview_overlay_layer(self, painter: QtGui.QPainter, /) -> None:
        previews = self._build_preview_shapes()
        if not previews:
            return
        context = self._draft_render_context(
            selected=self._fill_drawing,
            fill=self._fill_drawing,
            highlight=None,
            rotation_highlight=None,
        )
        for preview in previews:
            render_shape(painter=painter, shape=preview, context=context)

    def _draw_ai_existing_match_layer(self, painter: QtGui.QPainter, /) -> None:
        AI_EXISTING_MATCH_PALETTE: Final[Palette] = Palette(
            line=QtGui.QColor(255, 170, 0),
            fill=QtGui.QColor(255, 170, 0, 64),
            select_line=QtGui.QColor(255, 170, 0),
            select_fill=QtGui.QColor(255, 170, 0, 64),
            vertex_fill=QtGui.QColor(255, 170, 0),
            hvertex_fill=QtGui.QColor(255, 255, 255),
        )
        context = ShapeRenderContext(
            scale=self.scale,
            palette=AI_EXISTING_MATCH_PALETTE,
            point_size=self._point_size,
            point_type=self._point_type,
            selected=False,
            fill=True,
            highlight=None,
            rotation_highlight=None,
            line_style=Qt.PenStyle.DashLine,
        )
        for shape in self._ai_existing_shape_highlights:
            render_shape(painter=painter, shape=shape, context=context)

    def _render_draft(
        self, *, painter: QtGui.QPainter, draft: _DraftShape, highlighted: bool
    ) -> None:
        shape = _draft_to_shape(draft)
        context = self._draft_render_context(
            selected=False,
            fill=False,
            highlight=self._highlight if highlighted else None,
            rotation_highlight=self._rotation_highlight if highlighted else None,
        )
        render_shape(painter=painter, shape=shape, context=context)

    def _build_preview_shapes(self) -> list[Shape]:
        if self.create_mode == "ai_points_to_shape":
            # Defer inference until painting ends; unchanged inputs stop the loop.
            self._ai_preview_timer.start(0)
        if self._current is None:
            return []
        if self.create_mode == "polygon":
            return [self._build_polygon_preview(current=self._current)]
        if self.create_mode == "ai_points_to_shape":
            return self._ai_points_preview
        return []

    def _build_polygon_preview(self, *, current: _DraftShape) -> Shape:
        # The cursor closes the shape, so previewing a fill needs one fewer point.
        MIN_POINTS_FOR_FILL_PREVIEW: Final = 2

        preview = current
        if self._fill_drawing and len(preview.points) >= MIN_POINTS_FOR_FILL_PREVIEW:
            preview = preview.add_point(self._line.points[1], autoclose=True)
        return _draft_to_shape(preview)

    def _refresh_ai_points_preview(self) -> None:
        current = self._current
        if current is None or self.create_mode != "ai_points_to_shape":
            self._ai_points_preview = []
            self._ai_points_preview_key = None
            return
        key = (
            current,
            self._line,
            self._ai_assist_session.model_name,
            self._ai_assist_session.output_format,
            self._ai_assist_session.polygon_detail,
            self._ai_suppress_existing_shape_matches,
            self._allow_out_of_bounds_points,
            self.pixmap.cacheKey(),
            tuple(self.shapes),
        )
        if key == self._ai_points_preview_key:
            return
        self._ai_points_preview_key = key
        if not _ai_models.supports_point_prompts(model_name=self.get_ai_model_name()):
            self._ai_points_preview = []
            self._set_ai_existing_shape_highlights(shapes=[])
            self.update()
            return
        preview = current.add_point(
            self._line.points[1],
            label=self._line.point_labels[1],
        )
        try:
            proposal = self._propose_ai_shapes(
                prompt_kind="points",
                points=preview.points,
                point_labels=preview.point_labels,
            )
        except Exception as e:
            self._ai_points_preview = []
            self._set_ai_existing_shape_highlights(shapes=[])
            # Repeated failed prompts report once; a success re-arms the report.
            if not self._ai_inference_failed:
                self._report_inference_failure(error=e)
        else:
            self._ai_inference_failed = False
            self._ai_points_preview = proposal.new_shapes
            self._set_ai_existing_shape_highlights(
                shapes=proposal.matching_existing_shapes
            )
        self.update()

    def transform_widget_point_to_image(self, point: QPointF, /) -> QPointF:
        origin = self._compute_image_origin_offset(area=None)
        return point / self.scale - origin

    def transform_image_point_to_widget(
        self, point: QPointF, /, *, area: QtCore.QSize | None = None
    ) -> QPointF:
        return (point + self._compute_image_origin_offset(area=area)) * self.scale

    def _compute_image_origin_offset(self, *, area: QtCore.QSize | None) -> QPointF:
        if area is None:
            area = super().size()
        scaled_w = self.pixmap.width() * self.scale
        scaled_h = self.pixmap.height() * self.scale
        slack_w = max(area.width() - scaled_w, 0.0)
        slack_h = max(area.height() - scaled_h, 0.0)
        return (QPointF(slack_w, slack_h) / 2.0 + self._view_offset) / self.scale

    def is_out_of_pixmap(self, p: QPointF, /) -> bool:
        return _is_out_of_image(p, self.pixmap.size())

    def _should_constrain_to_pixmap(self, point: QPointF, /) -> bool:
        return not self._allow_out_of_bounds_points and self.is_out_of_pixmap(point)

    def _finalize(self) -> None:
        assert self._current is not None
        if self._reject_incompatible_point_prompt():
            return
        if self.create_mode in _AI_CREATE_MODES:
            try:
                proposal = self._build_ai_proposal()
            except Exception as e:
                self._report_inference_failure(error=e)
                self._cancel_current_shape()
                return
            self._ai_inference_failed = False
            new_shapes = proposal.new_shapes
            if not new_shapes:
                if not proposal.matching_existing_shapes:
                    self.inference_produced_no_shapes.emit()
                self._cancel_current_shape()
                self._set_ai_existing_shape_highlights(
                    shapes=proposal.matching_existing_shapes
                )
                return
            self._set_ai_existing_shape_highlights(
                shapes=proposal.matching_existing_shapes
            )
        else:
            self._current = self._current.close()
            if _is_degenerate_draft(self._current):
                self.degenerate_shape_rejected.emit()
                self._cancel_current_shape()
                return
            new_shapes = [_draft_to_shape(self._current)]
        self.shapes.extend(new_shapes)
        self.backup_shapes()
        self._reset_after_shape_creation()

    def _build_ai_proposal(self) -> _automation.AiAssistProposal:
        assert self._current is not None
        if self.create_mode == "ai_points_to_shape":
            return self._propose_ai_shapes(
                prompt_kind="points",
                points=self._current.points,
                point_labels=self._current.point_labels,
            )
        if self.create_mode == "ai_box_to_shape":
            # point_labels: 2=box corner, 3=opposite box corner (SAM convention)
            return self._propose_ai_shapes(
                prompt_kind="box",
                points=_normalize_bbox_points(bbox_points=self._current.points),
                point_labels=[2, 3],
            )
        raise AssertionError(f"unreachable: {self.create_mode}")

    def _reset_after_shape_creation(self) -> None:
        self._current = None
        # new_shape's handler blocks on the modal label dialog, so paint the
        # committed shape synchronously first. Some modes, including point and
        # AI-Box, can finalize without a matching preview on screen.
        self.repaint()
        self.new_shape.emit()
        self.update()

    def _cancel_current_shape(self) -> None:
        self._current = None
        self._set_ai_existing_shape_highlights(shapes=[])
        self.drawing_polygon.emit(False)  # noqa: FBT003 -- Qt signal payload is positional
        self.update()

    def _set_ai_existing_shape_highlights(self, *, shapes: list[Shape]) -> None:
        self._ai_existing_shape_highlights = shapes[:]

    def _clear_ai_existing_shape_highlights(self) -> None:
        if self._ai_existing_shape_highlights:
            self._set_ai_existing_shape_highlights(shapes=[])
        self.update()

    def _compute_canvas_size(self) -> QtCore.QSize:
        if self.pixmap.isNull():
            return super().minimumSizeHint()
        scaled = self._compute_scaled_pixmap_size()
        available = self.compute_settled_viewport_size()
        if available is None:
            return scaled
        return scaled.expandedTo(available)

    def _compute_scaled_pixmap_size(self) -> QtCore.QSize:
        return QtCore.QSize(
            int(self.pixmap.width() * self.scale),
            int(self.pixmap.height() * self.scale),
        )

    def compute_settled_viewport_size(self) -> QtCore.QSize | None:
        # The scroll area shows or hides its scrollbars after the next layout
        # pass, so the live viewport size lags a scale change until then.
        # Return the size it settles at for the current scale.
        if self.pixmap.isNull():
            return None
        scroll_area = self._find_scroll_area()
        if scroll_area is None:
            return None
        scaled = self._compute_scaled_pixmap_size()
        scaled_w, scaled_h = scaled.width(), scaled.height()

        viewport_size = scroll_area.maximumViewportSize()
        h_bar_height = scroll_area.horizontalScrollBar().sizeHint().height()
        v_bar_width = scroll_area.verticalScrollBar().sizeHint().width()
        needs_h_bar = scaled_w > viewport_size.width()
        needs_v_bar = scaled_h > viewport_size.height()
        if needs_v_bar:
            needs_h_bar = scaled_w > viewport_size.width() - v_bar_width
        if needs_h_bar:
            needs_v_bar = scaled_h > viewport_size.height() - h_bar_height

        available_w = viewport_size.width() - (v_bar_width if needs_v_bar else 0)
        available_h = viewport_size.height() - (h_bar_height if needs_h_bar else 0)
        return QtCore.QSize(available_w, available_h)

    def sizeHint(self) -> QtCore.QSize:
        return self._compute_canvas_size()

    def minimumSizeHint(self) -> QtCore.QSize:
        return self._compute_canvas_size()

    def wheelEvent(self, a0: QtGui.QWheelEvent, /) -> None:
        self._clear_ai_existing_shape_highlights()
        mods: Qt.KeyboardModifier = a0.modifiers()
        delta: QPoint = a0.angleDelta()
        if delta.isNull():
            a0.accept()
            return
        if mods == Qt.KeyboardModifier.ControlModifier:
            # with Ctrl/Command key
            # zoom
            if delta.y() != 0:
                self.zoom_request.emit(delta.y(), a0.position())
        elif mods == Qt.KeyboardModifier.ShiftModifier and delta.x() == 0:
            # Shift+wheel scrolls horizontally. macOS swaps the axis for us,
            # but Linux/Windows deliver the delta on y and expect the app to
            # remap it.
            self.scroll_request.emit(delta.y(), Qt.Orientation.Horizontal)
        else:
            # scroll
            self.scroll_request.emit(delta.x(), Qt.Orientation.Horizontal)
            self.scroll_request.emit(delta.y(), Qt.Orientation.Vertical)
        a0.accept()

    def _move_by_keyboard(self, *, offset: QPointF) -> None:
        shapes = self._movable_selected_shapes()
        if not shapes:
            return
        self._drag_shapes(
            shapes=shapes,
            cursor=self._prev_point + offset,
            constrain_cursor=False,
        )
        self.update()
        self._is_moving_shape = True

    def keyPressEvent(self, a0: QtGui.QKeyEvent, /) -> None:
        self._clear_ai_existing_shape_highlights()
        modifiers = a0.modifiers()
        key = a0.key()
        if self.mode == _CanvasMode.CREATE:
            if key == Qt.Key.Key_Escape and self._current is not None:
                self._cancel_current_shape()
            elif (
                key in (Qt.Key.Key_Return, Qt.Key.Key_Space) and self._can_close_shape()
            ):
                self._finalize()
            elif modifiers == Qt.KeyboardModifier.AltModifier:
                self._snapping = False
        elif self.mode == _CanvasMode.EDIT:
            direction = _ARROW_KEY_TO_DIRECTION.get(Qt.Key(key))
            if direction is not None:
                self._move_by_keyboard(offset=direction * MOVE_SPEED)
            elif a0.matches(QtGui.QKeySequence.StandardKey.SelectAll):
                self.select_shapes(shapes=self.shapes[:])
        self._update_status(extra_messages=None)

    def keyReleaseEvent(self, a0: QtGui.QKeyEvent, /) -> None:
        modifiers = a0.modifiers()
        if self.mode == _CanvasMode.CREATE:
            if not modifiers:
                self._snapping = True
        elif self.mode == _CanvasMode.EDIT:
            if self._is_moving_shape and self._movable_selected_shapes():
                self._commit_pending_shape_move()
                self._drag_anchor = None

    def set_last_label(self, *, text: str, flags: dict[str, bool]) -> list[Shape]:
        if not text:
            raise ValueError("text must not be empty")
        shapes = []
        for shape in reversed(self.shapes):
            if shape.label is not None:
                break
            shapes.append(shape)
        shapes.reverse()
        for shape in shapes:
            shape.label = text
            shape.flags = flags
        return shapes

    def undo_last_line(self) -> None:
        if self.create_mode in _AI_CREATE_MODES:
            # Remove all unlabeled shapes at the tail (added by AI in one shot)
            while self.shapes and self.shapes[-1].label is None:
                self.shapes.pop()
            self._cancel_current_shape()
            return
        self._current = _shape_to_draft(self.shapes.pop()).open()
        if self.create_mode in POLYLINE_SHAPE_TYPES:
            self._line = dataclasses.replace(
                self._line,
                points=(self._current.points[-1], self._current.points[0]),
                point_labels=(
                    self._current.point_labels[-1],
                    self._current.point_labels[0],
                ),
            )
        elif self.create_mode in (
            "rectangle",
            "line",
            "circle",
            "ai_box_to_shape",
        ):
            self._current = dataclasses.replace(
                self._current,
                points=self._current.points[0:1],
                point_labels=self._current.point_labels[0:1],
            )
        elif self.create_mode == "point":
            self._current = None
        else:
            assert self.create_mode == "oriented_rectangle"
        self.drawing_polygon.emit(True)  # noqa: FBT003 -- Qt signal payload is positional

    def undo_last_point(self) -> None:
        current = self._current
        if current is None or current.closed:
            return
        if (
            self.create_mode == "oriented_rectangle"
            and len(current.points) == ORIENTED_RECTANGLE_POINT_COUNT
        ):
            self._unlock_oriented_rectangle_first_edge(current=current)
            self.update()
            return
        current = current.pop_point()
        self._current = current
        if len(current.points) > 0:
            self._line = dataclasses.replace(
                self._line, points=(current.points[-1],) + self._line.points[1:]
            )
            self.update()
        else:
            self._cancel_current_shape()

    def _reset_interaction_state(self) -> None:
        self._drag_anchor = None
        self._current = None
        self.hovered_shape = None
        self._hovered_vertex = None
        self._hovered_edge = None
        self._hovered_rotation = None
        self._clear_highlight_state()
        self._set_ai_existing_shape_highlights(shapes=[])

    def load_pixmap(self, *, pixmap: QtGui.QPixmap, clear_shapes: bool = True) -> None:
        self.pixmap = pixmap
        self._drag_anchor = None
        self._pixmap_hash = None
        # A new image is a fresh inference context that should surface its own
        # first failure rather than staying muted by the prior image's latch.
        self._ai_inference_failed = False
        self._set_ai_existing_shape_highlights(shapes=[])
        if clear_shapes:
            self.shapes = []
        self.update()

    def load_shapes(self, *, shapes: list[Shape], replace: bool = True) -> None:
        self.shapes = list(shapes) if replace else self.shapes + list(shapes)
        self.backup_shapes()
        self._reset_interaction_state()
        self.update()

    def set_shape_visible(self, *, shape: Shape, value: bool) -> None:
        if shape.visible == value:
            return
        shape.visible = value
        self.update()

    def _apply_cursor(self, role: CursorRole, /) -> None:
        if role == self._cursor:
            return
        shape = _canvas_interaction.cursor_shape_for(role)
        # Push on first apply; swap the top of the stack we already own afterwards.
        if self._cursor == CursorRole.DEFAULT:
            QtWidgets.QApplication.setOverrideCursor(shape)
        else:
            QtWidgets.QApplication.changeOverrideCursor(shape)
        self._cursor = role

    def _release_cursor(self) -> None:
        if self._cursor == CursorRole.DEFAULT:
            return
        self._cursor = CursorRole.DEFAULT
        QtWidgets.QApplication.restoreOverrideCursor()

    def reset_state(self) -> None:
        self._ai_preview_timer.stop()
        self._ai_points_preview = []
        self._ai_points_preview_key = None
        self._release_cursor()
        self.pixmap = QtGui.QPixmap()
        self._pixmap_hash = None
        self._drag_anchor = None
        self.shapes = []
        self.shape_backups = collections.deque(maxlen=self._num_backups)
        self._is_moving_shape = False
        self.selected_shapes = []
        self._current = None
        self._view_offset = QPointF()
        self._highlight = None
        self._rotation_highlight = None
        self._set_ai_existing_shape_highlights(shapes=[])
        self.hovered_shape = None
        self._last_hovered_shape = None
        self._hovered_vertex = None
        self._last_hovered_vertex = None
        self._hovered_edge = None
        self._last_hovered_edge = None
        self._hovered_rotation = None
        self.update()


def _is_degenerate_draft(draft: _DraftShape, /) -> bool:
    points = draft.points
    shape_type = draft.shape_type
    if shape_type == "polygon":
        return len({(p.x(), p.y()) for p in points}) < MIN_POLYGON_POINT_COUNT
    if shape_type == "linestrip":
        return len({(p.x(), p.y()) for p in points}) < MIN_LINESTRIP_POINT_COUNT
    if shape_type == "rectangle":
        return (
            len(points) != RECTANGLE_POINT_COUNT
            or points[0].x() == points[1].x()
            or points[0].y() == points[1].y()
        )
    if shape_type in ("circle", "line"):
        return len(points) != CIRCLE_POINT_COUNT or points[0] == points[1]
    if shape_type == "oriented_rectangle":
        return (
            len(points) != ORIENTED_RECTANGLE_POINT_COUNT
            or points[0] == points[1]
            or points[1] == points[2]
        )
    return False


def _normalize_bbox_points(*, bbox_points: Sequence[QPointF]) -> list[QPointF]:
    if len(bbox_points) != RECTANGLE_POINT_COUNT:
        raise ValueError(f"Expected 2 points for bbox, got {len(bbox_points)}")

    p1, p2 = bbox_points
    xmin = min(p1.x(), p2.x())
    ymin = min(p1.y(), p2.y())
    xmax = max(p1.x(), p2.x())
    ymax = max(p1.y(), p2.y())
    return [QPointF(xmin, ymin), QPointF(xmax, ymax)]


def _snap_cursor_pos_for_square(*, pos: QPointF, opposite_vertex: QPointF) -> QPointF:
    offset = pos - opposite_vertex
    square = QtCore.QSizeF(1, 1).scaled(
        abs(offset.x()), abs(offset.y()), Qt.AspectRatioMode.KeepAspectRatio
    )
    return opposite_vertex + QPointF(
        -square.width() if offset.x() < 0 else square.width(),
        -square.height() if offset.y() < 0 else square.height(),
    )


def _compute_intersection_edges_image(
    *, p1: QPointF, p2: QPointF, image_size: QtCore.QSize
) -> QPointF:
    width = image_size.width()
    height = image_size.height()

    start_x = np.clip(p1.x(), 0.0, width)
    start_y = np.clip(p1.y(), 0.0, height)
    delta_x = p2.x() - start_x
    delta_y = p2.y() - start_y

    # Liang-Barsky line clipping.
    boundary_pairs = (
        ("x", start_x, -delta_x),
        ("x", width - start_x, delta_x),
        ("y", start_y, -delta_y),
        ("y", height - start_y, delta_y),
    )
    t_exit = 1.0
    exit_axis = "x"
    for axis, numerator, denominator in boundary_pairs:
        if denominator <= 0.0:
            continue
        t = numerator / denominator
        if t < t_exit:
            t_exit = t
            exit_axis = axis

    if t_exit > 0.0:
        return QPointF(start_x + t_exit * delta_x, start_y + t_exit * delta_y)

    # t_exit == 0: start is on a boundary and p2 is exterior. Slide along the
    # edge the segment actually exits through. At a corner start sits on both an
    # x and a y boundary, so the exiting axis, not start's position, picks it.
    if exit_axis == "x":
        return QPointF(start_x, np.clip(p2.y(), 0.0, height))
    return QPointF(np.clip(p2.x(), 0.0, width), start_y)


def _should_reselect_on_right_press(
    *, selected_shapes: list[Shape], hovered_shape: Shape | None
) -> bool:
    if not selected_shapes:
        return True
    if hovered_shape is None:
        return False
    return hovered_shape not in selected_shapes


def _opposite_corner_in_parallelogram(
    *, opposite_to: QPointF, neighbor1: QPointF, neighbor2: QPointF
) -> QPointF:
    return neighbor1 + neighbor2 - opposite_to


def _compute_shapes_bounds(*, shapes: list[Shape]) -> QRectF:
    assert shapes
    bounds = _shape_bounds(shape=shapes[0])
    for shape in shapes[1:]:
        rect = _shape_bounds(shape=shape)
        # Qt's rectangle union discards null rects, excluding point shapes.
        bounds.setCoords(
            min(bounds.left(), rect.left()),
            min(bounds.top(), rect.top()),
            max(bounds.right(), rect.right()),
            max(bounds.bottom(), rect.bottom()),
        )
    return bounds


def _project_oriented_rectangle_corners(
    *, anchor: QPointF, edge_axis: QPointF, moving: QPointF
) -> tuple[QPointF, QPointF]:
    perp = _utils.project_point_on_perpendicular_line(
        point=moving, line_start=edge_axis, line_end=anchor
    )
    para = _opposite_corner_in_parallelogram(
        opposite_to=perp, neighbor1=anchor, neighbor2=moving
    )
    return perp, para


def _is_out_of_image(point: QPointF, image_size: QtCore.QSize, /) -> bool:
    return (
        point.x() < 0
        or point.y() < 0
        or point.x() > image_size.width()
        or point.y() > image_size.height()
    )


def _reproject_oriented_rectangle_corners(
    *,
    corners: tuple[QPointF, ...],
    vertex_index: int,
    pos: QPointF,
    image_size: QtCore.QSize,
    allow_out_of_bounds: bool,
) -> tuple[QPointF, ...]:
    # The dragged corner and its two neighbors move so the shape stays a
    # parallelogram, clipped to the image unless out-of-bounds points are
    # allowed; the opposite anchor is fixed.
    anchor = corners[(vertex_index - 2) % 4]
    edge_axis = corners[(vertex_index - 1) % 4]
    moving = pos
    adjacent_perp, adjacent_para = _project_oriented_rectangle_corners(
        anchor=anchor, edge_axis=edge_axis, moving=moving
    )

    if not allow_out_of_bounds:
        if _is_out_of_image(moving, image_size):
            edge_a = _compute_intersection_edges_image(
                p1=adjacent_perp, p2=moving, image_size=image_size
            )
            edge_b = _compute_intersection_edges_image(
                p1=adjacent_para, p2=moving, image_size=image_size
            )
            if edge_a == edge_b:
                moving = QPointF(
                    np.clip(moving.x(), 0.0, image_size.width()),
                    np.clip(moving.y(), 0.0, image_size.height()),
                )
            else:
                moving = _utils.project_point_on_line(
                    point=moving, line_start=edge_a, line_end=edge_b
                )
            adjacent_perp, adjacent_para = _project_oriented_rectangle_corners(
                anchor=anchor, edge_axis=adjacent_para, moving=moving
            )

        if _is_out_of_image(adjacent_perp, image_size):
            adjacent_perp = _compute_intersection_edges_image(
                p1=anchor, p2=adjacent_perp, image_size=image_size
            )
            moving = _opposite_corner_in_parallelogram(
                opposite_to=anchor, neighbor1=adjacent_perp, neighbor2=adjacent_para
            )

        if _is_out_of_image(adjacent_para, image_size):
            adjacent_para = _compute_intersection_edges_image(
                p1=anchor, p2=adjacent_para, image_size=image_size
            )
            moving = _opposite_corner_in_parallelogram(
                opposite_to=anchor, neighbor1=adjacent_perp, neighbor2=adjacent_para
            )

    new_corners = list(corners)
    new_corners[vertex_index] = moving
    new_corners[(vertex_index + 1) % 4] = adjacent_perp
    new_corners[(vertex_index - 1) % 4] = adjacent_para
    return tuple(new_corners)

```


<a id="busercontent-com-wkentaro-labelme-main-labelme-label-file-py"></a>

## Source: https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/_label_file.py

```python
from __future__ import annotations

import base64
import io
import json
import math
import os
import stat
import time
import typing
from dataclasses import dataclass
from pathlib import Path
from pathlib import PureWindowsPath
from typing import Any
from typing import Final
from typing import cast

import numpy as np
import PIL.Image
import tifffile
from loguru import logger
from numpy.typing import NDArray

from labelme import __version__

from . import _utils
from ._shape import ShapeDict
from ._shape import ShapeType

PIL.Image.MAX_IMAGE_PIXELS = None


_SINGLE_CHANNEL_NDIM: Final = 2


def _validate_flags(*, flags: object) -> dict[str, bool]:
    if flags is None:
        return {}
    if not isinstance(flags, dict):
        raise TypeError(f"flags must be dict: {flags}")
    if not all(isinstance(k, str) and isinstance(v, bool) for k, v in flags.items()):
        raise TypeError(f"flags must be dict of str to bool: {flags}")
    return cast(dict[str, bool], flags)


def _validate_shape_semantics(
    *,
    shape_type: str,
    points: list[list[float]],
    mask: NDArray[np.bool_] | None,
) -> None:
    # Only invariants the GUI needs before Shape construction are checked.
    # Degenerate geometry (zero-extent rectangle, coincident points, 2-point
    # polygons) and mask/bbox extent drift can be produced by vertex edits and
    # fractional drags in released versions, so rejecting them would make
    # legitimately saved files unopenable.
    if shape_type not in typing.get_args(ShapeType):
        raise ValueError(f"shape_type is unsupported: {shape_type!r}")
    try:
        coordinates_are_finite = all(
            math.isfinite(coordinate) for point in points for coordinate in point
        )
    except OverflowError:
        coordinates_are_finite = False
    if not coordinates_are_finite:
        raise ValueError(f"points must contain finite coordinates: {points}")

    EXACT_POINT_COUNT_BY_SHAPE_TYPE: Final[dict[str, int]] = {
        "point": 1,
        "rectangle": 2,
        "line": 2,
        "circle": 2,
        "mask": 2,
        "oriented_rectangle": 4,
    }
    expected_point_count = EXACT_POINT_COUNT_BY_SHAPE_TYPE.get(shape_type)
    if expected_point_count is not None and len(points) != expected_point_count:
        noun = "point" if expected_point_count == 1 else "points"
        raise ValueError(
            f"points must contain exactly {expected_point_count} {noun} for "
            f"shape_type={shape_type!r}: {points}"
        )

    if shape_type != "mask":
        if mask is not None:
            raise ValueError(
                f"mask is only supported for shape_type='mask', got {shape_type!r}"
            )
        return
    if mask is None:
        raise ValueError("mask is required for shape_type='mask'")
    if mask.ndim != _SINGLE_CHANNEL_NDIM:
        raise ValueError(f"mask must decode to a 2D image, got shape {mask.shape}")


def _load_shape_json_obj(*, shape_json_obj: dict) -> ShapeDict:
    POINT_COORDINATE_COUNT: Final = 2
    SHAPE_KEYS: Final[set[str]] = {
        "label",
        "points",
        "group_id",
        "shape_type",
        "flags",
        "description",
        "mask",
        "locked",
    }

    if "label" not in shape_json_obj:
        raise ValueError(f"label is required: {shape_json_obj}")
    if not isinstance(shape_json_obj["label"], str):
        raise TypeError(f"label must be str: {shape_json_obj['label']}")
    label: str = shape_json_obj["label"]

    if "points" not in shape_json_obj:
        raise ValueError(f"points is required: {shape_json_obj}")
    if not isinstance(shape_json_obj["points"], list):
        raise TypeError(f"points must be list: {shape_json_obj['points']}")
    if not shape_json_obj["points"]:
        raise ValueError(f"points must be non-empty: {shape_json_obj}")
    if not all(
        isinstance(point, list)
        and len(point) == POINT_COORDINATE_COUNT
        and all(
            isinstance(xy, int | float) and not isinstance(xy, bool) for xy in point
        )
        for point in shape_json_obj["points"]
    ):
        raise ValueError(f"points must be list of [x, y]: {shape_json_obj['points']}")
    points: list[list[float]] = shape_json_obj["points"]

    if "shape_type" not in shape_json_obj:
        raise ValueError(f"shape_type is required: {shape_json_obj}")
    if not isinstance(shape_json_obj["shape_type"], str):
        raise TypeError(f"shape_type must be str: {shape_json_obj['shape_type']}")
    shape_type: str = shape_json_obj["shape_type"]

    flags = _validate_flags(flags=shape_json_obj.get("flags"))

    description: str = ""
    if shape_json_obj.get("description") is not None:
        if not isinstance(shape_json_obj["description"], str):
            raise TypeError(f"description must be str: {shape_json_obj['description']}")
        description = shape_json_obj["description"]

    group_id: int | None = None
    if shape_json_obj.get("group_id") is not None:
        if isinstance(shape_json_obj["group_id"], bool) or not isinstance(
            shape_json_obj["group_id"], int
        ):
            raise TypeError(f"group_id must be int: {shape_json_obj['group_id']}")
        group_id = shape_json_obj["group_id"]

    mask: NDArray[np.bool_] | None = None
    if shape_json_obj.get("mask") is not None:
        if not isinstance(shape_json_obj["mask"], str):
            raise TypeError(
                f"mask must be base64-encoded PNG: {shape_json_obj['mask']}"
            )
        try:
            mask = _utils.img_b64_to_arr(shape_json_obj["mask"]).astype(bool)
        except (OSError, ValueError) as e:
            raise ValueError(f"mask must be base64-encoded PNG: {e}") from e

    # Only a missing key means unlocked; a null would unlock a shape silently.
    locked: bool = False
    if "locked" in shape_json_obj:
        if not isinstance(shape_json_obj["locked"], bool):
            raise TypeError(f"locked must be bool: {shape_json_obj['locked']}")
        locked = shape_json_obj["locked"]

    _validate_shape_semantics(shape_type=shape_type, points=points, mask=mask)

    other_data = {k: v for k, v in shape_json_obj.items() if k not in SHAPE_KEYS}

    loaded: ShapeDict = ShapeDict(
        label=label,
        points=points,
        shape_type=shape_type,
        flags=flags,
        description=description,
        group_id=group_id,
        mask=mask,
        locked=locked,
        other_data=other_data,
    )
    if set(loaded.keys()) != SHAPE_KEYS | {"other_data"}:
        raise RuntimeError(
            f"unexpected keys: {set(loaded.keys())} != {SHAPE_KEYS | {'other_data'}}"
        )
    return loaded


def _dump_shape_to_json_obj(*, shape: ShapeDict) -> dict[str, Any]:
    json_obj: dict[str, Any] = dict(shape["other_data"])
    json_obj.update(
        label=shape["label"],
        points=[list(point) for point in shape["points"]],
        group_id=shape["group_id"],
        description=shape["description"],
        shape_type=shape["shape_type"],
        flags=shape["flags"],
        mask=None
        if shape["mask"] is None
        else _utils.img_arr_to_b64(shape["mask"].astype(np.uint8)),
    )
    # Written only when set, so files without locked shapes stay unchanged.
    if shape["locked"]:
        json_obj["locked"] = True
    return json_obj


class LabelFileError(Exception):
    """Base for read/write failures of labelme JSON annotation files."""


class LabelFileReadError(LabelFileError):
    """Wraps an underlying parse or image-decode failure during load."""


class ImageNotFoundError(LabelFileReadError):
    image_path: str

    def __init__(self, *, image_path: str) -> None:
        super().__init__(f"Image not found: {image_path}")
        self.image_path = image_path


# Qt's raster paint engine cannot handle an image whose width or height
# exceeds this, regardless of how high the allocation limit is raised.
RASTER_MAX_SIDE: Final = 32767


class ImageTooLargeError(OSError):
    """Raised when an image's dimensions exceed Qt raster engine display limits."""

    width: int
    height: int
    max_side: int

    def __init__(self, *, width: int, height: int, max_side: int) -> None:
        super().__init__(
            f"image is {width}x{height} pixels, exceeding the {max_side} pixel "
            "per-side limit"
        )
        self.width = width
        self.height = height
        self.max_side = max_side


class LabelFileWriteError(LabelFileError):
    """Wraps an underlying I/O failure during save."""


@dataclass(frozen=True)
class Annotation:
    image_path: str
    image_data: bytes
    shapes: list[ShapeDict]
    flags: dict[str, bool]
    other_data: dict[str, Any]


LABEL_FILE_SUFFIX: Final[str] = ".json"

_RESERVED_TOP_LEVEL_KEYS: Final[tuple[str, ...]] = (
    "version",
    "imageData",
    "imagePath",
    "shapes",
    "flags",
    "imageHeight",
    "imageWidth",
)


def is_label_file_path(*, filename: str) -> bool:
    return Path(filename).suffix.lower() == LABEL_FILE_SUFFIX


def read_image_file(*, filename: str, max_decode_mb: int | None = None) -> bytes:
    try:
        return _read_image_file(filename=filename, max_decode_mb=max_decode_mb)
    except OSError:
        raise
    except Exception as e:
        raise OSError(f"failed to read image {filename!r}: {e}") from e


def _read_image_file(*, filename: str, max_decode_mb: int | None) -> bytes:
    t_start = time.time()
    with _imread(filename, max_decode_mb=max_decode_mb) as image_pil:
        oriented: PIL.Image.Image = _utils.apply_exif_orientation(image_pil)

        ext = Path(filename).suffix.lower()
        if oriented is image_pil and ext in (".jpg", ".jpeg", ".png"):
            with open(filename, "rb") as f:
                image_data = f.read()
        else:
            with io.BytesIO() as f:
                has_transparency = "A" in oriented.mode or (
                    oriented.mode == "P" and "transparency" in oriented.info
                )
                fmt = "PNG" if has_transparency else "JPEG"
                if fmt == "JPEG" and oriented.mode == "P":
                    oriented = oriented.convert("RGB")
                elif fmt == "PNG" and oriented.mode == "PA":
                    oriented = oriented.convert("RGBA")
                oriented.save(fp=f, format=fmt, quality=95)
                f.seek(0)
                image_data = f.read()

    logger.debug(
        "Loaded image file: {!r} in {:.0f}ms", filename, (time.time() - t_start) * 1000
    )
    return image_data


def _check_image_dimensions(
    *,
    image_data: bytes,
    expected_height: int | None,
    expected_width: int | None,
) -> None:
    if expected_height is None and expected_width is None:
        return
    if expected_height is not None and (
        isinstance(expected_height, bool) or not isinstance(expected_height, int)
    ):
        raise TypeError(f"imageHeight must be int: {expected_height}")
    if expected_width is not None and (
        isinstance(expected_width, bool) or not isinstance(expected_width, int)
    ):
        raise TypeError(f"imageWidth must be int: {expected_width}")
    actual_w, actual_h = _utils.img_data_to_pil(image_data).size
    if expected_height is not None and expected_height != actual_h:
        raise ValueError(
            f"imageHeight mismatch: declared={expected_height}, actual={actual_h}"
        )
    if expected_width is not None and expected_width != actual_w:
        raise ValueError(
            f"imageWidth mismatch: declared={expected_width}, actual={actual_w}"
        )


def read_label_file_image_path(*, filename: str) -> str:
    # The recorded Image path is relative to the Annotation File.
    try:
        with open(filename, encoding="utf-8") as f:
            return _image_path_from_raw(json.load(f))
    # RuntimeError covers RecursionError from deeply nested JSON.
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as e:
        raise LabelFileReadError(f"failed to load {filename!r}: {e}") from e


def _image_path_from_raw(raw: dict[str, Any], /) -> str:
    # Annotation Files saved on Windows carry backslashes.
    return PureWindowsPath(raw["imagePath"]).as_posix()


def read_label_file(*, filename: str, max_decode_mb: int | None = None) -> Annotation:
    try:
        with open(filename, encoding="utf-8") as f:
            raw: dict[str, Any] = json.load(f)
        image_path = _image_path_from_raw(raw)
        if raw["imageData"] is None:
            resolved_image_path = str(Path(filename).parent / image_path)
            try:
                image_data = read_image_file(
                    filename=resolved_image_path, max_decode_mb=max_decode_mb
                )
            except FileNotFoundError as e:
                raise ImageNotFoundError(image_path=resolved_image_path) from e
        else:
            image_data = base64.b64decode(raw["imageData"])
        _check_image_dimensions(
            image_data=image_data,
            expected_height=raw.get("imageHeight"),
            expected_width=raw.get("imageWidth"),
        )
        shapes: list[ShapeDict] = []
        for shape_index, shape_json_obj in enumerate(raw["shapes"]):
            if not isinstance(shape_json_obj, dict):
                raise TypeError(f"shapes[{shape_index}] must be dict: {shape_json_obj}")
            try:
                shape = _load_shape_json_obj(shape_json_obj=shape_json_obj)
            except (TypeError, ValueError, RuntimeError) as e:
                raise ValueError(f"shapes[{shape_index}]: {e}") from e
            shapes.append(shape)
        flags = _validate_flags(flags=raw.get("flags"))
    except (
        OSError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as e:
        raise LabelFileReadError(f"failed to load {filename!r}: {e}") from e
    other_data = {k: v for k, v in raw.items() if k not in _RESERVED_TOP_LEVEL_KEYS}
    return Annotation(
        image_path=image_path,
        image_data=image_data,
        shapes=shapes,
        flags=flags,
        other_data=other_data,
    )


def write_label_file(
    *,
    filename: str,
    annotation: Annotation,
    image_height: int | None,
    image_width: int | None,
    save_image_data: bool,
) -> None:
    try:
        image_data_b64: str | None = None
        if save_image_data:
            _check_image_dimensions(
                image_data=annotation.image_data,
                expected_height=image_height,
                expected_width=image_width,
            )
            image_data_b64 = base64.b64encode(annotation.image_data).decode("utf-8")
        # JSON keys stay camelCase: changing them would break existing .json files.
        payload: dict[str, Any] = {
            "version": __version__,
            "flags": dict(annotation.flags) if annotation.flags else {},
            "shapes": [
                _dump_shape_to_json_obj(shape=shape) for shape in annotation.shapes
            ],
            "imagePath": annotation.image_path,
            "imageData": image_data_b64,
            "imageHeight": image_height,
            "imageWidth": image_width,
        }
        for key, value in annotation.other_data.items():
            if key in _RESERVED_TOP_LEVEL_KEYS:
                raise ValueError(f"reserved key in other_data: {key!r}")
            payload[key] = value

        # A failed save must leave the previous file intact, so write next to
        # it and rename over it only once the temporary file closed cleanly.
        # Windows cannot represent POSIX modes, so preservation is POSIX-only.
        try:
            existing_mode = (
                None if os.name == "nt" else stat.S_IMODE(os.stat(filename).st_mode)
            )
        except FileNotFoundError:
            existing_mode = None
        temporary_path = Path(f"{filename}.tmp")
        try:
            with open(temporary_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            if existing_mode is not None:
                os.chmod(temporary_path, existing_mode)
            os.replace(temporary_path, filename)
        finally:
            temporary_path.unlink(missing_ok=True)
    except (OSError, TypeError, ValueError) as e:
        raise LabelFileWriteError(f"failed to write {filename!r}: {e}") from e


def _check_decodable(
    *, width: int, height: int, bytes_per_pixel: float, max_decode_mb: int | None
) -> None:
    # Qt refuses to decode past its allocation limit and cannot raise it for an
    # image over the per-side limit, so decoding such an image is wasted work.
    # bytes_per_pixel is a lower bound on Qt's decoded format, so this never
    # rejects an image Qt would accept.
    if max_decode_mb is None or max(width, height) <= RASTER_MAX_SIDE:
        return
    if width * height * bytes_per_pixel > max_decode_mb * 2**20:
        raise ImageTooLargeError(width=width, height=height, max_side=RASTER_MAX_SIDE)


def _imread(filename: str, /, *, max_decode_mb: int | None) -> PIL.Image.Image:
    DISPLAYABLE_MODES: Final = {"1", "L", "P", "RGB", "RGBA", "LA", "PA"}

    ext: str = Path(filename).suffix.lower()
    image_pil: PIL.Image.Image | None = None
    try:
        image_pil = PIL.Image.open(filename)
        width, height = image_pil.size
        try:
            _check_decodable(
                width=width,
                height=height,
                bytes_per_pixel=1 / 8 if image_pil.mode == "1" else 1,
                max_decode_mb=max_decode_mb,
            )
        except ImageTooLargeError:
            image_pil.close()
            raise
        if image_pil.mode not in DISPLAYABLE_MODES:
            raise PIL.UnidentifiedImageError
        return image_pil
    except PIL.UnidentifiedImageError:
        if image_pil is not None:
            image_pil.close()
        if ext in (".tif", ".tiff"):
            return _imread_tiff(filename, max_decode_mb=max_decode_mb)
        raise


def _imread_tiff(filename: str, /, *, max_decode_mb: int | None) -> PIL.Image.Image:
    MULTI_CHANNEL_NDIM: Final = 3
    RGB_CHANNEL_COUNT: Final = 3

    with tifffile.TiffFile(filename) as tif:
        page = tif.pages.first
        # page.shape leads with the band axis for planar-separate TIFFs.
        _check_decodable(
            width=page.imagewidth,
            height=page.imagelength,
            bytes_per_pixel=1,
            max_decode_mb=max_decode_mb,
        )
        series = tif.series[0]
        img_arr: NDArray = series.asarray()
    # Planar-separate TIFFs put the band axis first.
    if img_arr.ndim == MULTI_CHANNEL_NDIM and series.axes.startswith("S"):
        img_arr = np.moveaxis(img_arr, 0, -1)

    if img_arr.ndim == _SINGLE_CHANNEL_NDIM:
        img_arr_normalized = _normalize_to_uint8(img_arr)
    elif img_arr.ndim == MULTI_CHANNEL_NDIM:
        if img_arr.shape[2] >= RGB_CHANNEL_COUNT:
            img_arr_normalized = np.stack(
                [
                    _normalize_to_uint8(img_arr[:, :, i])
                    for i in range(RGB_CHANNEL_COUNT)
                ],
                axis=2,
            )
        else:
            img_arr_normalized = _normalize_to_uint8(img_arr[:, :, 0])
    else:
        raise OSError(f"Unsupported image shape: {img_arr.shape}")

    return PIL.Image.fromarray(img_arr_normalized)


def _normalize_to_uint8(arr: NDArray, /) -> NDArray[np.uint8]:
    arr = arr.astype(np.float64)
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return np.zeros(arr.shape, dtype=np.uint8)
    min_val = finite.min()
    max_val = finite.max()
    if max_val - min_val == 0:
        return np.zeros(arr.shape, dtype=np.uint8)
    normalized = (arr - min_val) / (max_val - min_val) * 255
    bounded = np.nan_to_num(np.clip(normalized, 0, 255), nan=0.0)
    return bounded.astype(np.uint8)

```


<a id="ontent-com-wkentaro-labelme-v5-5-0-labelme-widgets-canvas-py"></a>

## Source: https://raw.githubusercontent.com/wkentaro/labelme/v5.5.0/labelme/widgets/canvas.py

```python
import imgviz
from qtpy import QtCore
from qtpy import QtGui
from qtpy import QtWidgets

import labelme.ai
import labelme.utils
from labelme import QT5
from labelme.logger import logger
from labelme.shape import Shape

# TODO(unknown):
# - [maybe] Find optimal epsilon value.


CURSOR_DEFAULT = QtCore.Qt.ArrowCursor
CURSOR_POINT = QtCore.Qt.PointingHandCursor
CURSOR_DRAW = QtCore.Qt.CrossCursor
CURSOR_MOVE = QtCore.Qt.ClosedHandCursor
CURSOR_GRAB = QtCore.Qt.OpenHandCursor

MOVE_SPEED = 5.0


class Canvas(QtWidgets.QWidget):
    zoomRequest = QtCore.Signal(int, QtCore.QPoint)
    scrollRequest = QtCore.Signal(int, int)
    newShape = QtCore.Signal()
    selectionChanged = QtCore.Signal(list)
    shapeMoved = QtCore.Signal()
    drawingPolygon = QtCore.Signal(bool)
    vertexSelected = QtCore.Signal(bool)
    mouseMoved = QtCore.Signal(QtCore.QPointF)

    CREATE, EDIT = 0, 1

    # polygon, rectangle, line, or point
    _createMode = "polygon"

    _fill_drawing = False

    def __init__(self, *args, **kwargs):
        self.epsilon = kwargs.pop("epsilon", 10.0)
        self.double_click = kwargs.pop("double_click", "close")
        if self.double_click not in [None, "close"]:
            raise ValueError(
                "Unexpected value for double_click event: {}".format(self.double_click)
            )
        self.num_backups = kwargs.pop("num_backups", 10)
        self._crosshair = kwargs.pop(
            "crosshair",
            {
                "polygon": False,
                "rectangle": True,
                "circle": False,
                "line": False,
                "point": False,
                "linestrip": False,
                "ai_polygon": False,
                "ai_mask": False,
            },
        )
        super(Canvas, self).__init__(*args, **kwargs)
        # Initialise local state.
        self.mode = self.EDIT
        self.shapes = []
        self.shapesBackups = []
        self.current = None
        self.selectedShapes = []  # save the selected shapes here
        self.selectedShapesCopy = []
        # self.line represents:
        #   - createMode == 'polygon': edge from last point to current
        #   - createMode == 'rectangle': diagonal line of the rectangle
        #   - createMode == 'line': the line
        #   - createMode == 'point': the point
        self.line = Shape()
        self.prevPoint = QtCore.QPoint()
        self.prevMovePoint = QtCore.QPoint()
        self.offsets = QtCore.QPoint(), QtCore.QPoint()
        self.scale = 1.0
        self.pixmap = QtGui.QPixmap()
        self.visible = {}
        self._hideBackround = False
        self.hideBackround = False
        self.hShape = None
        self.prevhShape = None
        self.hVertex = None
        self.prevhVertex = None
        self.hEdge = None
        self.prevhEdge = None
        self.movingShape = False
        self.snapping = True
        self.hShapeIsSelected = False
        self._painter = QtGui.QPainter()
        self._cursor = CURSOR_DEFAULT
        # Menus:
        # 0: right-click without selection and dragging of shapes
        # 1: right-click with selection and dragging of shapes
        self.menus = (QtWidgets.QMenu(), QtWidgets.QMenu())
        # Set widget options.
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.WheelFocus)

        self._ai_model = None

    def fillDrawing(self):
        return self._fill_drawing

    def setFillDrawing(self, value):
        self._fill_drawing = value

    @property
    def createMode(self):
        return self._createMode

    @createMode.setter
    def createMode(self, value):
        if value not in [
            "polygon",
            "rectangle",
            "circle",
            "line",
            "point",
            "linestrip",
            "ai_polygon",
            "ai_mask",
        ]:
            raise ValueError("Unsupported createMode: %s" % value)
        self._createMode = value

    def initializeAiModel(self, name):
        if name not in [model.name for model in labelme.ai.MODELS]:
            raise ValueError("Unsupported ai model: %s" % name)
        model = [model for model in labelme.ai.MODELS if model.name == name][0]

        if self._ai_model is not None and self._ai_model.name == model.name:
            logger.debug("AI model is already initialized: %r" % model.name)
        else:
            logger.debug("Initializing AI model: %r" % model.name)
            self._ai_model = model()

        if self.pixmap is None:
            logger.warning("Pixmap is not set yet")
            return

        self._ai_model.set_image(
            image=labelme.utils.img_qt_to_arr(self.pixmap.toImage())
        )

    def storeShapes(self):
        shapesBackup = []
        for shape in self.shapes:
            shapesBackup.append(shape.copy())
        if len(self.shapesBackups) > self.num_backups:
            self.shapesBackups = self.shapesBackups[-self.num_backups - 1 :]
        self.shapesBackups.append(shapesBackup)

    @property
    def isShapeRestorable(self):
        # We save the state AFTER each edit (not before) so for an
        # edit to be undoable, we expect the CURRENT and the PREVIOUS state
        # to be in the undo stack.
        if len(self.shapesBackups) < 2:
            return False
        return True

    def restoreShape(self):
        # This does _part_ of the job of restoring shapes.
        # The complete process is also done in app.py::undoShapeEdit
        # and app.py::loadShapes and our own Canvas::loadShapes function.
        if not self.isShapeRestorable:
            return
        self.shapesBackups.pop()  # latest

        # The application will eventually call Canvas.loadShapes which will
        # push this right back onto the stack.
        shapesBackup = self.shapesBackups.pop()
        self.shapes = shapesBackup
        self.selectedShapes = []
        for shape in self.shapes:
            shape.selected = False
        self.update()

    def enterEvent(self, ev):
        self.overrideCursor(self._cursor)

    def leaveEvent(self, ev):
        self.unHighlight()
        self.restoreCursor()

    def focusOutEvent(self, ev):
        self.restoreCursor()

    def isVisible(self, shape):
        return self.visible.get(shape, True)

    def drawing(self):
        return self.mode == self.CREATE

    def editing(self):
        return self.mode == self.EDIT

    def setEditing(self, value=True):
        self.mode = self.EDIT if value else self.CREATE
        if self.mode == self.EDIT:
            # CREATE -> EDIT
            self.repaint()  # clear crosshair
        else:
            # EDIT -> CREATE
            self.unHighlight()
            self.deSelectShape()

    def unHighlight(self):
        if self.hShape:
            self.hShape.highlightClear()
            self.update()
        self.prevhShape = self.hShape
        self.prevhVertex = self.hVertex
        self.prevhEdge = self.hEdge
        self.hShape = self.hVertex = self.hEdge = None

    def selectedVertex(self):
        return self.hVertex is not None

    def selectedEdge(self):
        return self.hEdge is not None

    def mouseMoveEvent(self, ev):
        """Update line with last point and current coordinates."""
        try:
            if QT5:
                pos = self.transformPos(ev.localPos())
            else:
                pos = self.transformPos(ev.posF())
        except AttributeError:
            return

        self.mouseMoved.emit(pos)

        self.prevMovePoint = pos
        self.restoreCursor()

        is_shift_pressed = ev.modifiers() & QtCore.Qt.ShiftModifier

        # Polygon drawing.
        if self.drawing():
            if self.createMode in ["ai_polygon", "ai_mask"]:
                self.line.shape_type = "points"
            else:
                self.line.shape_type = self.createMode

            self.overrideCursor(CURSOR_DRAW)
            if not self.current:
                self.repaint()  # draw crosshair
                return

            if self.outOfPixmap(pos):
                # Don't allow the user to draw outside the pixmap.
                # Project the point to the pixmap's edges.
                pos = self.intersectionPoint(self.current[-1], pos)
            elif (
                self.snapping
                and len(self.current) > 1
                and self.createMode == "polygon"
                and self.closeEnough(pos, self.current[0])
            ):
                # Attract line to starting point and
                # colorise to alert the user.
                pos = self.current[0]
                self.overrideCursor(CURSOR_POINT)
                self.current.highlightVertex(0, Shape.NEAR_VERTEX)
            if self.createMode in ["polygon", "linestrip"]:
                self.line.points = [self.current[-1], pos]
                self.line.point_labels = [1, 1]
            elif self.createMode in ["ai_polygon", "ai_mask"]:
                self.line.points = [self.current.points[-1], pos]
                self.line.point_labels = [
                    self.current.point_labels[-1],
                    0 if is_shift_pressed else 1,
                ]
            elif self.createMode == "rectangle":
                self.line.points = [self.current[0], pos]
                self.line.point_labels = [1, 1]
                self.line.close()
            elif self.createMode == "circle":
                self.line.points = [self.current[0], pos]
                self.line.point_labels = [1, 1]
                self.line.shape_type = "circle"
            elif self.createMode == "line":
                self.line.points = [self.current[0], pos]
                self.line.point_labels = [1, 1]
                self.line.close()
            elif self.createMode == "point":
                self.line.points = [self.current[0]]
                self.line.point_labels = [1]
                self.line.close()
            assert len(self.line.points) == len(self.line.point_labels)
            self.repaint()
            self.current.highlightClear()
            return

        # Polygon copy moving.
        if QtCore.Qt.RightButton & ev.buttons():
            if self.selectedShapesCopy and self.prevPoint:
                self.overrideCursor(CURSOR_MOVE)
                self.boundedMoveShapes(self.selectedShapesCopy, pos)
                self.repaint()
            elif self.selectedShapes:
                self.selectedShapesCopy = [s.copy() for s in self.selectedShapes]
                self.repaint()
            return

        # Polygon/Vertex moving.
        if QtCore.Qt.LeftButton & ev.buttons():
            if self.selectedVertex():
                self.boundedMoveVertex(pos)
                self.repaint()
                self.movingShape = True
            elif self.selectedShapes and self.prevPoint:
                self.overrideCursor(CURSOR_MOVE)
                self.boundedMoveShapes(self.selectedShapes, pos)
                self.repaint()
                self.movingShape = True
            return

        # Just hovering over the canvas, 2 possibilities:
        # - Highlight shapes
        # - Highlight vertex
        # Update shape/vertex fill and tooltip value accordingly.
        self.setToolTip(self.tr("Image"))
        for shape in reversed([s for s in self.shapes if self.isVisible(s)]):
            # Look for a nearby vertex to highlight. If that fails,
            # check if we happen to be inside a shape.
            index = shape.nearestVertex(pos, self.epsilon / self.scale)
            index_edge = shape.nearestEdge(pos, self.epsilon / self.scale)
            if index is not None:
                if self.selectedVertex():
                    self.hShape.highlightClear()
                self.prevhVertex = self.hVertex = index
                self.prevhShape = self.hShape = shape
                self.prevhEdge = self.hEdge
                self.hEdge = None
                shape.highlightVertex(index, shape.MOVE_VERTEX)
                self.overrideCursor(CURSOR_POINT)
                self.setToolTip(self.tr("Click & drag to move point"))
                self.setStatusTip(self.toolTip())
                self.update()
                break
            elif index_edge is not None and shape.canAddPoint():
                if self.selectedVertex():
                    self.hShape.highlightClear()
                self.prevhVertex = self.hVertex
                self.hVertex = None
                self.prevhShape = self.hShape = shape
                self.prevhEdge = self.hEdge = index_edge
                self.overrideCursor(CURSOR_POINT)
                self.setToolTip(self.tr("Click to create point"))
                self.setStatusTip(self.toolTip())
                self.update()
                break
            elif shape.containsPoint(pos):
                if self.selectedVertex():
                    self.hShape.highlightClear()
                self.prevhVertex = self.hVertex
                self.hVertex = None
                self.prevhShape = self.hShape = shape
                self.prevhEdge = self.hEdge
                self.hEdge = None
                self.setToolTip(
                    self.tr("Click & drag to move shape '%s'") % shape.label
                )
                self.setStatusTip(self.toolTip())
                self.overrideCursor(CURSOR_GRAB)
                self.update()
                break
        else:  # Nothing found, clear highlights, reset state.
            self.unHighlight()
        self.vertexSelected.emit(self.hVertex is not None)

    def addPointToEdge(self):
        shape = self.prevhShape
        index = self.prevhEdge
        point = self.prevMovePoint
        if shape is None or index is None or point is None:
            return
        shape.insertPoint(index, point)
        shape.highlightVertex(index, shape.MOVE_VERTEX)
        self.hShape = shape
        self.hVertex = index
        self.hEdge = None
        self.movingShape = True

    def removeSelectedPoint(self):
        shape = self.prevhShape
        index = self.prevhVertex
        if shape is None or index is None:
            return
        shape.removePoint(index)
        shape.highlightClear()
        self.hShape = shape
        self.prevhVertex = None
        self.movingShape = True  # Save changes

    def mousePressEvent(self, ev):
        if QT5:
            pos = self.transformPos(ev.localPos())
        else:
            pos = self.transformPos(ev.posF())

        is_shift_pressed = ev.modifiers() & QtCore.Qt.ShiftModifier

        if ev.button() == QtCore.Qt.LeftButton:
            if self.drawing():
                if self.current:
                    # Add point to existing shape.
                    if self.createMode == "polygon":
                        self.current.addPoint(self.line[1])
                        self.line[0] = self.current[-1]
                        if self.current.isClosed():
                            self.finalise()
                    elif self.createMode in ["rectangle", "circle", "line"]:
                        assert len(self.current.points) == 1
                        self.current.points = self.line.points
                        self.finalise()
                    elif self.createMode == "linestrip":
                        self.current.addPoint(self.line[1])
                        self.line[0] = self.current[-1]
                        if int(ev.modifiers()) == QtCore.Qt.ControlModifier:
                            self.finalise()
                    elif self.createMode in ["ai_polygon", "ai_mask"]:
                        self.current.addPoint(
                            self.line.points[1],
                            label=self.line.point_labels[1],
                        )
                        self.line.points[0] = self.current.points[-1]
                        self.line.point_labels[0] = self.current.point_labels[-1]
                        if ev.modifiers() & QtCore.Qt.ControlModifier:
                            self.finalise()
                elif not self.outOfPixmap(pos):
                    # Create new shape.
                    self.current = Shape(
                        shape_type="points"
                        if self.createMode in ["ai_polygon", "ai_mask"]
                        else self.createMode
                    )
                    self.current.addPoint(pos, label=0 if is_shift_pressed else 1)
                    if self.createMode == "point":
                        self.finalise()
                    elif (
                        self.createMode in ["ai_polygon", "ai_mask"]
                        and ev.modifiers() & QtCore.Qt.ControlModifier
                    ):
                        self.finalise()
                    else:
                        if self.createMode == "circle":
                            self.current.shape_type = "circle"
                        self.line.points = [pos, pos]
                        if (
                            self.createMode in ["ai_polygon", "ai_mask"]
                            and is_shift_pressed
                        ):
                            self.line.point_labels = [0, 0]
                        else:
                            self.line.point_labels = [1, 1]
                        self.setHiding()
                        self.drawingPolygon.emit(True)
                        self.update()
            elif self.editing():
                if self.selectedEdge():
                    self.addPointToEdge()
                elif (
                    self.selectedVertex()
                    and int(ev.modifiers()) == QtCore.Qt.ShiftModifier
                ):
                    # Delete point if: left-click + SHIFT on a point
                    self.removeSelectedPoint()

                group_mode = int(ev.modifiers()) == QtCore.Qt.ControlModifier
                self.selectShapePoint(pos, multiple_selection_mode=group_mode)
                self.prevPoint = pos
                self.repaint()
        elif ev.button() == QtCore.Qt.RightButton and self.editing():
            group_mode = int(ev.modifiers()) == QtCore.Qt.ControlModifier
            if not self.selectedShapes or (
                self.hShape is not None and self.hShape not in self.selectedShapes
            ):
                self.selectShapePoint(pos, multiple_selection_mode=group_mode)
                self.repaint()
            self.prevPoint = pos

    def mouseReleaseEvent(self, ev):
        if ev.button() == QtCore.Qt.RightButton:
            menu = self.menus[len(self.selectedShapesCopy) > 0]
            self.restoreCursor()
            if not menu.exec_(self.mapToGlobal(ev.pos())) and self.selectedShapesCopy:
                # Cancel the move by deleting the shadow copy.
                self.selectedShapesCopy = []
                self.repaint()
        elif ev.button() == QtCore.Qt.LeftButton:
            if self.editing():
                if (
                    self.hShape is not None
                    and self.hShapeIsSelected
                    and not self.movingShape
                ):
                    self.selectionChanged.emit(
                        [x for x in self.selectedShapes if x != self.hShape]
                    )

        if self.movingShape and self.hShape:
            index = self.shapes.index(self.hShape)
            if self.shapesBackups[-1][index].points != self.shapes[index].points:
                self.storeShapes()
                self.shapeMoved.emit()

            self.movingShape = False

    def endMove(self, copy):
        assert self.selectedShapes and self.selectedShapesCopy
        assert len(self.selectedShapesCopy) == len(self.selectedShapes)
        if copy:
            for i, shape in enumerate(self.selectedShapesCopy):
                self.shapes.append(shape)
                self.selectedShapes[i].selected = False
                self.selectedShapes[i] = shape
        else:
            for i, shape in enumerate(self.selectedShapesCopy):
                self.selectedShapes[i].points = shape.points
        self.selectedShapesCopy = []
        self.repaint()
        self.storeShapes()
        return True

    def hideBackroundShapes(self, value):
        self.hideBackround = value
        if self.selectedShapes:
            # Only hide other shapes if there is a current selection.
            # Otherwise the user will not be able to select a shape.
            self.setHiding(True)
            self.update()

    def setHiding(self, enable=True):
        self._hideBackround = self.hideBackround if enable else False

    def canCloseShape(self):
        return self.drawing() and (
            (self.current and len(self.current) > 2)
            or self.createMode in ["ai_polygon", "ai_mask"]
        )

    def mouseDoubleClickEvent(self, ev):
        if self.double_click != "close":
            return

        if (
            self.createMode == "polygon" and self.canCloseShape()
        ) or self.createMode in ["ai_polygon", "ai_mask"]:
            self.finalise()

    def selectShapes(self, shapes):
        self.setHiding()
        self.selectionChanged.emit(shapes)
        self.update()

    def selectShapePoint(self, point, multiple_selection_mode):
        """Select the first shape created which contains this point."""
        if self.selectedVertex():  # A vertex is marked for selection.
            index, shape = self.hVertex, self.hShape
            shape.highlightVertex(index, shape.MOVE_VERTEX)
        else:
            for shape in reversed(self.shapes):
                if self.isVisible(shape) and shape.containsPoint(point):
                    self.setHiding()
                    if shape not in self.selectedShapes:
                        if multiple_selection_mode:
                            self.selectionChanged.emit(self.selectedShapes + [shape])
                        else:
                            self.selectionChanged.emit([shape])
                        self.hShapeIsSelected = False
                    else:
                        self.hShapeIsSelected = True
                    self.calculateOffsets(point)
                    return
        self.deSelectShape()

    def calculateOffsets(self, point):
        left = self.pixmap.width() - 1
        right = 0
        top = self.pixmap.height() - 1
        bottom = 0
        for s in self.selectedShapes:
            rect = s.boundingRect()
            if rect.left() < left:
                left = rect.left()
            if rect.right() > right:
                right = rect.right()
            if rect.top() < top:
                top = rect.top()
            if rect.bottom() > bottom:
                bottom = rect.bottom()

        x1 = left - point.x()
        y1 = top - point.y()
        x2 = right - point.x()
        y2 = bottom - point.y()
        self.offsets = QtCore.QPointF(x1, y1), QtCore.QPointF(x2, y2)

    def boundedMoveVertex(self, pos):
        index, shape = self.hVertex, self.hShape
        point = shape[index]
        if self.outOfPixmap(pos):
            pos = self.intersectionPoint(point, pos)
        shape.moveVertexBy(index, pos - point)

    def boundedMoveShapes(self, shapes, pos):
        if self.outOfPixmap(pos):
            return False  # No need to move
        o1 = pos + self.offsets[0]
        if self.outOfPixmap(o1):
            pos -= QtCore.QPointF(min(0, o1.x()), min(0, o1.y()))
        o2 = pos + self.offsets[1]
        if self.outOfPixmap(o2):
            pos += QtCore.QPointF(
                min(0, self.pixmap.width() - o2.x()),
                min(0, self.pixmap.height() - o2.y()),
            )
        # XXX: The next line tracks the new position of the cursor
        # relative to the shape, but also results in making it
        # a bit "shaky" when nearing the border and allows it to
        # go outside of the shape's area for some reason.
        # self.calculateOffsets(self.selectedShapes, pos)
        dp = pos - self.prevPoint
        if dp:
            for shape in shapes:
                shape.moveBy(dp)
            self.prevPoint = pos
            return True
        return False

    def deSelectShape(self):
        if self.selectedShapes:
            self.setHiding(False)
            self.selectionChanged.emit([])
            self.hShapeIsSelected = False
            self.update()

    def deleteSelected(self):
        deleted_shapes = []
        if self.selectedShapes:
            for shape in self.selectedShapes:
                self.shapes.remove(shape)
                deleted_shapes.append(shape)
            self.storeShapes()
            self.selectedShapes = []
            self.update()
        return deleted_shapes

    def deleteShape(self, shape):
        if shape in self.selectedShapes:
            self.selectedShapes.remove(shape)
        if shape in self.shapes:
            self.shapes.remove(shape)
        self.storeShapes()
        self.update()

    def duplicateSelectedShapes(self):
        if self.selectedShapes:
            self.selectedShapesCopy = [s.copy() for s in self.selectedShapes]
            self.boundedShiftShapes(self.selectedShapesCopy)
            self.endMove(copy=True)
        return self.selectedShapes

    def boundedShiftShapes(self, shapes):
        # Try to move in one direction, and if it fails in another.
        # Give up if both fail.
        point = shapes[0][0]
        offset = QtCore.QPointF(2.0, 2.0)
        self.offsets = QtCore.QPoint(), QtCore.QPoint()
        self.prevPoint = point
        if not self.boundedMoveShapes(shapes, point - offset):
            self.boundedMoveShapes(shapes, point + offset)

    def paintEvent(self, event):
        if not self.pixmap:
            return super(Canvas, self).paintEvent(event)

        p = self._painter
        p.begin(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setRenderHint(QtGui.QPainter.HighQualityAntialiasing)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)

        p.scale(self.scale, self.scale)
        p.translate(self.offsetToCenter())

        p.drawPixmap(0, 0, self.pixmap)

        # draw crosshair
        if (
            self._crosshair[self._createMode]
            and self.drawing()
            and self.prevMovePoint
            and not self.outOfPixmap(self.prevMovePoint)
        ):
            p.setPen(QtGui.QColor(0, 0, 0))
            p.drawLine(
                0,
                int(self.prevMovePoint.y()),
                self.width() - 1,
                int(self.prevMovePoint.y()),
            )
            p.drawLine(
                int(self.prevMovePoint.x()),
                0,
                int(self.prevMovePoint.x()),
                self.height() - 1,
            )

        Shape.scale = self.scale
        for shape in self.shapes:
            if (shape.selected or not self._hideBackround) and self.isVisible(shape):
                shape.fill = shape.selected or shape == self.hShape
                shape.paint(p)
        if self.current:
            self.current.paint(p)
            assert len(self.line.points) == len(self.line.point_labels)
            self.line.paint(p)
        if self.selectedShapesCopy:
            for s in self.selectedShapesCopy:
                s.paint(p)

        if (
            self.fillDrawing()
            and self.createMode == "polygon"
            and self.current is not None
            and len(self.current.points) >= 2
        ):
            drawing_shape = self.current.copy()
            if drawing_shape.fill_color.getRgb()[3] == 0:
                logger.warning(
                    "fill_drawing=true, but fill_color is transparent,"
                    " so forcing to be opaque."
                )
                drawing_shape.fill_color.setAlpha(64)
            drawing_shape.addPoint(self.line[1])
            drawing_shape.fill = True
            drawing_shape.paint(p)
        elif self.createMode == "ai_polygon" and self.current is not None:
            drawing_shape = self.current.copy()
            drawing_shape.addPoint(
                point=self.line.points[1],
                label=self.line.point_labels[1],
            )
            points = self._ai_model.predict_polygon_from_points(
                points=[[point.x(), point.y()] for point in drawing_shape.points],
                point_labels=drawing_shape.point_labels,
            )
            if len(points) > 2:
                drawing_shape.setShapeRefined(
                    shape_type="polygon",
                    points=[QtCore.QPointF(point[0], point[1]) for point in points],
                    point_labels=[1] * len(points),
                )
                drawing_shape.fill = self.fillDrawing()
                drawing_shape.selected = True
                drawing_shape.paint(p)
        elif self.createMode == "ai_mask" and self.current is not None:
            drawing_shape = self.current.copy()
            drawing_shape.addPoint(
                point=self.line.points[1],
                label=self.line.point_labels[1],
            )
            mask = self._ai_model.predict_mask_from_points(
                points=[[point.x(), point.y()] for point in drawing_shape.points],
                point_labels=drawing_shape.point_labels,
            )
            y1, x1, y2, x2 = imgviz.instances.masks_to_bboxes([mask])[0].astype(int)
            drawing_shape.setShapeRefined(
                shape_type="mask",
                points=[QtCore.QPointF(x1, y1), QtCore.QPointF(x2, y2)],
                point_labels=[1, 1],
                mask=mask[y1 : y2 + 1, x1 : x2 + 1],
            )
            drawing_shape.selected = True
            drawing_shape.paint(p)

        p.end()

    def transformPos(self, point):
        """Convert from widget-logical coordinates to painter-logical ones."""
        return point / self.scale - self.offsetToCenter()

    def offsetToCenter(self):
        s = self.scale
        area = super(Canvas, self).size()
        w, h = self.pixmap.width() * s, self.pixmap.height() * s
        aw, ah = area.width(), area.height()
        x = (aw - w) / (2 * s) if aw > w else 0
        y = (ah - h) / (2 * s) if ah > h else 0
        return QtCore.QPointF(x, y)

    def outOfPixmap(self, p):
        w, h = self.pixmap.width(), self.pixmap.height()
        return not (0 <= p.x() <= w - 1 and 0 <= p.y() <= h - 1)

    def finalise(self):
        assert self.current
        if self.createMode == "ai_polygon":
            # convert points to polygon by an AI model
            assert self.current.shape_type == "points"
            points = self._ai_model.predict_polygon_from_points(
                points=[[point.x(), point.y()] for point in self.current.points],
                point_labels=self.current.point_labels,
            )
            self.current.setShapeRefined(
                points=[QtCore.QPointF(point[0], point[1]) for point in points],
                point_labels=[1] * len(points),
                shape_type="polygon",
            )
        elif self.createMode == "ai_mask":
            # convert points to mask by an AI model
            assert self.current.shape_type == "points"
            mask = self._ai_model.predict_mask_from_points(
                points=[[point.x(), point.y()] for point in self.current.points],
                point_labels=self.current.point_labels,
            )
            y1, x1, y2, x2 = imgviz.instances.masks_to_bboxes([mask])[0].astype(int)
            self.current.setShapeRefined(
                shape_type="mask",
                points=[QtCore.QPointF(x1, y1), QtCore.QPointF(x2, y2)],
                point_labels=[1, 1],
                mask=mask[y1 : y2 + 1, x1 : x2 + 1],
            )
        self.current.close()

        self.shapes.append(self.current)
        self.storeShapes()
        self.current = None
        self.setHiding(False)
        self.newShape.emit()
        self.update()

    def closeEnough(self, p1, p2):
        # d = distance(p1 - p2)
        # m = (p1-p2).manhattanLength()
        # print "d %.2f, m %d, %.2f" % (d, m, d - m)
        # divide by scale to allow more precision when zoomed in
        return labelme.utils.distance(p1 - p2) < (self.epsilon / self.scale)

    def intersectionPoint(self, p1, p2):
        # Cycle through each image edge in clockwise fashion,
        # and find the one intersecting the current line segment.
        # http://paulbourke.net/geometry/lineline2d/
        size = self.pixmap.size()
        points = [
            (0, 0),
            (size.width() - 1, 0),
            (size.width() - 1, size.height() - 1),
            (0, size.height() - 1),
        ]
        # x1, y1 should be in the pixmap, x2, y2 should be out of the pixmap
        x1 = min(max(p1.x(), 0), size.width() - 1)
        y1 = min(max(p1.y(), 0), size.height() - 1)
        x2, y2 = p2.x(), p2.y()
        d, i, (x, y) = min(self.intersectingEdges((x1, y1), (x2, y2), points))
        x3, y3 = points[i]
        x4, y4 = points[(i + 1) % 4]
        if (x, y) == (x1, y1):
            # Handle cases where previous point is on one of the edges.
            if x3 == x4:
                return QtCore.QPointF(x3, min(max(0, y2), max(y3, y4)))
            else:  # y3 == y4
                return QtCore.QPointF(min(max(0, x2), max(x3, x4)), y3)
        return QtCore.QPointF(x, y)

    def intersectingEdges(self, point1, point2, points):
        """Find intersecting edges.

        For each edge formed by `points', yield the intersection
        with the line segment `(x1,y1) - (x2,y2)`, if it exists.
        Also return the distance of `(x2,y2)' to the middle of the
        edge along with its index, so that the one closest can be chosen.
        """
        (x1, y1) = point1
        (x2, y2) = point2
        for i in range(4):
            x3, y3 = points[i]
            x4, y4 = points[(i + 1) % 4]
            denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
            nua = (x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)
            nub = (x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)
            if denom == 0:
                # This covers two cases:
                #   nua == nub == 0: Coincident
                #   otherwise: Parallel
                continue
            ua, ub = nua / denom, nub / denom
            if 0 <= ua <= 1 and 0 <= ub <= 1:
                x = x1 + ua * (x2 - x1)
                y = y1 + ua * (y2 - y1)
                m = QtCore.QPointF((x3 + x4) / 2, (y3 + y4) / 2)
                d = labelme.utils.distance(m - QtCore.QPointF(x2, y2))
                yield d, i, (x, y)

    # These two, along with a call to adjustSize are required for the
    # scroll area.
    def sizeHint(self):
        return self.minimumSizeHint()

    def minimumSizeHint(self):
        if self.pixmap:
            return self.scale * self.pixmap.size()
        return super(Canvas, self).minimumSizeHint()

    def wheelEvent(self, ev):
        if QT5:
            mods = ev.modifiers()
            delta = ev.angleDelta()
            if QtCore.Qt.ControlModifier == int(mods):
                # with Ctrl/Command key
                # zoom
                self.zoomRequest.emit(delta.y(), ev.pos())
            else:
                # scroll
                self.scrollRequest.emit(delta.x(), QtCore.Qt.Horizontal)
                self.scrollRequest.emit(delta.y(), QtCore.Qt.Vertical)
        else:
            if ev.orientation() == QtCore.Qt.Vertical:
                mods = ev.modifiers()
                if QtCore.Qt.ControlModifier == int(mods):
                    # with Ctrl/Command key
                    self.zoomRequest.emit(ev.delta(), ev.pos())
                else:
                    self.scrollRequest.emit(
                        ev.delta(),
                        QtCore.Qt.Horizontal
                        if (QtCore.Qt.ShiftModifier == int(mods))
                        else QtCore.Qt.Vertical,
                    )
            else:
                self.scrollRequest.emit(ev.delta(), QtCore.Qt.Horizontal)
        ev.accept()

    def moveByKeyboard(self, offset):
        if self.selectedShapes:
            self.boundedMoveShapes(self.selectedShapes, self.prevPoint + offset)
            self.repaint()
            self.movingShape = True

    def keyPressEvent(self, ev):
        modifiers = ev.modifiers()
        key = ev.key()
        if self.drawing():
            if key == QtCore.Qt.Key_Escape and self.current:
                self.current = None
                self.drawingPolygon.emit(False)
                self.update()
            elif key == QtCore.Qt.Key_Return and self.canCloseShape():
                self.finalise()
            elif modifiers == QtCore.Qt.AltModifier:
                self.snapping = False
        elif self.editing():
            if key == QtCore.Qt.Key_Up:
                self.moveByKeyboard(QtCore.QPointF(0.0, -MOVE_SPEED))
            elif key == QtCore.Qt.Key_Down:
                self.moveByKeyboard(QtCore.QPointF(0.0, MOVE_SPEED))
            elif key == QtCore.Qt.Key_Left:
                self.moveByKeyboard(QtCore.QPointF(-MOVE_SPEED, 0.0))
            elif key == QtCore.Qt.Key_Right:
                self.moveByKeyboard(QtCore.QPointF(MOVE_SPEED, 0.0))

    def keyReleaseEvent(self, ev):
        modifiers = ev.modifiers()
        if self.drawing():
            if int(modifiers) == 0:
                self.snapping = True
        elif self.editing():
            if self.movingShape and self.selectedShapes:
                index = self.shapes.index(self.selectedShapes[0])
                if self.shapesBackups[-1][index].points != self.shapes[index].points:
                    self.storeShapes()
                    self.shapeMoved.emit()

                self.movingShape = False

    def setLastLabel(self, text, flags):
        assert text
        self.shapes[-1].label = text
        self.shapes[-1].flags = flags
        self.shapesBackups.pop()
        self.storeShapes()
        return self.shapes[-1]

    def undoLastLine(self):
        assert self.shapes
        self.current = self.shapes.pop()
        self.current.setOpen()
        self.current.restoreShapeRaw()
        if self.createMode in ["polygon", "linestrip"]:
            self.line.points = [self.current[-1], self.current[0]]
        elif self.createMode in ["rectangle", "line", "circle"]:
            self.current.points = self.current.points[0:1]
        elif self.createMode == "point":
            self.current = None
        self.drawingPolygon.emit(True)

    def undoLastPoint(self):
        if not self.current or self.current.isClosed():
            return
        self.current.popPoint()
        if len(self.current) > 0:
            self.line[0] = self.current[-1]
        else:
            self.current = None
            self.drawingPolygon.emit(False)
        self.update()

    def loadPixmap(self, pixmap, clear_shapes=True):
        self.pixmap = pixmap
        if self._ai_model:
            self._ai_model.set_image(
                image=labelme.utils.img_qt_to_arr(self.pixmap.toImage())
            )
        if clear_shapes:
            self.shapes = []
        self.update()

    def loadShapes(self, shapes, replace=True):
        if replace:
            self.shapes = list(shapes)
        else:
            self.shapes.extend(shapes)
        self.storeShapes()
        self.current = None
        self.hShape = None
        self.hVertex = None
        self.hEdge = None
        self.update()

    def setShapeVisible(self, shape, value):
        self.visible[shape] = value
        self.update()

    def overrideCursor(self, cursor):
        self.restoreCursor()
        self._cursor = cursor
        QtWidgets.QApplication.setOverrideCursor(cursor)

    def restoreCursor(self):
        QtWidgets.QApplication.restoreOverrideCursor()

    def resetState(self):
        self.restoreCursor()
        self.pixmap = None
        self.shapesBackups = []
        self.update()

```


<a id="sercontent-com-wkentaro-labelme-v5-5-0-labelme-label-file-py"></a>

## Source: https://raw.githubusercontent.com/wkentaro/labelme/v5.5.0/labelme/label_file.py

```python
import base64
import contextlib
import io
import json
import os.path as osp

import PIL.Image

from labelme import PY2
from labelme import QT4
from labelme import __version__
from labelme import utils
from labelme.logger import logger

PIL.Image.MAX_IMAGE_PIXELS = None


@contextlib.contextmanager
def open(name, mode):
    assert mode in ["r", "w"]
    if PY2:
        mode += "b"
        encoding = None
    else:
        encoding = "utf-8"
    yield io.open(name, mode, encoding=encoding)
    return


class LabelFileError(Exception):
    pass


class LabelFile(object):
    suffix = ".json"

    def __init__(self, filename=None):
        self.shapes = []
        self.imagePath = None
        self.imageData = None
        if filename is not None:
            self.load(filename)
        self.filename = filename

    @staticmethod
    def load_image_file(filename):
        try:
            image_pil = PIL.Image.open(filename)
        except IOError:
            logger.error("Failed opening image file: {}".format(filename))
            return

        # apply orientation to image according to exif
        image_pil = utils.apply_exif_orientation(image_pil)

        with io.BytesIO() as f:
            ext = osp.splitext(filename)[1].lower()
            if PY2 and QT4:
                format = "PNG"
            elif ext in [".jpg", ".jpeg"]:
                format = "JPEG"
            else:
                format = "PNG"
            image_pil.save(f, format=format)
            f.seek(0)
            return f.read()

    def load(self, filename):
        keys = [
            "version",
            "imageData",
            "imagePath",
            "shapes",  # polygonal annotations
            "flags",  # image level flags
            "imageHeight",
            "imageWidth",
        ]
        shape_keys = [
            "label",
            "points",
            "group_id",
            "shape_type",
            "flags",
            "description",
            "mask",
        ]
        try:
            with open(filename, "r") as f:
                data = json.load(f)

            if data["imageData"] is not None:
                imageData = base64.b64decode(data["imageData"])
                if PY2 and QT4:
                    imageData = utils.img_data_to_png_data(imageData)
            else:
                # relative path from label file to relative path from cwd
                imagePath = osp.join(osp.dirname(filename), data["imagePath"])
                imageData = self.load_image_file(imagePath)
            flags = data.get("flags") or {}
            imagePath = data["imagePath"]
            self._check_image_height_and_width(
                base64.b64encode(imageData).decode("utf-8"),
                data.get("imageHeight"),
                data.get("imageWidth"),
            )
            shapes = [
                dict(
                    label=s["label"],
                    points=s["points"],
                    shape_type=s.get("shape_type", "polygon"),
                    flags=s.get("flags", {}),
                    description=s.get("description"),
                    group_id=s.get("group_id"),
                    mask=utils.img_b64_to_arr(s["mask"]).astype(bool)
                    if s.get("mask")
                    else None,
                    other_data={k: v for k, v in s.items() if k not in shape_keys},
                )
                for s in data["shapes"]
            ]
        except Exception as e:
            raise LabelFileError(e)

        otherData = {}
        for key, value in data.items():
            if key not in keys:
                otherData[key] = value

        # Only replace data after everything is loaded.
        self.flags = flags
        self.shapes = shapes
        self.imagePath = imagePath
        self.imageData = imageData
        self.filename = filename
        self.otherData = otherData

    @staticmethod
    def _check_image_height_and_width(imageData, imageHeight, imageWidth):
        img_arr = utils.img_b64_to_arr(imageData)
        if imageHeight is not None and img_arr.shape[0] != imageHeight:
            logger.error(
                "imageHeight does not match with imageData or imagePath, "
                "so getting imageHeight from actual image."
            )
            imageHeight = img_arr.shape[0]
        if imageWidth is not None and img_arr.shape[1] != imageWidth:
            logger.error(
                "imageWidth does not match with imageData or imagePath, "
                "so getting imageWidth from actual image."
            )
            imageWidth = img_arr.shape[1]
        return imageHeight, imageWidth

    def save(
        self,
        filename,
        shapes,
        imagePath,
        imageHeight,
        imageWidth,
        imageData=None,
        otherData=None,
        flags=None,
    ):
        if imageData is not None:
            imageData = base64.b64encode(imageData).decode("utf-8")
            imageHeight, imageWidth = self._check_image_height_and_width(
                imageData, imageHeight, imageWidth
            )
        if otherData is None:
            otherData = {}
        if flags is None:
            flags = {}
        data = dict(
            version=__version__,
            flags=flags,
            shapes=shapes,
            imagePath=imagePath,
            imageData=imageData,
            imageHeight=imageHeight,
            imageWidth=imageWidth,
        )
        for key, value in otherData.items():
            assert key not in data
            data[key] = value
        try:
            with open(filename, "w") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.filename = filename
        except Exception as e:
            raise LabelFileError(e)

    @staticmethod
    def is_label_file(filename):
        return osp.splitext(filename)[1].lower() == LabelFile.suffix

```


<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `7.9.1`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\labelme`

<a id="introspect-labelme"></a>
### `labelme`

```python
labelme: Initialize self.  See help(type(self)) for accurate signature.
```

<a id="introspect-labelme-widgets-canvas-canvas"></a>
### `labelme.widgets.canvas.Canvas`

**Declared Methods (AST Introspected):**

- `set_fill_drawing(self)`
- `set_show_labels(self)`
- `set_allow_out_of_bounds_points(self)`
- `pan_view(self)`
- `reset_view_offset(self)`
- `get_view_offset(self)`
- `get_selected_shapes_bounds(self)`
- `set_color_resolver(self)`
- `set_point_size(self)`
- `set_draft_palette(self)`
- `scale(self)`
- `scale()`
- `is_drawing(self)`
- `create_mode(self)`
- `create_mode()`
- `get_ai_model_name(self)`
- `set_ai_model_name(self)`
- `set_ai_output_format()`
- `set_ai_polygon_detail(self)`
- `set_ai_existing_shape_suppression(self)`


<a id="introspect-labelme-label-file-labelfile"></a>
### `labelme.label_file.LabelFile`

*(Installed symbol present in source)*

<a id="introspect-labelme-shape-shape"></a>
### `labelme.shape.Shape`

```python
labelme.shape.Shape(label: 'str | None' = None, group_id: 'int | None' = None, shape_type: 'ShapeType' = 'polygon', flags: 'dict[str, bool] | None' = None, description: 'str | None' = None, mask: 'npt.NDArray[np.bool_] | None' = None, points: 'npt.NDArray[np.float64]' = <factory>, point_labels: 'npt.NDArray[np.int_]' = <factory>, other_data: 'dict[str, Any]' = <factory>, locked: 'bool' = False, closed: 'bool' = False, visible: 'bool' = True) -> None
```

Shape(label: 'str | None' = None, group_id: 'int | None' = None, shape_type: 'ShapeType' = 'polygon', flags: 'dict[str, bool] | None' = None, description: 'str | None' = None, mask: 'npt.NDArray[np.bool_] | None' = None, points: 'npt.NDArray[np.float64]' = <factory>, point_labels: 'npt.NDArray[np.int_]' = <factory>, other_data: 'dict[str, Any]' = <factory>, locked: 'bool' = False, closed: 'bool' = False, visible: 'bool' = True)

**Key Attributes & Methods:**

- `can_add_point(self) -> 'bool'`
- `can_remove_point(self) -> 'bool'`
- `closed`
- `copy(self) -> 'Shape'`
- `description`
- `flags`
- `group_id`
- `insert_point(self, *, i: 'int', point: 'npt.ArrayLike', label: 'int' = 1) -> 'None'`
- `label`
- `locked`
- `mask`
- `move_vertex(self, *, i: 'int', pos: 'npt.ArrayLike') -> 'None'`
- `remove_point(self, *, i: 'int') -> 'None'`
- `shape_type`
- `translate(self, *, offset: 'npt.ArrayLike') -> 'None'`
- `visible`


<a id="introspect-labelme-app-mainwindow"></a>
### `labelme.app.MainWindow`

**Declared Methods (AST Introspected):**

- `has_no_shapes(self)`
- `populate_mode_actions(self)`
- `mark_dirty(self)`
- `mark_clean(self)`
- `show_status_message()`
- `reset_state(self)`
- `undo_shape_edit(self)`
- `tutorial(self)`
- `show_label_list_menu()`
- `validate_label(self)`
- `add_label(self)`
- `remove_labels(self)`
- `save_labels(self)`
- `set_scroll_value(self)`
- `set_fit_window_mode()`
- `set_fit_selection_mode()`
- `open_brightness_contrast_dialog()`
- `toggle_shape_visibility(self)`
- `eventFilter()`
- `closeEvent()`

