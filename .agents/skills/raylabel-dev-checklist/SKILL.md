---
name: raylabel-dev-checklist
description: >-
  Verification checklist and architectural patterns for adding or modifying CLI commands,
  spatial-split consumers, sidecar I/O, and DINOv3 backbones in RayLabel.
---

# RayLabel Development & Invariant Checklist

Use this skill when modifying or extending RayLabel's photogrammetry, annotation propagation, spatial splitting, active learning, or evaluation pipelines.

## 1. Spatial Split & Leakage Prevention
- Never parse `spatial_split.json` with raw `json.loads(...)` key lookups.
- Always load the manifest via `load_spatial_split(split_file)` from `raylabel.training.spatial_split`.
- Use `manifest.images_for_split(split)` or `manifest.active_images(split)` to filter views, and always filter out polygon indices listed in `manifest.excluded_shape_indices`.

## 2. Sidecar Discovery & Dual-Folder Syncing
- Use `resolve_view_key`, `resolve_sidecar_path`, `discover_sidecar_paths`, and `sync_save_sidecar` from `raylabel.annotation.sidecar`.
- Ensure both `"polygon"` ($\ge 3$ vertices) and `"rectangle"` ($2$ corner vertices) shapes are handled when `--task-type bbox` is active.

## 3. Raw-UAV Perspective Imagery Guard
- Always call `is_derived_geo_raster(path)` from `raylabel.slicing.slicer` (or `validate_raw_uav_images`) before training, slicing, prelabeling, auditing, or evaluating.

## 4. ODM Project Resolution & Modular CLI Architecture (`raylabel/cli/`)
- Always resolve ODM project directories via `resolve_odm_paths`, `load_reconstruction`, and `ProjectFrame` from `raylabel._typed.odm`.
- Keep Open3D raycasting in ODM's local offset frame and apply `engine.project_frame` (`to_utm_xyz`, `to_utm_vec3`, `to_utm_bounds_xy`) in `float64` when exporting map-space footprints, GeoJSONs, and orthophoto backdrops.
- Place CLI commands in their respective domain module under `raylabel/cli/` (`photogrammetry.py`, `annotation.py`, `training.py`, `evaluation.py`) using the shared `app` and `console` from `raylabel/cli/_common.py`.
- Re-export any new command function in `raylabel/cli/__init__.py` (`__all__`) to maintain backward compatibility.
- Whenever adding or modifying CLI commands or flags, update both the Quick Reference tables at the top of `README.md` and the `[tasks]` table in `pixi.toml`.

## 5. Labelme GUI Dock, Toolbar & Shortcut Invariants (`raylabel/_typed/labelme_gui.py`)
- Register any custom `QDockWidget` (`toggleViewAction()`) in Labelme's `&View` menu (`window._menus.view`) and re-capture `window._default_state = window.saveState()` after adding docks/toolbars so `View -> Reset Layout` preserves them.
- Keep RayLabel toolbar actions on a dedicated secondary toolbar row (`window.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)`) with compact `iconText` labels and group destructive operations under the `Delete / Clear ▾` `QToolButton` (`InstantPopup`) to prevent `...` toolbar overflow.
- Never bind single-key shortcuts `A` or `D` to custom actions (Labelme reserves `A`/`D` for Previous/Next Image); use `V` and `Shift+V` for candidate shape verification and `R` for on-demand single-shape oblique rectification (`Rectify (R)`).
- Keep the oblique rectification mode selector (`combo_raylabel_rectify_mode`: `none`, `depth`, `depth+patch`) synchronized with `engine.config.rectify_mode`, defaulting to `"none"` so rectification is always optional and toggleable.
- Ensure all auto-verification paths (including `audit-labels --auto-correct`) set `flags["accepted"] = True` and preserve `p.accepted` shapes during `prelabel`.

## 6. Pre-Commit Validation
1. Verify zero `# type: ignore` comments exist outside `raylabel/_typed/`.
2. Run `pixi run lint-check` (Ruff lint & format).
3. Run `pixi run typecheck` (Pyright strict mode).
4. Run `pixi run test` (Pytest suite).
