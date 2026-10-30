# RayLabel — Agent Development & Execution Rules

## 1. Git Branching & Commit Conventions
- Never commit directly to `main`. Always branch off `main` (or stack on the preceding feature branch) using `feat/<feature-name>` or `fix/<bug-name>`.
- Write atomic, semantic commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`.
- Automatically push active feature branches to the remote repository upon completing each logical component:
  `git push -u origin feat/<feature-name>`

## 2. Architecture Decisions (Interview Locked)
- **Platforms & Environment:** `win-64` and `linux-64` via `pixi.toml` using `conda-forge` (Python 3.12, COLMAP/pycolmap 4.2.x CUDA builds, Open3D, GDAL, PyTorch CUDA). PyPI only for `labelme`, `sahi`, `lightly`, and editable `raylabel`.
- **Package & CLI Name:** `raylabel` (`python -m raylabel.cli` and `raylabel` entry point).
- **Camera & Projection Math:** Always use `pycolmap` camera models (`cam_from_img` / `img_from_cam`) via typed adapters, respecting lens distortion and perspective divide. COLMAP pixel centers are at `(0.5, 0.5)`.
- **Labelme Integration:** Extend Labelme by subclassing `MainWindow` and connecting `Canvas` signals (`newShape`, `shapeMoved`) without vendoring Labelme source.
- **Polygon Propagation:** Densify polygon edges (default 10 px), raycast each sample onto the mesh, cull occluded samples via reverse line-of-sight rays (`t_hit >= ||P - o|| - eps`), clip to image bounds with Shapely, simplify (Douglas-Peucker 1 px), and skip views with `< 30%` visible area. Tag propagated shapes with `flags.propagated = True`, `source_image`, and shared `group_id`. Never overwrite manual shapes.
- **Orthophoto Generation:** Georeference via EXIF GPS -> `colmap model_aligner` (UTM/ENU), build DSM via `gdal.Grid`, and generate a true orthophoto by raycasting each ortho pixel vertically onto the mesh and sampling the most-nadir unoccluded camera into a Cloud-Optimized GeoTIFF (COG).
- **Offline Slicing:** Use `sahi.slicing.get_slice_bboxes` for the tile grid, windowed GDAL raster reads, and Shapely polygon clipping (`max(1% original area, 16 px^2)` threshold). Emit per-tile Labelme JSONs and a COCO JSON per slice size.
- **Strict Raw-UAV Training Invariant:** Model training (`train-model`, `train-ssl`), active learning (`prelabel`, `audit-labels`), evaluation (`eval-3d`), and slicing (`slice`) operate strictly and exclusively on raw UAV perspective camera imagery. Orthophotos and DSMs/DEMs are derived products and are prohibited as training inputs; any attempt to slice or train directly on derived rasters must immediately raise a `ValueError`.
- **Selectable Task Types (`--task-type {segmentation, bbox}`):** Pipeline fully supports both `segmentation` (multi-vertex polygon contours) and `bbox` (2-corner axis-aligned `rectangle` shapes `[[xmin, ymin], [xmax, ymax]]`). In `bbox` mode, boxes are densified around their 4-edge perimeter, raycast across terrain relief, clipped to target frame/tile bounds, and re-emitted as tight 2-corner bounding boxes.
- **Four Official DINOv3 Models & Hugging Face Auth:** Support 4 Meta DINOv3 foundation variants: `vitl16-sat493m` (satellite remote-sensing), `vitl16-lvd1689m` (large vision), `convnext-tiny` (lightweight conv), and `vits16` (compact distillation). Read `HF_TOKEN` from environment or `.env` without ever logging or leaking secret values, with graceful offline fallbacks to local backbones when the token is absent.
- **DINOv3-First SSL & GPU Tiers:** Auto-detect VRAM (`--gpu-tier` override) across `cpu`, `lt2` (<2 GB), `lt4` (<4 GB), `lt8` (<8 GB), `lt12` (<12 GB), `lt16` (<16 GB). Primary backbone is DINOv3 (`transformers` with `HF_TOKEN` from environment); `<2 GB` distills frozen DINOv3 ViT-S/16 into a YOLO-n student (or falls back to YOLO-n / torchvision backbone when `HF_TOKEN` is absent). Isolate `ultralytics` (AGPL-3.0) in the optional `yolo` Pixi feature.
- **Leakage-Free 3D Raycast Spatial Splitting (`spatial-split`):** Partition aerial surveys by raycasting viewports onto the 3D surface mesh, projecting ground centroids along the dominant horizontal principal axis (via 2D PCA or X-axis), raycasting annotations to 3D, clustering into unique 3D objects via Union-Find with `object_cluster_eps_m`, and enforcing a strict 3D safety buffer (default 2.0 m) between splits. Buffer-zone views are sorted into `buffer_excluded_images` (`split: "buffer"`). Zero 3D ground objects may leak across `train`, `val`, and `test`. Emits `spatial_split.json`, `spatial_split_map.png`, and QGIS-ready `spatial_split_qgis.geojson`. Downstream slicing, propagation, and training skip buffer images and respect spatial splits.
- **3D DBSCAN Consensus Evaluation (`eval-3d`):** Evaluate 2D raw detections against 3D raycast multi-view consensus clusters across the F1-Confidence curve. Conduct full hyperparameter grid search over `eps` (e.g. 0.5–5.0 m), `conf` (sweep of 19 steps), and `iou` (0.25, 0.50, 0.75) for `min_samples` in `{1, 2, 3}`. Emit dedicated subfolders `eval_3d/minpts_{1,2,3}/` containing `f1_confidence_curve.png`, `precision_recall_curve.png`, `dbscan_grid_heatmap.png`, `spatial_clusters_3d.png`, `metrics_minpts_{m}.json`, and `grid_search_minpts_{m}.csv`, plus `eval_3d/summary/` with `minpts_1_2_3_comparison.png`, `eval_3d_summary.csv`, `eval_3d_report.json`, `map_predictions_vs_gt.png`, `map_predictions_only.png`, `predictions_vs_gt.geojson`, and `predictions_only.geojson`.
- **Standalone & Integrated Map Creation (`export-map`):** Export publication-grade PNG map overlays and standard QGIS GeoJSON layers directly from 3D multi-view consensus in both Ground Truth comparison mode (`predictions_vs_gt`) and predictions-only mode (`predictions_only`) for unlabeled production flights.
- **Environment & COLMAP Isolation Invariants:** Isolate Pixi environments from roaming user site-packages (`PYTHONNOUSERSITE=1` and `sys.path` filtering in `raylabel/__init__.py`). On Windows, resolve `colmap.exe` and DLLs from `<sys.prefix>/Library/bin` and stage `colmap mapper` outputs in `sparse_sfm_staging` to protect metric sparse reconstructions.
- **Precomputed & Spatial-Grid-Indexed Consensus Eval:** Precompute 2D per-view candidate IoUs once and use 2D spatial grid hashing + bounding-box pruning for 3D footprint matching during `eval-3d` grid searches.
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
