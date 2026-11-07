# RayLabel: Multi-View Drone Photogrammetry, 3D Annotation Propagation & DINOv3 SSL

[![CI](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml/badge.svg)](https://github.com/Brezemil/RayLabel)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Type Checked: Pyright Strict](https://img.shields.io/badge/pyright-strict-green.svg)](https://github.com/microsoft/pyright)

**RayLabel** is an end-to-end aerial survey 3D multi-view annotation propagation, active-learning, and consensus evaluation engine built around **OpenDroneMap (ODM)** photogrammetric outputs. It bridges high-resolution raw drone imagery, calibrated OpenSfM camera poses (`opensfm/reconstruction.json`), 3D surface meshes (`odm_meshing/odm_mesh.ply`), georeferenced true orthophotos (`odm_orthophoto/odm_orthophoto.tif`), live Open3D raycast polygon propagation with occlusion culling, leakage-free 3D spatial dataset splitting, multi-scale offline tile slicing (SAHI), hardware-tiered DINOv3 Self-Supervised Learning (SSL), and closed-loop active learning with false-positive / false-negative label auditing.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph ODM["1. OpenDroneMap (ODM) Project Input (--odm-dir)"]
        UAV[Raw UAV Camera Images: images/]
        Recon[OpenSfM Poses & Brown/Fisheye Intrinsics: opensfm/reconstruction.json]
        Mesh[3D Surface Mesh: odm_meshing/odm_mesh.ply]
        Coords[CRS & Local Offset Frame: odm_georeferencing/coords.txt]
        OrthoFile[Georeferenced Orthophoto: odm_orthophoto/odm_orthophoto.tif]
    end

    subgraph Propagate["2. Core Goal: Label Once -> 3D Raycast Propagation"]
        direction TB
        UAV & Recon & Mesh & Coords & OrthoFile --> Engine[RaycastingEngine.from_odm]
        Engine --> Label1[Annotate 1 Raw UAV View or Orthophoto]
        Label1 --> Densify[Edge Densifier over 3D Relief]
        Densify --> Raycast[Surface Raycast onto ODM Mesh in Local Frame]
        Raycast --> LOS[Reverse Line-of-Sight Occlusion Culling]
        LOS --> AutoProject[Project Polygons to ALL Overlapping Raw UAV Views]
        AutoProject --> Sidecars[Atomic Labelme JSON Sidecars]
    end

    subgraph SpatialSplit["3. Leakage-Free 3D Raycast Spatial Dataset Split"]
        direction TB
        Sidecars & Engine --> RaySplit[raylabel spatial-split --odm-dir]
        RaySplit --> Manifest[spatial_split.json: 0 Leaked 3D Objects + QGIS GeoJSON & Map]
    end

    subgraph TrainingInvariant["Strict Raw-UAV Training Invariant"]
        direction TB
        UAVOnly[Raw UAV Perspective Frames ONLY]
        OrthoReject[Orthophotos & DSMs Strictly PROHIBITED]
        UAVOnly -.->|5-15x multi-view augmentation, no seamline distortion| SAHI
    end

    subgraph ActiveLearning["4. Active Learning, FP/FN Correction & 3D Consensus Evaluation"]
        Manifest & Sidecars & UAV --> SAHI[Offline SAHI Grid Slicer]
        SAHI --> Slices[Sliced Raw UAV Tile Pyramids]
        Slices --> SSL[raylabel train-ssl: DINOv3 Distillation]
        SSL --> ModelV1[raylabel train-model: Model Iteration 1]
        ModelV1 & Engine --> Prelabel[raylabel prelabel --odm-dir: Inference + 3D Consensus]
        Prelabel --> Audit[raylabel audit-labels --odm-dir: Flag FP & FN Candidates]
        Audit --> Fix[Review in GUI or raylabel audit-labels --auto-correct]
        Fix --> Slices2[Re-slice Corrected Full Raw UAV Dataset]
        Slices2 --> ModelV2[raylabel train-model: Model Iteration 2]
        ModelV2 & Engine --> Eval3D[raylabel eval-3d --odm-dir: 2D + 3D DBSCAN Consensus Grid Search]
        Eval3D --> EvalPlots[Publication Graphs, QGIS GeoJSONs & Maps: minpts=1,2,3]
    end
```

---

## 8-Step Quick Guide: Real-World ODM Aerial Dataset Walkthrough

The following step-by-step walkthrough exercises the complete ODM project loading, 3D raycasting, leakage-free spatial splitting, offline slicing, model distillation, pre-labeling, active-learning audit, 3D DBSCAN consensus evaluation, and map export lifecycle on an OpenDroneMap (ODM) aerial survey.

```
+---------------------------------------------------------------------------------------------------------+
|                                    RAYLABEL 8-STEP LIFECYCLE WALKTHROUGH                                |
|                                                                                                         |
|   [Step 0] Download DINOv3 Weights & Prepare ODM Survey Directory (--odm-dir)                           |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 1] ODM Input Resolution (images/, opensfm/reconstruction.json, odm_mesh.ply, coords.txt, ortho) |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 2] 3D Raycast Spatial Split (raylabel spatial-split --odm-dir, 0 Leaked Objects, GeoJSON + Map) |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 3] Label Images with Live 3D Propagation (raylabel annotate & propagate --odm-dir)              |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 4] Offline SAHI Slicing (--split train) ──► DINOv3 Distillation ──► Model Iteration 1           |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 5] Pre-Label Unlabeled Raw Views ──► 3D Consensus Audit (Flag FP/FN) ──► Auto-Correct           |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 6] Re-slice Cleaned Survey ──► Model Iteration 2 (Retrain on Full Verified Dataset)             |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 7] 2D + 3D DBSCAN Consensus Evaluation (raylabel eval-3d --odm-dir across minpts=1, 2, 3)       |
|       │                                                                                                 |
|       ▼                                                                                                 |
|   [Step 8] Map Creation: Predictions vs. GT Map or Predictions-Only Map (raylabel export-map --odm-dir) |
+---------------------------------------------------------------------------------------------------------+
```

### Step 0: Download Official DINOv3 Weights & Prepare an ODM Survey Directory

RayLabel integrates official Meta DINOv3 foundation backbones and accepts any finished OpenDroneMap (ODM) project directory via `--odm-dir` (or generates a complete synthetic ODM project for instant offline testing):

```bash
# 1. Download official Meta DINOv3 foundation weights via HF_TOKEN
pixi run raylabel download-weights

# Or download specific remote sensing or lightweight variants:
pixi run raylabel download-weights -v sat493m -v convnext-tiny

# 2. Generate a complete synthetic ODM survey (or point --odm-dir to your own finished ODM folder)
pixi run raylabel fetch-sample --output-dir data/odm_survey --mode synthetic
```

#### Checkpoint Paths
Downloaded DINOv3 foundation weights are organized under `checkpoints/dinov3/`:
- `checkpoints/dinov3/vitl16-sat493m/` — Meta DINOv3 satellite foundation model (300M parameters, pre-trained on 493M satellite tiles).
- `checkpoints/dinov3/vitl16-lvd1689m/` — Meta DINOv3 large vision model (pre-trained on 1.689B curated frames).
- `checkpoints/dinov3/convnext-tiny/` — Lightweight convolutional backbone for high-FPS edge inference.
- `checkpoints/dinov3/vits16/` — Compact ViT-S/16 backbone for knowledge distillation on lower-VRAM tiers.

---

### Step 1: ODM Project Directory Contract (`--odm-dir`)

Instead of running a separate reconstruction pipeline, RayLabel directly ingests finished **OpenDroneMap (ODM)** project directories via `--odm-dir` (`-d`):

```
data/odm_survey/
├── images/
│   ├── img_000.jpg                        # Raw UAV perspective frames (with EXIF GPS / RTK tags)
│   ├── img_001.jpg
│   └── ...
├── annotations/                           # Default output directory for Labelme JSON sidecars
├── opensfm/
│   └── reconstruction.json                # Calibrated OpenSfM camera intrinsics (Brown/Perspective/Fisheye) & Rodrigues poses
├── odm_meshing/
│   └── odm_mesh.ply                       # 3D triangle surface mesh in ODM local offset coordinates
├── odm_georeferencing/
│   └── coords.txt                         # CRS definition (e.g. WGS84 UTM 33N -> EPSG:32633) & (X_off, Y_off) offset
└── odm_orthophoto/
    └── odm_orthophoto.tif                 # Georeferenced true orthophoto GeoTIFF in global UTM coordinates
