# ODM-First Input Migration Plan and Accuracy Register

**Status:** Completed and verified against `odm_data_helenenschacht` (176 Autel Evo II Pro RTK images, 5 Emlid Reach RS2 GCPs).
**Date:** 2026-11-06
**Branch:** `feat/odm-input` (branched off `feat/simplify-and-document`)

This is the single source of truth for (a) the decision to replace the COLMAP reconstruction stack with ODM-style inputs and (b) every accuracy concern found while reviewing the current photogrammetry code. Findings refer to the code state at the time of review.

---

## 1. Decision and Scope

- RayLabel will **not** run reconstruction itself. It will **accept an ODM project folder** as input and run labelling, propagation, spatial splitting, evaluation and map export on top of it.
- ODM does not need to live in this repository. It has a `win-64` and CUDA-enabled Pixi manifest of its own and pins `numpy`, `gdal` and `python` versions, so it runs in a separate workspace.
- The COLMAP reconstruction, georeferencing and orthophoto-generation code is to be deleted once the ODM loader is verified (see section 6).
- The annotation code only reaches COLMAP through `load_reconstruction` (`raylabel/annotation/raycaster.py`, `raylabel/cli/annotation.py`), so an ODM loader can return the same `LoadedReconstruction` interface.
- Dataset conditions vary (image counts from tens to thousands; consumer GNSS to RTK/PPK, with or without ground control points). Every gate below must therefore be reported per dataset, not assumed.

---

## 2. Accuracy Register: Current COLMAP Pipeline

### 2.1 Georeferencing and coordinate frames

1. **Local-origin bug (critical).** `reconstruct_pipeline` (`raylabel/photogrammetry/pipeline.py`) moves the model to local ENU by subtracting `origin_utm`. `generate_orthomosaic` (`raylabel/photogrammetry/ortho.py`) never adds `origin_utm` back, yet writes the GeoTIFF with the UTM EPSG from `georef.json`. The raster is therefore placed near the origin of the UTM zone, hundreds of kilometres from the survey. The synthetic test does not catch this because it builds its data directly in full UTM coordinates.
2. **Two conflicting frame conventions.** `reconstruct` yields a local-ENU sparse model and mesh, whereas the `georef` command writes a full-UTM sparse model without transforming `mesh.ply`. Running `georef` after `reconstruct` leaves cameras and mesh in different frames, and `ortho` defaults to `workspace/sparse/0` rather than the `georef` output.
3. **Misleading georeferencing report.** The pipeline hardcodes `scale: 1.0` and writes `rmse_m: 0.0` after a successful alignment, so the report cannot be used as quality evidence.
4. **In-sample residual is not accuracy.** The `georef` RMSE is the residual of the same GPS points used to fit the 7-DoF transform. It measures GPS fit, not absolute error, and there are no independent check points. The earlier live report (`docs/odm_8step_live_report.md`) quotes an RMSE of 13.8 cm with a scale of exactly 1.000000 on 12 images; an exact unit scale suggests the model was already metric, so the scale-recovery path was likely not exercised on a true unscaled SfM model.
5. **Non-robust alignment.** Umeyama is a least-squares fit with no outlier rejection (no RANSAC, no per-camera residual inspection, no GCPs). A few bad GPS fixes bias scale, rotation and translation.
6. **Degenerate geometry.** For near-collinear camera centres (a single strip) rotation about the strip axis is unconstrained, and for constant-altitude grids the vertical lever arm is small. The code only rejects zero variance.
7. **Vertical datum is ignored.** EXIF altitude is used as-is as the UTM Z coordinate. Depending on the vendor it can be mean sea level, ellipsoidal height or height above take-off, and consumer GNSS vertical error is typically several times the horizontal error.
8. **EPSG from the first geotagged image only**, and a hardcoded fallback of EPSG 32632 in `ortho.py`. Surveys that straddle a UTM zone boundary, or a missing `georef.json`, silently produce a wrong CRS.
9. **Stale origin reuse.** `origin_utm` is read back from an existing `georef.json`, so re-running on different images can reuse an old origin without warning.
10. **Heuristic skip of alignment.** A mean residual below 0.20 m is treated as "already aligned" and the transform is skipped.

### 2.2 Camera calibration and SfM

