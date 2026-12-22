# RayLabel — Agent & Contributor Guidelines

`RayLabel` is a strictly typed, ODM- and Agisoft-Metashape-native **multi-view 3D photogrammetry labelling, raycast propagation, and leakage-free spatial dataset export engine** serving as the upstream counterpart to `RayCluster`. Keep changes minimal, deterministic, strictly typed, and faithful to the repository's adapter boundaries and companion invariants.

---

## 1. Git Branching, CI & Commit Conventions

- Never commit directly to `main`. Branch off `main` (or stack on the preceding active feature/fix branch) using `feat/<name>`, `fix/<name>`, `refactor/<scope>`, or `docs/<scope>`.
- Write atomic semantic commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`).
- Do not push branches to a remote repository unless the user explicitly asks to push or prepare a PR.
- `.github/workflows/ci.yml` triggers only on `workflow_dispatch` and `release: [published]` so pushes and PRs on private repositories do not burn GitHub Actions runner quota. Always run `pixi run check` locally before every commit.
- Never modify files inside sibling or external reference repositories (`RayCluster`, `_trainer_*`) unless the user explicitly authorizes cross-repo edits, and never commit personal filesystem paths, `.env`, `config.yaml`, datasets, meshes, or outputs.

---

## 2. Companion Ecosystem & Cross-Repository Geometric Parity (RayLabel <-> RayCluster)

`RayLabel` and `RayCluster` form a decoupled two-stage workflow sharing strict OpenDroneMap (ODM) and dataset contracts with zero Python import coupling between repositories:

- **`RayLabel` (Upstream):** Annotates raw UAV views, propagates shapes in 3D via Open3D Embree raycasting, and exports leakage-free sliced/full-frame datasets (`COCO`, `YOLO`, `Labelme`, `footprints.geojson`, `export_summary.json`).
- **`RayCluster` (Downstream):** Ingests any external detector or segmentor predictions alongside `RayLabel` exports and ODM assets, raycasts predictions in 3D, calibrates DBSCAN (`train + val`), and runs frozen `test` 2D-vs-3D evaluation.

All changes across either repository must preserve these **five shared parity invariants**:

1. **ODM/Metashape Dual-Frame, `float64` `.obj` & `Float32` Embree Centering (`_typed/odm.py`, `_typed/metashape.py`, `_typed/o3d.py`):**
   - Select the OpenSfM sub-reconstruction with maximum shots, resolve `0/reconstruction.json` fallbacks cleanly, compute `fy` via `focal * w * (aspect_ratio or 1.0)` when `focal_y` is absent, match `UTM (?:zone )?(\d+)\s*([NS])` (plus `ETRS89`/`NAD83` northern-hemisphere guards), honor explicit `0 0 0` `coords.txt` offsets without stale `georef.json` fallbacks, and deduplicate cameras on full intrinsic tuples.
   - For Agisoft Metashape `.xml` exports, prefer `adjusted` over `initial` calibration, map `cx`/`cy` from image center, set `fx = f + b1`, swap tangential `p1`/`p2` into OpenCV convention, support `k4` and skew `b2`, skip disabled/unaligned cameras, select active/largest component, extract EPSG robustly from WKT1 ensemble strings, and support projected ECEF-to-CRS Jacobian poses, geographic-to-ortho fallback, `--crs`, local chunks, and `--mesh-offset`.
   - Load `.obj` meshes directly in `float64` (`_load_obj_float64`) because Open3D's OBJ reader truncates raw UTM vertices to `float32`. Subtract `float64` mesh bounding-box midpoint `0.5 * (vmin + vmax)` **before** casting vertices and ray origins to `Float32` Open3D Embree BVH buffers; never feed raw UTM coordinates (`~500000`, `~5600000`) into `Float32` Embree rays. Unit-normalize ray directions and translate intersections to UTM in `float64` via `ProjectFrame(crs_wkt, epsg, offset_xyz)`.
2. **4-Model Analytical Camera & Distortion Math (`camera.py`):**
   - Maintain identical implementations of `PinholeIntrinsics`, `SimpleRadialIntrinsics`, `OpenCVIntrinsics` (Brown-Conrady `k1, k2, k3, p1, p2` plus optional Metashape `k4, b2`), `FisheyeIntrinsics` (`k1, k2`), Rodrigues conversions (`rodrigues_to_rotmat`, `rotmat_to_rodrigues`), monotonic polynomial derivative fold-over bounds (`_monotonic_radial_limit`, `_monotonic_fisheye_theta_limit`), `enforce_fov_domain: bool = True`, and 25-iteration damped Newton-Raphson undistortion.
3. **Interior-Anchored One-Sided Foreground Depth Filter:**
   - Sample an inset `5x5` interior core + centroid + `10 px` densified perimeter ring (`raycast_polygon_to_utm` in `RayLabel`; `_raycast_robust` in `RayCluster`). When at least 3 interior rays hit, apply the one-sided cutoff `t_fg = P25(t_int)`, `sigma_t = max(0.25, 1.4826 * mad(t_int <= P60), 0.02 * t_fg)`, `t_cutoff = P60(t_int) + 2.5 * sigma_t` to reject canopy-gap background terrain spillover while retaining elevated foreground centroids via coordinate-wise median. Never project sky/horizon misses onto a synthetic flat plane.
4. **Slice Export & 1:1 Padded-Tile Provenance:**
   - Emit deterministic `{stem}_s{slice_size}_x{x0}_y{y0}` stems, canonical `data.yaml` class ID order (never alphabetical), `footprints.geojson` (`slice_footprint`, `object_3d`), and `export_summary.json`. Zero-pad edge remainder pixels in `--boundary-mode pad` at exact `1:1` pixel scale (`u_cam = x0 + u_tile`).
5. **Strict `_typed/` Adapter Isolation & Qt/GDAL DLL Hygiene:**
   - Keep zero `# type: ignore` comments and zero untyped third-party imports anywhere outside `<pkg>/_typed/`. Guard against roaming user site-packages (`PYTHONNOUSERSITE` / `<pkg>/__init__.py`).
   - Never add `opencv` on Windows (conda-forge `opencv` pulls `qt6-main`, colliding with PyPI `PySide6` / GDAL DLLs): `RayLabel` extracts mask contours via `skimage.measure.find_contours` and unifies Linux Qt6 via `[target.linux-64.dependencies] pyside6 = ">=6.8"`; `RayCluster` polygonizes masks via `gdal.Polygonize`.

