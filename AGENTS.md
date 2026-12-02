# RayLabel — Agent Development & Execution Rules

## 1. Git Branching & Commit Conventions
- Never commit directly to `main`. Always branch off `main` (or stack on the preceding feature branch) using `feat/<feature-name>` or `fix/<bug-name>`.
- Write atomic, semantic commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`.
- Automatically push active feature branches to the remote repository upon completing each logical component:
  `git push -u origin feat/<feature-name>`

## 2. Architecture Decisions (Interview Locked)
- **Platforms & Environment:** `win-64` and `linux-64` via `pixi.toml` using `conda-forge` (Python 3.12, Open3D, GDAL, PyTorch CUDA). PyPI only for `labelme`, `sahi`, `lightly`, and editable `raylabel`.
- **Package & CLI Name:** `raylabel` (`python -m raylabel.cli` and `raylabel` entry point). The CLI is structured as a modular package `raylabel/cli/` (`_common.py`, `photogrammetry.py`, `annotation.py`, `training.py`, `evaluation.py`, `__init__.py`, `__main__.py`), keeping CLI command handlers thin and delegating domain logic to `raylabel/photogrammetry/`, `raylabel/annotation/`, `raylabel/slicing/`, and `raylabel/training/`.
- **ODM-First Input Contract (`raylabel/_typed/odm.py`):** RayLabel accepts finished OpenDroneMap (ODM) project directories via `--odm-dir` (or explicit `--images-dir`, `--mesh`, `--reconstruction`, `--ortho` paths). Always use `resolve_odm_paths`, `load_reconstruction`, and `ProjectFrame` from `raylabel._typed.odm` to resolve `images/`, `odm_meshing/odm_mesh.ply`, `opensfm/reconstruction.json`, `odm_georeferencing/coords.txt`, and `odm_orthophoto/odm_orthophoto.tif`. Keep Open3D raycasting and camera-to-camera propagation in ODM's local offset frame (preserving `Float32` sub-millimeter precision) and apply `ProjectFrame(epsg, offset_xyz)` in `float64` for map footprints, GeoJSON exports, and orthophoto overlays.
- **Centralized Sidecar & View Resolution (`raylabel/annotation/sidecar.py`):** Always use `resolve_view_key`, `resolve_sidecar_path`, `discover_sidecar_paths`, and `sync_save_sidecar` from `raylabel.annotation.sidecar` for Labelme JSON lookup, dual-directory (`images_dir` + `annotations_dir`) mtime arbitration, and atomic sidecar synchronization instead of re-implementing file matching per module.
- **Camera & Projection Math:** Always use typed OpenSfM / camera intrinsics (`PinholeIntrinsics`, `SimpleRadialIntrinsics`, `OpenCVIntrinsics` with $k_1, k_2, p_1, p_2, k_3$ Brown-Conrady distortion, and `FisheyeIntrinsics`) and Rodrigues angle-axis poses (`rodrigues_to_rotmat`, `rotmat_to_rodrigues`) from `raylabel.camera`.
- **Labelme Integration & Interactive Mini-Map (`raylabel/_typed/minimap_widget.py`, `raylabel/_typed/labelme_gui.py`):** Extend Labelme by subclassing `MainWindow` and connecting `Canvas` signals (`newShape`, `shapeMoved`, `selectionChanged`) without vendoring Labelme source. Provide an interactive Orthophoto Mini-Map dock widget (`dock_orthophoto_minimap`) registered in Labelme's `View` menu (`Orthophoto & Overlapping Views`) and preserved in `window._default_state` across `View -> Reset Layout`, featuring orthophoto rendering, 8-point raycast footprint projection in UTM, a 5-mode view filter dropdown (`All Views`, `Has Propagated Labels`, `Has Any Labels`, `Has No Labels`, `Overlap With Selected Feature`), layer cycling via mouse wheel with on-screen HUD badge, direct view switching on click, and pan/zoom navigation. In `Overlap With Selected Feature` mode, selecting a bounding box or polygon immediately unprojects boundary and centroid samples to 3D surface coordinates on the ODM local mesh, renders the feature's 3D ground footprint and a glowing target marker on the mini-map, tests line-of-sight visibility across all candidate views, and preserves the feature filter across image navigation while automatically re-selecting matching linked shapes (`link_id`). Provide an Image Selection List filter dropdown above `file_list` with 4 modes (`All Images`, `Unconfirmed Propagated / AI`, `Labelled`, `Unlabelled`), live item counts, filter-aware next/prev navigation skipping hidden rows, and active image visibility preservation upon label verification. Place RayLabel actions on a dedicated secondary toolbar row (`addToolBarBreak`) with compact shorthand buttons (`Auto-Prop`, `Auto-Accept`, `Propagate (P)`, `Accept (V)`, `Accept All (Shift+V)`, `Rectify (R)`), an oblique rectification mode dropdown (`combo_raylabel_rectify_mode`: `Rectify: Off`, `Rectify: Depth-Core`, `Rectify: Depth+Visual`), and a `Delete / Clear ▾` dropdown (`InstantPopup`) for `Delete Linked Propagated Shapes (Shift+Delete)`, `Clear Unedited Propagated Shapes (All Views)`, and `Clear All Propagated Shapes (All Views)` so all controls remain directly visible without an overflow (`...`) button. Candidate shapes (unaccepted propagated, AI prelabeled, and audit candidate shapes) are rendered with dashed outlines (`Qt.PenStyle.DashLine`) and verified into solid outlines with `V` (selected) or `Shift+V` (all on view), keeping `A` and `D` conflict-free for Previous/Next Image navigation. In-GUI propagation supports toggleable auto-propagation, `P` shortcut, on-demand single-shape oblique rectification (`R` shortcut), toggleable auto-accept on edit, smart `Delete` (which syncs the active sidecar, refreshes the mini-map, and when `Auto-Prop` is on, removes unconfirmed linked copies across overlapping views while preserving accepted/edited shapes), dataset-wide unconditional linked deletion (`Shift+Delete`) tracking `link_id`, clear all / clear unedited actions, and modification tracking (`flags.edited = True`, `flags.accepted = True`).
- **Polygon Propagation & Optional Oblique Rectification (`--rectify-mode {none,depth,depth+patch}`):** Densify polygon edges (default 10 px), raycast each sample onto the mesh, cull occluded samples via reverse line-of-sight rays (`t_hit >= ||P - o|| - eps`), clip to image bounds with Shapely, simplify (Douglas-Peucker 1 px), and skip views with `< 30%` visible area. Tag propagated shapes with `flags.propagated = True`, `source_image`, and shared `group_id`. Never overwrite manual shapes. Support optional oblique/sideways view rectification (`RectifyMode = Literal["none", "depth", "depth+patch"]`, default `"none"`): `depth` samples a $7 \times 7$ interior core grid to estimate the foreground 3D anchor and regularized tangent plane, clamping silhouette-overshoot perimeter rays that hit background terrain behind the object; `depth+patch` additionally performs scale-matched 2D ZNCC + Sobel gradient template alignment within a local search radius in the target image.
- **Offline Slicing:** Use `sahi.slicing.get_slice_bboxes` for the tile grid, windowed GDAL raster reads, and Shapely polygon clipping (`max(1% original area, 16 px^2)` threshold). Emit per-tile Labelme JSONs and a COCO JSON per slice size.
- **Strict Raw-UAV Training Invariant:** Model training (`train-model`, `train-ssl`), active learning (`prelabel`, `audit-labels`), evaluation (`eval-3d`), and slicing (`slice`) operate strictly and exclusively on raw UAV perspective camera imagery. Orthophotos and DSMs/DEMs are derived products and are prohibited as training inputs; any attempt to slice or train directly on derived rasters must immediately raise a `ValueError`.
- **Selectable Task Types (`--task-type {segmentation, bbox}`):** Pipeline fully supports both `segmentation` (multi-vertex polygon contours) and `bbox` (2-corner axis-aligned `rectangle` shapes `[[xmin, ymin], [xmax, ymax]]`). In `bbox` mode, boxes are densified around their 4-edge perimeter, raycast across terrain relief, clipped to target frame/tile bounds, and re-emitted as tight 2-corner bounding boxes.
- **Four Official DINOv3 Models & Hugging Face Auth:** Support 4 Meta DINOv3 foundation variants: `vitl16-sat493m` (satellite remote-sensing), `vitl16-lvd1689m` (large vision), `convnext-tiny` (lightweight conv), and `vits16` (compact distillation). Read `HF_TOKEN` from environment or `.env` without ever logging or leaking secret values, with graceful offline fallbacks to local backbones when the token is absent.
- **DINOv3-First SSL & GPU Tiers:** Auto-detect VRAM (`--gpu-tier` override) across `cpu`, `lt2` (<2 GB), `lt4` (<4 GB), `lt8` (<8 GB), `lt12` (<12 GB), `lt16` (<16 GB). Primary backbone is DINOv3 (`transformers` with `HF_TOKEN` from environment); `<2 GB` distills frozen DINOv3 ViT-S/16 into a YOLO-n student (or falls back to YOLO-n / torchvision backbone when `HF_TOKEN` is absent). Isolate `ultralytics` (AGPL-3.0) in the optional `yolo` Pixi feature.
- **Leakage-Free 3D Raycast Spatial Splitting (`spatial-split`):** Partition aerial surveys by raycasting viewports onto the 3D surface mesh, projecting ground centroids along the dominant horizontal principal axis (via 2D PCA or X-axis), raycasting annotations to 3D, clustering into unique 3D objects via Union-Find with `object_cluster_eps_m`, and enforcing a strict 3D safety buffer (default 2.0 m) between splits. Buffer-zone views are sorted into `buffer_excluded_images` (`split: "buffer"`). Zero 3D ground objects may leak across `train`, `val`, and `test`. Emits `spatial_split.json`, `spatial_split_map.png` (clean point dot map with Train `#10b981`, Val `#3b82f6`, Test `#a855f7` at 70% opacity, and excluded buffer `#94a3b8` at 25% opacity over orthophoto backdrops), and QGIS-ready `spatial_split_qgis.geojson`. Downstream slicing, propagation, and training skip buffer images and respect spatial splits.
- **3D DBSCAN Consensus Evaluation (`eval-3d`):** Evaluate 2D raw detections against 3D raycast multi-view consensus clusters across the F1-Confidence curve. Conduct full hyperparameter grid search over `eps` (e.g. 0.5–5.0 m), `conf` (sweep of 19 steps), and `iou` (0.25, 0.50, 0.75) for `min_samples` in `{1, 2, 3}`. Emit dedicated subfolders `eval_3d/minpts_{1,2,3}/` containing `f1_confidence_curve.png`, `precision_recall_curve.png`, `dbscan_grid_heatmap.png`, `spatial_clusters_3d.png`, `metrics_minpts_{m}.json`, and `grid_search_minpts_{m}.csv`, plus `eval_3d/summary/` with `minpts_1_2_3_comparison.png`, `eval_3d_summary.csv`, `eval_3d_report.json`, `map_predictions_vs_gt.png`, `map_predictions_only.png`, `predictions_vs_gt.geojson`, and `predictions_only.geojson`.
- **Standalone & Integrated Map Creation (`export-map`):** Export publication-grade PNG map overlays and standard QGIS GeoJSON layers directly from 3D multi-view consensus in both Ground Truth comparison mode (`predictions_vs_gt`) and predictions-only mode (`predictions_only`) for unlabeled production flights.
- **Environment Isolation Invariants:** Isolate Pixi environments from roaming user site-packages (`PYTHONNOUSERSITE=1` and `sys.path` filtering in `raylabel/__init__.py`).
- **Precomputed & Spatial-Grid-Indexed Consensus Eval:** Precompute 2D per-view candidate IoUs once and use 2D spatial grid hashing + bounding-box pruning for 3D footprint matching during `eval-3d` grid searches.
- **ODM Migration Reference:** See [`docs/odm_input_migration_plan.md`](docs/odm_input_migration_plan.md) for the accuracy register that motivated replacing the legacy COLMAP reconstruction/orthophoto stack with the ODM-first loader (`raylabel/_typed/odm.py`) and the empirical acceptance gate benchmarks on `odm_data_helenenschacht`.
- **Repository Audit & User QoL Roadmap Reference:** See [`docs/repo_audit_and_qol_suggestions.md`](docs/repo_audit_and_qol_suggestions.md) for the codebase bug/edge-case audit register (GUI layout/shortcut fixes, active learning flag contracts, dual-folder sidecar sync, datum parsing) and prioritized user Quality-of-Life (QoL) roadmap.
- **GitHub-Native MathJax Formatting Rules:** When writing mathematical expressions in markdown documentation, always use standalone `$$...$$` blocks surrounded by empty blank lines. Never put LaTeX math in Markdown headings or table cells. Never write multiple subscripted inline `$...$` expressions on the same line to avoid GitHub Markdown parser corruption (underscores causing unexpected italics).

