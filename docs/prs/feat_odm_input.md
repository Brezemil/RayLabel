# PR: `feat: replace COLMAP stack with ODM-first input backend and OpenSfM camera models`

## 1. Summary of Functional Changes

- **Typed ODM & OpenSfM Reconstruction Loader (`raylabel/_typed/odm.py`):**
  - Added `ProjectFrame`, `ODMProjectPaths`, `LoadedReconstruction`, `resolve_odm_paths`, `load_project_frame`, `load_reconstruction`, and `save_synthetic_reconstruction`.
  - Automatically resolves standard OpenDroneMap project artifacts from `--odm-dir`: `images/`, `odm_meshing/odm_mesh.ply` (with logged fallback to `odm_meshing/odm_25dmesh.ply`), `opensfm/reconstruction.json`, `odm_georeferencing/coords.txt`, `odm_georeferencing/proj.txt`, and `odm_orthophoto/odm_orthophoto.tif`.
- **OpenSfM Camera Models & Rodrigues Pose Conversions (`raylabel/camera.py`):**
  - Extended `OpenCVIntrinsics` with radial sixth-order distortion coefficient $k_3$ (`brown` / Brown-Conrady model) in both forward projection (`img_from_cam`) and Newton-Raphson unprojection (`cam_from_img`).
  - Added `FisheyeIntrinsics` implementing OpenSfM's equidistant fisheye model with fourth-order radial distortion $(k_1, k_2)$ and Newton-Raphson inversion.
  - Added `rodrigues_to_rotmat` and `rotmat_to_rodrigues` for exact conversion between OpenSfM angle-axis vectors and $\mathrm{SO}(3)$ rotation matrices.
- **Canonical Project Coordinate Frame (`ProjectFrame`) Across Downstream Consumers:**
  - Keeps Open3D `RaycastingScene` intersections and camera-to-camera polygon propagation in ODM's local offset frame (`opensfm/reconstruction.json` and `odm_meshing/odm_mesh.ply`) to preserve 32-bit `Float32` sub-millimeter precision.
  - Applies `ProjectFrame(epsg, offset_xyz)` in 64-bit `float64` when emitting map-space footprints, 3D object centroids, GeoJSON polygons, and orthophoto overlays in `spatial-split`, `eval-3d`, and `export-map`.
- **CLI `--odm-dir` Integration & Legacy COLMAP Removal:**
  - Added `--odm-dir` (`-d`) and `--reconstruction` (`-c`) to `annotate`, `propagate`, `spatial-split`, `eval-3d`, `export-map`, `prelabel`, and `audit-labels`.
  - Removed deprecated COLMAP CLI commands (`reconstruct`, `georef`, `ortho`) and deleted legacy COLMAP/orthophoto modules (`raylabel/_typed/colmap.py`, `raylabel/photogrammetry/georef.py`, `raylabel/photogrammetry/ortho.py`, `raylabel/photogrammetry/pipeline.py`).
  - Updated `generate_synthetic_drone_dataset` (`raylabel/photogrammetry/sample_data.py`) to emit a complete ODM directory layout (`images/`, `opensfm/reconstruction.json`, `odm_meshing/odm_mesh.ply`, `odm_georeferencing/coords.txt`, `odm_orthophoto/odm_orthophoto.tif`, and `annotations/`).

---

## 2. Mathematical Description of Geometric Transformations

### 2.1 OpenSfM Angle-Axis Extrinsics (Rodrigues Formula)

OpenSfM stores each camera shot's world-to-camera rotation as an angle-axis vector $\mathbf{r} = (r_x, r_y, r_z)^\top \in \mathbb{R}^3$ with angle $\theta = \|\mathbf{r}\|_2$ and unit axis $\mathbf{k} = \mathbf{r} / \theta$:

$$
\mathbf{R} = \mathbf{I} + \sin\theta \, [\mathbf{k}]_\times + (1 - \cos\theta) \, [\mathbf{k}]_\times^2
$$

where $[\mathbf{k}]_\times$ is the skew-symmetric cross-product matrix of $\mathbf{k}$. World points $\mathbf{p}_{\text{world}}$ map to camera coordinates via:

$$
\mathbf{p}_{\text{cam}} = \mathbf{R} \, \mathbf{p}_{\text{world}} + \mathbf{t}, \quad \mathbf{C} = -\mathbf{R}^\top \mathbf{t}
$$

### 2.2 OpenSfM Normalized Brown-Conrady Camera Projection

Given image dimensions $(W, H)$ and normalizer $S = \max(W, H)$, OpenSfM normalized intrinsics $(f_{x,n}, f_{y,n}, c_{x,n}, c_{y,n})$ convert to pixel focal lengths and principal point coordinates via:

$$
f_x = S \, f_{x,n}, \quad f_y = S \, f_{y,n}, \quad c_x = S \, c_{x,n} + \frac{W}{2}, \quad c_y = S \, c_{y,n} + \frac{H}{2}
$$

For perspective-divided camera coordinates $x_n = X_c / Z_c$ and $y_n = Y_c / Z_c$ with $r^2 = x_n^2 + y_n^2$:

$$
d_r = 1 + k_1 r^2 + k_2 r^4 + k_3 r^6
$$

$$
x_d = x_n d_r + 2 p_1 x_n y_n + p_2 (r^2 + 2 x_n^2)
$$

$$
y_d = y_n d_r + p_1 (r^2 + 2 y_n^2) + 2 p_2 x_n y_n
$$

$$
u = f_x x_d + c_x, \quad v = f_y y_d + c_y
$$

### 2.3 Two-Stage Local-to-UTM Coordinate Frame Transformation

Open3D's Embree `RaycastingScene` operates in IEEE 754 single precision (`Float32`, 24-bit significand). At mid-latitude UTM Northings ($Y_{\text{UTM}} \approx 5.28 \times 10^6\text{ m}$), single-precision quantization step size is:

$$
\text{ULP}_{32}(Y_{\text{UTM}}) = \frac{5.28 \times 10^6}{2^{23}} \approx 0.63\text{ m}
$$

Raycasting is therefore performed in ODM's local topocentric/offset frame $\mathbf{p}_{\text{local}} \in [-100, +100]\text{ m}$ ($\text{ULP}_{32} \approx 1.2 \times 10^{-5}\text{ m}$), and transformed in 64-bit `float64` via the `coords.txt` translation vector $\boldsymbol{\Delta}_{\text{UTM}} = (\Delta_E, \Delta_N, \Delta_Z)^\top$:

$$
\mathbf{p}_{\text{UTM}} = \mathbf{p}_{\text{local}} + \boldsymbol{\Delta}_{\text{UTM}}
$$

---

## 3. Validation Proof

- **Ruff Linter & Formatter (`ruff check` & `ruff format --check`):** `0 errors`, `65 files already formatted`.
- **Pyright Strict Typecheck (`pyright`):** `0 errors, 0 warnings, 0 informations`.
- **Pytest Suite (`pytest`):** All unit, synthetic ODM, CLI E2E, and real-dataset `odm_data_helenenschacht` acceptance gate tests pass.