---

## 3. Repository Layout & Architecture Invariants

```text
raylabel/
├── __init__.py                # User site-packages isolation guard + __version__
├── __main__.py                # `python -m raylabel` entrypoint
├── types.py                   # Exact NumPy aliases & runtime array shape validators
├── camera.py                  # 4-model intrinsics, monotonic distortion limits, Rodrigues & Pose
├── geometry.py                # Ring densification, points_in_ring, near-plane 3D clipping, Douglas-Peucker
├── cli/
│   ├── __init__.py            # Re-exports strict 3-command Typer app (`annotate`, `propagate`, `export`)
│   ├── __main__.py            # CLI module execution wrapper
│   ├── _common.py             # Shared `app`, `console`, and `resolve_cli_odm_inputs`
│   ├── annotation.py          # `annotate` and `propagate` command handlers
│   └── export.py              # `export` command handler
├── annotation/
│   ├── __init__.py
│   ├── app.py                 # `RayLabelMainWindow` subclassing Labelme without vendoring
│   ├── raycaster.py           # `RaycastingEngine`: multi-view propagation, LOS culling, `depth`/`depth+patch`
│   └── sidecar.py             # Single canonical Labelme JSON sidecar resolver, merger & atomic writer
├── export/
│   ├── __init__.py
│   ├── exporter.py            # Shared-image tile writer + GeoJSON / split map / summary orchestrator
│   ├── formats.py             # COCO (`instances_*.json`), YOLO (`data.yaml` + `.txt`), Labelme writers
│   ├── grid.py                # `validate_raw_uav_images`, `compute_slice_grid`, border polygon clipping
│   └── splitter.py            # 25-ray footprints, PCA strip split, `buffer_m`, `IoMin` & 3D object isolation
└── _typed/                    # STRICT ISOLATION ZONE for untyped third-party libraries
    ├── labelme_gui.py         # Labelme MainWindow adapter & headless Qt availability guard
    ├── minimap_widget.py      # Interactive UTM Orthophoto Mini-Map dock widget & frustum hit-testing
    ├── o3d.py                 # Open3D Embree RaycastingScene (float64 .obj loader + midpoint shift -> Float32)
    ├── odm.py                 # ODM/Metashape path resolver, OpenSfM parser, dispatch, `ProjectFrame` transforms
    ├── metashape.py           # Agisoft Metashape XML camera/calibration parser & synthetic XML writer
    ├── raster.py              # GDAL GeoTIFF/ortho reader, geotransform, CRS, tile crop writer
    ├── shapes.py              # Shapely polygon repair, `IoMin` STRtree check, `skimage.measure.find_contours`
    └── split_viz.py           # Matplotlib Agg spatial split overview map (`splits_map.png`)
```