```

#### Dual-Frame Precision Architecture (`Local Frame` vs. `ProjectFrame`)
- **Sub-Millimeter Raycast Precision in Local Frame:** Open3D's Embree `RaycastingScene` stores mesh vertices in 32-bit floating point (`Float32`). Passing raw UTM coordinates ($X \approx 610{,}860\text{ m}, Y \approx 5{,}277{,}713\text{ m}$) directly into `Float32` would sacrifice ~0.5 m of mantissa precision. RayLabel keeps `odm_mesh.ply` and all OpenSfM camera poses in ODM's centered local coordinate frame (`[-200 m, +200 m]`) during raycasting and camera-to-camera polygon propagation.
- **Exact `float64` Georeferencing via `ProjectFrame`:** When projecting polygons onto `odm_orthophoto.tif` or exporting QGIS GeoJSON layers and map overlays, RayLabel applies `ProjectFrame(epsg, offset_xyz)` from `odm_georeferencing/coords.txt` in 64-bit floating point (`float64`).

---

### Step 2: Make the Leakage-Free 3D Raycast Spatial Dataset Split & QGIS Overlay (`spatial-split`)

In multi-view UAV aerial photogrammetry, standard random splitting causes severe cross-split data leakage: overlapping camera frames and identical physical 3D objects appear in both training and test sets, inflating accuracy metrics.

RayLabel's `spatial-split` command eliminates 3D data leakage:
1. Raycasts camera viewports onto the 3D surface mesh to compute continuous ground footprints.
2. Projects footprint centroids along the survey's dominant horizontal principal axis (via 2D PCA on ground centroids).
3. Raycasts 2D annotation polygons to 3D and clusters them into unique 3D reference objects using Union-Find (`--object-cluster-eps-m 1.5`).
4. Enforces a strict 3D Euclidean safety buffer (e.g. `--buffer-m 2.0`) between partitions. Views situated inside the buffer zone are sorted out into `buffer_excluded_images` (`split: "buffer"`), strictly guaranteeing **zero cross-split leaked 3D objects**.

```bash
# Compute leakage-free 3D spatial split with 2-meter safety buffer and visual map from an ODM directory
pixi run raylabel spatial-split --odm-dir data/odm_survey --output data/odm_survey/spatial_split.json --buffer-m 2.0
```

#### Exact Spatial Split Output: `data/odm_survey/spatial_split.json`

The generated manifest provides partition rosters, footprints, and zero-leakage verification:

```json
{
  "train_images": ["img_000.jpg", "img_001.jpg", "img_002.jpg"],
  "val_images": ["img_003.jpg"],
  "test_images": ["img_004.jpg"],
  "buffer_excluded_images": ["img_005.jpg"],
  "buffer_m": 2.0,
  "leaked_objects_count": 0,
  "leaked_3d_objects_before_filter": 2,
  "spatial_axis_vector": [0.9821, 0.1884],
  "output_path": "data/odm_survey/spatial_split.json",
  "map_path": "data/odm_survey/spatial_split_map.png",
  "geojson_path": "data/odm_survey/spatial_split_qgis.geojson",
  "view_footprints": [ ... ],
  "object_footprints": [ ... ],
  "excluded_shape_indices": { ... }
}
```

#### Visual Map & QGIS GeoJSON Inspection

`spatial-split` automatically outputs two companion artifacts alongside the manifest:
- `spatial_split_map.png`: Publication-grade overview map rendering image center dots per split set over the georeferenced orthophoto backdrop (`train` in green `#10b981`, `val` in blue `#3b82f6`, `test` in purple `#a855f7` at 70% opacity, and excluded buffer/dropped images in subtle slate `#94a3b8` at 25% opacity), eliminating text clutter and wireframe boxes from the primary overview while preserving full footprint geometry in QGIS.
- `spatial_split_qgis.geojson`: Standard RFC 7946 GeoJSON overlay containing camera footprint polygons, optical centers, 3D object footprints, and zone strip bounding boxes, ready to drag-and-drop directly into QGIS to visually inspect partitions.

---

### Step 3: Label Images with 3D Raycast Propagation (`annotate` & `propagate`)

With the ODM project directory (and optional spatial partition) ready, launch the interactive Labelme GUI or run headless batch propagation. RayLabel projects shapes into 3D, tests for line-of-sight occlusions, clips against viewports, skips `buffer_excluded_images`, and strictly confines propagation within the specified split partition:

```bash
# Quick Start: Launch interactive Labelme GUI directly on any finished ODM directory
pixi run raylabel annotate --odm-dir data/odm_survey

# Option A: Launch interactive Labelme GUI restricted to train partition (skips buffer views)
pixi run raylabel annotate --odm-dir data/odm_survey --split-file data/odm_survey/spatial_split.json --split train

# Option B: Headless propagation with polygon segmentation (confined to train split)
pixi run raylabel propagate --odm-dir data/odm_survey --split-file data/odm_survey/spatial_split.json --split train --task-type segmentation

# Option C: Headless propagation with 2-point bounding boxes (confined to train split)
pixi run raylabel propagate --odm-dir data/odm_survey --split-file data/odm_survey/spatial_split.json --split train --task-type bbox
```

#### Interactive Orthophoto Mini-Map Dock Widget

When running `raylabel annotate`, RayLabel extends Labelme with a dedicated, interactive **Orthophoto Mini-Map** dock widget located on the right side of the canvas:
- **Orthophoto Backdrop & Real-Time Footprints:** Renders the georeferenced orthophoto backdrop centered around the active UAV camera, displaying the active view footprint boundary in bright cyan, optical centers, and boundaries of candidate overlapping perspective images.
- **Dropdown View Filter (`All Views` / `Has Propagated Labels` / `Has Any Labels` / `Has No Labels` / `Overlap With Selected Feature`):**
  - *All Views*: Displays outlines of all overlapping camera frustums and cycles through all overlapping frames.
  - *Has Propagated Labels*: Filters the mini-map to show and cycle through only candidate views that contain unaccepted propagated shapes awaiting review.
  - *Has Any Labels*: Displays only views with existing annotations.
  - *Has No Labels*: Displays only completely unannotated frames to assist in rapid data completion.
  - *Overlap With Selected Feature*: Instantly filters candidate camera outlines to only those views that physically observe the specific bounding box or polygon currently selected on the canvas (via 3D raycast visibility and shared `link_id`), displaying the feature's 3D ground footprint and a glowing target marker directly on the orthophoto mini-map. The feature filter persists smoothly as you switch between overlapping views, automatically re-selecting the linked shape on new views to let you inspect, audit, or adjust the feature from multiple camera angles.
- **`Ctrl + MouseWheel`:** Smoothly zooms into or out of the orthophoto overview.
- **`Ctrl + LeftDrag` or `Middle-Click Drag`:** Pans the mini-map viewport across the terrain.
- **Plain `MouseWheel` (without Ctrl):** Cycles through candidate layers matching the active filter, highlighting each candidate view in yellow and displaying an on-screen HUD badge with the image name, active filter mode, selected feature label, and overlap percentage.
- **Direct View Switching:** Left-clicking any overlapping camera border, center dot, or highlighted layer badge immediately loads and switches to that raw UAV image in Labelme.
- **Explicit Orthophoto Path (`--ortho`):** RayLabel automatically discovers `odm_orthophoto/odm_orthophoto.tif` within `--odm-dir`. You can also pass `--ortho <path>` to specify a custom orthophoto GeoTIFF.

#### In-GUI Label Propagation Controls & Verification Shortcuts

