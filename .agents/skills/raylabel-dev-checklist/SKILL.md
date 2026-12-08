---
name: raylabel-dev-checklist
description: >-
  Verification checklist and architectural patterns for modifying RayLabel's CLI commands,
  3D raycast propagation, canonical Labelme sidecars, GUI widgets, or slice-direct 3D dataset export.
---

# RayLabel Development & Invariant Checklist

Use this skill when modifying or extending RayLabel's photogrammetry loading, 3D raycast annotation propagation, Labelme GUI integration, or slice-direct 3D dataset export pipelines.

## 1. Unified 3D Spatial Export & Leakage Prevention (`raylabel/export/`)
- Always use `compute_slice_grid`, `validate_raw_uav_images`, and `clip_polygons_to_slice` from `raylabel.export.grid` and `compute_slice_spatial_split` / `export_dataset` from `raylabel.export`.
- Guard raw UAV perspective inputs via `validate_raw_uav_images(images_dir)` (`is_derived_geo_raster`) so orthophotos and DSMs/DEMs never enter exported image tiles.
- Enforce both cross-split ground footprint isolation (`IoMin <= max_footprint_overlap`) and 3D annotated object isolation (`link_id` + `object_cluster_eps_m`), diverting conflicting, buffer-zone, and off-mesh (`< 3` hits) slices into `images/buffer/`.
- Respect `--verified-only` default (`True`): only export manual shapes (`not p.is_candidate`) and explicitly accepted propagated shapes (`flags.accepted == True`).

## 2. Single Canonical Sidecar Resolution (`raylabel/annotation/sidecar.py`)
- Always use `resolve_annotations_dir`, `resolve_sidecar_path`, `discover_sidecar_paths`, `load_sidecar`, and `write_sidecar` instead of duplicating path lookup or writing dual-folder mirrors.
- Respect `TaskMode = Literal["auto", "segmentation", "bbox"]` during annotation/propagation (`auto` preserves `"rectangle"` vs `"polygon"` per shape) and `TaskType = Literal["segmentation", "bbox"]` during dataset export.
- Preserve non-polygon/non-rectangle Labelme items (`mask`, `point`, `line`, `circle`, `linestrip`) in `sidecar.other_shapes` and extract exterior contours from `mask` shapes via `Sidecar.extractable_polygons()`.

## 3. ODM Project Resolution & Three-Command CLI (`raylabel/cli/`)
- Always resolve ODM project directories via `resolve_odm_paths`, `load_reconstruction`, and `ProjectFrame` from `raylabel._typed.odm`.
- Keep Open3D/Embree raycasting in ODM's local offset frame and apply `engine.project_frame` (`to_utm_xyz`, `to_utm_vec3`, `to_utm_bounds_xy`) in `float64` when exporting UTM footprints, GeoJSONs, and orthophoto backdrops.
- Keep all CLI surface strictly limited to the three commands (`annotate`, `propagate`, `export`) across `raylabel/cli/` (`_common.py`, `annotation.py`, `export.py`, `__init__.py`), and update both `README.md` and `pixi.toml` `[tasks]` if flags change.

## 4. Labelme GUI, Mini-Map & DLL Hygiene (`raylabel/_typed/labelme_gui.py`, `raylabel/_typed/minimap_widget.py`, `raylabel/annotation/app.py`)
- Register custom `QDockWidget` actions in `window._menus.view` and re-capture `window._default_state = window.saveState()` after setup.
- Keep RayLabel actions on a dedicated secondary toolbar row (`addToolBarBreak`) with `Delete / Clear ▾` (`InstantPopup`) and the `combo_raylabel_rectify_mode` selector (`none`, `depth`, `depth+patch`).
- Keep `A` and `D` unbound for Previous/Next Image; bind `P` (propagate), `V` / `Shift+V` (accept selected / all), and `R` (rectify selected). Invoke Labelme's `_matches_file_search(image_path=...)` by keyword.
- Preserve `flags["propagated"] = True` alongside `flags["accepted"] = True` on verification, and diff per-shape vertex snapshots by `id(shape)` in `_on_shape_action`.
- Do not add `opencv` to Windows `pixi.toml` dependencies (`qt6-main` collides with PyPI `PySide6`); use `skimage.measure.find_contours` inside `raylabel/_typed/shapes.py`.

## 5. Pre-Commit Validation
1. Verify zero `# type: ignore` comments and zero untyped third-party imports (`open3d`, `labelme`, `PySide6`, `osgeo`, `shapely`, `matplotlib`, `skimage`) exist outside `raylabel/_typed/`.
2. Run `pixi run check` (`lint-check`, `typecheck`, `test`) — zero errors permitted.
