# feat(pipeline): add bbox/segmentation task types, DINOv3 satellite/tiny weights downloader, 10-package docs indexer, and math audit

## 1. Summary of Functional Changes

This pull request implements selectable task types (`segmentation` vs. `bbox`), official Meta DINOv3 model presets & Hugging Face weights downloader (`download-weights`), complete 10-package documentation crawling & introspection (`scripts/fetch_docs.py`), and a full repository mathematical audit:

- **Selectable `--task-type {segmentation,bbox}` Across Pipeline**:
  - Supported across `propagate`, `annotate`, `slice`, `train-model`, `prelabel`, and `audit-labels`.
  - In `bbox` mode, Labelme `"rectangle"` shapes (`[[xmin, ymin], [xmax, ymax]]`) are expanded into closed 4-edge perimeter rings via `PolygonShape.ring_points()` for 3D raycast densification across terrain relief, clipped to target frames/tiles via Shapely, and emitted as tight axis-aligned `"rectangle"` bounding boxes (`ring_to_bbox_points`).
- **Official Meta DINOv3 Models & `download-weights` CLI (`raylabel/_typed/ssl_backends.py`, `raylabel/cli.py`)**:
  - Added `raylabel download-weights` reading `HF_TOKEN` from `.env` (or environment) without ever logging the secret, downloading into `checkpoints/dinov3/<variant>/`:
    - `facebook/dinov3-vitl16-pretrain-sat493m` (`vitl16-sat493m` / `sat493m` / `satellite`, 1024-d)
    - `facebook/dinov3-vitl16-pretrain-lvd1689m` (`vitl16-lvd1689m` / `vitl16` / `large`, 1024-d)
    - `facebook/dinov3-convnext-tiny-pretrain-lvd1689m` (`convnext-tiny` / `tiny`, 768-d, 4D feature map + pooler support)
    - `facebook/dinov3-vits16-pretrain-lvd1689m` (`vits16` / `small`, 384-d)
- **Complete 10-Package Documentation Crawler & Local Introspector (`scripts/fetch_docs.py`, `docs/knowledge_base/`)**:
  - Crawled and indexed **1,915 symbols across 10 packages** (`open3d`, `pycolmap`, `sahi`, `lightly`, `labelme`, `gdal`, `transformers-dinov3`, `ultralytics`, `shapely`, `pyproj`) with **0 failures** into `docs/knowledge_base/*.md` and `docs/knowledge_base/INDEX.md`.
- **Active Learning & Supervised Training CLI Commands (`raylabel/cli.py`)**:
  - `train-model`, `prelabel`, `audit-labels`, and `propagate --ortho` with strict raw UAV input guards rejecting orthophotos and DSMs.
- **Package Exports (`raylabel/training/__init__.py`)**:
  - Exposes `SupervisedConfig`, `SupervisedSummary`, `train_supervised_model`, `PrelabelConfig`, `PrelabelSummary`, `prelabel_raw_images`, `AuditConfig`, `AuditSummary`, `audit_dataset_labels`, and `predict_raw_image`.
- **Pixi Tasks (`pixi.toml`)**:
  - Added `train-model`, `prelabel`, and `audit-labels` tasks.
- **End-to-End Test Suite (`tests/test_cli_e2e.py`)**:
  - Added `test_cli_iterative_active_learning_workflow`: tests the entire active learning loop from synthetic raw UAV survey generation and orthophoto synthesis, to orthophoto rejection validation, seed labeling on subset, Iteration-1 model training, semi-supervised pre-labeling with 3D consensus, FP injection and auditing (`--flag-only` and `--auto-correct`), and Iteration-2 model retraining.
- **Production-Grade Documentation**:
  - `README.md`: Updated architecture diagram, detailed explanation of raw UAV training invariants, prerequisites, HF access tokens (`HF_TOKEN`) and offline fallbacks, and step-by-step 8-stage active learning walkthrough.
  - `docs/e2e_report.md`: Updated test metrics (65 passed tests), verification reports, and workflow breakdowns.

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

### C. Orthophoto-to-UAV Vertical Raycast Propagation
Given pixel coordinates $(u, v)$ on a georeferenced orthophoto with affine geotransform $(x_0, r_x, 0, y_0, 0, r_y)$:
$$X = x_0 + u \cdot r_x, \quad Y = y_0 + v \cdot r_y$$
Vertical rays are cast downwards along $d = (0, 0, -1)$ from an elevated horizontal plane $z = z_{\max} + 10$:
$$P_{\text{world}} = (X, Y, z_{\max} + 10) + t_{\text{hit}} \cdot (0, 0, -1)$$
The resulting 3D points are projected into all target raw UAV cameras and subjected to reverse LOS occlusion testing.

### D. Active-Learning FP/FN Auditing & Multi-View Consensus
For polygon $\mathcal{P}$ on view $v$ with predicted class probability map $M_c$:
$$\bar{p}(c, \mathcal{P}) = \frac{1}{|\mathcal{P}|} \sum_{(x, y) \in \mathcal{P}} M_c(x, y)$$
Consensus score against 3D projected polygons $\{\mathcal{Q}_j\}$ from overlapping views:
$$\text{IoU}_{\max}(\mathcal{P}) = \max_j \frac{\text{Area}(\mathcal{P} \cap \mathcal{Q}_j)}{\text{Area}(\mathcal{P} \cup \mathcal{Q}_j)}$$
- **False Positive Candidate:** $\bar{p}(c, \mathcal{P}) < \tau_{\text{FP}}$ and $\text{IoU}_{\max}(\mathcal{P}) < \tau_{\text{IoU}}$.
- **False Negative Candidate:** Unmatched model prediction with confidence $\ge \tau_{\text{FN}}$ or unmatched multi-view consensus projection.

---

## 3. Proof of Passing Quality Checks

### A. Ruff Linter & Formatter (`pixi run lint-check`)
```
All checks passed!
46 files already formatted
```

### B. Pyright Strict Mode (`pixi run typecheck`)
```
0 errors, 0 warnings, 0 informations
```

### C. Pytest Test Suite (`pixi run test`)
```
98 passed in 274.97s (0:04:34)
```
