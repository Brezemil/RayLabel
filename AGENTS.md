# RayLabel — Agent Development & Execution Rules

## 1. Git Branching & Commit Conventions
- Never commit directly to `main`. Branch off `main` (or stack on the preceding feature branch) using `feat/<feature-name>`, `fix/<bug-name>`, or `refactor/<scope>`.
- Write atomic, semantic commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`.
- Do not push branches to a remote repository unless the user explicitly asks to push or prepare a PR.

## 2. Architecture Decisions
- **Mission Scope (Pure 3D Photogrammetry Labelling):** RayLabel is strictly a multi-view 3D photogrammetry labelling, raycast propagation, and leakage-free dataset export tool built around OpenDroneMap (ODM). Do not re-introduce training loops, SSL backbones, active learning heuristics, or evaluation dashboards (preserve Labelme's own built-in GUI tools such as `Create AI-Polygon` and `Create AI-Mask`).
- **Platforms & Environment (`pixi.toml`, `pyproject.toml`):** Target `win-64` and `linux-64` via `conda-forge` (`python 3.12`, `open3d`, `gdal`, `pyproj`, `shapely`, `matplotlib-base`, `numpy`, `pillow`, `typer`, `rich`, `pytest`, `ruff`, `pyright`). PyPI only for editable `raylabel` and `labelme >= 7.0`. Do not add `opencv` on Windows: conda-forge `opencv` pulls `qt6-main`, which collides with PyPI `PySide6` DLLs (`labelme`) and breaks GUI / Qt loading; mask contour extraction uses `skimage.measure.find_contours` (from `labelme`'s `scikit-image` dependency) inside `raylabel/_typed/shapes.py`.
- **Three-Command CLI (`raylabel/cli/`):** Expose strictly three CLI commands under `raylabel` (`python -m raylabel`):
  1. `raylabel annotate` (`raylabel/cli/annotation.py`)
  2. `raylabel propagate` (`raylabel/cli/annotation.py`)
  3. `raylabel export` (`raylabel/cli/export.py`)
  Keep command handlers thin, use `app`, `console`, and `resolve_cli_odm_inputs` from `raylabel/cli/_common.py`, and re-export command callbacks in `raylabel/cli/__init__.py`.
- **ODM-First Input Contract (`raylabel/_typed/odm.py`):** Always resolve ODM directories via `resolve_odm_paths`, `load_reconstruction`, and `ProjectFrame`. Keep Open3D raycasting and camera-to-camera propagation in ODM's local topocentric offset frame (with an explicit bounding-box shift preserving `Float32` Embree sub-millimeter precision), and apply `ProjectFrame(epsg, offset_xyz)` in `float64` when exporting UTM map footprints, GeoJSONs, and orthophoto overlays.
- **Single Canonical Sidecar Directory (`raylabel/annotation/sidecar.py`):** Resolve sidecar storage once via `resolve_annotations_dir(images_dir, annotations_dir, odm_dir)` and `resolve_sidecar_path` (explicit `--annotations-dir`, else `<odm_dir>/annotations` if it exists, else `<images_dir>`). Never re-introduce dual-directory mirroring or mtime races; write atomically with `write_sidecar` preserving non-polygon/non-rectangle Labelme items (e.g. `mask`, `point`, `line`, `circle`, `linestrip`) in `sidecar.other_shapes`.
- **Camera & Projection Math (`raylabel/camera.py`):** Always use typed camera intrinsics (`PinholeIntrinsics`, `SimpleRadialIntrinsics`, `OpenCVIntrinsics`, `FisheyeIntrinsics`) and Rodrigues pose helpers (`rodrigues_to_rotmat`, `rotmat_to_rodrigues`). `View.project` / `project_world` exposes `*, enforce_fov_domain: bool = True` so distortion-monotonic off-frame projections can compute `ref_area` when requested without allowing barrel foldovers.
- **Task Mode & Export Task Type Contract:**
  - Propagation (`annotate` / `propagate`) accepts `TaskMode = Literal["auto", "segmentation", "bbox"]` (default `"auto"`, preserving `"rectangle"` vs `"polygon"` per source shape).
  - Export (`export`) accepts `TaskType = Literal["segmentation", "bbox"]` (default `"segmentation"`).
- **Labelme GUI & Orthophoto Mini-Map Invariants (`raylabel/_typed/labelme_gui.py`, `raylabel/_typed/minimap_widget.py`, `raylabel/annotation/app.py`):**
  - Extend Labelme by subclassing `MainWindow` without vendoring source code; keep `dock_orthophoto_minimap` in Labelme's `View` menu (`window._menus.view`) and re-capture `window._default_state = window.saveState()` after setup.
  - Keep RayLabel actions on a dedicated secondary toolbar row (`addToolBarBreak`) with `Delete / Clear ▾` (`InstantPopup`) and the `combo_raylabel_rectify_mode` selector (`none`, `depth`, `depth+patch`). Keep `A` and `D` unbound for Previous/Next Image navigation; bind `P` (propagate), `V` (accept selected), `Shift+V` (accept all), and `R` (rectify selected).
  - Never clear `flags["propagated"]` when accepting a shape (`flags["accepted"] = True` + `flags["propagated"] = True`) so verified shapes render solid and are excluded from subsequent propagation passes.
  - Diff canvas shapes by per-shape vertex snapshot in `_on_shape_action` so editing one shape never marks untouched propagated shapes edited/accepted.
  - Extract exterior polygon contours from Labelme `AI-Mask` (`shape_type == "mask"`) shapes via `Sidecar.extractable_polygons()` / `mask_dict_to_polygon_shape()` so AI-Masks propagate across 3D views and export to COCO/YOLO.
  - Keep mini-map pan (`pan_offset_utm`) and cursor-anchored zoom in UTM meters, hit-test clicking within 6 px of overlapping frustum borders on click release (`drag < 4 px`), and cache sidecar status by `st_mtime_ns`.
- **Unified Slice-Direct 3D Spatial Export (`raylabel/export/`):**
  - Enforce `validate_raw_uav_images(images_dir)` (`raylabel/export/grid.py`) so orthophotos and DSM/DEM rasters never enter training exports.
  - Support `--slice-size <N>` (or `--full-frame` for `slice_size=None`), `--overlap`, and `--boundary-mode {shiftback, pad}` (zero black padding on right/bottom edges in `pad` mode).
  - Raycast 25 pixels per slice (`16` perimeter + `3x3` interior) into UTM `float64`, compute 2D PCA centered at exact `axis_origin` `mu`, enforce cross-split `IoMin <= --max-footprint-overlap` via Shapely `STRtree` (`intersection_over_min_area`, `find_cross_split_overlaps`) and 3D annotated object clustering (`link_id` + `--object-cluster-eps-m`), and divert buffer, overlapping, conflicting, and off-mesh (`< 3` hits) slices into `output_dir/images/buffer/` (tagged `"overlap"` in `footprints.geojson`).
  - Default `--verified-only` to `True` (exporting only manual and `flags.accepted == True` shapes). Write shared tile images once across `coco`, `yolo`, and `labelme` formats alongside `footprints.geojson`, `splits_map.png`, and `export_summary.json`.
- **Environment Isolation & Single-Source Docs:** Guard against roaming user site-packages in `raylabel/__init__.py`. Keep repository documentation consolidated strictly in `README.md`, `AGENTS.md`, and `.agents/skills/raylabel-dev-checklist/SKILL.md` (no scattered markdown files or `docs/` folders).
- **GitHub-Native MathJax Rules:** Write math equations in standalone `$$...$$` blocks surrounded by blank lines. Never place LaTeX math inside headings or table cells, and never put multiple subscripted inline `$...$` expressions on the same line.

## 3. Code Quality & Pre-Commit Validation
Before committing or marking any task complete:
1. Verify zero `# type: ignore` comments and zero untyped third-party imports (`open3d`, `labelme`, `PySide6`, `osgeo`, `shapely`, `matplotlib`, `skimage`) exist anywhere in `raylabel/` outside `raylabel/_typed/`.
2. Run `pixi run lint-check` (`ruff check . && ruff format --check .`) — zero errors permitted.
3. Run `pixi run typecheck` (`pyright` strict mode) — zero errors or warnings permitted. Keep geometry math explicitly typed via `raylabel.types` (`Float64Array`, `Points2D`, `Points3D`, `BoolMask`).
4. Run `pixi run test` (`pytest -q`) — 100% passing suite required (including `test_helenenschacht_odm_loader_and_gates` when `odm_data_helenenschacht` is present).