RayLabel connects directly to Labelme canvas events and provides toolbar actions and menu items for fluid multi-view labeling:
- **Dashed Outlines for Candidate & Propagated Shapes:** All unverified candidate shapes (3D propagated annotations, AI prelabels from `raylabel prelabel`, and active learning audit suggestions from `raylabel audit-labels`) render on the canvas with distinct dashed lines (`Qt.PenStyle.DashLine`), immediately distinguishing them from human-verified annotations.
- **Accept Propagated / Candidate Shape (`A`):** Press `A` (or click **RayLabel -> Accept Propagated Shape**) to accept the selected candidate shape as verified, instantly transitioning its outline from dashed to solid and atomically saving the updated sidecar (`flags.propagated = False`, `flags.prelabeled = False`, `flags.accepted = True`).
- **Accept All on Active Image (`Shift+A`):** Press `Shift+A` to accept all candidate and propagated shapes on the currently displayed raw UAV image.
- **Toggleable Auto-Accept on Edit:** By default, dragging or resizing a candidate shape tracks human modification (`flags.edited = True`) while preserving its dashed outline until explicitly accepted via `A` or `Shift+A`. Enabling **RayLabel -> Auto-Accept on Edit** automatically marks any modified shape as a verified, solid annotation upon edit.
- **Automatic & On-Demand Propagation (`P`):** Creating or editing a shape immediately propagates it to overlapping views when **Auto-Propagate Mode** is toggled on. You can also press `P` (or click **Propagate Now**) at any time to propagate labels on the active view.
- **Delete Linked Propagated (`Shift+Delete`):** Deletes the selected shape and automatically removes all associated propagated copies across every sidecar file in the dataset using its unique `link_id`.
- **Clear All Propagated Shapes:**
  - *Clear All Propagated Shapes*: Removes all unaccepted propagated annotations across the entire dataset (user-accepted shapes are preserved).
  - *Clear Only Unedited Propagated Shapes*: Removes only unedited propagated shapes while preserving any shapes that you have manually adjusted (`flags.edited = True`) or accepted (`flags.accepted = True`).
- **Decoupled Lightly SSL Architecture:** Self-supervised pretraining (`raylabel train-ssl`) and offline active learning audits (`raylabel prelabel`, `raylabel audit-labels`) are kept strictly decoupled as CLI commands rather than embedding heavy PyTorch CUDA training loops into the desktop Qt event loop. This architecture prevents GUI thread freezing, avoids CUDA/PySide6 memory bloat, and eliminates Windows DLL collisions while maintaining maximum annotator responsiveness.

#### Image List Status Filter Dropdown (`All Images` / `Unconfirmed Propagated / AI` / `Labelled` / `Unlabelled`)

RayLabel enhances Labelme's primary **Image List** dock (on the left panel) with a live status filter dropdown positioned directly beneath the search bar:
- **`All Images ({total})`:** Displays all raw UAV perspective frames in the opened survey.
- **`Unconfirmed Propagated / AI ({count})`:** Isolates only frames containing $\ge 1$ unconfirmed candidate annotation awaiting human review (`is_candidate == True`: 3D propagated shapes, AI prelabels from `raylabel prelabel`, or audit candidates from `raylabel audit-labels` without `flags.accepted == True`).
- **`Labelled ({count})`:** Displays frames with $\ge 1$ verified annotation and zero unconfirmed candidate shapes.
- **`Unlabelled ({count})`:** Displays completely empty frames (0 annotations in sidecar or missing sidecar), allowing you to focus on raw unannotated regions.
- **Active Image Visibility Invariant:** While reviewing an image, accepting annotations via `A` or `Shift+A` decrements the unconfirmed count and increments the verified count in real time, but keeps the currently viewed image visible in the list until you navigate away to prevent jarring UI jumps.
- **Filter-Aware Keyboard Navigation:** Previous/Next keyboard shortcuts (`a` and `d`) and toolbar arrows automatically respect the active filter, skipping hidden non-matching rows so you can rapidly cycle through unconfirmed or unlabelled frames.

#### Labelme Sidecar Output: Polygon Segmentation (`img_001.json`)

When `--task-type segmentation` is selected, RayLabel writes a multi-vertex polygon contour representing the draped 3D geometry:

```json
{
  "version": "5.5.0",
  "flags": {},
  "shapes": [
    {
      "label": "roof",
      "points": [
        [412.5, 318.2],
        [580.1, 312.6],
        [575.4, 492.0],
        [408.8, 486.3]
      ],
      "group_id": 1,
      "description": "",
      "shape_type": "polygon",
      "flags": {
        "propagated": true
      },
      "mask": null,
      "raylabel": {
        "link_id": "3f9a1c8e4b20",
        "source_image": "img_000.jpg"
      }
    }
  ],
  "imagePath": "img_001.jpg",
  "imageData": null,
  "imageHeight": 1080,
  "imageWidth": 1920
}
```

#### Labelme Sidecar Output: Bounding Box (`img_001.json`)

When `--task-type bbox` is selected, RayLabel wraps the reprojected 3D vertices into an axis-aligned 2-corner rectangle `[[xmin, ymin], [xmax, ymax]]`:

```json
{
  "version": "5.5.0",
  "flags": {},
  "shapes": [
    {
      "label": "roof",
      "points": [
        [408.8, 312.6],
        [580.1, 492.0]
      ],
      "group_id": 1,
      "description": "",
      "shape_type": "rectangle",
      "flags": {
        "propagated": true
      },
      "mask": null,
      "raylabel": {
        "link_id": "3f9a1c8e4b20",
        "source_image": "img_000.jpg"
      }
    }
  ],
  "imagePath": "img_001.jpg",
  "imageData": null,
  "imageHeight": 1080,
  "imageWidth": 1920
}
```

Every propagated shape carries `flags.propagated = true`, a shared `group_id`, and a unique `link_id`. Manual human edits are never overwritten, and views inside the 3D buffer zone are never contaminated.

---

### Step 4: Train a Model (Iteration 1) on the Labeled Non-Buffer Raw UAV Images (`slice`, `train-ssl`, `train-model`)

RayLabel enforces a strict architectural invariant: **all model training occurs exclusively on raw UAV perspective images**. Orthophotos and DSMs are prohibited and rejected automatically.

```bash
# 1. Pre-slice raw UAV train partition into multi-scale tile pyramids (512x512 and 1024x1024)
pixi run raylabel slice --images-dir data/odm_survey/images --annotations-dir data/odm_survey/annotations --output-dir data/slices_v1 --slice-sizes 512 1024 --overlap 0.2 --split-file data/odm_survey/spatial_split.json --split train --task-type segmentation

# 2. Self-supervised feature distillation from DINOv3 into lightweight student
pixi run raylabel train-ssl --data-dir data/slices_v1/512 --output-dir checkpoints/ssl --backbone sat493m --method distill --epochs 10

# 3. Train Supervised Segmentation Model (Iteration 1) on the seed train partition
pixi run raylabel train-model --slices-dir data/slices_v1/512 --output-dir checkpoints/model_v1 --ssl-checkpoint checkpoints/ssl/backbone.pt --epochs 8 --split-file data/odm_survey/spatial_split.json --split train --task-type segmentation
```

#### Exact Slicing and Training Outputs

- `data/slices_v1/512/{images/*.png, annotations/*.json, coco.json}`: Sliced uniform tiles with translated, clipped polygon coordinates and standard COCO dataset manifests. If an orthophoto or DSM is accidentally passed, the slicer throws an immediate guard error.
- `checkpoints/ssl/backbone.pt` & `checkpoints/ssl/metrics.json`: Distilled student backbone weights and contrastive loss history across epochs.
- `checkpoints/model_v1/model.pt` & `checkpoints/model_v1/training_summary.json`: Iteration-1 segmentation model weights and validation metrics (mIoU, class precision, recall) trained on the seed labeled tiles.

---

### Step 5: Enhance Existing Labels & Pre-Label Unlabeled Imagery, Reviewing FP/FN Predictions (`prelabel` & `audit-labels`)

Active learning leverages the Iteration-1 model to infer annotations across the remaining unlabeled raw UAV images. RayLabel filters predictions using 3D multi-view raycast consensus across overlapping cameras:

```bash
# 1. Semi-supervised pre-labeling on unlabeled raw UAV frames with 3D consensus
pixi run raylabel prelabel --odm-dir data/odm_survey --model checkpoints/model_v1/model.pt --confidence-threshold 0.50 --only-unlabeled

# 2. Audit all annotations (Flag-only mode: inspect candidates without modifying labels)
pixi run raylabel audit-labels --odm-dir data/odm_survey --model checkpoints/model_v1/model.pt --fp-threshold 0.35 --fn-threshold 0.60 --flag-only

# 3. Review flagged shapes in Labelme GUI or execute auto-correct
pixi run raylabel audit-labels --odm-dir data/odm_survey --model checkpoints/model_v1/model.pt --auto-correct
```

#### Auditing Output: `audit_report.json`

The auditing pass generates a structured machine-readable report recording detected anomalies across all raw images:

```json
{
  "summary": {
    "audited_images": 20,
    "fp_candidates": 3,
    "fn_candidates": 5,
    "corrected_shapes": 8
  },
  "images": {
    "img_001.jpg": {
      "fp_candidates": 1,
      "fn_candidates": 0,
      "fp_details": [
        {
          "label": "roof",
          "model_prob": 0.1842,
          "has_consensus": false,
          "reason": "low_model_prob (0.18)"
        }
      ],
      "fn_details": []
    },
    "img_002.jpg": {
      "fp_candidates": 0,
      "fn_candidates": 1,
      "fp_details": [],
      "fn_details": [
        {
          "label": "roof",
          "confidence": 0.8421,
          "source": "model_prediction",
          "reason": "missed_object_fn"
        }
      ]
    }
  }
}
```

#### Sidecar Flagging & Automated Correction Mechanism

- **False Positive (FP) Candidates:** Low-confidence shapes whose mean foreground probability is below the threshold and which have no overlapping 3D consensus projection from neighbouring views receive `flags: {"audit_fp_candidate": true}`. Under `--auto-correct`, these false positives are automatically purged.
- **False Negative (FN) Candidates:** High-confidence model predictions or 3D multi-view consensus projections landing on an unlabeled region receive `flags: {"audit_fn_candidate": true}`. Under `--auto-correct`, they are promoted to verified labels with `flags: {"verified": true}`.

---

### Step 6: Save the Reviewed & Reworked Labels and Retrain Model Iteration 2 (`slice` & `train-model`)

With false positives purged and false negatives promoted, re-slice the entire cleaned raw UAV dataset and train Model Iteration 2:

```bash
# 1. Re-slice full cleaned and verified dataset
pixi run raylabel slice --images-dir data/odm_survey/images --annotations-dir data/odm_survey/annotations --output-dir data/slices_v2 --slice-sizes 512 --overlap 0.2

# 2. Retrain Supervised Model (Iteration 2) on the expanded dataset
pixi run raylabel train-model --slices-dir data/slices_v2/512 --output-dir checkpoints/model_v2 --ssl-checkpoint checkpoints/ssl/backbone.pt --epochs 12

# 3. Extract L2-normalized feature embeddings from tiles for vector search
pixi run raylabel embed --slices-dir data/slices_v2/512 --output checkpoints/model_v2/embeddings.pt

# 4. Perform nearest-neighbor cosine similarity retrieval on target query tiles
pixi run raylabel similar --embeddings checkpoints/model_v2/embeddings.pt --query-image data/slices_v2/512/images/slice_0042.png --top-k 5
```

#### Intermediate Output Artifacts

- `checkpoints/model_v2/model.pt`: Production-ready segmentation model achieving superior mIoU and boundary sharpness due to multi-view consistency.
- `checkpoints/model_v2/embeddings.pt`: Tensor of 384-dimensional or 768-dimensional L2-normalized tile embeddings.
- Nearest-neighbor retrieval results ranking dataset tiles by visual and semantic similarity for rapid curation.

---

### Step 7: 3D DBSCAN Consensus Evaluation — What is Consensus Performance Projected to Map Space? (`eval-3d`)

To quantify how multi-view 3D consensus improves detection reliability over single-view 2D inference, RayLabel performs an exhaustive 3D DBSCAN consensus evaluation:
1. Overlapping 2D image predictions are raycast onto the 3D surface mesh into map space $(X, Y, Z)$.
2. Clusters points with 3D DBSCAN across the full parameter grid: neighborhood radius $\epsilon \in \{0.5, 1.0, 1.5, 2.0, 3.0, 5.0\}$ meters, confidence thresholds $\tau_{\mathrm{conf}} \in [0.05, 0.95]$ (19 steps), and 3D IoU thresholds $\tau_{\mathrm{IoU}} \in \{0.25, 0.50, 0.75\}$ for density thresholds $\min\_samples \in \{1, 2, 3\}$.
3. Computes 3D Precision, Recall, F1, mean 3D IoU, Average Precision (AP), and consensus-filtered 2D reprojection F1 along the F1-Confidence curve.
4. Generates publication-ready vector plots, structured JSON/CSV reports, and map-space predictions vs. GT visual overlays.

```bash
pixi run raylabel eval-3d --odm-dir data/odm_survey --model checkpoints/model_v2/model.pt --split-file data/odm_survey/spatial_split.json --output-dir eval_3d
```

#### Evaluation Directory Tree & Artifacts

```
eval_3d/
├── minpts_1/
│   ├── f1_confidence_curve.png       # F1-Confidence sweep across detection confidences 0.05..0.95
│   ├── precision_recall_curve.png    # Precision-Recall curve with computed 3D Average Precision (AP)
│   ├── dbscan_grid_heatmap.png       # Heatmap matrix of 3D F1 across eps x IoU thresholds
│   ├── spatial_clusters_3d.png       # 3D scatter plot of Ground Truth, Consensus Clusters & Noise
│   ├── map_predictions_vs_gt.png     # Map-space overlay of consensus predictions vs. ground truth
│   ├── map_predictions_only.png      # Map-space overlay of predictions only
│   ├── predictions_vs_gt.geojson     # QGIS GeoJSON of predictions vs. ground truth
│   ├── predictions_only.geojson      # QGIS GeoJSON of predictions only
│   ├── metrics_minpts_1.json         # Optimal hyperparameter metrics for min_samples=1
│   └── grid_search_minpts_1.csv      # Complete grid search parameter sweep log
├── minpts_2/
│   └── ...
├── minpts_3/
│   └── ...
└── summary/
    ├── minpts_1_2_3_comparison.png  # Multi-panel comparison of minpts=1, 2, 3 vs. 2D baseline
    ├── eval_3d_summary.csv           # Consolidated comparison across all evaluated settings
    ├── eval_3d_report.json           # Machine-readable evaluation report with overall best parameters
    ├── map_predictions_vs_gt.png     # Best setting map predictions vs. GT overlay
    ├── map_predictions_only.png      # Best setting predictions-only overlay
    ├── predictions_vs_gt.geojson     # Best setting QGIS GeoJSON overlay
    └── predictions_only.geojson      # Best setting predictions-only QGIS GeoJSON
```

#### Sample Evaluation Summary Report (`eval_3d/summary/eval_3d_report.json`)

```json
{
  "timestamp": "2026-10-28T07:15:00.000000+00:00",
  "baseline_2d": {
    "precision": 0.8125,
    "recall": 0.7222,
    "f1": 0.7647
  },
  "overall_best": {
    "min_samples": 2,
    "eps": 1.5,
    "conf_threshold": 0.45,
    "iou_threshold": 0.5,
    "f1_3d": 0.9412
  },
  "map_space_consensus": {
    "map_precision": 0.9412,
    "map_recall": 0.9412,
    "map_f1": 0.9412,
    "map_mean_iou": 0.8154,
    "map_ap": 0.952,
    "map_predictions_vs_gt_png": "map_predictions_vs_gt.png",
    "map_predictions_only_png": "map_predictions_only.png",
    "predictions_vs_gt_geojson": "predictions_vs_gt.geojson",
    "predictions_only_geojson": "predictions_only.geojson"
  },
  "results_by_minpts": {
    "1": {
      "best_eps": 1.0,
      "best_conf_threshold": 0.5,
      "best_iou_threshold": 0.5,
      "precision_3d": 0.8889,
      "recall_3d": 0.8889,
      "f1_3d": 0.8889,
      "mean_iou_3d": 0.7421,
      "ap_3d": 0.895,
      "precision_2d_consensus": 0.9,
      "recall_2d_consensus": 0.85,
      "f1_2d_consensus": 0.8743,
      "num_clusters": 8,
      "num_noise_filtered": 2
    },
    "2": {
      "best_eps": 1.5,
      "best_conf_threshold": 0.45,
      "best_iou_threshold": 0.5,
      "precision_3d": 0.9412,
      "recall_3d": 0.9412,
      "f1_3d": 0.9412,
      "mean_iou_3d": 0.8154,
      "ap_3d": 0.952,
      "precision_2d_consensus": 0.95,
      "recall_2d_consensus": 0.9,
      "f1_2d_consensus": 0.9243,
      "num_clusters": 8,
      "num_noise_filtered": 5
    },
    "3": {
      "best_eps": 2.0,
      "best_conf_threshold": 0.4,
      "best_iou_threshold": 0.5,
      "precision_3d": 0.9231,
      "recall_3d": 0.8571,
      "f1_3d": 0.8889,
      "mean_iou_3d": 0.791,
      "ap_3d": 0.9125,
      "precision_2d_consensus": 0.945,
      "recall_2d_consensus": 0.82,
      "f1_2d_consensus": 0.8781,
      "num_clusters": 7,
      "num_noise_filtered": 9
    }
  }
}
```

