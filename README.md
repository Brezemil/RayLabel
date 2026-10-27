# RayLabel: Multi-View Drone Photogrammetry, 3D Annotation Propagation & DINOv3 SSL

[![CI](https://github.com/Brezemil/RayLabel/actions/workflows/ci.yml/badge.svg)](https://github.com/Brezemil/RayLabel)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Type Checked: Pyright Strict](https://img.shields.io/badge/pyright-strict-green.svg)](https://github.com/microsoft/pyright)

**RayLabel** is an end-to-end aerial survey photogrammetry and deep learning annotation engine. It bridges high-resolution multi-view drone imagery, incremental Structure-from-Motion (COLMAP), 3D surface meshes (Open3D), live raycast polygon propagation with occlusion culling, georeferenced orthophoto synthesis (GDAL), multi-scale offline tile slicing (SAHI), and DINOv3-first Self-Supervised Learning (SSL) distillation tailored across hardware VRAM tiers.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph Capture["1. Aerial Survey & Georeferencing"]
        D[Drone Flights] --> EXIF[EXIF GPS Tags]
        D --> Imgs[High-Res Aerial Images]
        EXIF --> UTM[WGS84 -> UTM Projection]
    end

    subgraph Photogrammetry["2. Structure-from-Motion & Surface Meshing"]
        Imgs --> COLMAP[COLMAP Incremental SfM]
        COLMAP --> Sparse[Sparse 3D Reconstruction]
        UTM & Sparse --> Umeyama[Umeyama Similarity Transform]
        Umeyama --> Georef[Georeferenced Model + georef.json]
        Georef --> Poisson[Open3D / Poisson Meshing]
        Poisson --> Mesh[Surface Mesh: mesh.ply]
        Mesh & Georef --> Ortho[True Orthophoto COG + DSM]
    end

    subgraph Annotation["3. Raycast 3D Annotation Propagation"]
        Labelme[Labelme GUI Canvas] --> UserPoly[User Polygon: View 0]
        UserPoly & Mesh --> Raycast[Surface Raycaster & Edge Densifier]
        Raycast --> LOS[Reverse Line-of-Sight Occlusion Culling]
        LOS --> TargetViews[Propagate to Views 1..N]
        TargetViews --> Sidecars[Atomic Labelme JSON Sidecars]
    end

    subgraph Slicing["4. Offline Multi-Scale Slicing"]
        Imgs & Ortho & Sidecars --> SAHI[SAHI Multi-Scale Grid Slicer]
        SAHI --> ShapelyClip[Shapely Polygon Clipping]
        ShapelyClip --> TilePyramid[Tile Pyramids: 512px, 1024px]
        TilePyramid --> COCO[Standardized COCO Dataset]
    end

    subgraph SSL["5. Hardware-Tiered DINOv3 SSL & Distillation"]
        TilePyramid --> VRAM[GPU Tier Profiler: <2GB .. 16GB+]
        VRAM --> Distill[DINOv3 Teacher -> Student Distillation / Continued SSL]
        Distill --> Embeddings[L2-Normalized Embedding Bank]
        Embeddings --> Search[Cosine Nearest-Neighbor Tile Search]
    end
```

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

## Installation

RayLabel uses [Pixi](https://pixi.sh) to provide a hermetic, reproducible environment across Windows (`win-64`) and Linux (`linux-64`) with CUDA-accelerated builds of COLMAP, Open3D, GDAL, and PyTorch.

```bash
git clone https://github.com/Brezemil/RayLabel.git
cd RayLabel

# Install all dependencies and activate environment
pixi install
```

---

## Quickstart & CLI Reference

Both `raylabel <command>` and `python -m raylabel <command>` are supported.

### 1. Hardware Inspection
```bash
pixi run gpu-info
```

### 2. Fetch Sample Survey Dataset
Generate a deterministic synthetic aerial survey dataset with 8 camera views, 3D building mesh, EXIF GPS coordinates, and ground truth roof polygon annotation:
```bash
pixi run raylabel fetch-sample --output-dir data/sample --num-images 8 --image-size 512 --synthetic
```

### 3. Georeference Reconstruction to UTM
Align COLMAP camera centers to real-world UTM coordinates using EXIF GPS fixes:
```bash
pixi run raylabel georef --sparse-dir data/sample/sparse/0 --images-dir data/sample/images --output-dir data/sample/sparse_utm
```

### 4. Generate True Orthophoto & DSM
Raycast vertical rays onto the mesh, sample unoccluded nadir camera views, and generate a Cloud-Optimized GeoTIFF:
```bash
pixi run raylabel ortho --workspace data/sample --output data/sample/ortho.tif --resolution 0.05
```

### 5. Propagate Annotations
Raycast building roof annotations from the first view across all overlapping drone views with reverse line-of-sight occlusion testing:
```bash
pixi run raylabel propagate --images-dir data/sample/images --mesh data/sample/mesh.ply --colmap-dir data/sample/sparse/0
```

### 6. Interactive Labelme Annotation GUI
Launch the RayLabel-enhanced Labelme editor. Drawing or moving any polygon automatically raycasts and propagates it across all views:
```bash
pixi run raylabel annotate --images-dir data/sample/images --mesh data/sample/mesh.ply --colmap-dir data/sample/sparse/0
```

### 7. Multi-Scale Offline Slicing
Slice drone frames into overlapping 512×512 and 1024×1024 tile pyramids with Shapely polygon clipping:
```bash
pixi run raylabel slice --images-dir data/sample/images --annotations-dir data/sample/annotations --output-dir data/slices --slice-sizes 512 --slice-sizes 1024 --overlap 0.2
```

### 8. Self-Supervised Learning & Distillation
Run self-supervised representation learning or distillation:
```bash
pixi run raylabel train-ssl --data-dir data/slices/512 --output-dir checkpoints/ssl --epochs 10
```

### 9. Nearest-Neighbor Semantic Tile Search
Query precomputed embedding bank for visually and semantically similar tiles:
```bash
pixi run raylabel similar --embeddings checkpoints/ssl/embeddings.pt --query data/slices/512/images/tile_000.png --top-k 5
```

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
