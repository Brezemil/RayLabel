# PR: `feat: implement interactive orthophoto mini-map, in-gui label propagation, and clean spatial split map`

## 1. Summary of Functional Changes

- **Interactive Orthophoto Mini-Map Dock Widget (`raylabel/_typed/minimap_widget.py`):**
  - Implemented `OrthophotoMiniMapWidget` (with a zero-overhead headless fallback stub) docked inside the Labelme annotation window.
  - Dynamically renders the georeferenced orthophoto (`odm_orthophoto/odm_orthophoto.tif` or `--ortho <path>`) with active image viewport boundaries and optical centers.
  - Computes 8-point perimeter 3D raycast footprints for all reconstructed views, transforms coordinates to UTM via `ProjectFrame`, and computes exact Shapely 2D polygon intersection percentages.
  - Interactive navigation controls:
    - `Ctrl + MouseWheel`: Smooth zoom centered at cursor.
    - `Ctrl + LeftDrag` or `Middle-Click Drag`: Pan the orthophoto mini-map viewport.
    - Plain `MouseWheel`: Cycles through overlapping candidate camera views ordered by overlap percentage, displaying an on-screen HUD badge with view index, image name, and overlap percentage.
    - Click-to-switch: Clicking an overlapping camera footprint border, center dot, or highlighted layer badge immediately switches to and displays that image in Labelme.
- **In-GUI Automated & On-Demand Polygon/BBox Propagation (`raylabel/annotation/app.py`, `raylabel/_typed/labelme_gui.py`):**
  - Subclassed `LabelmeMainWindow` with `RayLabelMainWindow`, hooking into `Canvas.newShape` and `Canvas.shapeMoved`.
  - Added toggleable **Auto-Propagate Mode** (toolbar icon and menu item `RayLabel -> Auto-Propagate Mode`).
  - Added **Propagate Now** (`P`) action to immediately project annotations from the active image across all overlapping views.
  - Added **Delete Linked Propagated** (`Shift+Delete`) action to delete a selected annotation and atomically cascade the deletion across every sidecar file in the dataset matching its `link_id`.
  - Added **Clear Propagated Shapes** actions:
    - Clear all propagated shapes across the dataset.
    - Clear only unedited propagated shapes (preserving any propagated shapes manually modified by the user where `flags.edited = True`).
  - Automated modification tracking: modifying any propagated shape immediately sets `flags.edited = True` to prevent automated overwrite.
- **Display Server & PySide6 ICU DLL Invariant Resolution (`raylabel/__init__.py`, `raylabel/_typed/labelme_gui.py`):**
  - Preloads system `C:\Windows\System32\icu*.dll` libraries before initializing PySide6 to prevent Windows conda-forge/PySide6 symbol clobbering.
  - Explicitly registers `QT_PLUGIN_PATH = site-packages/PySide6/plugins` to ensure Qt platform plugins (Windows/XCB/Wayland) resolve reliably.
- **Clean Spatial Split Map Visualization (`raylabel/_typed/split_viz.py`):**
  - Refactored `render_spatial_split_map` to eliminate text clutter, dense coordinate annotations, and overlapping bounding boxes from the primary overview.
  - Renders clean view center dots over the orthophoto backdrop:
    - Train: `#10b981` (green), $\alpha = 0.70$
    - Val: `#3b82f6` (blue), $\alpha = 0.70$
    - Test: `#a855f7` (purple), $\alpha = 0.70$
    - Excluded buffer/dropped images: `#94a3b8` (slate grey), $\alpha = 0.25$
  - Preserves complete polygon footprints and optical center geometry in the companion `spatial_split_qgis.geojson`.
- **CLI & Sidecar Extensions (`raylabel/cli/annotation.py`, `raylabel/annotation/sidecar.py`):**
  - Added `--ortho` option to `raylabel annotate` CLI.
  - Implemented `clear_propagated_shapes` and `remove_linked_shapes` sidecar utilities with atomic write synchronization.

---

## 2. Mathematical Description of Geometric Transformations

### 2.1 8-Point Perimeter Raycast & Ground Footprint Projection

To map perspective camera views onto the true orthophoto backdrop, each camera viewport with dimensions $(W, H)$ is sampled at 8 perimeter boundary points:

