# RayLabel: Technical Repository Audit & Quality-of-Life (QoL) Roadmap

**Document Status:** Complete Engineering Audit & Product Roadmap  
**Target Version:** RayLabel 0.1.0+ (Post-ODM Migration)  
**Scope:** GUI Usability, Active Learning Pipeline, Sidecar Synchronization, Photogrammetry Georeferencing, Exception Safety, and Developer Ergonomics.

---

## Executive Summary

Following the architectural migration to an **OpenDroneMap (ODM) First** contract ([`odm_input_migration_plan.md`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/docs/odm_input_migration_plan.md)), RayLabel establishes an end-to-end pipeline linking raw perspective UAV camera imagery, 3D Embree raycasting over local triangulated relief meshes (`odm_meshing/odm_mesh.ply`), leakage-free 3D spatial splitting, multi-scale offline tile slicing (SAHI), foundation model distillation (Meta DINOv3), and 3D DBSCAN multi-view consensus evaluation.

This engineering audit examines the entire codebase to:
1. Document the **resolved GUI and workflow issues** completed in the current branch.
2. Uncover **actionable bugs and edge cases** across active learning, headless propagation, sidecar serialization, coordinate reference parsing, and exception management.
3. Establish a prioritized, high-impact **Quality-of-Life (QoL) roadmap** tailored to drone annotators, GIS specialists, and aerial computer vision practitioners.

---

## 1. Resolved GUI & Workflow Issues (Fixed in Current Branch)

