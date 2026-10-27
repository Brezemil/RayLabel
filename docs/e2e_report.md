# RayLabel: End-to-End Verification Report

**Date:** 2026-10-27  
**Platform:** Windows 11 (`win-64`)  
**Repository Branch:** `feat/cli-and-e2e`  

---

## 1. Hardware Profile & GPU Tier Resolution

RayLabel was executed and verified on the local host machine:

| Metric | Detected Value | RayLabel Tier Mapping |
| :--- | :--- | :--- |
| **GPU Model** | NVIDIA GeForce MX550 | Entry-level mobile dedicated CUDA GPU |
| **Total VRAM** | 2,047.8 MiB (~2.00 GiB) | Headroom boundary < 2.25 GiB |
| **Free VRAM** | 1,570.1 MiB | Sufficient for fp16 inference and lightweight student training |
| **CUDA Acceleration** | Enabled (`torch.cuda.is_available() == True`) | Device 0 |
| **Resolved GPU Tier** | **`lt2`** | Mode: `distill` (Frozen fp16 DINOv3 ViT-S/16 teacher $\to$ YOLO-n / MobileNet student) |

The CLI command `python -m raylabel gpu-info` correctly detected the hardware parameters and printed the 6-tier execution profile table:

```
RayLabel Hardware Profile
  Device Name:    NVIDIA GeForce MX550
  CUDA Available: Yes
  VRAM:           1570.1 / 2047.8 MiB
  Resolved Tier:  lt2
```

---

## 2. Test Suite Execution & Verification Summary

The complete test suite was executed using Pytest:

```bash
pixi run test
```

### Results Breakdown
- **Total Tests:** 78 passed, 0 failed, 0 skipped
- **Pass Rate:** **100%**

| Test Module | Description | Test Count | Status |
| :--- | :--- | :---: | :---: |
| `tests/test_geometry_and_camera.py` | COLMAP projection, distortion, camera centers, look_at matrix math | 14 | **PASSED** |
| `tests/test_raycaster.py` | Ray-mesh intersection, reverse line-of-sight occlusion, cyclic edge runs | 13 | **PASSED** |
| `tests/test_slicing_and_sidecar.py` | SAHI grid tiling, Shapely polygon clipping, COCO export, sidecars | 18 | **PASSED** |
| `tests/test_tiers.py` | VRAM boundary detection, profile resolving, memory headroom calculations | 7 | **PASSED** |
| `tests/test_ssl.py` | DINOv3 loading, student backbones, SimCLR, DINO multi-crop, KoLeo loss | 9 | **PASSED** |
| `tests/test_active_learning.py` | Supervised tile datasets, segmentation head, sliding inference, auditing | 13 | **PASSED** |
| `tests/test_cli_e2e.py` | Complete end-to-end CLI workflow execution from synthetic survey to active learning loop | 4 | **PASSED** |
| **Total** | | **78** | **PASSED** |

---

## 3. Code Quality & Pre-Commit Validation

### Ruff Linter & Formatter (`pixi run lint-check`)
- **Ruff Check:** Passed with 0 errors across all Python files.
- **Ruff Format:** All Python files formatted with 100-character line length according to PEP 8 standards.
- **PEP 8 Naming:** Projective geometry matrix variables (`R`, `K`, `P`, `T`, `N`) cleanly ignored via `tool.ruff.lint.pep8-naming`.

### Pyright Strict Mode (`pixi run typecheck`)
- **Type Checking Mode:** Strict (`typeCheckingMode = "strict"`).
- **Errors:** 0 errors
- **Warnings:** 0 warnings
- **Informations:** 0 informations
- **Rule Adherence:** All photogrammetry and geometry math strictly typed with NumPy NDArray float64 aliases; untyped third-party libraries (`open3d`, `pycolmap`, `osgeo.gdal`, `labelme`, `sahi`, `lightly`) strictly confined behind `raylabel/_typed/` adapters.

---

## 4. End-to-End Pipeline & Active-Learning Verification Workflows

The test suite exercises two extensive end-to-end CLI pipelines:

### Workflow A: Core Photogrammetry & SSL Retrieval Pipeline (`test_cli_pipeline_e2e`)
1. **`fetch-sample`**: Generated a synthetic aerial survey dataset with 6 camera views (320×320 px), procedural terrain mesh, elevated building, WGS84 EXIF GPS tags, COLMAP sparse reconstruction, and ground-truth Labelme polygon annotation on the roof.
2. **`georef`**: Read EXIF GPS tags from all 6 images, converted coordinates to UTM Zone 32N (EPSG 32632), aligned camera centers to UTM via Umeyama similarity transform, and generated `georef.json` ($s=1.0$).
3. **`ortho`**: Cast vertical nadir rays from an elevated plane across the GeoGrid, tested line-of-sight occlusion against all 6 camera views, bilinearly sampled RGB colors from the most-nadir unoccluded view, and wrote `dsm.tif` and `orthophoto.tif` (Cloud-Optimized GeoTIFF).
4. **`propagate`**: Densified the building roof polygon (12 px step), raycast onto the mesh, culled occluded vertices via reverse LOS rays ($t_{\text{hit}} \ge D - \epsilon$), clipped against viewport bounds with Shapely, simplified via Douglas-Peucker (1.0 px tolerance), and propagated annotations to overlapping camera views.
5. **`slice`**: Decomposed the aerial frames into multi-scale tile pyramids (160×160 and 256×256 pixels) with 20% overlap, clipping polygons and outputting tile-local Labelme JSON sidecars and a unified `coco.json`.
6. **`train-ssl`**: Ran 1 epoch of DINOv3 knowledge distillation into a lightweight student model on CPU with batch size 4, successfully saving `backbone.pt` and `embeddings.pt`.
7. **`similar`**: Queried `embeddings.pt` using a tile image and retrieved top-3 nearest neighbor tiles ranked by cosine similarity, verifying top match identity with similarity score $\approx 1.0000$.

### Workflow B: Iterative Active-Learning & Raw UAV Training Invariant Pipeline (`test_cli_iterative_active_learning_workflow`)
1. **Raw UAV Input Invariant Verification**: Verified that passing an orthophoto-only directory to `raylabel slice` or `raylabel train-ssl` fails cleanly with an explicit error explaining that model training must strictly use raw UAV perspective frames, prohibiting orthophotos and DSMs.
2. **Orthophoto-to-UAV Raycast Propagation**: Propagated seed polygon annotations from orthophoto coordinates onto raw UAV images via vertical surface raycasting and reverse LOS culling (`raylabel propagate --ortho`).
3. **Iteration-1 Supervised Training**: Sliced the labeled raw UAV subset and trained a supervised segmentation model (`raylabel train-model --epochs 3`).
4. **Semi-Supervised Pre-Labeling**: Pre-labeled the remaining unlabeled raw UAV images with sliding-window inference and 3D raycast multi-view consensus (`raylabel prelabel --mesh --colmap-dir`).
5. **False-Positive & False-Negative Auditing**: Injected a synthetic false-positive polygon on background terrain; ran `raylabel audit-labels --flag-only`, successfully verifying that `audit_report.json` was generated and flagged the FP candidate; then executed `raylabel audit-labels --auto-correct`, verifying that the bogus polygon was pruned and verified shapes retained.
6. **Iteration-2 Model Retraining**: Re-sliced the full, verified raw UAV dataset and successfully executed Model Iteration 2 training (`raylabel train-model`).