## 3. Code Quality & Pre-Commit Validation
Before opening a pull request or marking a feature complete:
- Run `pixi run lint-check` (Ruff formatting and linting). Zero errors permitted.
- Run `pixi run typecheck` (Pyright strict mode). All photogrammetry and geometry math must be explicitly typed using `numpy.typing.NDArray[np.float64]` aliases.
- Untyped third-party libraries (`open3d`, `pycolmap`, `labelme`, `osgeo.gdal`, `sahi`, `lightly`, `ultralytics`) may only be imported inside `raylabel/_typed/` adapters. `# type: ignore` is permitted only inside `raylabel/_typed/`.
- Run `pixi run test` (`pytest`). All unit and synthetic geometry tests must pass.

## 4. Pull Request Requirements
- PR title must follow conventional commit naming.
- PR description must include:
  1. Summary of functional changes.
  2. Proof of passing type checks, linter runs, and pytest suite.
  3. Mathematical description of any geometric transformations introduced.
- If `gh` is not authenticated, write PR descriptions to `docs/prs/` and prompt the user to run `gh auth login` if needed.

---

## 5. Raycasting Fallacies Audit & Invariants

Audit of the multi-view 3D raycasting, camera projection, occlusion culling, oblique rectification, and downstream spatial-split / consensus-evaluation pipelines. Every fallacy below must be guarded by automated tests and preserved across future edits.