The interactive annotation environment extends [Labelme](https://github.com/labelmeai/labelme) via [`raylabel/_typed/labelme_gui.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/_typed/labelme_gui.py) and [`raylabel/annotation/app.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/app.py) without vendoring third-party source. Three significant operational bottlenecks were identified and resolved in the current feature branch:

### 1.1 `Orthophoto & Overlapping Views` Dock Toggle & Layout Reset Preservation
- **Issue & Symptom:** When users closed the interactive Orthophoto Mini-Map dock widget or selected Labelme's **View -> Reset Layout**, the mini-map dock was permanently hidden and could not be recovered without restarting the application. Furthermore, the dock widget did not register an action in Labelme's primary **View** menu.
- **Root Cause:** Labelme constructs its dock layout during `MainWindow.__init__` and saves a reference snapshot `window._default_state = window.saveState()`. Because RayLabel's [`setup_minimap_dock`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/_typed/labelme_gui.py#L486-L501) runs after Labelme's initialization, the dock was absent from `_default_state`. When **Reset Layout** restored `_default_state`, the mini-map dock was stripped from the window's dock hierarchy. In addition, `minimap_dock.toggleViewAction()` was never appended to Labelme's `view_menu`.
- **Resolution:** 
  1. RayLabel retrieves Labelme's **View** menu (`window.view_menu` or finding `&View` in `window.menuBar()`) and appends `minimap_dock.toggleViewAction()`, allowing users to show or hide the mini-map pane at any time.
  2. Immediately after adding `minimap_dock` via `window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, minimap_dock)`, RayLabel re-captures `window._default_state = window.saveState()`, ensuring that **Reset Layout** cleanly preserves the mini-map dock geometry and docking position.

### 1.2 Toolbar Ellipsis Overflow Elimination via Dedicated Toolbar Row & Action Consolidation
- **Issue & Symptom:** On laptops and standard 1080p displays, adding RayLabel actions with explicit text (e.g., `"Auto-Propagate Mode"`, `"Propagate Labels to Other Views"`, `"Accept Propagated Shape (Verified)"`, `"Accept All Propagated Shapes on Image"`, `"Delete Linked Propagated Shapes"`) caused the main window toolbar to overflow. The rightmost actions collapsed into an ellipsis menu button (`...`), hiding critical propagation and verification controls during annotation.
- **Root Cause:** All Labelme default tools (`Open`, `Next Image`, `Prev Image`, `Save`, `Create Polygons`, `Zoom In`, `Zoom Out`) shared a single horizontal toolbar row with RayLabel's actions. The cumulative minimum width exceeded 1600 pixels.
- **Resolution:**
  1. **Secondary Toolbar Row:** RayLabel invokes `window.addToolBarBreak()` prior to adding `window.addToolBar("RayLabel")`, creating a dedicated secondary toolbar row positioned directly above the canvas.
  2. **Compact Shorthand Labels:** Action button text was trimmed to concise operator labels: `Auto-Prop`, `Auto-Accept`, `Propagate (P)`, `Accept (V)`, and `Accept All (Shift+V)`.
  3. **Unified `Delete / Clear ▾` Dropdown:** Destructive actions (`Delete Linked Shapes`, `Clear Unedited Propagated`, `Clear All Propagated`) were consolidated into a single `QToolButton` with `setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup)`, preventing clutter while keeping dataset-wide cleanup accessible.

### 1.3 Conflict-Free Keyboard Shortcuts: `V` / `Shift+V` Verification vs. `A` / `D` Navigation
- **Issue & Symptom:** Pressing `A` to accept a candidate propagated polygon shape inadvertently triggered Labelme's built-in `open_prev` action, causing the canvas to switch to the previous image instead of confirming the selected label.
- **Root Cause:** Labelme binds `A` to navigate to the previous image and `D` to navigate to the next image (`self.actions.open_prev` and `self.actions.open_next`). Binding RayLabel's single-shape acceptance action to `Qt.Key.Key_A` created a direct Qt shortcut collision.
- **Resolution:**
  1. Re-bound candidate shape verification to `V` (`Accept (V)`) for the selected shape and `Shift+V` (`Accept All (Shift+V)`) for all candidate shapes on the active image.
  2. Left `A` and `D` completely pristine, allowing fluid back-and-forth image navigation across the survey.

---

## 2. Codebase Bug & Edge-Case Audit (Identified & Patched in Current Branch)

A comprehensive code inspection revealed seven actionable bugs and edge cases across `raylabel/`, all of which have been patched in the current branch alongside this audit:

```mermaid
flowchart TD
    subgraph AuditFindings["Codebase Audit Findings by Subsystem"]
        AL["2.1 Active Learning: Verified Shape Stripping & Non-standard Flag Mutation"]
        DualSidecar["2.2 Sidecar I/O: Ad-Hoc Folder Mirroring instead of sync_save_sidecar"]
        Headless["2.3 Headless Annotation: launch_app Drops Ortho & Task Type"]
        ZeroDims["2.4 Canvas Serialization: Zero Width/Height in Fresh Sidecars"]
        Coords["2.5 Georeferencing: False WGS84 Assumption on Non-Standard Datums"]
        Exceptions["2.6 Error Handling: Silent Exception Swallowing in Minimap & Raycaster"]
        PixiTasks["2.7 Build / Environment: Stale Pre-ODM Tasks in pixi.toml"]
    end
```

---

### 2.1 Active Learning: Flag Inconsistency & Accidental Shape Stripping

**Location:** [`raylabel/training/active_learning.py` lines 763–786](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L763-L786) and [lines 1178–1180](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L1178-L1180)

#### Finding A: Premature Deletion of User-Verified Prelabels in `prelabel_dataset`
In [`prelabel_raw_images`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L763-L786):
```python
has_manual = any(not p.propagated and not p.flags.get("prelabeled", False) for p in sc.polygons)
if config.only_unlabeled and has_manual:
    sidecars[img_p.name] = (sc_p, sc)
    continue

# ... predict shapes ...

if pred_shapes:
    sc.polygons = [p for p in sc.polygons if not p.flags.get("prelabeled", False)] + (pred_shapes)
```

**Root Cause:**
1. If `--only-unlabeled` is `False` (or if an image has only propagated or previously prelabeled shapes), `[p for p in sc.polygons if not p.flags.get("prelabeled", False)]` unconditionally deletes all polygons containing `"prelabeled": True`. If an annotator reviewed that image in the GUI and verified an AI prelabel using `V` (which sets `flags["accepted"] = True`), the shape **still contains** `"prelabeled": True` in its dictionary unless the key was deleted. As a result, running `prelabel` re-strips previously verified human work!
2. In `has_manual`, checking `not p.propagated` causes human-accepted propagated shapes (`p.accepted == True` and `p.propagated == True`) to be treated as non-manual. Consequently, `has_manual` returns `False`, causing images with accepted 3D propagated annotations to be erroneously re-predicted when `--only-unlabeled` is `True`.

**Recommended Fix:**
Check `p.accepted` in both filters:
```python
# A shape is manual/confirmed if accepted == True or if it is neither propagated nor prelabeled
has_confirmed = any(
    p.accepted or (not p.propagated and not p.flags.get("prelabeled", False)) for p in sc.polygons
)
if config.only_unlabeled and has_confirmed:
    sidecars[img_p.name] = (sc_p, sc)
    continue

# When updating predictions, preserve any shape that has been verified/accepted
if pred_shapes:
    sc.polygons = [
        p for p in sc.polygons if p.accepted or not p.flags.get("prelabeled", False)
    ] + pred_shapes
```

---

#### Finding B: Flag Contract Violation in `audit_dataset` Auto-Correction
In [`audit_dataset_labels`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L1178-L1180):
```python
if p.flags.get("audit_fn_candidate", False) or p.flags.get("prelabeled", False):
    p.flags = {"verified": True}
    if "audit_reason" in p.extra:
        del p.extra["audit_reason"]
    corrected_shapes += 1
    surviving.append(p)
```

**Root Cause:**
Setting `p.flags = {"verified": True}` violates the RayLabel flag contract:
- Throughout [`raylabel/annotation/sidecar.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/sidecar.py), [`raylabel/_typed/labelme_gui.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/_typed/labelme_gui.py), and [`raylabel/annotation/app.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/app.py), candidate verification is governed strictly by `p.accepted` (which evaluates `bool(self.flags.get("accepted", False))`).
- Because `audit_dataset` sets `"verified": True` instead of `"accepted": True`, `p.accepted` evaluates to `False`. When opened in `raylabel annotate`, the auto-corrected shapes continue to be rendered with dashed outlines (`Qt.PenStyle.DashLine`), and the image list filter still classifies them as `Unconfirmed Propagated / AI`!

**Recommended Fix:**
Mutate flags according to the canonical contract:
```python
if p.flags.get("audit_fn_candidate", False) or p.flags.get("prelabeled", False):
    p.flags["accepted"] = True
    p.flags.pop("prelabeled", None)
    p.flags.pop("audit_fn_candidate", None)
    p.flags.pop("audit_fp_candidate", None)
    p.extra.pop("audit_reason", None)
    corrected_shapes += 1
    surviving.append(p)
```

---

### 2.2 Sidecar I/O: Ad-Hoc Folder Mirroring Instead of `sync_save_sidecar`

**Location:** [`raylabel/training/active_learning.py` lines 842–853](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L842-L853) and [lines 1188–1198](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/active_learning.py#L1188-L1198)

```python
for sc_p, sc in sidecars.values():
    write_sidecar(sc_p, sc)
    if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
        alt_p = config.images_dir.parent / "annotations" / sc_p.name
        write_sidecar(alt_p, sc)
    elif (
        config.annotations_dir is not None
        and (config.images_dir / sc_p.name).exists()
        and (config.images_dir / sc_p.name).resolve() != sc_p.resolve()
    ):
        write_sidecar(config.images_dir / sc_p.name, sc)
```

**Root Cause:**
`active_learning.py` bypasses the centralized dual-directory synchronization helper [`sync_save_sidecar`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/sidecar.py) and implements an incomplete ad-hoc file mirror. If `annotations/` exists but `images_dir` is not a direct child of `odm_dir`, or if custom `--annotations-dir` paths are specified, atomic saving is broken, leaving files out-of-sync and risking mtime arbitration failure during sidecar discovery.

**Recommended Fix:**
Replace the custom loop with:
```python
from raylabel.annotation.sidecar import sync_save_sidecar

for sc_p, sc in sidecars.values():
    sync_save_sidecar(
        sidecar=sc,
        primary_path=sc_p,
        images_dir=config.images_dir,
        annotations_dir=config.annotations_dir,
    )
```

---

### 2.3 Headless Fallback Omits Orthophoto & Task Type in `launch_app`

**Location:** [`raylabel/annotation/app.py` lines 761–768](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/app.py#L761-L768)

```python
if headless or not is_gui_available():
    summary = propagate_dataset(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
    )
    logger.info("Propagated dataset in headless mode: %s", summary)
    return 0
```

**Root Cause:**
When `raylabel annotate` is launched on headless Linux servers or CI containers without a display server (`is_gui_available() == False`), `launch_app` correctly falls back to batch propagation, but fails to pass `ortho_path=ortho_path`. If an annotator created reference annotations on `odm_orthophoto.tif`, those labels are silently omitted during headless propagation.

**Recommended Fix:**
Forward `ortho_path`:
```python
if headless or not is_gui_available():
    summary = propagate_dataset(
        engine=engine,
        images_dir=images_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho_path,
    )
    logger.info("Propagated dataset in headless mode: %s", summary)
    return 0
```

---

### 2.4 Zero Dimension Assignment in `_save_active_canvas_to_sidecar`

**Location:** [`raylabel/annotation/app.py` lines 500–516](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/app.py#L500-L516)

```python
sidecar_data = load_or_create_sidecar(sidecar_path, active_path, 0, 0)
sidecar_data.polygons = poly_shapes
sync_save_sidecar(
    sidecar=sidecar_data,
    primary_path=sidecar_path,
    images_dir=self.images_dir,
    annotations_dir=self.annotations_dir,
)
```

**Root Cause:**
When a brand-new image with no pre-existing `.json` sidecar is annotated and saved from the canvas, passing `width=0, height=0` causes `load_or_create_sidecar` to construct a `Sidecar` object with `imageWidth: 0, imageHeight: 0`. While Labelme's GUI renders from the active `QImage`, downstream utilities (`slice`, `spatial-split`, SAHI) fail or produce empty bounding boxes if sidecar dimensions are zero.

**Recommended Fix:**
Extract width and height from the calibrated view in `self.engine.views` or the active `QImage`:
```python
width, height = 0, 0
view = self.engine.views.get(active_path.name)
if view is not None:
    width, height = view.intrinsics.width, view.intrinsics.height
elif hasattr(self, "image") and self.image is not None and not self.image.isNull():
    width, height = self.image.width(), self.image.height()

sidecar_data = load_or_create_sidecar(sidecar_path, active_path, width, height)
```

---

### 2.5 False WGS84 Assumptions on Non-Standard Datums in `parse_project_frame`

**Location:** [`raylabel/_typed/odm.py` lines 285–290](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/_typed/odm.py#L285-L290)

```python
m = re.search(r"UTM\s+(\d+)\s*([NS])", line1, re.IGNORECASE)
if m:
    zone = int(m.group(1))
    hemi = m.group(2).upper()
    epsg = (32600 if hemi == "N" else 32700) + zone
```

**Root Cause:**
ODM's `coords.txt` header often states `WGS84 UTM 33N`, which maps to `EPSG:32633`. However, European surveys using ETRS89 (e.g. `ETRS89 UTM 33N` -> `EPSG:25833`) or North American surveys using NAD83 (e.g. `NAD83 UTM 18N` -> `EPSG:26918`) will match the regex `r"UTM\s+(\d+)\s*([NS])"`, causing RayLabel to default to WGS84 (`32633` or `32618`). This causes systematic datum shifts of 0.5–2.0 meters when overlaying annotations in local GIS databases unless a companion `proj.txt` is present to override it.

**Recommended Fix:**
Inspect datum prefixes in `line1` before assigning EPSG:
```python
m = re.search(r"UTM\s+(\d+)\s*([NS])", line1, re.IGNORECASE)
if m:
    zone = int(m.group(1))
    hemi = m.group(2).upper()
    upper1 = line1.upper()
    if "ETRS89" in upper1 or "ETRF" in upper1:
        epsg = 25800 + zone
    elif "NAD83" in upper1:
        epsg = 26900 + zone
    else:
        epsg = (32600 if hemi == "N" else 32700) + zone
```

---

### 2.6 Silent Exception Swallowing in `minimap_widget.py` & `raycaster.py`

**Locations:** 
- [`raylabel/_typed/minimap_widget.py` lines 138, 195, 227, 265, 322, 437](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/_typed/minimap_widget.py#L138)
- [`raylabel/annotation/raycaster.py` line 478](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/annotation/raycaster.py#L476-L479)

```python
# raycaster.py line 476:
for jp in json_paths:
    try:
        sc = load_sidecar(jp)
    except Exception:
        continue
```

**Root Cause:**
In `raycaster.py`, syntax errors or schema corruptions in a single sidecar JSON cause the entire file to be silently discarded without any warning or log message. The user receives no feedback explaining why annotations on a particular camera view failed to propagate. Similarly, in `minimap_widget.py`, multiple naked `except Exception: pass` blocks during candidate view raycasting hide potential geometric topology errors.

**Recommended Fix:**
Log parsing failures with `logger.warning`:
```python
for jp in json_paths:
    try:
        sc = load_sidecar(jp)
    except Exception as exc:
        logger.warning("Skipping unparseable sidecar %s: %s", jp.name, exc)
        continue
```

---

### 2.7 Stale Pre-ODM Tasks in `pixi.toml`

**Location:** [`pixi.toml` lines 62–64](file:///C:/Users/emilb/Documents/GitHub/RayLabel/pixi.toml#L62-L64)

```toml
[tasks]
index-docs = "python scripts/fetch_docs.py"
fetch-sample = "raylabel fetch-sample"
reconstruct = "raylabel reconstruct"
georef = "raylabel georef"
ortho = "raylabel ortho"
```

**Root Cause:**
During the ODM-first refactoring, legacy reconstruction commands (`reconstruct`, `georef`, `ortho`) were removed from [`raylabel/cli/photogrammetry.py`](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/cli/photogrammetry.py) in favor of the direct `--odm-dir` contract. However, `pixi.toml` still contains tasks pointing to these nonexistent CLI subcommands. Running `pixi run reconstruct` outputs `Error: No such command 'reconstruct'`. Furthermore, frequent tasks such as `download-weights` and `similar` are missing.

**Recommended Fix:**
Prune dead commands and add modern convenience tasks in `pixi.toml`:
```toml
[tasks]
fetch-sample = "raylabel fetch-sample"
download-weights = "raylabel download-weights"
annotate = "raylabel annotate"
propagate = "raylabel propagate"
slice = "raylabel slice"
spatial-split = "raylabel spatial-split"
eval-3d = "raylabel eval-3d"
export-map = "raylabel export-map"
train-ssl = "raylabel train-ssl"
train-model = "raylabel train-model"
prelabel = "raylabel prelabel"
audit-labels = "raylabel audit-labels"
embed = "raylabel embed"
similar = "raylabel similar"
gpu-info = "raylabel gpu-info"
```

---

## 3. Prioritized Quality-of-Life (QoL) Suggestions for Users

To enhance the efficiency of aerial annotators and machine learning practitioners handling complex drone photogrammetry datasets, the following eight QoL improvements are prioritized by impact and feasibility:

```mermaid
flowchart LR
    subgraph GUIQoL["Interactive GUI QoL"]
        Q1["1. Confirmation & Undo for Dataset Actions"]
        Q2["2. Confidence Badges & Prelabel Slider"]
        Q3["3. Multi-View 2x2 Crop Inspection Popup"]
        Q4["4. Mini-Map Progress & Coverage Heatmap"]
        Q5["5. Auto-Advance on Verification (Shift+V)"]
    end

    subgraph CLIQoL["CLI & Pipeline QoL"]
        Q6["6. 'raylabel doctor' Diagnostic Command"]
        Q7["7. Self-Contained HTML Eval & Audit Reports"]
        Q8["8. Pixi Task Cleanup & Shell Completion"]
    end
```

---

### 3.1 GUI & Interactive Annotation QoL Improvements

#### 1. Confirmation Dialog & 1-Step Undo Stack for Dataset-Wide Clear/Delete
- **User Pain Point:** Clicking **Clear All Propagated Shapes** or pressing `Shift+Delete` on a linked shape permanently mutates JSON sidecars across dozens or hundreds of files. An accidental keystroke can destroy hours of review without confirmation.
- **Proposed Solution:**
  1. Add a modal confirmation dialog displaying exact metrics: *"Are you sure you want to delete 47 linked shapes across 18 camera views?"* with explicit **Cancel** and **Confirm** buttons.
  2. Implement an in-memory 1-step undo journal (`_undo_sidecar_backup`) that snapshots touched sidecars before dataset-wide deletions, allowing `Ctrl+Z` to revert the last multi-view operation immediately.

#### 2. Confidence Score Badges & Live Toolbar Slider Filter for AI Prelabels
- **User Pain Point:** `raylabel prelabel` writes model confidence scores into `PolygonShape.extra["score"]`, but candidate shapes currently display identical dashed outlines regardless of whether confidence is 0.51 or 0.98. Annotators must guess which shapes are reliable.
- **Proposed Solution:**
  1. Render a subtle semi-transparent pill badge showing the confidence score (e.g. `94%`) at the centroid of candidate shapes on the canvas.
  2. Add a `Conf Threshold: [ ===|=== ] 0.65` slider directly on the secondary RayLabel toolbar row. Adjusting the slider dynamically hides candidate shapes below the threshold from the canvas, allowing annotators to verify high-confidence predictions with `Shift+V` before lowering the threshold to inspect edge cases.

#### 3. Synchronized Multi-View Split Inspection Popup (2x2 Multi-Angle Crop Gallery)
- **User Pain Point:** When evaluating whether an ambiguous candidate polygon on a raw UAV view is a true building corner or an occluded tree canopy, annotators currently have to scroll through the mini-map to find overlapping images, losing their canvas context.
- **Proposed Solution:**
  - Right-clicking or pressing `Space` while hovering over a candidate shape opens a floating 2x2 thumbnail popup.
  - The popup extracts bounding crops of that exact physical 3D object from its top 4 overlapping UAV views (ranked by highest unoccluded line-of-sight area).
  - Annotators can instantly verify 3D geometry from multiple perspectives without leaving the primary image.

#### 4. Mini-Map Survey Progress Heatmap & Coverage Layer
- **User Pain Point:** In a survey with 500+ raw UAV images, annotators have difficulty tracking which geographic zones of the site have been fully annotated, which have unconfirmed AI prelabels, and which are completely untouched.
- **Proposed Solution:**
  - Add a **Coverage View** toggle to the Orthophoto Mini-Map dock widget.
  - Render survey camera positions as color-coded circular status dots overlaid on the orthophoto backdrop:
    - **Green (`#10b981`):** Image is `Labelled` (all shapes verified).
    - **Amber (`#f59e0b`):** Image has `Unconfirmed Propagated / AI` candidate shapes awaiting review.
    - **Slate (`#64748b`):** Image is `Unlabelled` (0 annotations).
  - Enables flight supervisors to visually audit project completion across the flight path.

#### 5. Auto-Advance on Verification ("Verify & Next Unconfirmed" Workflow Mode)
- **User Pain Point:** Rapidly clearing prelabeled datasets requires repeatedly pressing `Shift+V` (accept all) and then pressing `D` (next image). In large flights, this repetitive two-key sequence slows down verification throughput.
- **Proposed Solution:**
  - Provide a toggle button **Auto-Advance** in the RayLabel toolbar.
  - When enabled, pressing `Shift+V` accepts all candidate shapes on the active image and immediately navigates to the next image matching the active filter (skipping to the next unconfirmed image in the survey).

---

### 3.2 CLI, Training & Evaluation QoL Improvements

#### 6. Unified Survey Diagnostic Command: `raylabel doctor` / `raylabel inspect-odm`
- **User Pain Point:** When an ODM survey directory is misconfigured (e.g. corrupted `odm_mesh.ply`, missing `coords.txt`, non-matching image filenames in `reconstruction.json`, or out-of-memory GPU settings), errors appear late in execution (e.g. deep inside Open3D raycasting or PyTorch dataloaders).
- **Proposed Solution:**
  - Introduce `raylabel doctor --odm-dir <path>` providing a clean, rich diagnostic report:
    - **Reconstruction:** Number of cameras registered, Brown/Fisheye distortion models identified, optical center coordinates.
    - **Mesh Integrity:** Triangle and vertex counts, bounding box dimensions, local coordinate offset check.
    - **Georeferencing:** CRS EPSG code, horizontal offset (X_off, Y_off), orthophoto GeoTIFF resolution and ground sampling distance (GSD).
    - **Sidecars & Status:** Count of verified, candidate, and unlabelled images across `images/` and `annotations/`.
    - **Hardware:** Detected GPU, available VRAM, and recommended `--gpu-tier` profile.

#### 7. Interactive Self-Contained HTML Report for `eval-3d` and `audit-labels`
- **User Pain Point:** `eval-3d` and `audit-labels` generate dozens of separate static files (`f1_confidence_curve.png`, `dbscan_grid_heatmap.png`, `metrics_minpts_2.json`, `audit_report.json`). Reviewing these across folders is cumbersome for ML teams and stakeholder presentations.
- **Proposed Solution:**
  - Generate a single, standalone HTML dashboard (`eval_3d/report.html` and `audit_report.html`) containing:
    - Interactive Plotly curves for F1-Confidence and Precision-Recall.
    - Clickable confusion matrix / crop gallery showing False Positives and False Negatives.
    - Deep-link URLs or CLI launch commands (`pixi run raylabel annotate --image <name>`) to jump directly to flagged error views in the Labelme GUI.

#### 8. Modernize `pixi.toml` Tasks and Shell Autocompletion Scripts
- **User Pain Point:** As documented in Finding 2.7, `pixi.toml` contains broken legacy tasks. Additionally, entering long file paths for `--odm-dir` and `--split-file` without shell autocompletion is error-prone.
- **Proposed Solution:**
  - Clean up `pixi.toml` task definitions to match all 15 active CLI commands.
  - Add shell completion generation documentation:
    ```bash
    raylabel --install-completion bash
    raylabel --install-completion zsh
    raylabel --install-completion powershell
    ```

---

## 4. Implementation Roadmap & Priority Matrix

| Item | Subsystem | Complexity | User Impact | Recommended Target |
| :--- | :--- | :--- | :--- | :--- |
| **Fix `prelabel` Verified Shape Stripping** | Active Learning | Low | Critical | **Fixed in Current Branch** |
| **Fix `audit_dataset` Auto-Correct Flag Contract** | Active Learning | Low | Critical | **Fixed in Current Branch** |
| **Clean Up Stale Tasks in `pixi.toml`** | Build & Tooling | Low | Medium | **Fixed in Current Branch** |
| **Forward `ortho_path` in Headless Fallback** | Annotation CLI | Low | High | **Fixed in Current Branch** |
| **Fix Zero Width/Height in Canvas Sidecar Save** | Annotation Engine | Low | High | **Fixed in Current Branch** |
| **Replace Ad-hoc Sidecar Mirroring with `sync_save_sidecar`** | Sidecar I/O | Low | High | **Fixed in Current Branch** |
| **Fix Non-WGS84 Datum Regex in `coords.txt`** | ODM Photogrammetry | Medium | Medium | **Fixed in Current Branch** |
| **Confirmation & 1-Step Undo for Dataset Cleanup** | GUI Usability | Medium | High | **Priority 2** |
| **Confidence Badges & Prelabel Slider Filter** | GUI Usability | Medium | High | **Priority 3** |
| **Auto-Advance on Verification (`Shift+V`)** | GUI Usability | Low | High | **Priority 3** |
| **`raylabel doctor` Diagnostic Command** | CLI Diagnostics | Medium | High | **Priority 3** |
| **Orthophoto Mini-Map Coverage Heatmap** | GUI Usability | Medium | Medium | **Priority 4** |
| **Synchronized Multi-View 2x2 Crop Inspection** | GUI Usability | High | High | **Priority 4** |
| **Interactive HTML Evaluation & Audit Reports** | Evaluation & Reporting | High | Medium | **Priority 4** |

---

*This document serves as the formal engineering reference and quality roadmap for RayLabel.*