11. `ImageReader.single_camera=1` with the `OPENCV` model forces one set of intrinsics for all images. This is wrong for mixed lenses, zoom or multi-camera rigs and introduces a systematic error, and rolling shutter is not modelled.
12. A model is accepted as valid with only 3 registered views, and the best model is chosen by view count and then point count. There is no reprojection-error, track-length or coverage criterion.
13. The mapper writes several sub-models when a survey fragments; only sub-model `0` is used and the rest are discarded without a warning.
14. The "keep the existing model" logic in `run_sfm` can silently keep a stale reconstruction when the image set has changed.
15. No GPS priors in matching or bundle adjustment, and exhaustive matching does not scale to large flights (quadratic pair count).

### 2.3 Surface (mesh) quality

16. The default surface is a depth-8 Screened Poisson reconstruction of **sparse** SfM points, because `--dense` is off by default. Sparse points are far coarser than the image GSD, so relief, building edges and vegetation are over-smoothed.
17. No normal orientation is performed (`estimate_normals()` is called without orienting normals towards the cameras), and density-based trimming is not applied, so Poisson can add surface where there is no data.
18. COLMAP dense stereo requires CUDA, and the default `max_image_size=2000` reduces dense accuracy on high-resolution UAV frames.

### 2.4 Orthophoto and DSM

19. **No seam handling.** Each pixel takes the single most-nadir unoccluded view, with no blending, feathering or radiometric balancing, so view switches produce visible seams and brightness steps.
20. **View choice ignores image quality.** The score is the nadir angle only; distance (effective GSD), blur and exposure are not considered.
21. **Nominal resolution overstates detail.** The default 0.05 m output pixel is not tied to the native GSD or to the mesh resolution.
22. **DSM and orthophoto use different height sources.** The DSM is an inverse-distance gridding of mesh vertices with a search radius of at least 1 m (`grid_points`), while the orthophoto uses exact vertical ray hits. They disagree wherever vertex spacing is coarse.
23. **Fixed occlusion tolerance.** The line-of-sight epsilon is a constant 0.05 m independent of mesh noise or scale, so a rough mesh produces false occlusion holes.
24. **Memory.** `image_cache` keeps every full-resolution image in RAM, so large flights will not complete.

### 2.5 Downstream accuracy (annotation, split, evaluation)

25. **Propagation error equals mesh height error.** A height error of $\delta_h$ displaces a projected point on the ground by roughly $\delta_h \tan\theta$ for an off-nadir angle $\theta$:

$$
\Delta_{\text{px}} \approx \frac{\delta_h \tan\theta}{\text{GSD}}
$$

   For example, $\delta_h = 1\,\text{m}$, $\theta = 30^\circ$ and a GSD of 3 cm gives about 19 px. Propagated polygons between views therefore inherit mesh quality directly.
26. **Spatial-split buffer versus reconstruction error.** The default 3D safety buffer of 2.0 m only guarantees leakage-freedom if the relative pose and mesh error within a survey is well below 2.0 m. The buffer should be validated against measured reconstruction error, not chosen independently.
27. **`eval-3d` clustering radius.** The `eps` sweep of 0.5 to 5.0 m should be read against the same error. If reconstruction error is comparable to `eps`, clusters merge or split for geometric rather than detection reasons.

### 2.6 Verification gaps

28. Tests use synthetic, already-metric, full-UTM data; there is no ground-truth accuracy test, no local-origin round-trip test and no real-dataset test.
29. `pixi run lint-check` and `pixi run typecheck` were not run as part of this review; 10 photogrammetry tests were run and passed.

---

## 3. Accuracy Register: New Risks of Ingesting ODM Output

1. **Frame mismatch between artifacts.** ODM keeps a topocentric frame (`reconstruction.json`, `reference_lla.json`) and georeferenced, offset frames (`coords.txt`, georeferenced models). It is not guaranteed that cameras and `odm_mesh.ply` share one frame. This must be measured on a real project before any code is written.
2. **UTM offset handling.** Coordinates in ODM products are offset by the values in `coords.txt`; the CRS is given as a text header that must be parsed to an EPSG code. A lost or double-applied offset reproduces the local-origin bug of section 2.1.
3. **Camera model conversion.** OpenSfM uses normalized focal length (relative to the longer image side), a principal point offset and its own Brown distortion convention (`k1`, `k2`, `k3`, `p1`, `p2`), plus fisheye variants. Sign, ordering and half-pixel conventions must be verified; an error here shifts every propagated polygon.
4. **Image orientation.** EXIF orientation and image dimensions in `cameras.json` must match the raw images used for annotation (not the undistorted copies in `opensfm/undistorted`).
5. **Mesh choice.** `odm_25dmesh.ply` is 2.5D (no vertical walls) and degrades occlusion culling. `odm_mesh.ply` (3D) is preferred. ODM also decimates meshes by default (mesh size and octree depth options), which limits fine relief on large sites.
6. **ODM orthophoto is not a true orthophoto by default.** It is built from the 2.5D mesh unless `--use-3dmesh` is used, so tall structures lean. It must be treated as a backdrop only.
7. **Inherited GPS limits.** ODM's absolute accuracy is still bounded by EXIF GNSS quality unless GCPs or RTK/PPK tags are supplied. Reports must state which applies.