### Summary Register (F1–F11)

| ID | Subsystem | Location | Status |
| :--- | :--- | :--- | :--- |
| **F1** | Camera Distortion, Undistortion & `look_at` | `raylabel/camera.py` | Remediated |
| **F2** | Float32 Embree Precision & Ray Normalization | `raylabel/_typed/o3d.py` | Remediated |
| **F3** | Sub-Reconstruction Selection & Camera Deduplication | `raylabel/_typed/odm.py` | Remediated |
| **F4** | Missing `project_frame` in `raylabel propagate` | `raylabel/cli/annotation.py` | Remediated |
| **F5** | Premature In-Bounds Filtering & Near-Plane Clipping | `raylabel/annotation/raycaster.py`, `raylabel/geometry.py` | Remediated |
| **F6** | Unbounded Occlusion Epsilon & `1.5 * r_obj` Blindspot | `raylabel/annotation/raycaster.py` | Remediated |
| **F7** | Depth-Core AABB Leak, Scalar Clamping & Identity Fallback | `raylabel/annotation/raycaster.py` | Remediated |
| **F8** | Unwarped Patch Matching & Orthophoto `depth+patch` OOM | `raylabel/annotation/raycaster.py` | Remediated |
| **F9** | Corner-Only Spatial Split Raycasting & Airborne Fallback | `raylabel/training/spatial_split.py` | Remediated |
| **F10** | Perimeter-Only Non-Robust 3D Consensus Raycasting | `raylabel/training/consensus_eval.py` | Remediated |
| **F11** | Mini-Map Centroid-in-Ring Bowtie & 8-Point Footprints | `raylabel/_typed/minimap_widget.py` | Remediated |