---

### Step 8: Create a Map with Predictions vs. Ground Truth — or a Predictions-Only Map (`export-map`)

Export high-resolution map overlays and standard QGIS GeoJSON vector layers directly from 3D multi-view consensus. This supports both verified surveys with Ground Truth labels and unlabeled production flights:

#### Mode 1: Predictions vs. Ground Truth Map (PNG + QGIS GeoJSON)

Compare model consensus detections directly against ground-truth annotations draped on the orthophoto:

```bash
pixi run raylabel export-map --odm-dir data/odm_survey --model checkpoints/model_v2/model.pt --output-dir eval_3d/map
```

Generates:
- `eval_3d/map/map_predictions_vs_gt.png`: High-resolution cartographic map rendering True Positives (green), False Positives (red), and False Negatives / missed objects (amber) with confidence labels.
- `eval_3d/map/predictions_vs_gt.geojson`: QGIS-compatible GeoJSON layer with full attribution.
- `eval_3d/map/map_predictions_only.png`: Standalone prediction layer.
- `eval_3d/map/predictions_only.geojson`: Standalone prediction GeoJSON.

#### Mode 2: Predictions-Only Map (PNG + QGIS GeoJSON for Unlabeled Surveys)

When running inference on brand new, unlabeled aerial surveys where ground-truth sidecars do not exist, pass `--predictions-only`:

```bash
pixi run raylabel export-map --odm-dir data/odm_survey --model checkpoints/model_v2/model.pt --predictions-only --output-dir eval_3d/map_pred_only
```

Generates:
- `eval_3d/map_pred_only/map_predictions_only.png`: Orthophoto map with draped consensus polygons color-coded by class and confidence.
- `eval_3d/map_pred_only/predictions_only.geojson`: Ready-to-import GIS layer with camera support counts and 3D centroid elevations.

#### Exact QGIS GeoJSON Structure (`predictions_vs_gt.geojson`)

```json
{
  "type": "FeatureCollection",
  "crs": {
    "type": "name",
    "properties": {
      "name": "urn:ogc:def:crs:EPSG::32632"
    }
  },
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Polygon",
        "coordinates": [
          [
            [450123.45, 5234567.89],
            [450135.21, 5234568.12],
            [450134.88, 5234580.45],
            [450123.11, 5234580.20],
            [450123.45, 5234567.89]
          ]
        ]
      },
      "properties": {
        "feature_type": "consensus_prediction",
        "cluster_id": 0,
        "label": "roof",
        "confidence": 0.924,
        "num_views": 4,
        "is_true_positive": true,
        "centroid_world": [450129.16, 5234574.16, 125.4],
        "fill_color": "#10b981",
        "stroke_color": "#059669"
      }
    },
    {
      "type": "Feature",
      "geometry": {
        "type": "Polygon",
        "coordinates": [
          [
            [450122.90, 5234567.50],
            [450135.50, 5234567.90],
            [450135.10, 5234580.90],
            [450122.50, 5234580.50],
            [450122.90, 5234567.50]
          ]
        ]
      },
      "properties": {
        "feature_type": "ground_truth",
        "object_id": "gt_obj_0001",
        "label": "roof",
        "matched": true,
        "centroid_world": [450129.0, 5234574.2, 125.3],
        "fill_color": "#3b82f6",
        "stroke_color": "#2563eb"
      }
    }
  ]
}
```

---

## Core Invariants & Architectural Foundations

### 1. Core Goal: Label Once, Auto-Label Overlapping Views via 3D Raycasting
In aerial survey photogrammetry, standard 2D annotation workflows require human annotators to repeatedly draw identical bounding polygons across dozens of overlapping oblique drone frames.

RayLabel eliminates this redundancy entirely:
1. The user annotates a polygon on a single raw UAV perspective frame or directly onto the georeferenced orthophoto.
2. RayLabel densifies the polygon boundary edges into 3D relief samples and casts rays through the calibrated camera model onto the Open3D triangle mesh or DSM surface.
3. For every other camera in the survey, RayLabel performs reverse line-of-sight (LOS) occlusion testing against the 3D surface mesh to ensure terrain, walls, or roof ridges do not occlude the geometry.
4. Unoccluded contours are clipped against camera viewport bounds with Shapely, simplified via Douglas-Peucker ($\tau = 1.0\text{ px}$), and saved as atomic Labelme JSON sidecars (`img_xxx.json`) linked by a shared 3D group ID.

### 2. Strict Raw-UAV Training Invariant: Why Never Train on Orthophotos?
All model training, slicing, self-supervised distillation, pre-labeling, and label auditing in RayLabel (**`slice`**, **`train-ssl`**, **`train-model`**, **`prelabel`**, **`audit-labels`**) operate **strictly on raw UAV perspective camera frames**. Orthophotos and DSMs are prohibited and rejected automatically.

| Dimension | Orthophoto / DSM Training (Prohibited) | Raw UAV Perspective Training (RayLabel Invariant) |
| :--- | :--- | :--- |
| **Seamline Discontinuities** | Severe seamline polygon cuts, color blending mismatches, and tearing across roofs | Zero seamlines; continuous, pristine camera sensor captures |
| **Perspective Distortion** | Building-lean stretching, rubber-sheet smearing, and occluded facade ghosting | Natural perspective projection preserving real optical sensor MTF |
| **Multi-View Augmentation** | Collapsed into a single flattened synthetic nadir image | **5×–15× natural multi-view data augmentation** per 3D object from different angles and sun azimuths |
| **Target Task Alignment** | Unusable for real-time onboard drone inference during live flights | Directly matches onboard camera viewpoints and oblique perspectives |

### 3. Closed-Loop Active Learning & FP/FN Auditing Workflow
Training high-accuracy segmentation models on aerial surveys is an iterative active-learning workflow:
- **Seed Annotation & 3D Raycasting:** Annotate a small seed subset (10–20% of raw views or the orthophoto). Raycasting propagates polygons to overlapping camera views.
- **Iteration-1 Training:** Slicing the labeled raw UAV subset offline into multi-scale tile pyramids and training a DINOv3-distilled model (`train-ssl` → `train-model`).
- **Semi-Supervised Pre-Labeling (`prelabel`):** The model runs sliding-window inference across the remaining unlabeled raw UAV images. Predictions with multi-view 3D raycast consensus across overlapping cameras are accepted with high confidence.
- **Label Auditing (`audit-labels`):** Audits both human and prelabeled annotations across the raw UAV dataset:
  - **False Positive (FP) Detection:** Annotations where model foreground probability is below threshold ($\tau_{\mathrm{FP}} = 0.35$) **and** lacking 3D multi-view consensus are flagged as `audit_fp_candidate`.
  - **False Negative (FN) Detection:** High-confidence model predictions ($\tau_{\mathrm{FN}} = 0.60$) or 3D multi-view consensus projections with no matching existing polygon are flagged as `audit_fn_candidate`.
- **Review or Auto-Correction:** Review flagged shapes inside `raylabel annotate` or execute `--auto-correct` to strip FPs and promote FNs to verified labels.
- **Iteration-2 Retraining:** Re-slice the full dataset and train Model Iteration 2 on the expanded, verified dataset.

---

## Offline Slicing vs. Dynamic On-the-Fly Slicing

A central architectural decision in RayLabel is **pre-computing tile pyramids offline** rather than cropping patches dynamically in the PyTorch `Dataset.__getitem__` pipeline.

| Metric | Dynamic On-the-Fly Slicing | Offline Slicing (RayLabel) | Architectural Advantage |
| :--- | :--- | :--- | :--- |
| **Disk I/O & Decoding Overhead** | 50–100 MP full-frame images decoded per worker call (~250–600 ms / patch) | Pre-rendered 512×512 or 1024×1024 tiles loaded directly (~2–8 ms / tile) | **50×–100× reduction in decoding latency** |
| **Worker RAM Consumption** | Each PyTorch DataLoader worker maintains full 100 MP RGB bitmaps in RAM (>300 MB / worker) | Workers hold small, uniform tiles (~1–3 MB / worker) | **Eliminates out-of-memory worker crashes and CPU thrashing** |
| **GPU Compute Saturation** | GPU experiences compute starvation while awaiting worker JPEG/TIFF decompression | Direct sequential memory transfer to GPU memory | **Continuous >95% GPU kernel utilization** |
| **Polygon Boundary Clipping** | Vector polygons must be clipped via Shapely inside the hot training loop | Polygons are clipped and translated once into tile-local coordinates | **Zero CPU geometry bottleneck during training** |
| **Reproducibility & Standards** | Non-deterministic crops make exact validation runs difficult across runs | Static per-tile Labelme JSONs and global `coco.json` per resolution | **Immediate interoperability with standard COCO / YOLO tooling** |

