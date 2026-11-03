# PR: `refactor: simplify codebase, fix split/sidecar/DINOv3 bugs, and add comprehensive documentation`

## 1. Summary of Functional Changes

### Bug Fixes & `AGENTS.md` Compliance
1. **Split Manifest Key Resolution in `export-map` & `eval-3d` ([`consensus_eval.py`](../../raylabel/training/consensus_eval.py))**:
   - Fixed [`export_prediction_map`](../../raylabel/training/consensus_eval.py) and [`evaluate_3d_consensus`](../../raylabel/training/consensus_eval.py) to load `spatial_split.json` via [`load_spatial_split`](../../raylabel/training/spatial_split.py) and `manifest.images_for_split(split)` (which reads `"train_images"`, `"val_images"`, `"test_images"`) rather than raw `split_dict.get(config.split, [])`, which previously returned an empty view list when filtering by split.
2. **Cross-Split Shape Exclusion in Batch Propagation ([`raycaster.py`](../../raylabel/annotation/raycaster.py))**:
   - Updated [`propagate_dataset`](../../raylabel/annotation/raycaster.py) to check `manifest.excluded_shape_indices` when `split_file` is active so manual annotations flagged as cross-split or buffer-zone 3D objects are never propagated across views.
   - Replaced bare `except Exception: pass` around orthophoto propagation with explicit `logger.warning(...)` diagnostics.
3. **Live GUI Bounding-Box Propagation ([`labelme_gui.py`](../../raylabel/_typed/labelme_gui.py))**:
   - Updated [`extract_polygon_shape`](../../raylabel/_typed/labelme_gui.py) to accept both `"polygon"` ($\ge 3$ vertices) and `"rectangle"` ($\ge 2$ vertices) shapes so live canvas propagation works under `--task-type bbox`.
4. **Full DINOv3 Variant Support in Supervised Training & Active Learning ([`active_learning.py`](../../raylabel/training/active_learning.py))**:
   - Updated [`load_seg_model`](../../raylabel/training/active_learning.py) and [`train_supervised_model`](../../raylabel/training/active_learning.py) to resolve backbones via [`is_dinov3_variant`](../../raylabel/_typed/ssl_backends.py) and [`resolve_dinov3_variant`](../../raylabel/_typed/ssl_backends.py), supporting all four official DINOv3 variants (`vitl16-sat493m`, `vitl16-lvd1689m`, `convnext-tiny`, `vits16`) plus `vitb16`.
5. **Unified Raw-UAV Perspective Imagery Guard ([`active_learning.py`](../../raylabel/training/active_learning.py) & [`slicer.py`](../../raylabel/slicing/slicer.py))**:
   - Unified [`is_raw_uav_path`](../../raylabel/training/active_learning.py) to delegate to the token-boundary-aware [`is_derived_geo_raster`](../../raylabel/slicing/slicer.py), rejecting `"orthomosaic"` and `"dtm"` rasters while avoiding false-positive rejections on valid filenames containing `"dem"` or `"ortho"` substrings (e.g., `demonstration_01.jpg`).
6. **CLI `similar --backbone` Forwarding & Strict `_typed` Isolation ([`trainer.py`](../../raylabel/training/trainer.py) & [`exif.py`](../../raylabel/_typed/exif.py))**:
   - Added `backbone_override` to [`query_similar`](../../raylabel/training/trainer.py) and forwarded `--backbone` from `raylabel similar`.
   - Moved `save_jpeg_with_gps` from [`sample_data.py`](../../raylabel/photogrammetry/sample_data.py) into [`raylabel/_typed/exif.py`](../../raylabel/_typed/exif.py), ensuring zero `# type: ignore` comments exist outside `raylabel/_typed/`.

### Codebase Simplification & Modularization
1. **Modular `raylabel/cli/` Package**:
   - Split the monolithic 1,981-line `raylabel/cli.py` into focused domain modules under `raylabel/cli/`:
     - [`_common.py`](../../raylabel/cli/_common.py): Shared Typer application and Rich console.
     - [`photogrammetry.py`](../../raylabel/cli/photogrammetry.py): `gpu-info`, `fetch-sample`, `reconstruct`, `georef`, `ortho`.
     - [`annotation.py`](../../raylabel/cli/annotation.py): `annotate`, `propagate`, `slice`.
     - [`training.py`](../../raylabel/cli/training.py): `train-ssl`, `embed`, `similar`, `train-model`, `prelabel`, `audit-labels`, `download-weights`.
     - [`evaluation.py`](../../raylabel/cli/evaluation.py): `spatial-split`, `eval-3d`, `export-map`.
     - [`__init__.py`](../../raylabel/cli/__init__.py) & [`__main__.py`](../../raylabel/cli/__main__.py): Full backward-compatible re-exports and `python -m raylabel.cli` entry point.