### Detailed Fallacy Specifications & Required Invariants

#### F1 — Radial Distortion Foldover, Undamped Newton Undistortion & `look_at` Singularity
- **Locations:** `raylabel/camera.py` (`_project_points`, `_compute_pixel_rays`, `SimpleRadialIntrinsics`, `OpenCVIntrinsics`, `FisheyeIntrinsics`, `look_at`).
- **Fallacy:**
  1. `_project_points` only checks normalized radius against `_corner_radius * domain_scale` (1.25) without enforcing radial distortion monotonicity. Under negative barrel distortion (`k1 < 0`), points far outside the field of view fold back across the distortion turnaround and project inside the sensor as ghost detections.
  2. `cam_from_img` in `SimpleRadialIntrinsics`, `OpenCVIntrinsics`, and `FisheyeIntrinsics` performs 10 fixed undamped Newton iterations, substitutes `1.0` for singular Jacobian determinants (`abs(det) <= 1e-12`), performs no convergence check, and `_compute_pixel_rays` ignores any returned validity mask.
  3. `look_at` falls back to `[0, 1, 0]` even when the view direction `z` is collinear with `[0, 1, 0]`, producing zero cross products and a NaN rotation matrix.
- **Invariant:** Enforce monotonic radial distortion limits (via polynomial derivative roots) in `_project_points` and `FisheyeIntrinsics.img_from_cam`; use damped Newton-Raphson with singular-step zeroing, residual checks, and NaN invalidation in `cam_from_img`; propagate invalid masks into `_compute_pixel_rays`; choose an orthogonal fallback axis in `look_at` when `z` aligns with `[0, 1, 0]`.

