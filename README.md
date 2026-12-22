# RayLabel

[![CI](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml/badge.svg)](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Type Checked: Pyright Strict](https://img.shields.io/badge/pyright-strict-green.svg)](https://github.com/microsoft/pyright)

**Label an object once in a drone photo — propagate it in 3D across every overlapping view — export leakage-free training datasets.**

RayLabel is a multi-view photogrammetry labelling, 3D raycast propagation, and spatial dataset export tool supporting **OpenDroneMap (ODM)** and **Agisoft Metashape**. It extends [Labelme](https://github.com/wkentaro/labelme) with 3D mesh raycasting, occlusion culling, an interactive orthophoto mini-map, and UTM-based `train`/`val`/`test` splitting for **COCO**, **YOLO**, and **Labelme**. Downstream 3D evaluation is handled by its companion repo, **RayCluster**.

---

## How It Works

```mermaid
flowchart LR
    A["1. Inputs<br/>ODM or Metashape Project<br/>(Images, Camera Poses, Mesh, Ortho)"] --> B["2. Annotate & Propagate<br/>Labelme GUI or Headless CLI<br/>(3D Embree Raycast + LOS Culling)"]
    B --> C["3. Export<br/>Raw-UAV Slices (shiftback / pad)<br/>(2D PCA Split, Buffer, IoMin Isolation)"]
```

---

## Quickstart

```bash
git clone https://github.com/Brezemil/RayLabel.git
cd RayLabel
pixi install
```

Run the three CLI commands against an **ODM** or **Agisoft Metashape** project folder (`--project-dir` and `--odm-dir` are aliases):

```bash
# 1. Interactive Labelme GUI with live 3D propagation & orthophoto mini-map
pixi run raylabel annotate --project-dir data/my_survey

# 2. Headless batch propagation from manual labels (or an orthophoto sidecar)
pixi run raylabel propagate --project-dir data/my_survey -t auto

# 3. Slice raw UAV views, split cleanly in 3D UTM space, and export datasets
pixi run raylabel export --project-dir data/my_survey -o data/export -f all
```

For custom Metashape layouts or shifted exports, pass files explicitly:

```bash
pixi run raylabel export \
  --reconstruction path/to/cameras_33n.xml \
  --mesh path/to/model.obj \
  --images-dir path/to/images \
  --crs EPSG:32633 --mesh-offset 0,0,0 \
  -o data/export -f all
```

---

## Supported Photogrammetry Inputs

| Backend | Auto-Discovered Layout | Camera & Mesh Details |
| :--- | :--- | :--- |
| **OpenDroneMap (ODM)** | `images/`, `opensfm/reconstruction.json`, `odm_meshing/odm_mesh.ply` (or `odm_25dmesh.ply`), `coords.txt`/`proj.txt`, `odm_orthophoto/odm_orthophoto.tif` | `perspective`, `simple_radial`, `brown` (OpenCV), and `fisheye` with monotonic distortion bounds and damped Newton undistortion. |
| **Agisoft Metashape** | Unique `*.xml`, unique `*.obj`/`*.ply`, optional `*.tif` (excluding DSM/DEM/DTM), `images/` | Prefers `adjusted` over `initial` calibration; supports `k1`–`k4`, `b1`/`b2`, swapped `p1`/`p2`, and fisheye; selects active/largest component; reads `.obj` meshes in `float64` to prevent `float32` UTM truncation. |

Both backends center vertices around a `float64` bounding-box midpoint before uploading to Open3D's `Float32` Embree scene, then restore world coordinates in `float64`.

---

## Interactive GUI & Shortcuts

RayLabel subclasses Labelme's `MainWindow` without vendoring it, preserving built-in tools like **Create AI-Polygon** and **Create AI-Mask** (exterior contours are extracted automatically for propagation and export). Unconfirmed propagated shapes draw with **dashed outlines** and turn **solid** once accepted.

| Shortcut / Action | Behavior |
| :--- | :--- |
| `P` | Propagate shapes on the active view to all overlapping views |
| `V` / `Shift+V` | Accept selected shape / accept all candidates on the active image |
| `R` | Rectify selected shape on oblique views (`none`, `depth`, or `depth+patch`) |
| `Delete` / `Shift+Delete` | Remove shape (+ unconfirmed links if `Auto-Prop`) / clear linked chain across dataset |
| `A` / `D` | Previous / Next image (respects active status filter) |
| Mini-map (`View` menu) | UTM orthophoto dock: **Middle/Shift-Drag** pan, **Ctrl+Wheel** zoom, **Wheel** cycle overlaps, **Click** jump to view |

---

## Leakage-Free Export & Output Layout

- **Strict raw-UAV guard:** Derived geo-rasters (`ortho*`, `dsm*`, `dem*`, `dtm*`) are blocked from entering training exports.
- **3D spatial split:** Each slice casts a 25-ray stencil onto the mesh for a UTM ground footprint. Slices are ordered along the 2D PCA strip axis, separated by `--buffer-m`, and checked for cross-split `IoMin` overlap and shared 3D objects (`link_id` + `--object-cluster-eps-m`).
- **Zero-leakage diversion:** Boundary-buffer, overlapping, object-conflicting, and off-mesh (`< 3` hits) slices move to `images/buffer/` (tagged `"overlap"` in `footprints.geojson`).

```text
data/export/
├── images/{train,val,test,buffer}/   # Written once regardless of how many -f formats you pick
├── annotations/instances_*.json      # COCO (-f coco or all)
├── labels/{train,val,test,buffer}/   # YOLO .txt (-f yolo or all) + data.yaml
├── footprints.geojson                # QGIS-ready WGS84 slice & 3D object polygons
├── splits_map.png                    # Spatial split overview over orthophoto backdrop
└── export_summary.json               # Counts, categories, PCA axis, and 0-leakage audit
```

---

## Key CLI Options

Shared input flags across `annotate`, `propagate`, and `export`:

| Flag | Default | Purpose |
| :--- | :--- | :--- |
| `--project-dir`, `--odm-dir`, `-d` | `None` | ODM or Metashape folder for auto-discovery |
| `--images-dir` / `-i`, `--mesh` / `-m`, `--reconstruction` / `-c`, `--ortho` | `None` | Explicit overrides (`.ply`/`.obj` mesh; `.json`/`.xml` reconstruction) |
| `--annotations-dir`, `-a` | Auto | Canonical directory for Labelme JSON sidecars |
| `--crs`, `--mesh-offset` | `None` / `0,0,0` | Optional CRS override (e.g., `EPSG:32633`) and `ox,oy,oz` shift (m) for Metashape |

Command-specific highlights:
- **`annotate`:** `--headless`/`--gui`, `-t auto|segmentation|bbox`, `-r none|depth|depth+patch`
- **`propagate`:** `--densify-step` (`10.0`), `--simplify-tol` (`1.0`), `--min-visible-ratio` (`0.30`), `-t`, `-r`
- **`export`:** `-f coco|yolo|labelme|all` (repeatable), `-t segmentation|bbox`, `-s` (`1024`) or `--full-frame`, `--overlap` (`0.2`), `--boundary-mode shiftback|pad`, `--buffer-m` (`2.0`), `--verified-only`/`--include-unverified`, `--jpeg-quality`

Run `pixi run raylabel <command> --help` for all options.

---

## Development & Citation

```bash
pixi run check    # ruff check, ruff format --check, pyright (strict), pytest -q
```

See [AGENTS.md](AGENTS.md) for architecture invariants and `_typed/` adapter isolation rules.

Released under the [MIT License](LICENSE). If you use RayLabel in research, please cite [CITATION.cff](CITATION.cff):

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