---

## 4. Fallacies Audit & Invariant Register (F1–F17)

Every logical, geometric, GUI, or export fallacy below is covered by automated regression tests and must be preserved across future edits.

| ID | Subsystem | Location | Status |
| :--- | :--- | :--- | :--- |
| **F1** | Radial Distortion Foldover, Undamped Newton, `enforce_fov_domain`, & `look_at` | `raylabel/camera.py` | Remediated |
| **F2** | Uncentered Float32 Embree Precision Loss & Direction Normalization | `raylabel/_typed/o3d.py` | Remediated |
| **F3** | Sub-Reconstruction Selection, OpenSfM `aspect_ratio`, UTM `zone` Regex, Explicit `0 0 0` `coords.txt`, & Camera Deduplication | `raylabel/_typed/odm.py` | Remediated |
| **F4** | Missing `project_frame` in `raylabel propagate` | `raylabel/cli/annotation.py` | Remediated |
| **F5** | Premature In-Bounds Filtering, Near-Plane Straddling `ref_area`, & AABB Fast-Reject | `raylabel/annotation/raycaster.py`, `raylabel/geometry.py` | Remediated |
| **F6** | Unbounded Occlusion Epsilon & `self_occ_radius` Blindspot | `raylabel/annotation/raycaster.py` | Remediated |
| **F7** | Depth-Core AABB Leak, Plane-Residual Clamping, Non-Mutating `rectify_shape_on_target` & Dense Edge Grad | `raylabel/annotation/raycaster.py` | Remediated |
| **F8** | Tangent-Plane Affine Warping, Vectorized ZNCC + Gradient Correlation & Zero Ortho PIL Loads | `raylabel/annotation/raycaster.py` | Remediated |
| **F9** | Corner-Only Annotation Raycasting & Non-Airborne Ground Centroid Fallback | `raylabel/export/splitter.py` | Remediated |
| **F10** | Slice-Direct 25-Ray Footprint, Exact PCA `axis_origin` `mu`, & `IoMin` Cross-Split Isolation | `raylabel/export/splitter.py`, `raylabel/_typed/shapes.py` | Remediated |
| **F11** | Mini-Map Separate Centroid Marker, 16+1 Ray Footprints, UTM Pan/Zoom & Border Hit-Testing | `raylabel/_typed/minimap_widget.py` | Remediated |
| **F12** | Dual-Directory Sidecar Sync Races & Stale `st_mtime` Arbitration | `raylabel/annotation/sidecar.py` | Remediated |
| **F13** | Clearing `flags["propagated"]` on Accept Triggering $O(K^2)$ Re-Propagation Cascades | `raylabel/annotation/app.py`, `raylabel/annotation/raycaster.py` | Remediated |
| **F14** | Coarse Canvas Change Marking Untouched Propagated Shapes Edited/Accepted | `raylabel/annotation/app.py` | Remediated |
| **F15** | Dropping Live Labelme `AI-Mask` / Non-Polygon Shapes & Image Dimensions on Save | `raylabel/annotation/app.py`, `raylabel/annotation/sidecar.py`, `raylabel/_typed/shapes.py` | Remediated |
| **F16** | Conda `opencv` (`qt6-main`) vs PyPI `PySide6` Windows DLL Collision | `pixi.toml`, `raylabel/_typed/shapes.py` | Remediated |
| **F17** | Positional `_matches_file_search` Call Failing Under Labelme 7 (`image_path=` Kwarg) | `raylabel/annotation/app.py` | Remediated |