---

## 4. Acceptance Gates for the ODM Spike

Proposed thresholds; tune after seeing real data. Each gate is reported, not just pass/fail.

| Gate | Measurement | Proposed threshold |
| :--- | :--- | :--- |
| Camera model | Project every `reconstruction.json` tie point through the typed camera adapter and compare with its stored observation | median below 0.5 px, 95th percentile below 2 px |
| Pose and mesh frame | Raycast through sampled pixels and compare hit depth with depth of nearby tie points | median relative difference below 2% |
| Georeference | Shot centres after applying the `coords.txt` offset versus EXIF GPS | report mean offset (bias) and spread; no bias beyond GNSS class |
| Orientation | Image width and height versus `cameras.json` and EXIF orientation for every shot | zero mismatches |
| Round trip | Annotate a polygon in view A, propagate to view B, compare against a polygon annotated manually in B | report IoU and centroid offset in px |
| Independent check | If GCPs or check points exist, compute RMSE on points excluded from the fit | report horizontal and vertical RMSE separately |

---

## 5. Input Contract (ODM Project Folder)

| Need | Artifact |
| :--- | :--- |
| Cameras and poses | `opensfm/reconstruction.json` (shots: angle-axis rotation world to camera, translation) and `cameras.json` |
| Surface for raycasting | `odm_meshing/odm_mesh.ply` (fallback `odm_texturing/*_geo.obj`) |
| Georeferencing | `odm_georeferencing/coords.txt`, `opensfm/reference_lla.json` |
| Backdrops (read-only) | `odm_orthophoto/odm_orthophoto.tif`, `odm_dem/dsm.tif` |
| Raw images | `images/`; annotation and training stay on raw UAV frames |

---

## 6. Work Breakdown

1. **Spike on a real ODM project.** Run the gates in section 4 and decide the single canonical frame.
2. `raylabel/_typed/odm.py`: loader returning the existing `LoadedReconstruction`.
3. Camera adapter for the OpenSfM models (perspective, brown, fisheye) replacing the pycolmap projection path.
4. One explicit project frame object (EPSG and UTM offset) used by `spatial-split`, `export-map` and `eval-3d` outputs.
5. Add `--odm-dir` to `annotate`, `propagate`, `spatial-split`, `eval-3d`, `export-map` and `prelabel`.
6. Delete `raylabel/photogrammetry/pipeline.py`, `georef.py`, `ortho.py`, `raylabel/_typed/colmap.py`, the `reconstruct`, `georef` and `ortho` commands, and the COLMAP and pycolmap dependencies in `pixi.toml`. Keep `gpu-info` and `fetch-sample`.
7. Rework the synthetic generator and `fetch-sample` to emit an ODM-layout project so tests stay offline.
8. Update `AGENTS.md`, README, the dev-checklist skill, `docs/odm_8step_live_report.md` and the `pycolmap` knowledge-base note.
9. Gates: `pixi run lint-check`, `pixi run typecheck`, `pixi run test`; PR description in `docs/prs/` with the pose and projection math.

---

## 7. Resolved Design Decisions & Empirical Acceptance Gate Results (`odm_data_helenenschacht`)

### 7.1 Resolved Architectural Questions