---

## Mathematical Foundations

### 1. Camera Projection, OpenSfM Rigid Poses & Lens Distortion

RayLabel adopts the OpenSfM / OpenDroneMap projective camera conventions. Let $X \in \mathbb{R}^3$ denote a 3D point in ODM local reconstruction coordinates. Each shot stores a Rodrigues angle-axis vector $\omega \in \mathbb{R}^3$ and translation vector $t \in \mathbb{R}^3$, transforming points into the camera coordinate system via $R = \exp([\omega]_\times) \in \mathrm{SO}(3)$:

$$
x_{\mathrm{cam}} = R \, X + t
$$

The optical center $C \in \mathbb{R}^3$ in local world coordinates corresponds to the null-space of the projection:

$$
C = -R^T \, t
$$

OpenSfM normalizes camera intrinsics by the largest image dimension $S = \max(W, H)$, translating normalized coordinates to pixel coordinates $(u, v)$ via:

$$
f_x = f_{\mathrm{norm}} \, S, \quad f_y = f_{\mathrm{norm}} \cdot \alpha \cdot S
$$

$$
c_x = \frac{W}{2} + c_{x,\mathrm{norm}} \, S, \quad c_y = \frac{H}{2} + c_{y,\mathrm{norm}} \, S
$$

Using calibrated focal lengths and principal point offsets, continuous image points unproject to normalized ray coordinates $(\tilde{u}, \tilde{v})$:

$$
\tilde{u} = \frac{u - c_x}{f_x}, \quad \tilde{v} = \frac{v - c_y}{f_y}
$$

Accounting for non-linear 5-parameter Brown-Conrady (`brown`) radial and tangential lens distortion with radial distance $r = \sqrt{\tilde{u}^2 + \tilde{v}^2}$:

$$
\delta_r = 1 + k_1 r^2 + k_2 r^4 + k_3 r^6
$$

$$
\begin{bmatrix} \tilde{u}_{\mathrm{dist}} \\ \tilde{v}_{\mathrm{dist}} \end{bmatrix} = \delta_r \begin{bmatrix} \tilde{u} \\ \tilde{v} \end{bmatrix} + \begin{bmatrix} 2 p_1 \tilde{u} \tilde{v} + p_2 (r^2 + 2 \tilde{u}^2) \\ p_1 (r^2 + 2 \tilde{v}^2) + 2 p_2 \tilde{u} \tilde{v} \end{bmatrix}
$$

The normalized ray direction transforms into local world coordinates via:

$$
d_{\mathrm{world}} = R^T \, d_{\mathrm{cam}}, \quad \|d_{\mathrm{world}}\|_2 = 1
$$

### 2. Ray-Mesh Intersection & Reverse Line-of-Sight Occlusion Culling

Given an initial polygon drawn on view $A$, vertices and edge samples are raycast from optical center $C_A$ along $d_{\mathrm{world}}$ onto the 3D surface mesh using Open3D's Embree raycasting engine, yielding surface hit points $P \in \mathbb{R}^3$.

To evaluate whether surface point $P$ is visible from a target camera $B$ with optical center $C_B$:

1. Compute the reverse line-of-sight (LOS) unit direction vector and Euclidean separation distance:

$$
d_{\mathrm{LOS}} = \frac{P - C_B}{\|P - C_B\|_2}, \quad D = \|P - C_B\|_2
$$

2. Cast a reverse ray from target camera center $C_B$ along $d_{\mathrm{LOS}}$ against the 3D surface mesh, returning the first-intersection distance $t$:

3. The point $P$ is deemed unoccluded if and only if:

$$
t_{\mathrm{hit}} \ge D - \epsilon
$$

where the adaptive occlusion margin is defined by:

$$
\epsilon = \max\left(10^{-3}, L_{\mathrm{scene}} \times 10^{-3}\right)
$$

with $L_{\mathrm{scene}}$ denoting the 3D bounding box diagonal of the reconstruction mesh (`scene_diagonal`), preventing false self-occlusion from numerical triangle-edge discretization.

### 3. Edge Densification over 3D Relief & Douglas-Peucker Simplification

A straight line segment between two 2D vertices in view $A$ does not map to a straight line when draped over non-planar 3D terrain. RayLabel densifies every polygon edge by introducing intermediate samples spaced at most $\Delta s$ pixels apart (parameter `step_px`, default 10 px):

$$
N = \max\left(1, \left\lceil \frac{\|p_{k+1} - p_k\|_2}{\Delta s} \right\rceil\right)
$$

$$
p_{k, j} = p_k + \frac{j}{N}(p_{k+1} - p_k), \quad j \in \{0, 1, \dots, N\}
$$

After casting each sample into 3D and reprojecting unoccluded points into target view $B$, the resulting 2D ring is clipped against viewport bounds $[0, W] \times [0, H]$ using Shapely and simplified via the Douglas-Peucker algorithm with perpendicular tolerance $\tau = 1.0\text{ px}$.

Propagated polygons are retained only if their visible area ratio meets the geometric threshold:

$$
\frac{\mathrm{Area}(\mathcal{P}_{\mathrm{visible}})}{\mathrm{Area}(\mathcal{P}_{\mathrm{footprint}})} \ge 0.30
$$

Target views exhibiting $< 30\%$ visible area are culled as heavily occluded or out-of-frame.

### 4. ODM Local-Offset Frame, ProjectFrame Georeferencing & Affine GeoTransform Inversion

#### Dual-Frame Coordinate Transformation
OpenDroneMap centers `odm_meshing/odm_mesh.ply` and `opensfm/reconstruction.json` around a local topocentric origin by subtracting a 2D horizontal UTM translation offset recorded in `odm_georeferencing/coords.txt`. This keeps all mesh vertex coordinates within $[-250\text{ m}, +250\text{ m}]$, preserving full sub-millimeter precision inside Open3D's 32-bit floating-point (`Float32`) Embree BVH accelerator.

When transforming 3D surface hit points into global UTM coordinates for orthophoto projection, map rendering, or GeoJSON export, `ProjectFrame` applies the exact offset in 64-bit floating point (`float64`):

$$
P_{\mathrm{UTM}} = P_{\mathrm{local}} + t_{\mathrm{offset}}
$$

$$
P_{\mathrm{local}} = P_{\mathrm{UTM}} - t_{\mathrm{offset}}
$$

#### Affine GeoTransform and Exact Pixel-Center Inversion
For a north-up georeferenced orthophoto (`odm_orthophoto/odm_orthophoto.tif`) with upper-left UTM anchor $(x_0, y_0)$ and spatial pixel dimensions $dx > 0$ and $dy > 0$, continuous pixel coordinates map to global UTM coordinates $(x, y)$ evaluated at pixel centers:

$$
x = x_0 + (\mathrm{col} + 0.5) \, dx
$$

$$
y = y_0 - (\mathrm{row} + 0.5) \, dy
$$

The exact closed-form inverse transformation from global UTM coordinates $(x, y)$ back to continuous orthophoto pixel coordinates $(\mathrm{col}, \mathrm{row})$ is:

$$
\mathrm{col} = \frac{x - x_0}{dx} - 0.5
$$

$$
\mathrm{row} = \frac{y_0 - y}{dy} - 0.5
$$

### 5. Active-Learning Multi-View Consensus & FP/FN Auditing Math

#### Foreground Model Probability
For an existing or proposed polygon $\mathcal{P}$ on view $A$, let $\mathcal{M}_c(u, v) \in [0, 1]$ denote the model's predicted softmax probability map for class $c$. The mean foreground probability across the interior pixel footprint $\Omega(\mathcal{P})$ is:

$$
\bar{p}(\mathcal{P}) = \frac{1}{|\Omega(\mathcal{P})|} \sum_{(u, v) \in \Omega(\mathcal{P})} \mathcal{M}_c(u, v)
$$