### Key Remediation Invariants
- **F1–F2 (Projection & Raycasting Numerics):** Enforce monotonic radial distortion limits (polynomial derivative roots) while exposing `enforce_fov_domain: bool = True` for off-frame `ref_area`; damp Newton undistortion and propagate invalid masks; center Embree mesh vertices around a `float64` midpoint before `Float32` upload and unit-normalize ray directions.
- **F3–F4 (ODM Frame Fidelity):** Select the OpenSfM reconstruction with maximum shots, compute `fy` via `focal * w * (aspect_ratio or 1.0)` when `focal_y` is absent, match `UTM (?:zone )?(\d+)\s*([NS])` (plus `ETRS89`/`NAD83` northern-hemisphere guards), honor direct `.txt` coords files and explicit `0 0 0` offsets without falling back to `georef.json`, deduplicate cameras on full intrinsic tuples, and always forward `rec.project_frame` to `RaycastingEngine`.
- **F5–F8 (Propagation, Occlusion & Oblique Rectification):** Fast-reject off-screen projections by 2D AABB before casting reverse rays; clip near-plane-straddling polygons (computing `ref_area` over FOV-domain vertices when straddled so `1/z_near` does not blow up area ratio); bound occlusion epsilon; test masked interior samples to prevent chord-bridging across central occluders; copy rather than mutate `self.config` in `rectify_shape_on_target` while scoring dense edges over gradient magnitude and keeping template warping affine-aligned.
- **F9–F11 (3D Spatial Split & Mini-Map):** Combine masked interior and densified perimeter rays with MAD-filtered foreground depth for 3D object centroids (falling back to slice ground centroid, never airborne camera Z); store exact PCA mean `mu` in `SpatialSplitResult.axis_origin`; prune cross-split `IoMin > max_footprint_overlap` and multi-split 3D object clusters deterministically to `buffer/`; keep mini-map pan (`pan_offset_utm`) and cursor-anchored zoom in UTM meters, render selection centroids separately from boundary rings, and allow 6 px border hit-testing on click release.
- **F12–F17 (Canonical Sidecar, GUI State & DLL Hygiene):** Store sidecars in one canonical directory; preserve `flags["propagated"] = True` on acceptance; snapshot vertex coordinates per shape ID before marking edits; round-trip Labelme `AI-Mask` (`other_shapes`) with exterior contour extraction via `skimage.measure.find_contours`; keep `opencv` out of Windows Pixi dependencies so PySide6 loads cleanly; invoke Labelme `_matches_file_search(image_path=...)` by keyword.