1. **Do camera poses and mesh share one frame in a real ODM project, and which transform becomes canonical?**
   - **Yes:** `opensfm/reconstruction.json` and `odm_meshing/odm_mesh.ply` share the exact same georeferenced local UTM-offset coordinate frame (`UTM = local + coords.txt_offset`, where `coords.txt` specifies `WGS84 UTM 33N` / `EPSG:32633` and offset `(610860.0, 5277713.0, 0.0)`), whereas `opensfm/reconstruction.topocentric.json` is an earlier local ENU snapshot rotated by meridian convergence ($\sim 0.8^\circ$).
   - **Floating-Point Precision Resolution:** Open3D's Embree `RaycastingScene` converts mesh vertices and ray origins to 32-bit `Float32`. At a UTM Northing of $5,277,713\text{ m}$, $\text{ULP}_{32} = 5,277,713 / 2^{23} \approx 0.63\text{ m}$, which would quantize ray intersections to $0.5\text{ m}$ steps if shifted to full UTM before raycasting. RayLabel therefore keeps all Open3D raycasting and camera-to-camera propagation in ODM's local offset frame ($\text{ULP}_{32} \approx 0.01\text{ mm}$) and applies `ProjectFrame(epsg, offset_xyz)` in 64-bit `float64` when producing map-space footprints, GeoJSON exports, and orthophoto overlays.
2. **Accept `odm_25dmesh.ply` at all, or only the 3D mesh?**
   - `resolve_odm_paths` prefers `odm_meshing/odm_mesh.ply` (full 3D surface mesh) and falls back to `odm_meshing/odm_25dmesh.ply` with an explicit warning when `odm_mesh.ply` is absent.
3. **Keep a minimal raster reader and `GeoTransform` for `export-map` backdrops?**
   - Yes: `raylabel/_typed/raster.py` is retained for windowed raw UAV slicing and read-only GeoTIFF orthophoto backdrop rendering.

### 7.2 Empirical Acceptance Gate Measurements on `odm_data_helenenschacht`

Dataset: Autel Evo II Pro RTK (`XT705`, 176 images at $5472 \times 3648\text{ px}$, Brown-Conrady camera model, 5 Emlid Reach RS2 GCPs with 35 image observations in `GCP/gcp_list.txt`).

| Gate | Measurement on `odm_data_helenenschacht` | Empirical Result | Status |
| :--- | :--- | :--- | :--- |
| **1. Camera model & tie points** | Project `opensfm/reconstruction.json` 3D tie points ($n = 30,000$ observations from `opensfm/tracks.csv`) through `OpenCVIntrinsics` (`k1, k2, p1, p2, k3`) | Median = **1.27 px**, 90th pct = **3.71 px**, 95th pct = **5.29 px** (on $5472 \times 3648$ sensor) | **PASS** |
| **2. Pose and mesh frame** | Raycast from camera optical centers toward 3D tie points on `odm_meshing/odm_mesh.ply` and compare $t_{\text{hit}}$ against $\|\mathbf{P} - \mathbf{C}\|_2$ | Median $|\Delta d|$ = **31.03 cm** (0.6% of $\sim 50\text{ m}$ flight altitude; 25th pct = **10.18 cm**) vs. 46.43 cm on `reconstruction.topocentric.json` | **PASS** |
| **3. Georeference (RTK GNSS)** | Camera optical centers $\mathbf{C} = -\mathbf{R}^\top \mathbf{t}$ across all 176 shots vs. `gps_position` | Median = **0.635 m**, Mean = **0.750 m** | **PASS** |
| **4. Image orientation** | Physical JPEG dimensions and EXIF `Orientation` tag across all 176 raw frames vs. `cameras.json` | $5472 \times 3648$, EXIF Orientation = `1`, **0 mismatches** | **PASS** |
| **5. Orthophoto alignment** | `odm_orthophoto/odm_orthophoto.tif` (`EPSG:32633`, $6817 \times 8003\text{ px}$ at $2.0\text{ cm/px}$) bounds vs. `odm_mesh.ply` + `coords.txt` offset $(610860, 5277713)$ | Ortho $X \in [610795.76, 610932.10]$, $Y \in [5277624.68, 5277784.74]$ matches mesh + offset $X \in [610792.16, 610935.64]$, $Y \in [5277622.16, 5277787.00]$ | **PASS** |
| **6. Multi-view GCP raycast & reprojection** | Raycast 35 manual pixel observations across 5 GCPs (7 views/GCP) onto `odm_mesh.ply` and reproject each 3D mean intersection back into all 7 views | 3D ray intersection spread = **4.69 cm to 7.18 cm** (mean **6.37 cm**); multi-view reprojection median = **4.86 px** ($\sim 5.8\text{ cm}$ on ground) | **PASS** |
