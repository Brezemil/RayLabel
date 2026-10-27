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
- **DINOv3-First SSL & GPU Tiers:** Auto-detect VRAM (`--gpu-tier` override) across `cpu`, `lt2` (<2 GB), `lt4` (<4 GB), `lt8` (<8 GB), `lt12` (<12 GB), `lt16` (<16 GB). Primary backbone is DINOv3 (`transformers` with `HF_TOKEN` from environment); `<2 GB` distills frozen DINOv3 ViT-S/16 into a YOLO-n student (or falls back to YOLO-n / torchvision backbone when `HF_TOKEN` is absent). Isolate `ultralytics` (AGPL-3.0) in the optional `yolo` Pixi feature.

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
