# RayLabel: Multi-View Drone Photogrammetry & 3D Raycast Labelling

[![CI](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml/badge.svg)](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Type Checked: Pyright Strict](https://img.shields.io/badge/pyright-strict-green.svg)](https://github.com/microsoft/pyright)

**RayLabel** is a focused 3D multi-view photogrammetry labelling, raycast propagation, and leakage-free dataset export engine built around **OpenDroneMap (ODM)** and **Agisoft Metashape** reconstructions. Annotate a roof, defect, or ground feature once in any raw UAV camera image (or georeferenced orthophoto) using polygons, rectangles, or Labelme's built-in **Create AI-Polygon** / **Create AI-Mask** tools, propagate it across all overlapping unoccluded drone views in 3D via Open3D mesh raycasting, verify candidate projections in an interactive GUI with an orthophoto mini-map, and export sliced or full-frame datasets cleanly partitioned in 3D UTM coordinates to **COCO**, **YOLO**, and **Labelme**.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph ODM["1. OpenDroneMap (ODM) Project Input (--odm-dir)"]
        UAV["Raw UAV Perspective Images: images/"]
        Recon["OpenSfM Poses & Intrinsics: opensfm/reconstruction.json"]
        Mesh["3D Surface Mesh: odm_meshing/odm_mesh.ply"]
        Coords["CRS & Origin Offset: odm_georeferencing/coords.txt"]
        Ortho["True Orthophoto: odm_orthophoto/odm_orthophoto.tif"]
    end

    subgraph Annotate["2. Interactive GUI & Headless 3D Propagation"]
        direction TB
        UAV & Recon & Mesh & Coords & Ortho --> Engine["RaycastingEngine.from_odm"]
        Engine --> Label1["Label in 1 Raw UAV View (or Orthophoto) via Polygons / BBox / AI-Mask"]
        Label1 --> Densify["Boundary & Interior Sampler over 3D Terrain"]
        Densify --> Raycast["Centered Float32 Embree Mesh Raycasting"]
        Raycast --> LOS["Reverse Line-of-Sight & Interior Occlusion Culling"]
        LOS --> Rectify["Optional Oblique Rectification: none / depth / depth+patch"]
        Rectify --> Sidecars["Single Canonical Labelme JSON Sidecars"]
    end

    subgraph Export["3. Unified Slice-Direct 3D Spatial Dataset Export"]
        direction TB
        UAVOnly["Strict Raw-UAV Imagery Guard (No Orthophotos / DSMs)"] --> Grid
        Sidecars & Engine --> Grid["Slice Grid (shiftback / pad) or --full-frame"]
        Grid --> Footprints["25-Ray Slice Footprints in UTM float64"]
        Footprints --> Split["2D PCA Strip Axis + Buffer Zone + Cross-Split IoMin & 3D Object Isolation"]
        Split --> Filter["--verified-only Default (Manual & Accepted Shapes Only)"]
        Filter --> OutImgs["Shared images/{train,val,test,buffer}/"]
        OutImgs --> Writers["COCO instances_*.json | YOLO labels/*.txt + data.yaml | Labelme JSON | footprints.geojson | splits_map.png"]
    end
```

---

## Quick Reference: CLI Commands

RayLabel exposes exactly **three commands** under both `raylabel <command>` and `python -m raylabel <command>` (or `pixi run raylabel <command>`):

| Command | Purpose | Primary One-Liner |
| :--- | :--- | :--- |
| `annotate` | Launch interactive Labelme GUI with real-time 3D raycast propagation, verification, oblique rectification, and orthophoto mini-map (or `--headless` batch pass). | `pixi run raylabel annotate --odm-dir data/odm_survey` |
| `propagate` | Run headless batch 3D raycast propagation from manual polygons, rectangles, AI-Masks, or an orthophoto sidecar across all calibrated views. | `pixi run raylabel propagate --odm-dir data/odm_survey -t auto` |
| `export` | Slice raw UAV imagery (`shiftback`, `pad`, or `--full-frame`), partition strictly in 3D UTM ground space with zero cross-split overlap or 3D object leakage, and write COCO / YOLO / Labelme. | `pixi run raylabel export --odm-dir data/odm_survey -o data/export -f all` |

---

## Command Reference & Options

### 1. `raylabel annotate`

Launches the extended Labelme GUI integrated with Open3D mesh raycasting, image status filtering, and the interactive UTM Orthophoto Mini-Map dock. Supports Labelme's built-in tools (including **Create AI-Polygon** and **Create AI-Mask**) alongside real-time 3D propagation.

```bash
pixi run raylabel annotate --odm-dir data/odm_survey --task-type auto --rectify-mode none
```

| Flag | Short | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `--project-dir` / `--odm-dir` | `-d` | `Path \| None` | `None` | ODM or Agisoft Metashape project directory resolving images, mesh, reconstruction, and ortho. |
| `--images-dir` | `-i` | `Path \| None` | `None` | Explicit directory of raw perspective UAV images. |
| `--mesh` | `-m` | `Path \| None` | `None` | Explicit path to 3D triangular surface mesh (`.ply` / `.obj`; `.obj` parsed in `float64`). |
| `--reconstruction` / `--colmap-dir` | `-c` | `Path \| None` | `None` | Explicit path to `opensfm/reconstruction.json`, Metashape `.xml`, or parent directory. |
| `--annotations-dir` | `-a` | `Path \| None` | `None` | Canonical directory for Labelme JSON sidecars (auto-resolved if omitted). |
| `--headless` / `--gui` | | `bool` | `--gui` (`False`) | Run headless batch propagation instead of launching the GUI window. |
| `--task-type` | `-t` | `auto \| segmentation \| bbox` | `auto` | Output geometry mode: preserve source (`auto`), coerce polygons (`segmentation`), or rectangles (`bbox`). |
| `--ortho` | | `Path \| None` | `None` | Explicit georeferenced GeoTIFF orthophoto (`odm_orthophoto.tif`). |
| `--rectify-mode` | `-r` | `none \| depth \| depth+patch` | `none` | Oblique/sideways foreground depth-core and ZNCC/gradient rectification mode. |
| `--crs` | | `str \| None` | `None` | Optional explicit projected CRS override (e.g., `EPSG:32633`) for Metashape XML exports. |
| `--mesh-offset` | | `str \| None` | `None` | Optional mesh shift offset `ox,oy,oz` in meters (e.g., Metashape Shift X/Y/Z). |

---

### 2. `raylabel propagate`

Headless batch propagation of manual shapes across all overlapping camera views (and optionally from a georeferenced orthophoto sidecar JSON into all raw perspective views). Only manual shapes (`flags.propagated == False`) act as propagation sources; already propagated shapes (`flags.propagated == True`), even once verified (`flags.accepted == True`), are preserved without re-triggering cascading re-propagation.

```bash
pixi run raylabel propagate --odm-dir data/odm_survey --task-type auto --rectify-mode depth+patch
```

| Flag | Short | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `--project-dir` / `--odm-dir` | `-d` | `Path \| None` | `None` | ODM or Agisoft Metashape project directory resolving images, mesh, reconstruction, and ortho. |
| `--images-dir` | `-i` | `Path \| None` | `None` | Explicit directory of raw perspective UAV images. |
| `--mesh` | `-m` | `Path \| None` | `None` | Explicit path to 3D triangular surface mesh (`.ply` / `.obj`; `.obj` parsed in `float64`). |
| `--reconstruction` / `--colmap-dir` | `-c` | `Path \| None` | `None` | Explicit path to `opensfm/reconstruction.json`, Metashape `.xml`, or parent directory. |
| `--annotations-dir` | `-a` | `Path \| None` | `None` | Canonical directory for Labelme JSON sidecars (auto-resolved if omitted). |
| `--ortho` | | `Path \| None` | `None` | Optional orthophoto whose `.json` sidecar annotations are cast onto the mesh and propagated. |
| `--densify-step` | | `float` | `10.0` | Maximum pixel step when densifying polygon/box edges over 3D terrain relief. |
| `--simplify-tol` | | `float` | `1.0` | Douglas-Peucker contour simplification tolerance (pixels) in target views. |
| `--min-visible-ratio` | | `float` | `0.30` | Minimum unoccluded visible area fraction required to keep a propagated shape. |
| `--task-type` | `-t` | `auto \| segmentation \| bbox` | `auto` | Propagated shape type (`auto`, `segmentation`, or `bbox`). |
| `--rectify-mode` | `-r` | `none \| depth \| depth+patch` | `none` | Optional oblique view foreground rectification mode. |
| `--crs` | | `str \| None` | `None` | Optional explicit projected CRS override (e.g., `EPSG:32633`) for Metashape XML exports. |
| `--mesh-offset` | | `str \| None` | `None` | Optional mesh shift offset `ox,oy,oz` in meters (e.g., Metashape Shift X/Y/Z). |

---

### 3. `raylabel export`

Runs the unified slice-direct 3D spatial splitter and shared-image dataset exporter directly on raw UAV perspective imagery. Derived geo-rasters (`orthophoto*.tif`, `dsm*.tif`, `dem*.tif`, etc.) are automatically rejected from the image directory via `validate_raw_uav_images`.

```bash
pixi run raylabel export --odm-dir data/odm_survey -o data/export -f all -s 1024 --boundary-mode shiftback
```

| Flag | Short | Type | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `--project-dir` / `--odm-dir` | `-d` | `Path \| None` | `None` | ODM or Agisoft Metashape project directory resolving images, mesh, reconstruction, and ortho. |
| `--images-dir` | `-i` | `Path \| None` | `None` | Explicit directory of raw perspective UAV images. |
| `--mesh` | `-m` | `Path \| None` | `None` | Explicit path to 3D surface mesh (`.ply` / `.obj`; `.obj` parsed in `float64`). |
| `--reconstruction` / `--colmap-dir` | `-c` | `Path \| None` | `None` | Explicit path to `opensfm/reconstruction.json`, Metashape `.xml`, or parent directory. |
| `--crs` | | `str \| None` | `None` | Optional explicit projected CRS override (e.g., `EPSG:32633`) for Metashape XML exports. |
| `--mesh-offset` | | `str \| None` | `None` | Optional mesh shift offset `ox,oy,oz` in meters (e.g., Metashape Shift X/Y/Z). |
| `--annotations-dir` | `-a` | `Path \| None` | `None` | Canonical directory for Labelme JSON sidecars (auto-resolved if omitted). |
| `--ortho` | | `Path \| None` | `None` | Optional orthophoto backdrop used for `splits_map.png` and CRS metadata. |
| `--output-dir` | `-o` | `Path` | `data/export` | Destination directory for exported splits, labels, GeoJSON, and map PNG. |
| `--format` | `-f` | `coco \| yolo \| labelme \| all` | `coco` | Repeatable export format selector (`-f coco -f yolo` or `-f all`). |
| `--task-type` | `-t` | `segmentation \| bbox` | `segmentation` | Exported geometry format (`segmentation` polygons or `bbox` boxes). |
| `--slice-size` | `-s` | `int` | `1024` | Square slice dimension in pixels (ignored when `--full-frame` is set). |
| `--full-frame` | | `bool` | `False` | Export full unsliced camera images instead of tiled crops. |
| `--overlap` | | `float` | `0.2` | Fractional overlap between neighboring tiles in `[0.0, 1.0)`. |
| `--boundary-mode` | | `shiftback \| pad` | `shiftback` | `shiftback` shifts the last row/column inward; `pad` steps at uniform stride and zero-pads edges to exact square size. |
| `--train-ratio` | | `float` | `0.70` | Initial fraction of valid slices allocated to `train`. |
| `--val-ratio` | | `float` | `0.15` | Initial fraction of valid slices allocated to `val`. |
| `--test-ratio` | | `float` | `0.15` | Initial fraction of valid slices allocated to `test`. |
| `--buffer-m` | | `float` | `2.0` | Safety margin (meters) along PCA split boundaries where slices move to `buffer/`. |
| `--max-footprint-overlap` | | `float` | `0.0` | Maximum allowed cross-split ground footprint overlap ratio (`IoMin`). |
| `--object-cluster-eps-m` | | `float` | `1.5` | 3D centroid distance threshold (meters) for same-object clustering isolation. |
| `--verified-only` / `--include-unverified` | | `bool` | `--verified-only` | Export only manual and accepted shapes (`True`), or include unaccepted propagated candidates (`False`). |
| `--jpeg-quality` | | `int \| None` | `None` | Optional JPEG compression quality `1..100` (defaults to lossless PNG tiles). |

---

## Interactive GUI Workflow & Shortcuts

RayLabel subclasses Labelme's `MainWindow` without vendoring its code, keeping native Labelme features intact alongside dedicated 3D photogrammetry tools on a second toolbar row (`View -> Orthophoto & Overlapping Views` toggles the mini-map dock):

- **Shape Creation & AI Assistance**: Draw polygons, rectangles, or use Labelme's built-in **Create AI-Polygon** and **Create AI-Mask** tools. `AI-Mask` (`shape_type="mask"`) objects are preserved cleanly in `other_shapes` during editing while their exterior boundaries are automatically extracted for 3D multi-view propagation and COCO/YOLO export.
- **Verification & Visual Distinction**: Unaccepted propagated shapes render with dashed outlines (`Qt.PenStyle.DashLine`) and move to solid outlines upon acceptance:
  - `V`: Accept selected shape (`flags.accepted = True`, preserving `flags.propagated = True` so it never triggers recursive propagation).
  - `Shift+V`: Accept all candidate shapes on the active image.
  - Editing only untouched/moved shapes uses per-shape vertex snapshot diffing so moving one shape never marks neighboring propagated shapes edited.
- **3D Propagation & Rectification**:
  - `P`: Propagate shapes on the active view to all overlapping views.
  - `R`: Run on-demand oblique rectification on the selected shape using the selected toolbar mode (`Off`, `Depth-Core`, `Depth+Visual`).
  - `Auto-Prop` / `Auto-Accept`: Toolbar toggles for automatic propagation on edits and auto-acceptance when dragging vertices.
- **Linked Deletion (`Delete` / `Shift+Delete`)**: Deleting a shape removes linked unconfirmed copies when `Auto-Prop` is active while leaving accepted/manual copies untouched; `Shift+Delete` or the `Delete / Clear ▾` menu clears linked propagated chains dataset-wide.
- **Image List Filter & Navigation**: Filter the file list by `All Images`, `Unconfirmed Propagated`, `Labelled`, or `Unlabelled`; `A` / `D` remain conflict-free for Previous/Next navigation and skip hidden filtered items.
- **Orthophoto Mini-Map Dock**:
  - Displays 16-point + optical-center raycast camera footprints in UTM over `odm_orthophoto.tif` with 5 filter modes (`All Views`, `Has Propagated Labels`, `Has Any Labels`, `Has No Labels`, `Overlap With Selected Feature`).
  - Supports **Middle-Drag / Shift+Drag** pan in UTM meters, **Ctrl+Wheel** cursor-anchored zoom, **Wheel** cycling through overlapping views at the cursor, **Click** within a polygon (or within 6 px of overlapping frustum borders) to jump straight to that image, and **Right-Click / Double-Click / Reset** to refit bounds.

---

## Shared-Image Export Directory Structure

Regardless of how many `-f` formats are selected, slice images are written **once** under `output_dir/images/`:

```text
data/export/
├── images/
│   ├── train/      # Train slices (+ .json sidecars when -f labelme)
│   ├── val/        # Validation slices
│   ├── test/       # Test slices
│   └── buffer/     # Diverted boundary-buffer, cross-split overlapping, 3D-object-conflicting, and off-mesh slices
├── annotations/    # Written when -f coco (or -f all)
│   ├── instances_train.json
│   ├── instances_val.json
│   ├── instances_test.json
│   └── instances_buffer.json
├── labels/         # Written when -f yolo (or -f all)
│   ├── train/*.txt
│   ├── val/*.txt
│   ├── test/*.txt
│   └── buffer/*.txt
├── data.yaml             # Ultralytics YOLO config (if yolo selected; points to images/train, val, test)
├── footprints.geojson    # QGIS-ready WGS84 GeoJSON with slice polygons (tag "overlap" for buffer) & 3D objects
├── splits_map.png        # Publication-grade spatial split plot over orthophoto backdrop
└── export_summary.json   # Slice/annotation counts, category list, PCA axis origin/vector, 0-leakage audit
```

---

## Mathematical & Geometric Foundations

### 1. ODM Dual-Frame Precision (`Float32` Local vs. `float64` UTM)

Embree raycasting inside Open3D runs natively in 32-bit floats (`Float32`). Passing raw UTM coordinates (millions of meters) causes sub-millimeter quantization errors. RayLabel keeps Open3D meshes and OpenSfM camera poses inside ODM's local topocentric frame centered by an explicit bounding-box shift during Embree intersection, and applies `ProjectFrame(epsg, offset_xyz)` in 64-bit `float64` when emitting UTM footprints, GeoJSON polygons, or orthophoto coordinates:

$$
\mathbf{P}_{\text{UTM}} = \mathbf{P}_{\text{local}} + \mathbf{o}_{\text{coords}}
$$

### 2. Perspective Projection, Radial Monotonicity & Undistortion

OpenSfM distortion models (`SimpleRadialIntrinsics`, `OpenCVIntrinsics` Brown-Conrady with radial/tangential coefficients, and `FisheyeIntrinsics`) restrict forward projection to the strictly monotonic domain inside the smallest positive root of the radial polynomial derivative, preventing far-off-axis negative barrel coefficients from folding back into the sensor as ghost polygons. Inverse ray unprojection (`cam_from_img`) uses damped Newton-Raphson iteration with analytical Jacobian checking and marks unconverged pixels invalid.

### 3. Reverse Line-of-Sight & Interior Occlusion Culling

Boundary edges are densified over 3D terrain (`densify_step_px`) and interior 5x5 masked grids are raycast onto the mesh. Every visible target sample casts a reverse ray back from the target optical center toward the 3D surface point to test for intervening occluders:

$$
t_{\text{hit}} \ge \|\mathbf{P} - \mathbf{c}_{\text{target}}\|_2 - \epsilon_{\text{occ}}
$$

Where occlusion tolerance is bounded cleanly (`min(0.15, 0.001 * diagonal)` scaled modestly with ray range). When a central occluder blocks the interior between disconnected visible perimeter arcs, RayLabel prevents chord-bridging across the occluder and culls projections whose visible fraction falls below `--min-visible-ratio`.

### 4. Oblique Rectification (`depth` & `depth+patch`)

In `--rectify-mode depth`, an interior foreground core grid masked by `points_in_ring` estimates a regularized 3D tangent plane so perimeter rays that overshoot oblique silhouettes onto background terrain clamp onto the foreground object plane rather than leaping meters behind it. In `depth+patch`, RayLabel derives the local 3D tangent-plane affine Jacobian between source and target cameras to warp a cropped source patch directly into the target view's perspective, running vectorized ZNCC + Sobel gradient correlation with parabolic sub-pixel refinement and a soft epipolar prior.

### 5. Slice-Direct 3D Spatial Splitting & Cross-Split `IoMin` Isolation

Every raw image slice shoots a 25-ray stencil (16 perimeter + 3x3 interior pixels) onto the ODM 3D mesh to obtain its UTM ground footprint. Centroids are ordered along the 2D Principal Component Analysis (PCA) axis centered at the empirical ground mean, partitioned by ratio, padded by `--buffer-m`, and verified for both cross-split footprint isolation and 3D object isolation. Standard IoU under-reports when a narrow close-range tile falls entirely inside a wide oblique tile, so RayLabel enforces Intersection-over-Minimum-Area (`IoMin`) accelerated via Shapely `STRtree`:

$$
\text{IoMin}(A, B) = \frac{\text{Area}(A \cap B)}{\min(\text{Area}(A),\, \text{Area}(B))} \le \tau_{\text{overlap}}
$$

Any slice violating `--max-footprint-overlap`, hitting fewer than 3 mesh triangles (sky/horizon views), falling inside `--buffer-m`, or sharing a 3D annotated object across splits is deterministically diverted into `images/buffer/` and tagged `"overlap"` in `footprints.geojson`, guaranteeing zero 3D leakage between `train`, `val`, and `test`.

---

## Installation & Developer Workflow

RayLabel uses [Pixi](https://pixi.sh/) to manage reproducible `conda-forge` geospatial/C++ packages (`python 3.12`, `open3d`, `gdal`, `pyproj`, `shapely`, `matplotlib-base`) alongside `labelme` (`PySide6`, `scikit-image`).

```bash
# Install environment and editable raylabel package
pixi install

# Run full validation suite: ruff lint/format + pyright --strict + pytest
pixi run check
```

Individual quality gates:

```bash
pixi run lint-check    # ruff check . && ruff format --check .
pixi run typecheck     # pyright (strict mode; untyped imports isolated to raylabel/_typed/)
pixi run test          # pytest -q
```

---

## Citation & License

`RayLabel` is released under the [MIT License](LICENSE). If you use `RayLabel` in academic work, please cite [CITATION.cff](CITATION.cff):

```bibtex
@software{brezovsky2026raylabel,
  author  = {Brezovsky, Emil},
  title   = {RayLabel: Multi-View Drone Photogrammetry 3D Raycast Labelling and Leakage-Free Spatial Dataset Export},
  year    = {2026},
  version = {0.1.0},
  url     = {https://github.com/Brezemil/RayLabel},
  license = {MIT}
}
```