#### F2 — Uncentered Float32 Embree Precision Loss & Direction Normalization
- **Locations:** `raylabel/_typed/o3d.py` (`MeshScene.__init__`, `cast_rays`, `cast_rays_full`).
- **Fallacy:** Embree `RaycastingScene` stores vertices and ray origins in 32-bit `Float32`. Meshes carrying large coordinate offsets (e.g., UTM coordinates) lose sub-meter precision before raycasting, and non-unit ray directions return scaled `t_hit` values that diverge from Euclidean distance.
- **Invariant:** Compute an explicit `float64` bounding-box midpoint shift in `MeshScene.__init__`, upload shifted vertices to Embree in `Float32` while retaining original `float64` vertices, shift ray origins and unit-normalize ray directions in `cast_rays` and `cast_rays_full`, and return `np.inf` for invalid/NaN/zero-length rays.

#### F3 — Sub-Reconstruction Selection & Lossy Camera Deduplication
- **Locations:** `raylabel/_typed/odm.py` (`load_reconstruction`, `save_synthetic_reconstruction`).
- **Fallacy:** `load_reconstruction` blindly selects `raw[0]` when OpenSfM emits multiple sub-reconstructions instead of selecting the largest component by shot count. `save_synthetic_reconstruction` deduplicates camera models using only `(w, h, proj_type, round(focal_x, 4))`, merging distinct `fy`, principal points, and distortion parameters.
- **Invariant:** Select the sub-reconstruction with the maximum number of registered shots (logging a warning when multiple exist) and deduplicate cameras on the full intrinsics parameter tuple.

#### F4 — Missing `project_frame` in `raylabel propagate` CLI
- **Location:** `raylabel/cli/annotation.py` (`propagate`).
- **Fallacy:** `propagate` constructs `RaycastingEngine` without `project_frame=rec.project_frame`, leaving `offset_xyz = (0, 0, 0)` so `propagate_ortho_polygon` casts rays at full UTM coordinates against a local-frame mesh and misses every triangle.
- **Invariant:** Always pass `project_frame=rec.project_frame` when instantiating `RaycastingEngine` from a `LoadedReconstruction`.

#### F5 — Premature In-Bounds Filtering Before Image-Frame Clipping, Near-Plane Straddling & Wasted Reverse Raycasts
- **Locations:** `raylabel/annotation/raycaster.py` (`project_and_test_visibility`, `_propagate_3d_points_to_views`), `raylabel/geometry.py`.
- **Fallacy:**
  1. `_propagate_3d_points_to_views` filters projected points to `uv_all[visible]` (already masked by `in_bounds`) before calling `consolidate_clipped_ring`, slicing border-crossing edges diagonally and dropping polygons larger than the target frame (`count_nonzero(visible) < 3`).
  2. Polygons straddling the target camera near plane drop behind-camera vertices rather than clipping 3D edges against `z >= z_near`.
  3. Reverse occlusion rays are cast for views whose projected 2D bounding box does not intersect the target frame at all.
- **Invariant:** Clip straddling 3D polygons against a positive camera near plane, reject non-overlapping views via projected 2D AABB before casting reverse occlusion rays, and pass all unoccluded `in_front` points to `consolidate_clipped_ring` so Shapely clips edges cleanly against image bounds.

#### F6 — Unbounded Diagonal Occlusion Epsilon & `1.5 * r_obj` Occlusion Blindspot
- **Locations:** `raylabel/annotation/raycaster.py` (`PropagationConfig.resolve_occlusion_eps`, `project_and_test_visibility`, `_propagate_3d_points_to_views`).
- **Fallacy:**
  1. Scaling default occlusion epsilon linearly by `scene_diagonal * 1e-3` yields 1.5–3.0 m margins on large surveys, passing rays straight through genuine occluders.
  2. Applying `extra_occlusion_tol = 1.5 * r_obj` globally along reverse rays in `depth`/`depth+patch` modes disables occlusion culling meters in front of large objects.
- **Invariant:** Cap default diagonal epsilon (`min(0.15, scene_diagonal * 1e-3)`) combined with distance-proportional tolerance (`2e-3 * dist`); restrict object-radius self-occlusion tolerance to rays clamped by depth-core whose reverse hit lies within the foreground object's neighborhood.