#### 3D Multi-View Consensus IoU
Let $\{\mathcal{Q}_j\}$ denote the set of 2D polygons projected onto view $A$ by 3D raycasting from all overlapping neighbouring views. The multi-view consensus overlap is defined as the maximum Intersection-over-Union (IoU):

$$
\mathrm{IoU}_{\max}(\mathcal{P}) = \max_{j} \frac{\mathrm{Area}(\mathcal{P} \cap \mathcal{Q}_j)}{\mathrm{Area}(\mathcal{P} \cup \mathcal{Q}_j)}
$$

#### False Positive (FP) Auditing Rule
An annotation $\mathcal{P}$ is flagged as a False Positive candidate (`audit_fp_candidate`) when its model foreground probability falls below the confidence threshold $\tau_{\mathrm{FP}} = 0.35$ and it lacks 3D multi-view consensus:

$$
\bar{p}(\mathcal{P}) < \tau_{\mathrm{FP}} \quad \text{and} \quad \mathrm{IoU}_{\max}(\mathcal{P}) < \tau_{\mathrm{IoU}}
$$

where $\tau_{\mathrm{IoU}} = 0.30$. Under `--auto-correct`, these candidate shapes are stripped.

#### False Negative (FN) Auditing Rule (Missed Objects)
A shape is flagged as a False Negative candidate (`audit_fn_candidate`) if a high-confidence model prediction is undetected by existing annotations:

$$
c(\hat{\mathcal{P}}) \ge \tau_{\mathrm{FN}} \quad \text{and} \quad \max_{\mathcal{P} \in \mathcal{A}} \mathrm{IoU}(\hat{\mathcal{P}}, \mathcal{P}) < \tau_{\mathrm{IoU}}
$$

where $\tau_{\mathrm{FN}} = 0.60$. Similarly, if a multi-view 3D consensus projection $\mathcal{Q}$ has no matching existing polygon:

$$
\max_{\mathcal{P} \in \mathcal{A}} \mathrm{IoU}(\mathcal{Q}, \mathcal{P}) < \tau_{\mathrm{IoU}}
$$

Under `--auto-correct`, FN candidates and prelabeled predictions are promoted into verified annotations with `flags: {"verified": true}`.

### 6. Leakage-Free 3D Raycast Spatial Splitting & 3D DBSCAN Consensus Evaluation

#### View Ground Centroid Raycasting & Horizontal Principal Axis
For each camera view $v$, a uniform $K \times K$ grid of pixel coordinates $\{u_k, v_k\}_{k=1}^{K^2}$ across the image plane is raycast against the 3D surface mesh. Using camera center $C_v$ and world ray directions $d_k = R_v^T d_{\mathrm{cam}, k}$, the surface hit point is:

$$
P_k = C_v + t_k \, d_k
$$

The horizontal ground centroid $\bar{P}_v \in \mathbb{R}^2$ is computed by averaging the horizontal coordinates of all unoccluded ray hits:

$$
\bar{P}_v = \frac{1}{|\mathcal{K}_{\mathrm{hit}}|} \sum_{k \in \mathcal{K}_{\mathrm{hit}}} \begin{bmatrix} P_{k, x} \\ P_{k, y} \end{bmatrix}
$$

For $N$ views with mean centroid $\mu = \frac{1}{N} \sum_{v=1}^N \bar{P}_v$, the $2 \times 2$ horizontal spatial covariance matrix is:

$$
\Sigma = \frac{1}{N} \sum_{v=1}^N (\bar{P}_v - \mu)(\bar{P}_v - \mu)^T
$$

The dominant horizontal principal axis $w_1 \in \mathbb{R}^2$ ($\|w_1\|_2 = 1$) is the eigenvector of $\Sigma$ corresponding to the maximum eigenvalue $\lambda_1$:

$$
\Sigma \, w_1 = \lambda_1 \, w_1
$$

Each camera view $v$ is assigned a scalar spatial coordinate along this axis:

$$
z_v = (\bar{P}_v - \mu)^T w_1
$$

Sorting views by $z_v$ establishes a contiguous 1D spatial ordering partitioned into non-overlapping index ranges $[0, N_{\mathrm{tr}})$, $[N_{\mathrm{tr}}, N_{\mathrm{tr}} + N_{\mathrm{va}})$, and $[N_{\mathrm{tr}} + N_{\mathrm{va}}, N)$ according to target train, validation, and test split ratios.

#### 3D Object Proximity Clustering & Buffer Enforcement
2D annotation polygons are raycast onto the mesh to compute 3D object centroids $c_i \in \mathbb{R}^3$. Annotations are grouped into unique 3D reference objects $\mathcal{O}_m$ via Union-Find clustering if their link IDs match or if their 3D Euclidean distance satisfies:

$$
\|c_i - c_j\|_2 \le \epsilon_{\mathrm{cluster}}
$$

where $\epsilon_{\mathrm{cluster}} = 1.5\text{ m}$. To prevent cross-split spatial leakage, a 3D Euclidean safety buffer $B$ (default 2.0 m) is enforced between split boundaries:

$$
\|c_i - c_j\|_2 > B \quad \forall \, \mathcal{O}_i \in \mathrm{Split}_A, \, \mathcal{O}_j \in \mathrm{Split}_B \quad (A \neq B)
$$

Any shape observing a 3D object that spans multiple splits or lies within buffer distance $B$ of a foreign split is recorded in `excluded_shape_indices` and excluded from training sidecars, guaranteeing:

$$
N_{\mathrm{leaked}} = 0
$$

#### 3D DBSCAN Consensus Clustering & Hyperparameter Optimization
Candidate 2D predictions with model confidence $c_d \ge \tau_{\mathrm{conf}}$ are raycast into 3D, yielding centroid points $p_d \in \mathbb{R}^3$. For each class, 3D DBSCAN groups points using neighborhood radius $\epsilon$ and minimum density threshold $N_{\min}$:

$$
\mathcal{N}_\epsilon(p) = \{q \in \mathcal{P} \mid \|p - q\|_2 \le \epsilon\}
$$

$$
\mathrm{Core}(p) \iff |\mathcal{N}_\epsilon(p)| \ge N_{\min}
$$

For each consensus cluster $\mathcal{C}_k$, the confidence-weighted 3D centroid is computed as:

$$
C_k = \frac{\sum_{d \in \mathcal{C}_k} c_d \, p_d}{\sum_{d \in \mathcal{C}_k} c_d}
$$

and its ground footprint is represented by the 2D convex hull $\Omega(\mathcal{C}_k)$. Consensus clusters are matched greedily against ground-truth 3D objects $\mathcal{G}_m$ using footprint Intersection-over-Union:

$$
\mathrm{IoU}_{\mathrm{3D}}(\mathcal{C}_k, \mathcal{G}_m) = \frac{\mathrm{Area}(\Omega(\mathcal{C}_k) \cap \Omega(\mathcal{G}_m))}{\mathrm{Area}(\Omega(\mathcal{C}_k) \cup \Omega(\mathcal{G}_m))}
$$

A true positive match requires:

$$
\mathrm{IoU}_{\mathrm{3D}} \ge \tau_{\mathrm{IoU}}
$$

The grid search identifies the optimal parameter tuple:

$$
(\epsilon^*, \tau_{\mathrm{conf}}^*, \tau_{\mathrm{IoU}}^*) = \arg\max_{\epsilon, \tau_{\mathrm{conf}}, \tau_{\mathrm{IoU}}} F_1(\epsilon, \tau_{\mathrm{conf}}, \tau_{\mathrm{IoU}}; N_{\min})
$$

evaluated independently across $N_{\min} \in \{1, 2, 3\}$.

---

## Hardware Tier Profiling & DINOv3 SSL

RayLabel automatically inspects device VRAM at runtime and configures optimal execution profiles across 6 hardware tiers:

| GPU Tier | Available VRAM | Default Mode | Backbone Model | Frozen Blocks | Batch Size | Grad Accum | Precision | Max Image Side |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`cpu`** | 0 GB (No CUDA) | `embed` | DINOv3 ViT-S/16 | 12 (All) | 8 | 1 | `32-true` | 1600 px |
| **`lt2`** | < 2.25 GB (e.g. MX550) | `distill` | DINOv3 → YOLO-n / MobileNet | 12 (All teacher) | 16 | 4 | `16-mixed` | 1600 px |
| **`lt4`** | < 4.25 GB | `ssl` (DINO) | DINOv3 ViT-S/16 | 8 | 16 | 4 | `16-mixed` (Ckpt) | 2400 px |
| **`lt8`** | < 8.50 GB | `ssl` (DINO) | DINOv3 ViT-S/16 | 0 | 32 | 2 | `16-mixed` | 3200 px |
| **`lt12`** | < 12.50 GB | `ssl` (DINO) | DINOv3 ViT-B/16 | 6 | 32 | 2 | `16-mixed` | 4000 px |
| **`lt16`** | ≥ 12.50 GB | `ssl` (DINO) | DINOv3 ViT-B/16 | 0 | 48 | 1 | `16-mixed` | 5000 px |

---

## Prerequisites, Installation & Setup

### 1. Prerequisites
Before running RayLabel, ensure the following are installed on your host system:
1. **Pixi Package Manager:** RayLabel relies on [Pixi](https://pixi.sh) to isolate CUDA C++ extensions, GDAL, and Open3D:
   - **Linux / macOS:**
     ```bash
     curl -fsSL https://pixi.sh/install.sh | bash
     ```
   - **Windows (PowerShell):**
     ```powershell
     iwr -useb https://pixi.sh/install.ps1 | iex
     # or via winget:
     winget install prefix-dev.pixi
     ```
2. **NVIDIA GPU Driver:** A CUDA 12+ or 13+ compatible display driver. (If running on a CPU-only host, RayLabel automatically activates the `cpu` execution tier).
3. **Optional GitHub CLI (`gh`):** If automating PR submissions, install `gh` and authenticate via `gh auth login`.

### 2. Environment Installation
Clone the repository and install all dependencies:
```bash
git clone https://github.com/Brezemil/RayLabel.git
cd RayLabel
pixi install
```

### 3. API Keys & Hugging Face Tokens (`HF_TOKEN`)
RayLabel natively integrates Meta's state-of-the-art DINOv3 vision foundation models:
- `facebook/dinov3-vitl16-pretrain-sat493m`: Official Meta DINOv3 satellite & remote-sensing foundation model (300M parameters, pre-trained on 493M satellite imagery tiles).
- `facebook/dinov3-vitl16-pretrain-lvd1689m`: Large vision model (pre-trained on 1.689B curated frames).
- `facebook/dinov3-convnext-tiny-pretrain-lvd1689m`: Ultra-fast lightweight convolutional backbone.
- `facebook/dinov3-vits16-pretrain-lvd1689m`: Compact ViT-S/16 backbone for distillation and lower-VRAM tiers.

These models are hosted on Hugging Face. Request one-click access at:
[Meta DINOv3 on Hugging Face](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m)

Export your Hugging Face User Access Token:
```bash
export HF_TOKEN="hf_your_token_here"
# On Windows PowerShell:
$env:HF_TOKEN="hf_your_token_here"
```
Or place `HF_TOKEN=hf_...` inside a `.env` file in the repository root.

#### Pre-Downloading Official DINOv3 Weights (`download-weights`)
You can download all official checkpoints ahead of time with a single command:
```bash
# Download all 4 official DINOv3 checkpoints (satellite, large, convnext-tiny, vits16)
pixi run raylabel download-weights

# Or download specific model variants or aliases
pixi run raylabel download-weights -v sat493m -v convnext-tiny
```

> [!TIP]
> **Offline Fallback Guarantee:** If `HF_TOKEN` is omitted or network connectivity is disabled, RayLabel automatically falls back to a local Vision Transformer / ResNet / MobileNet backbone with zero errors. The entire pipeline remains 100% operational offline without any API keys.

### 4. Optional YOLO Feature Environment
Due to AGPL-3.0 licensing constraints, `ultralytics` YOLO models are isolated in an optional Pixi feature:
```bash
# Install optional YOLO feature environment
pixi install -e yolo

# Run training or inference with the YOLO backend
pixi run -e yolo raylabel train-ssl --backbone yolo-n --method distill --data-dir data/slices/512
```

### 5. Annotation & Model Task Types: Polygons vs. Bounding Boxes (`--task-type`)
RayLabel supports two first-class geometry representations across the entire annotation, photogrammetry, slicing, active-learning, and training pipeline:
- **Polygon Segmentation (`--task-type segmentation`, default):** Full pixel-accurate 2D polygon contours (`shape_type: "polygon"`). Ideal for complex rooflines, building footprints, and cadastral mapping.
- **Bounding Boxes (`--task-type bbox`, `-t bbox`):** 2-point axis-aligned bounding boxes (`shape_type: "rectangle"`, `[[xmin, ymin], [xmax, ymax]]`). Ideal for rapid object detection workflows (vehicles, containers, solar panels).

The `--task-type` option is supported across all downstream tools:
```bash
# 1. Propagate 2D annotations into bounding boxes across views via 3D raycasting
pixi run raylabel propagate --task-type bbox --odm-dir data/odm_survey

# 2. Interactive or Headless Annotation with bounding boxes
pixi run raylabel annotate --task-type bbox --odm-dir data/odm_survey

# 3. Offline Multi-Scale Slicing clipping to bounding boxes
pixi run raylabel slice --task-type bbox --images-dir data/odm_survey/images --annotations-dir data/odm_survey/annotations --output-dir data/slices

# 4. Supervised Model Training on bounding box tiles
pixi run raylabel train-model --task-type bbox --slices-dir data/slices/512 --output-dir checkpoints/model_bbox

# 5. Pre-Labeling Unlabeled Raw UAV Frames with Bounding Box Predictions
pixi run raylabel prelabel --task-type bbox --odm-dir data/odm_survey --model checkpoints/model_bbox/model.pt

# 6. Auditing & Auto-Correcting Bounding Box Labels
pixi run raylabel audit-labels --task-type bbox --odm-dir data/odm_survey --model checkpoints/model_bbox/model.pt --auto-correct
```

---

## CLI Command Reference

Both `raylabel <command>` and `python -m raylabel <command>` are supported.

| Command | Purpose |
| :--- | :--- |
| `raylabel gpu-info` | Inspect GPU hardware, detected VRAM, and GPU tier execution profiles. |
| `raylabel fetch-sample` | Generate deterministic synthetic ODM aerial survey or download sample imagery. |
| `raylabel annotate` | Launch interactive Labelme GUI with real-time 3D raycast propagation (`--odm-dir`). |
| `raylabel propagate` | Headless batch 3D raycast propagation across camera views and orthophoto (`--odm-dir`). |
| `raylabel spatial-split` | Leakage-free 3D raycast spatial dataset partitioning with zero cross-split object leakage (`--odm-dir`). |
| `raylabel slice` | Multi-scale SAHI grid tiling on raw UAV frames with Shapely polygon clipping. |
| `raylabel download-weights` | Download official Meta DINOv3 model checkpoints from Hugging Face into local directory. |
| `raylabel train-ssl` | Self-supervised learning and DINOv3 knowledge distillation across GPU tiers. |
| `raylabel train-model` | Supervised segmentation model training on sliced raw UAV tile pyramids. |
| `raylabel prelabel` | Pre-label unlabeled raw UAV images with sliding-window inference & 3D consensus (`--odm-dir`). |
| `raylabel audit-labels` | Flag & correct False Positive (FP) and False Negative (FN) annotations across raw images (`--odm-dir`). |
| `raylabel eval-3d` | 2D vs. 3D DBSCAN consensus grid search & F1-confidence evaluation across minpts=1,2,3 (`--odm-dir`). |
| `raylabel export-map` | Generate map-space consensus predictions and optional predictions vs. GT map overlays (`--odm-dir`). |
| `raylabel embed` | Extract L2-normalized feature embeddings from tiles into `embeddings.pt`. |
| `raylabel similar` | Nearest-neighbor tile retrieval ranked by cosine similarity. |

---

## Pre-Commit Quality Validation

All pull requests and commits are strictly validated against:
- **Linter & Formatter:** Zero errors via Ruff (`pixi run lint-check`).
- **Strict Type Checker:** Zero errors via Pyright Strict Mode (`pixi run typecheck`).
- **Test Suite:** 100% passing rate across all unit and synthetic geometry tests (`pixi run test`).
- **Full Verification Suite:**
  ```bash
  pixi run check
  ```

---

## License

MIT License. See [LICENSE](LICENSE) for details.