- **Mission Scope (Pure 3D Photogrammetry Labelling):** Keep `RayLabel` strictly focused on multi-view 3D photogrammetry labelling, raycast propagation, and leakage-free dataset export around ODM. Do not re-introduce training loops, SSL backbones, active learning heuristics, or evaluation dashboards (preserve Labelme's own built-in tools such as `Create AI-Polygon` and `Create AI-Mask`).
- **Platforms & Environment (`pixi.toml`, `pyproject.toml`):** Target `win-64` and `linux-64` via `conda-forge` (`python 3.12`, `open3d`, `gdal`, `pyproj`, `shapely`, `matplotlib-base`, `numpy`, `pillow`, `typer`, `rich`, `pytest`, `ruff`, `pyright`). Keep `[target.linux-64.dependencies] pyside6 = ">=6.8"` so Linux shares `conda-forge`'s `qt6-main` ABI without breaking Windows PyPI `PySide6` (`labelme >= 7.0`).
- **Three-Command CLI (`raylabel/cli/`):** Expose strictly `annotate`, `propagate`, and `export` under `raylabel` (`python -m raylabel`). Keep handlers thin using `raylabel/cli/_common.py`, and keep [cli/__init__.py](raylabel/cli/__init__.py) synchronized.
- **Single Canonical Sidecar Directory (`raylabel/annotation/sidecar.py`):** Resolve sidecar storage once via `resolve_annotations_dir(images_dir, annotations_dir, odm_dir)` and `resolve_sidecar_path` (explicit `--annotations-dir`, else `<odm_dir>/annotations` if it exists, else `<images_dir>`). Write atomically with `write_sidecar` preserving non-polygon/non-rectangle Labelme items (`mask`, `point`, `line`, `circle`, `linestrip`) in `sidecar.other_shapes`.
- **Task Mode & Export Task Type Contract:** Propagation (`annotate` / `propagate`) accepts `TaskMode = Literal["auto", "segmentation", "bbox"]` (default `"auto"`, preserving `"rectangle"` vs `"polygon"` per shape); export (`export`) accepts `TaskType = Literal["segmentation", "bbox"]` (default `"segmentation"`).
- **Labelme GUI & Orthophoto Mini-Map Invariants (`_typed/labelme_gui.py`, `_typed/minimap_widget.py`, `annotation/app.py`):**
  - Subclass Labelme's `MainWindow` without vendoring source code; keep `dock_orthophoto_minimap` in `window._menus.view` and re-capture `window._default_state = window.saveState()`.
  - Keep RayLabel actions on a secondary toolbar row (`addToolBarBreak`) with `Delete / Clear ▾` (`InstantPopup`) and `combo_raylabel_rectify_mode` (`none`, `depth`, `depth+patch`). Keep `A` and `D` unbound for navigation; bind `P` (propagate), `V` (accept selected), `Shift+V` (accept all), and `R` (rectify selected).
  - Never clear `flags["propagated"]` when accepting (`flags["accepted"] = True` + `flags["propagated"] = True`); diff canvas shapes per `id(shape)` in `_on_shape_action`; extract exterior contours from `AI-Mask` (`shape_type == "mask"`) via `Sidecar.extractable_polygons()` / `mask_dict_to_polygon_shape()`; keep mini-map pan (`pan_offset_utm`), cursor-anchored zoom, and 6 px frustum-border click-release hit-testing in UTM meters.
- **Unified Slice-Direct 3D Spatial Export (`raylabel/export/`):** Enforce `validate_raw_uav_images(images_dir)` so derived ortho/DSM/DEM rasters never enter training exports; support `--slice-size`, `--full-frame`, `--overlap`, and `--boundary-mode {shiftback, pad}`; compute 25-ray slice footprints in UTM `float64`, 2D PCA centered at exact `axis_origin` `mu`, cross-split `IoMin <= --max-footprint-overlap` via `STRtree`, and union-find 3D object isolation (`link_id` + `--object-cluster-eps-m`), diverting buffer, overlap, conflicting, and off-mesh (`< 3` hits) slices to `output_dir/images/buffer/` (`"overlap"` in `footprints.geojson`); keep `--verified-only` default `True`.
- **Single-Source Documentation & MathJax:** Keep repository docs consolidated in [README.md](README.md), [AGENTS.md](AGENTS.md), and [.agents/skills/raylabel-dev-checklist/SKILL.md](.agents/skills/raylabel-dev-checklist/SKILL.md) (plus archival `LICENSE`, `CITATION.cff`, `.github/workflows/ci.yml`). Write equations in standalone `$$...$$` blocks surrounded by blank lines; never place LaTeX math inside headings or table cells, or multiple subscripted inline math expressions on one line.

---

## 4. Code Quality & Pre-Commit Validation

Before committing or marking any task complete:

1. **Adapter & Hygiene Audit:** Confirm zero `# type: ignore` comments and zero untyped third-party imports (`open3d`, `labelme`, `PySide6`, `osgeo`, `shapely`, `matplotlib`, `skimage`, `pyproj`) exist anywhere in `raylabel/` outside `raylabel/_typed/`, and verify no hardcoded personal paths exist in docs or non-guarded test defaults.
2. **Full Local Gate (`pixi run check`):**
   - `pixi run lint-check` (`ruff check . && ruff format --check .`) — zero errors permitted.
   - `pixi run typecheck` (`pyright` strict across `raylabel/` and `tests/`) — zero errors or warnings permitted. Keep geometry math typed via `raylabel.types` (`Float64Array`, `Points2D`, `Points3D`, `BoolMask`).
   - `pixi run test` (`pytest -q`) — 100% passing suite required (including Rich ANSI-safe CLI assertions when `GITHUB_ACTIONS=true` / `FORCE_COLOR=1`, plus `test_helenenschacht_odm_loader_and_gates` when `odm_data_helenenschacht` is present).
3. If `README.md` or CLI options change, keep docstrings and `pixi.toml` `[tasks]` synchronized.

---

## 5. Fallacies Audit & Invariant Register (F1–F18)

Every logical, geometric, GUI, export, or CI fallacy below is covered by automated regression tests and must be preserved across future edits.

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
| **F13** | Clearing `flags["propagated"]` on Accept Triggering `O(K^2)` Re-Propagation Cascades | `raylabel/annotation/app.py`, `raylabel/annotation/raycaster.py` | Remediated |
| **F14** | Coarse Canvas Change Marking Untouched Propagated Shapes Edited/Accepted | `raylabel/annotation/app.py` | Remediated |
| **F15** | Dropping Live Labelme `AI-Mask` / Non-Polygon Shapes & Image Dimensions on Save | `raylabel/annotation/app.py`, `raylabel/annotation/sidecar.py`, `raylabel/_typed/shapes.py` | Remediated |
| **F16** | Conda `opencv` (`qt6-main`) vs PyPI `PySide6` Windows DLL Collision | `pixi.toml`, `raylabel/_typed/shapes.py` | Remediated |
| **F17** | Positional `_matches_file_search` Call Failing Under Labelme 7 (`image_path=` Kwarg) | `raylabel/annotation/app.py` | Remediated |
| **F18** | Rich CI ANSI Word-Boundary Breakage & Linux Conda/PyPI Dual-Qt6 Abort | `tests/test_cli_e2e.py`, `pixi.toml`, `.github/workflows/ci.yml` | Remediated |

### Key Remediation Invariants

- **F1–F2 (Projection & Raycasting Numerics):** Enforce monotonic radial distortion limits (polynomial derivative roots) while exposing `enforce_fov_domain: bool = True` for off-frame `ref_area`; damp Newton undistortion and propagate invalid masks; center Embree mesh vertices around a `float64` midpoint before `Float32` upload and unit-normalize ray directions.
- **F3–F4 (ODM Frame Fidelity):** Select the OpenSfM reconstruction with maximum shots, compute `fy` via `focal * w * (aspect_ratio or 1.0)` when `focal_y` is absent, match `UTM (?:zone )?(\d+)\s*([NS])` (plus `ETRS89`/`NAD83` northern-hemisphere guards), honor direct `.txt` coords files and explicit `0 0 0` offsets without falling back to `georef.json`, deduplicate cameras on full intrinsic tuples, and always forward `rec.project_frame` to `RaycastingEngine`.
- **F5–F8 (Propagation, Occlusion & Oblique Rectification):** Fast-reject off-screen projections by 2D AABB before casting reverse rays; clip near-plane-straddling polygons (computing `ref_area` over FOV-domain vertices when straddled so `1/z_near` does not blow up area ratio); bound occlusion epsilon; test masked interior samples to prevent chord-bridging across central occluders; copy rather than mutate `self.config` in `rectify_shape_on_target` while scoring dense edges over gradient magnitude and keeping template warping affine-aligned.
- **F9–F11 (3D Spatial Split & Mini-Map):** Combine masked interior and densified perimeter rays with MAD-filtered foreground depth for 3D object centroids (falling back to slice ground centroid, never airborne camera Z); store exact PCA mean `mu` in `SpatialSplitResult.axis_origin`; prune cross-split `IoMin > max_footprint_overlap` and multi-split 3D object clusters deterministically to `buffer/`; keep mini-map pan (`pan_offset_utm`) and cursor-anchored zoom in UTM meters, render selection centroids separately from boundary rings, and allow 6 px border hit-testing on click release.
- **F12–F18 (Canonical Sidecar, GUI State, DLL Hygiene & CI):** Store sidecars in one canonical directory; preserve `flags["propagated"] = True` on acceptance; snapshot vertex coordinates per shape ID before marking edits; round-trip Labelme `AI-Mask` (`other_shapes`) with exterior contour extraction via `skimage.measure.find_contours`; keep `opencv` out of Windows dependencies while locking Linux `conda-forge` `pyside6` alongside `qt6-main`; invoke `_matches_file_search(image_path=...)` by keyword; strip Rich ANSI escapes in CLI tests and verify headless Linux EGL/XKB deps in CI.