#### F7 — Depth-Core Rectification Fallacies: AABB Leak, Plane-Blind Scalar Clamping, Normal Over-Tilting & No-Op Fallback
- **Locations:** `raylabel/annotation/raycaster.py` (`_raycast_polygon_depth_core`, `rectify_shape_on_target`), `raylabel/geometry.py`.
- **Fallacy:**
  1. The 7x7 core grid samples the polygon's axis-aligned bounding box without a point-in-polygon mask, leaking onto background surfaces for diagonal or concave polygons.
  2. Clamping compares scalar ray range `t_p` against `p25` rather than residual to the fitted foreground tangent plane, and blends the SVD plane normal 50/50 toward the camera ray, warping genuinely sloped surfaces viewed obliquely.
  3. Perimeter rays are unprojected twice (`raycast_pixels` then `pixel_rays`).
  4. `rectify_shape_on_target` propagates across all survey views only to discard `N - 1`, and its fallback reprojects clamped rays back into the same target view (a mathematical identity).
- **Invariant:** Mask core samples with `points_in_ring`, fit the plane via orthogonal least squares with light regularization (`0.85 * n_svd + 0.15 * n_reg`), clamp perimeter outliers by residual to the fitted plane, reuse single-pass raycasts, and restrict `rectify_shape_on_target` to the target view without an identity reprojection fallback.

#### F8 — Unwarped Template Matching & Orthophoto `depth+patch` Misalignment/OOM
- **Locations:** `raylabel/annotation/raycaster.py` (`_refine_points_with_patch_matching`, `propagate_ortho_polygon`).
- **Fallacy:** `_refine_points_with_patch_matching` correlates an unrotated axis-aligned source crop against rotated/cross-heading target frames using a slow nested Python loop without sub-pixel peak refinement or soft epipolar weighting, and `propagate_ortho_polygon` passes `source_ring_uv` and `ortho_tif.name`, risking multi-GB GeoTIFF PIL loads and misaligned ortho-to-perspective patches.
- **Invariant:** Warp the source template into the target view via the local 3D tangent-plane affine Jacobian, vectorize sliding-window ZNCC + gradient correlation in NumPy with parabolic sub-pixel peak refinement and a soft epipolar prior, and pass `source_ring_uv=None` from `propagate_ortho_polygon`.

#### F9 — Corner-Only Annotation Raycasting, Airborne `view.center` Fallback & Hardcoded Leakage Metric
- **Location:** `raylabel/training/spatial_split.py` (`compute_spatial_split`).
- **Fallacy:** Sidecar annotations are raycast only at raw vertices (4 corners for bounding boxes), causing elevated objects to sample background terrain; total ray misses fall back to airborne `view.center` altitude; `leaked_objects_count=0` is hardcoded without post-exclusion verification, and overlapping split-boundary view footprints are not diagnosed.
- **Invariant:** Sample densified perimeter plus masked interior grid points with foreground-depth outlier filtering; on total ray miss, fall back to the view's ground footprint centroid rather than airborne `view.center`; compute `leaked_objects_count` post-exclusion and warn when adjacent split view footprints overlap.

#### F10 — Perimeter-Only Non-Robust Raycasting in 3D Consensus Evaluation
- **Location:** `raylabel/training/consensus_eval.py` (`_raycast_shape_to_3d`).
- **Fallacy:** Raycasting only perimeter samples and averaging with unweighted `np.mean` lets background overshoot hits pull 3D centroids by meters and inflate footprints during DBSCAN consensus clustering.
- **Invariant:** Combine densified perimeter and interior point-in-ring samples, reject background depth outliers relative to the foreground depth distribution, and compute centroids via `np.median` on inliers.

#### F11 — Mini-Map Centroid-in-Ring Bowtie Artifact & Degenerate Oblique Footprints
- **Location:** `raylabel/_typed/minimap_widget.py` (`_init_footprints`, `update_selected_feature`, `paintEvent`).
- **Fallacy:** `update_selected_feature` appends the centroid to the boundary array drawn as a `QPolygonF` ring, creating a self-intersecting bowtie wedge; `_init_footprints` samples only 8 perimeter points, averages surviving hits instead of raycasting the optical center, and silently swallows exceptions.
- **Invariant:** Store selected-feature boundary UTM vertices separately from the raycast centroid marker; sample a 16-point perimeter plus the optical center in `_init_footprints`, repair geometries safely, and log failures instead of silent `pass`.