2. **Centralized Sidecar & View Resolution ([`sidecar.py`](../../raylabel/annotation/sidecar.py))**:
   - Consolidated `resolve_view_key`, `resolve_sidecar_path`, `discover_sidecar_paths`, and `sync_save_sidecar` in `raylabel/annotation/sidecar.py` and removed duplicated sidecar lookup logic from `raycaster.py`, `app.py`, and `slicer.py`.
3. **Deduplicated Camera Math & SSL Training Helpers ([`camera.py`](../../raylabel/camera.py) & [`trainer.py`](../../raylabel/training/trainer.py))**:
   - Shared `_compute_pixel_rays`, `_project_points`, and `_is_in_image` across `Pose`, `CameraSpec`, and `View` in `raylabel/camera.py`.
   - Extracted `_create_ssl_dataloader` and `_save_and_embed_backbone` across `_train_distill`, `_train_simclr`, and `_train_dino` in `raylabel/training/trainer.py`.
4. **Comprehensive In-Code Documentation**:
   - Added Google-style docstrings with standalone `$$...$$` MathJax blocks across all modules in `raylabel/`.

---

## 2. Proof of Passing Validation Checks

- **Ruff Linter & Formatter (`pixi run lint-check`)**:
  ```text
  All checks passed!
  59 files already formatted
  ```
- **Pyright Strict Typecheck (`pixi run typecheck`)**:
  ```text
  0 errors, 0 warnings, 0 informations
  ```
- **Pytest Suite (`pixi run test`)**:
  ```text
  124 passed in 190.4s
  ```

---

## 3. Mathematical Description of Geometric Transformations Documented

### World-to-Camera Projection & Unprojection ([`raylabel/camera.py`](../../raylabel/camera.py))

Given a world point $\mathbf{P}_w \in \mathbb{R}^3$ and camera extrinsics $(\mathbf{R}, \mathbf{t}) \in \mathrm{SE}(3)$, its camera-frame coordinates are:

$$
\mathbf{P}_c = \mathbf{R} \mathbf{P}_w + \mathbf{t} = \begin{bmatrix} X_c \\ Y_c \\ Z_c \end{bmatrix}
$$

With optical center in world coordinates:

$$
\mathbf{C}_w = -\mathbf{R}^\top \mathbf{t}
$$

For points with positive depth ($Z_c > 0$), normalized undistorted image plane coordinates $(x_n, y_n) = (X_c / Z_c, Y_c / Z_c)$ are mapped through the `pycolmap` distortion model (`img_from_cam`) to continuous pixel coordinates $(u, v)$ where pixel centers lie at $(0.5, 0.5)$. Conversely, unprojecting a pixel $(u, v)$ via `cam_from_img` yields $(x_n, y_n)$, which defines the unit world-space ray direction:

$$
\mathbf{d}_w = \frac{\mathbf{R}^\top \begin{bmatrix} x_n & y_n & 1 \end{bmatrix}^\top}{\left\| \begin{bmatrix} x_n & y_n & 1 \end{bmatrix}^\top \right\|_2}
$$

### Multi-View Raycast Line-of-Sight Visibility ([`raylabel/annotation/raycaster.py`](../../raylabel/annotation/raycaster.py))

When projecting a 3D mesh surface hit point $\mathbf{P}_w$ into a target view with optical center $\mathbf{C}_{\text{tgt}}$, occlusion culling casts a ray from $\mathbf{C}_{\text{tgt}}$ along:

$$
\mathbf{d}_{\text{los}} = \frac{\mathbf{P}_w - \mathbf{C}_{\text{tgt}}}{\left\| \mathbf{P}_w - \mathbf{C}_{\text{tgt}} \right\|_2}
$$

The sample is unoccluded if and only if the first mesh intersection distance $t_{\text{hit}}$ satisfies:

$$
t_{\text{hit}} \ge \left\| \mathbf{P}_w - \mathbf{C}_{\text{tgt}} \right\|_2 - \varepsilon
$$

where $\varepsilon = \max\left(10^{-3}, 2.5 \times 10^{-3} \cdot D_{\text{mesh}}\right)$ scales with the mesh bounding-box diagonal $D_{\text{mesh}}$.
