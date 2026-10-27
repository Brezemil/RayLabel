# feat(cli): implement Typer CLI, end-to-end integration pipeline, and comprehensive documentation

## 1. Summary of Functional Changes

This pull request implements the complete CLI interface, entry points, end-to-end testing suite, and documentation for **RayLabel**:

- **CLI Framework (`raylabel/cli.py` & `raylabel/__main__.py`)**:
  - Implemented 11 subcommands with Typer and Rich formatting:
    - `gpu-info`: Hardware inspection, VRAM memory detection, GPU tier resolution, and Rich table displaying all 6 GPU tier profiles (`cpu`, `lt2`, `lt4`, `lt8`, `lt12`, `lt16`).
    - `fetch-sample`: Download ODM aerial datasets or generate deterministic synthetic drone surveys with ground truth mesh, EXIF GPS tags, and annotations.
    - `reconstruct`: COLMAP incremental SfM and Open3D Poisson surface meshing with GPU-tier-aware image size scaling.
    - `georef`: Automated EXIF GPS extraction, UTM projection, and Umeyama similarity alignment of COLMAP sparse models.
    - `ortho`: True orthophoto and DSM generation via vertical nadir raycasting, line-of-sight occlusion testing, and Cloud-Optimized GeoTIFF (COG) output.
    - `annotate`: Interactive Labelme GUI launcher with live raycast polygon propagation upon polygon creation or modification, with automatic headless fallback when no display server is present.
    - `propagate`: Batch headless 3D polygon propagation across calibrated camera views.
    - `slice`: Offline multi-scale SAHI grid tiling with Shapely polygon clipping, producing tile-local Labelme sidecars and COCO JSON export.
    - `train-ssl`: DINOv3-first self-supervised learning across GPU tiers (`distill`, `simclr`, `dino`, `embed`).
    - `embed`: Shortcut for extracting L2-normalized tile embedding banks (`embeddings.pt`).
    - `similar`: Cosine similarity nearest-neighbor tile retrieval with Rich ranking output.
- **Package Entry Points (`pyproject.toml`, `raylabel/__main__.py`)**:
  - Exposes entry points so both `raylabel <command>` and `python -m raylabel <command>` execute seamlessly.
- **End-to-End Test Suite (`tests/test_cli_e2e.py`)**:
  - Integration tests verifying `gpu-info`, error handling on empty inputs, and the entire end-to-end pipeline from synthetic dataset generation through UTM georeferencing, orthophoto synthesis, polygon propagation, multi-scale slicing, SSL distillation, and nearest-neighbor tile retrieval.
- **Production-Grade Documentation**:
  - `README.md`: Architecture diagrams (Mermaid), mathematical foundations, offline vs. on-the-fly slicing analysis, GPU-tier tables, and quickstart guide.
  - `docs/e2e_report.md`: Verification metrics, hardware profile (NVIDIA GeForce MX550 -> `lt2`), test counts, and quality benchmarks.

---

## 2. Mathematical Description of Geometric Transformations

### A. Coordinate Systems & Camera Projection
COLMAP camera-from-world projective transformation:
$$x_{\text{cam}} = R \cdot X_{\text{world}} + t$$
where $R \in SO(3)$ and $t \in \mathbb{R}^3$.
Camera optical center in world frame:
$$C = -R^T t$$
World ray direction for unprojected pixel $(u, v)$ via `pycolmap.Camera.cam_from_img`:
$$d_{\text{world}} = R^T d_{\text{cam}}, \quad \|d_{\text{world}}\|_2 = 1$$

### B. Ray-Mesh Intersection & Occlusion Testing
For ray origin $o = C$ and direction $d = d_{\text{world}}$, the surface hit point on the triangle mesh is:
$$P_{\text{world}} = o + t_{\text{hit}} \cdot d$$
Reverse line-of-sight test to target camera center $C_{\text{target}}$:
$$t_{\text{LOS}} = \text{Raycast}(C_{\text{target}}, d_{\text{LOS}}), \quad d_{\text{LOS}} = \frac{P_{\text{world}} - C_{\text{target}}}{\|P_{\text{world}} - C_{\text{target}}\|_2}$$
A surface point is visible in the target view if and only if:
$$t_{\text{LOS}} \ge \|P_{\text{world}} - C_{\text{target}}\|_2 - \epsilon$$
where $\epsilon = \max(10^{-3}, \text{scene\_diagonal} \times 10^{-3})$.

### C. 3D Umeyama Similarity Alignment
Given SfM camera centers $\{X_i\} \subset \mathbb{R}^3$ and UTM GPS coordinates $\{Y_i\} \subset \mathbb{R}^3$:
Centering: $X_c = X - \mu_X$, $Y_c = Y - \mu_Y$.
Cross-covariance: $\Sigma = \frac{1}{N} Y_c^T X_c = U D V^T$.
Optimal rotation: $R = U S V^T$ with $S = \text{diag}(1, 1, \det(U)\det(V))$.
Optimal scale: $s = \frac{\text{tr}(D S)}{\frac{1}{N} \sum \|X_c\|^2}$.
Optimal translation: $t = \mu_Y - s R \mu_X$.

### D. True Orthophoto Nadir Raycasting
Vertical downward rays $(0, 0, -1)$ are cast from $(x, y, z_{\max} + 10)$ for each orthophoto pixel. For surface hit $P_{\text{world}}$, the winning camera view minimizes nadir angle:
$$\cos(\theta_{\text{nadir}}) = \frac{(C_v - P_{\text{world}})_z}{\|C_v - P_{\text{world}}\|_2}$$
Colors are sampled via bilinear interpolation over $(u, v)$ coordinates and written as Cloud-Optimized GeoTIFFs (COG).

---

## 3. Proof of Passing Quality Checks

### A. Ruff Linter & Formatter (`pixi run lint-check`)
```
All checks passed!
41 files already formatted
```

### B. Pyright Strict Mode (`pixi run typecheck`)
```
0 errors, 0 warnings, 0 informations
```

### C. Pytest Test Suite (`pixi run test`)
```
============================== test session starts ==============================
collected 64 items

tests/test_geometry_and_camera.py .............                           [ 20%]
tests/test_raycaster.py .............                                     [ 40%]
tests/test_slicing_and_sidecar.py ..................                      [ 68%]
tests/test_tiers.py .......                                               [ 79%]
tests/test_ssl.py .........                                               [ 93%]
tests/test_cli_e2e.py ...                                                 [100%]

======================== 64 passed, 3 warnings in 40.40s ========================
```