$$
\mathcal{B} = \left\{ (0, 0), \left(\frac{W}{2}, 0\right), (W, 0), \left(W, \frac{H}{2}\right), (W, H), \left(\frac{W}{2}, H\right), (0, H), \left(0, \frac{H}{2}\right) \right\}
$$

For each pixel coordinate $\mathbf{x} = (u, v) \in \mathcal{B}$:
1. Unproject $\mathbf{x}$ to a camera-space unit ray direction $\mathbf{d}_{\text{cam}} = \text{unproject}(\mathbf{x})$ using the calibrated OpenSfM intrinsics (Brown-Conrady or Fisheye).
2. Transform ray origin and direction to ODM local offset world coordinates via the camera pose $(\mathbf{R}, \mathbf{t})$:

$$
\mathbf{o}_{\text{world}} = -\mathbf{R}^\top \mathbf{t}, \quad \mathbf{d}_{\text{world}} = \mathbf{R}^\top \mathbf{d}_{\text{cam}}
$$

3. Intersect ray $(\mathbf{o}_{\text{world}}, \mathbf{d}_{\text{world}})$ with the 3D surface triangle mesh (`RaycastingScene`) to find hit position $\mathbf{p}_{\text{local}} = (x_l, y_l, z_l)$.
4. Project $\mathbf{p}_{\text{local}}$ to global UTM coordinates $(E, N)$ using the `ProjectFrame`:

$$
E = x_l + X_{\text{offset}}, \quad N = y_l + Y_{\text{offset}}
$$

Connecting the 8 projected UTM points produces the ground footprint polygon $\mathcal{P}_i \subset \mathbb{R}^2$.

### 2.2 Mini-Map Viewport Pan and Zoom Affine Transformation

Let the orthophoto display viewport have bounding box $[E_{\min}, N_{\min}, E_{\max}, N_{\max}]$ with geographic dimensions:

$$
\Delta E = E_{\max} - E_{\min}, \quad \Delta N = N_{\max} - N_{\min}
$$

Under zoom factor $s > 0$ and normalized viewport pan offset $(\delta u, \delta v) \in [-0.5, 0.5]^2$ centered at UTM centroid $(E_c, N_c)$:

$$
E'_{\min} = E_c + \delta u \Delta E - \frac{\Delta E}{2 s}, \quad E'_{\max} = E_c + \delta u \Delta E + \frac{\Delta E}{2 s}
$$

$$
N'_{\min} = N_c + \delta v \Delta N - \frac{\Delta N}{2 s}, \quad N'_{\max} = N_c + \delta v \Delta N + \frac{\Delta N}{2 s}
$$

Any UTM coordinate $(E, N)$ maps to mini-map widget pixel coordinates $(x_{\text{px}}, y_{\text{px}})$ of widget size $(W_w, H_w)$ via:

$$
x_{\text{px}} = \frac{E - E'_{\min}}{E'_{\max} - E'_{\min}} \, W_w
$$

$$
y_{\text{px}} = \left(1 - \frac{N - N'_{\min}}{N'_{\max} - N'_{\min}}\right) \, H_w
$$

### 2.3 Multi-View Overlap Ratio

Given active image footprint $\mathcal{P}_{\text{active}}$ and candidate image footprint $\mathcal{P}_j$, the directional overlap percentage $\Omega_j$ is evaluated as:

$$
\Omega_j = \frac{\operatorname{Area}(\mathcal{P}_{\text{active}} \cap \mathcal{P}_j)}{\operatorname{Area}(\mathcal{P}_{\text{active}})} \times 100\%
$$

Candidate overlapping views are sorted descending by $\Omega_j$ and filtered by $\Omega_j \ge 5\%$ for interactive layer cycling.

---

## 3. Pre-Commit Validation Proof

- **Typecheck (Pyright Strict Mode):**
  ```
  0 errors, 0 warnings, 0 informations
  ```
  Zero `# type: ignore` comments outside `raylabel/_typed/`.
- **Linter & Formatter (Ruff):**
  ```
  All checks passed!
  64 files already formatted
  ```
- **Test Suite (Pytest):**
  ```
  127 passed, 1 skipped, 5 warnings in 326.31s (0:05:26)
  ```
