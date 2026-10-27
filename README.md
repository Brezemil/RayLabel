# RayLabel: Multi-View Drone Photogrammetry, 3D Annotation Propagation & DINOv3 SSL

[![CI](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml/badge.svg)](https://github.com/Brezemil/RayLabel)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Type Checked: Pyright Strict](https://img.shields.io/badge/pyright-strict-green.svg)](https://github.com/microsoft/pyright)

**RayLabel** is an end-to-end aerial survey photogrammetry, 3D multi-view annotation propagation, and active-learning segmentation engine. It bridges high-resolution raw drone imagery, incremental Structure-from-Motion (COLMAP), 3D surface meshes (Open3D), live raycast polygon propagation with occlusion culling, georeferenced orthophoto synthesis (GDAL), multi-scale offline tile slicing (SAHI), hardware-tiered DINOv3 Self-Supervised Learning (SSL), and closed-loop active learning with false-positive / false-negative label auditing.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph Flight["1. Aerial Survey & Georeferencing"]
        UAV[Raw UAV Camera Images] --> EXIF[EXIF GPS Tags]
        EXIF --> UTM[WGS84 -> UTM Projection]
    end

    subgraph SfM["2. 3D Reconstruction & True Orthophoto / DSM"]
        UAV --> COLMAP[COLMAP Incremental SfM]
        COLMAP --> Sparse[Sparse 3D Reconstruction]
        UTM & Sparse --> Umeyama[Umeyama Similarity Transform]
        Umeyama --> Georef[Georeferenced Sparse Model]
        Georef --> Poisson[Open3D Surface Meshing]
        Poisson --> Mesh[3D Mesh: mesh.ply]
        Mesh & Georef --> OrthoGen[Vertical Raycast & Nadir View Sampling]
        OrthoGen --> OrthoFile[True Orthophoto COG + DSM / DEM]
    end

    subgraph Propagate["3. Core Goal: Label Once -> 3D Raycast Propagation"]
        direction TB
        Label1[Annotate 1 Raw UAV View or Orthophoto] --> Densify[Edge Densifier over 3D Relief]
        Densify --> Raycast[Surface Raycast onto Mesh / DSM]
        Raycast --> LOS[Reverse Line-of-Sight Occlusion Culling]
        LOS --> AutoProject[Project Polygons to ALL Overlapping Raw UAV Views]
        AutoProject --> Sidecars[Atomic Labelme JSON Sidecars]
    end

    subgraph TrainingInvariant["Strict Raw-UAV Training Invariant"]
        direction TB
        UAVOnly[Raw UAV Perspective Frames ONLY]
        OrthoReject[Orthophotos & DSMs Strictly PROHIBITED]
        UAVOnly -.->|5-15x multi-view augmentation, no seamline distortion| SAHI
    end

    subgraph ActiveLearning["4. Active Learning & FP/FN Correction Loop"]
        Sidecars & UAV --> SAHI[Offline SAHI Grid Slicer]
        SAHI --> Slices[Sliced Raw UAV Tile Pyramids]
        Slices --> SSL[raylabel train-ssl: DINOv3 Distillation]
        SSL --> ModelV1[raylabel train-model: Model Iteration 1]
        ModelV1 & UAV --> Prelabel[raylabel prelabel: Inference + 3D Consensus]
        Prelabel --> Audit[raylabel audit-labels: Flag FP & FN Candidates]
        Audit --> Fix[Review in GUI or raylabel audit-labels --auto-correct]
        Fix --> Slices2[Re-slice Corrected Full Raw UAV Dataset]
        Slices2 --> ModelV2[raylabel train-model: Model Iteration 2]
    end
```

---

## Core Invariants & Architectural Foundations

### 1. Core Goal: Label Once, Auto-Label Overlapping Views via 3D Raycasting
In aerial survey photogrammetry, standard 2D annotation requires human annotators to repeatedly draw identical bounding polygons across dozens of overlapping oblique drone frames. 

**RayLabel eliminates this redundancy entirely:**
1. The user annotates a polygon on **a single raw UAV perspective frame** (or directly onto the georeferenced orthophoto).
2. RayLabel densifies the polygon boundary edges into 3D relief samples and casts rays through the calibrated camera model onto the Open3D triangle mesh / DSM surface.
3. For every other camera in the survey, RayLabel performs **reverse line-of-sight (LOS) occlusion testing** ($t_{\text{hit}} \ge D - \epsilon$) to ensure hills, walls, or roof ridges do not occlude the geometry.
4. Unoccluded contours are clipped against camera viewport bounds with Shapely, simplified via Douglas-Peucker ($\tau = 1.0\text{ px}$), and saved as atomic Labelme JSON sidecars (`img_xxx.json`) linked by a shared 3D group ID.

### 2. Strict Raw-UAV Training Invariant: Why Never Train on Orthophotos?
All model training, slicing, self-supervised distillation, pre-labeling, and label auditing in RayLabel (**`slice`**, **`train-ssl`**, **`train-model`**, **`prelabel`**, **`audit-labels`**) operate **strictly on raw UAV perspective camera frames**. Orthophotos and DSMs are prohibited and rejected automatically.

| Dimension | Orthophoto / DSM Training (Prohibited) | Raw UAV Perspective Training (RayLabel Invariant) |
| :--- | :--- | :--- |
| **Seamline Discontinuities** | Severe seamline polygon cuts, color blending mismatches, and tearing across roofs | Zero seamlines; continuous, pristine camera sensor captures |
| **Perspective Distortion** | Building-lean stretching, rubber-sheet smearing, and occluded facade ghosting | Natural perspective projection preserving real optical sensor MTF |
| **Multi-View Augmentation** | Collapsed into a single flattened synthetic nadir image | **5×–15× natural multi-view data augmentation** per 3D object from different angles and sun azimuths |
| **Target Task Alignment** | Unusable for real-time onboard drone inference during live flights | Directly matches onboard camera viewpoints and oblique perspectives |

### 3. Closed-Loop Active Learning & FP/FN Auditing
Training high-accuracy segmentation models on aerial surveys is an iterative active-learning workflow:
- **Seed Annotation & 3D Raycasting:** Annotate a small seed subset (10–20% of raw views or the orthophoto). Raycasting propagates polygons to overlapping camera views.
- **Iteration-1 Training:** Slicing the labeled raw UAV subset offline into multi-scale tile pyramids and training a DINOv3-distilled model (`train-ssl` $\to$ `train-model`).
- **Semi-Supervised Pre-Labeling (`prelabel`):** The model runs sliding-window inference across the remaining unlabeled raw UAV images. Crucially, predictions with multi-view 3D raycast consensus across overlapping cameras are accepted with high confidence.
- **Label Auditing (`audit-labels`):** Audits both human and prelabeled annotations across the raw UAV dataset:
  - **False Positive (FP) Detection:** Annotations where model foreground probability is below threshold ($\tau_{\text{FP}} = 0.35$) **and** lacking 3D multi-view consensus are flagged as `audit_fp_candidate`.
  - **False Negative (FN) Detection:** High-confidence model predictions ($\tau_{\text{FN}} = 0.60$) or 3D multi-view consensus projections with no matching existing polygon are flagged as `audit_fn_candidate`.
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

### 1. Camera Projection & Lens Distortion
RayLabel adopts the COLMAP projective camera conventions. A 3D world coordinate point $X_{\text{world}} \in \mathbb{R}^3$ is mapped into camera frame coordinates $x_{\text{cam}} \in \mathbb{R}^3$ via rotation matrix $R \in SO(3)$ and translation vector $t \in \mathbb{R}^3$:

$$x_{\text{cam}} = R \cdot X_{\text{world}} + t$$

The camera optical center $C \in \mathbb{R}^3$ in world coordinates is:

$$C = -R^T \cdot t$$

For any continuous pixel coordinate $(u, v)$, the unprojected ray direction $d_{\text{cam}} \in \mathbb{R}^3$ is evaluated using `pycolmap` camera models (`cam_from_img`), accounting for non-linear radial and tangential lens distortion. COLMAP pixel centers are defined at $(0.5, 0.5)$. The corresponding ray direction in world coordinates is:

$$d_{\text{world}} = R^T \cdot d_{\text{cam}}, \quad \|d_{\text{world}}\|_2 = 1$$

### 2. Ray-Mesh Intersection & Occlusion Culling
Given an initial polygon drawn on view $A$, vertices and edge samples are raycast from optical center $C_A$ along $d_{\text{world}}$ onto the 3D surface mesh using Open3D's Embree raycasting engine, yielding hit points $P_{\text{world}} \in \mathbb{R}^3$.

To determine whether $P_{\text{world}}$ is visible from a target camera $B$ (with optical center $C_B$):
1. Compute the reverse line-of-sight (LOS) ray:
   $$d_{\text{LOS}} = \frac{P_{\text{world}} - C_B}{\|P_{\text{world}} - C_B\|_2}, \quad \text{distance } D = \|P_{\text{world}} - C_B\|_2$$
2. Cast a ray from $C_B$ along $d_{\text{LOS}}$ against the mesh, returning first-intersection distance $t_{\text{hit}}$.
3. $P_{\text{world}}$ is unoccluded if:
   $$t_{\text{hit}} \ge D - \epsilon$$
   where $\epsilon = \max(10^{-3}, \text{scene\_diagonal} \times 10^{-3})$ is an adaptive tolerance margin preventing false self-occlusion from numerical triangle-edge discretization.

### 3. Edge Densification over 3D Relief & Douglas-Peucker Simplification
A straight line segment between two 2D vertices in view $A$ does not map to a straight line when draped over non-planar 3D terrain. RayLabel densifies every polygon edge with a maximum spacing step (default 10 px):

$$N_{\text{samples}} = \max\left(1, \left\lceil \frac{\|p_{k+1} - p_k\|_2}{\text{step\_px}} \right\rceil\right)$$

After reprojecting visible 3D samples into target view $B$, the resulting 2D ring is clipped against target viewport bounds $[0, W] \times [0, H]$ using Shapely, and simplified via Douglas-Peucker with tolerance $\tau = 1.0\text{ px}$. Propagated polygons are retained only if their visible area ratio exceeds 30%:

$$\frac{\text{Area}(\text{Target Polygon})}{\text{Area}(\text{Projected Full Footprint})} \ge 0.30$$

### 4. Umeyama Similarity Alignment & Orthorectification
Georeferencing aligns the SfM model to UTM (EPSG coordinate system) by finding the optimal similarity transformation $(s, R, t)$ between camera centers $\{c_i\}$ and WGS84 GPS fixes $\{g_i\}$ projected to UTM coordinates.

Minimizing the mean squared error:
$$\min_{s, R, t} \frac{1}{N} \sum_{i=1}^N \|g_i - (s R c_i + t)\|^2$$

Given centered coordinates $X_c = X - \mu_X$ and $Y_c = Y - \mu_Y$, and cross-covariance $\Sigma_{XY} = \frac{1}{N} Y_c^T X_c = U D V^T$:
$$S = \text{diag}(1, 1, \det(U) \det(V)), \quad R = U S V^T$$
$$s = \frac{\text{tr}(D S)}{\text{Var}(X)}, \quad t = \mu_Y - s R \mu_X$$

**True Orthophoto Generation:** Vertical downward rays $(0, 0, -1)$ are cast from an elevated horizontal plane $(x, y, z_{\max} + 10)$ for every pixel grid center. For each hit point $P_{\text{world}}$, the most-nadir unoccluded registered camera view is selected based on nadir cosine:
$$\cos(\theta_{\text{nadir}}) = \frac{(C_v - P_{\text{world}})_z}{\|C_v - P_{\text{world}}\|_2}$$
Color values are sampled bilinearly from the winning view and written into a Cloud-Optimized GeoTIFF (COG).

---

## Hardware Tier Profiling & DINOv3 SSL

RayLabel automatically detects device VRAM at runtime and configures optimal training profiles:

| GPU Tier | Available VRAM | Default Mode | Backbone Model | Frozen Blocks | Batch Size | Grad Accum | Precision | COLMAP Max Img |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`cpu`** | 0 GB (No CUDA) | `embed` | DINOv3 ViT-S/16 | 12 (All) | 8 | 1 | `32-true` | 1600 px |
| **`lt2`** | < 2.25 GB (e.g. MX550) | `distill` | DINOv3 $\to$ YOLO-n / MobileNet | 12 (All teacher) | 16 | 4 | `16-mixed` | 1600 px |
| **`lt4`** | < 4.25 GB | `ssl` (DINO) | DINOv3 ViT-S/16 | 8 | 16 | 4 | `16-mixed` (Ckpt) | 2400 px |
| **`lt8`** | < 8.50 GB | `ssl` (DINO) | DINOv3 ViT-S/16 | 0 | 32 | 2 | `16-mixed` | 3200 px |
| **`lt12`** | < 12.50 GB | `ssl` (DINO) | DINOv3 ViT-B/16 | 6 | 32 | 2 | `16-mixed` | 4000 px |
| **`lt16`** | $\ge$ 12.50 GB | `ssl` (DINO) | DINOv3 ViT-B/16 | 0 | 48 | 1 | `16-mixed` | 5000 px |

---

## Prerequisites, Manual Installation & API Keys

### 1. Manual Prerequisites
Before running RayLabel, ensure the following are installed on your host system:
1. **Pixi Package Manager:** RayLabel relies on [Pixi](https://pixi.sh) to isolate CUDA C++ extensions, GDAL, COLMAP, and Open3D:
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
- **Offline Fallback Guarantee:** If `HF_TOKEN` is omitted or network connectivity is disabled, RayLabel **automatically falls back** to a local Vision Transformer / ResNet / MobileNet backbone with zero errors. The entire pipeline remains 100% operational offline without any API keys.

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
pixi run raylabel propagate --task-type bbox --images-dir data/survey/images --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0

# 2. Interactive or Headless Annotation with bounding boxes
pixi run raylabel annotate --task-type bbox --images-dir data/survey/images --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0

# 3. Offline Multi-Scale Slicing clipping to bounding boxes
pixi run raylabel slice --task-type bbox --images-dir data/survey/images --annotations-dir data/survey/annotations --output-dir data/slices

# 4. Supervised Model Training on bounding box tiles
pixi run raylabel train-model --task-type bbox --slices-dir data/slices/512 --output-dir checkpoints/model_bbox

# 5. Pre-Labeling Unlabeled Raw UAV Frames with Bounding Box Predictions
pixi run raylabel prelabel --task-type bbox --images-dir data/survey/images --model checkpoints/model_bbox/model.pt --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0

# 6. Auditing & Auto-Correcting Bounding Box Labels
pixi run raylabel audit-labels --task-type bbox --images-dir data/survey/images --model checkpoints/model_bbox/model.pt --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0 --auto-correct
```

---

## End-to-End Example: Orthophoto & DEM Creation $\to$ 3D Raycast Labeling $\to$ Iterative Model Pre-Labeling & FP/FN Correction

The following walkthrough demonstrates the complete 8-stage photogrammetric annotation and active-learning lifecycle on a raw drone survey.

### Stage 1: 3D Reconstruction, UTM Georeferencing & True Orthophoto / DSM
Generate the 3D surface mesh and georeference camera positions from EXIF GPS coordinates:
```bash
# 1. Structure-from-Motion and Poisson 3D Surface Meshing
pixi run raylabel reconstruct --images-dir data/survey/images --workspace data/survey

# 2. UTM Georeferencing via Umeyama Similarity Transform
pixi run raylabel georef --sparse-dir data/survey/sparse/0 --images-dir data/survey/images --output-dir data/survey/sparse_utm

# 3. True Orthophoto & DSM (Digital Surface Model) Generation
pixi run raylabel ortho --workspace data/survey --output data/survey/ortho.tif --resolution 0.05
```

### Stage 2: Seed Labeling & Automatic 3D Multi-View Raycast Propagation
Label a single raw UAV image in the Labelme GUI (or label the orthophoto) and automatically propagate polygons to all overlapping raw UAV views:
```bash
# Option A: Interactive Labelme GUI with real-time 3D raycast propagation
pixi run raylabel annotate --images-dir data/survey/images --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0

# Option B: Batch headless propagation from existing seed sidecars or from orthophoto labels
pixi run raylabel propagate --images-dir data/survey/images --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0 --ortho data/survey/ortho.tif
```

### Stage 3: Slicing Labeled Raw UAV Subset & Model Training (Iteration 1)
Pre-slice the labeled raw UAV perspective images into multi-scale tile pyramids and train the supervised model:
```bash
# Slicing operates strictly on raw UAV perspective images (orthophotos are excluded)
pixi run raylabel slice --images-dir data/survey/images --annotations-dir data/survey/annotations --output-dir data/slices_v1 --slice-sizes 512 --overlap 0.2

# Pretrain self-supervised representations or distill DINOv3 into lightweight student
pixi run raylabel train-ssl --data-dir data/slices_v1/512 --output-dir checkpoints/ssl --method distill --epochs 10

# Train Supervised Segmentation Model (Iteration 1)
pixi run raylabel train-model --slices-dir data/slices_v1/512 --output-dir checkpoints/model_v1 --ssl-checkpoint checkpoints/ssl/backbone.pt --epochs 8
```

### Stage 4: Model Iteration 1 — Pre-Labeling Remaining Raw UAV Images
Pre-label the remaining raw UAV images with sliding-window inference and 3D raycast multi-view consensus:
```bash
pixi run raylabel prelabel --images-dir data/survey/images --model checkpoints/model_v1/model.pt --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0 --confidence-threshold 0.50 --only-unlabeled
```

### Stage 5: Auditing & Correcting False Positives (FP) & False Negatives (FN)
Audit all raw UAV images to flag low-confidence annotations lacking 3D consensus as False Positives, and identify missed objects as False Negatives:
```bash
# 1. Audit and generate audit_report.json (Flag-only mode)
pixi run raylabel audit-labels --images-dir data/survey/images --model checkpoints/model_v1/model.pt --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0 --fp-threshold 0.35 --fn-threshold 0.60 --flag-only

# 2. Review flagged shapes in Labelme GUI or run automated correction
pixi run raylabel audit-labels --images-dir data/survey/images --model checkpoints/model_v1/model.pt --mesh data/survey/mesh.ply --colmap-dir data/survey/sparse/0 --auto-correct
```

### Stage 6: Model Iteration 2 — Retraining on Full Verified Dataset
Re-slice the entire cleaned, verified dataset and train Model Iteration 2:
```bash
# Re-slice full dataset
pixi run raylabel slice --images-dir data/survey/images --annotations-dir data/survey/annotations --output-dir data/slices_v2 --slice-sizes 512 --overlap 0.2

# Train Supervised Segmentation Model (Iteration 2)
pixi run raylabel train-model --slices-dir data/slices_v2/512 --output-dir checkpoints/model_v2 --ssl-checkpoint checkpoints/ssl/backbone.pt --epochs 12
```

---

## Quickstart & CLI Reference

Both `raylabel <command>` and `python -m raylabel <command>` are supported.

| Command | Purpose |
| :--- | :--- |
| `raylabel gpu-info` | Inspect GPU hardware, detected VRAM, and GPU tier execution profiles. |
| `raylabel fetch-sample` | Download sample drone dataset or generate deterministic synthetic drone survey. |
| `raylabel reconstruct` | Run incremental COLMAP SfM and Open3D Poisson surface meshing. |
| `raylabel georef` | Align reconstruction to real-world UTM coordinates using EXIF GPS fixes. |
| `raylabel ortho` | Raycast vertical rays to build DSM and synthesize a Cloud-Optimized True Orthophoto. |
| `raylabel annotate` | Launch interactive Labelme GUI with real-time 3D raycast propagation. |
| `raylabel propagate` | Headless batch 3D raycast propagation across camera views (supports `--ortho`). |
| `raylabel slice` | Multi-scale SAHI grid tiling on raw UAV frames with Shapely polygon clipping. |
| `raylabel download-weights` | Download official Meta DINOv3 model checkpoints from Hugging Face into local directory. |
| `raylabel train-ssl` | Self-supervised learning and DINOv3 knowledge distillation across GPU tiers. |
| `raylabel train-model` | Supervised segmentation model training on sliced raw UAV tile pyramids. |
| `raylabel prelabel` | Pre-label unlabeled raw UAV images with sliding-window inference & 3D consensus. |
| `raylabel audit-labels` | Flag & correct False Positive (FP) and False Negative (FN) annotations across raw images. |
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
