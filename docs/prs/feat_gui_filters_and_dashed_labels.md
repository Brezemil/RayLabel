# PR: `feat: implement mini-map view filters, dashed outlines for propagated labels, and acceptance shortcuts`

## 1. Summary of Functional Changes

- **Orthophoto Mini-Map 5-Mode View Filter Dropdown (`raylabel/_typed/minimap_widget.py`):**
  - Added a floating `QComboBox` filter selector inside the Orthophoto Mini-Map dock widget with 5 filtering modes:
    - `"All Views"`: Displays all overlapping camera footprints and cycles through all candidate views.
    - `"Has Propagated Labels"`: Filters the mini-map to display and cycle through only views that contain unaccepted propagated shapes awaiting review.
    - `"Has Any Labels"`: Displays only views with existing annotations.
    - `"Has No Labels"`: Displays only completely unannotated views to assist in rapid data completion.
    - `"Overlap With Selected Feature"`: Filters candidate views to only those that observe the specific bounding box or polygon currently selected on the Labelme canvas, based on shared `link_id` and instantaneous 3D raycast visibility.
  - Dynamically updates the HUD badge and candidate outlines as annotators switch views or select different shapes on the canvas.
- **Dashed Outlines for Unaccepted Propagated Annotations (`raylabel/_typed/labelme_gui.py`):**
  - Extended Labelme `Canvas._render_context` to dynamically assign `Qt.PenStyle.DashLine` to any shape flagged with `propagated == True` and `accepted == False`.
  - Manual, edited, and user-accepted annotations render with solid outlines (`Qt.PenStyle.SolidLine`), giving annotators clear visual feedback.
- **In-GUI Verification & Acceptance Key Shortcuts (`raylabel/annotation/app.py`, `raylabel/_typed/labelme_gui.py`):**
  - **`A` Shortcut ("Accept Selected Shape"):** Promotes the selected propagated shape to a verified annotation (`flags.propagated = False`, `flags.accepted = True`, `flags.edited = True`), immediately repainting it with a solid outline and atomically persisting the updated sidecar to disk.
  - **`Shift+A` Shortcut ("Accept All Propagated Shapes on Current View"):** Promotes all propagated shapes on the active image to verified annotations and atomically syncs sidecars.
  - **Toggleable "Auto-Accept on Edit" Mode:** Adds a checkable action in the menu and toolbar (default: `False`). When `False`, dragging or resizing a propagated shape sets `flags.edited = True` while retaining its dashed outline until accepted via `A` or `Shift+A`. When `True`, modifying a shape automatically accepts it as verified.
- **Decoupled Lightly SSL Architectural Policy:**
  - Preserves Self-Supervised Learning (SimCLR / DINO pretraining via `raylabel train-ssl`) and offline active learning audits (`raylabel prelabel`, `raylabel audit-labels`) as decoupled CLI background jobs. This policy prevents desktop Qt GUI event loop freezes, avoids PyTorch CUDA / PySide6 memory contention, and eliminates Windows DLL clobbering while keeping the Labelme multi-view interface lightweight and responsive.

---

## 2. Mathematical Description of Geometric Transformations

### 2.1 Feature-Specific 3D Raycast Overlap Evaluation

Given a selected 2D shape contour $\mathcal{S} \subset [0, W_{\text{src}}] \times [0, H_{\text{src}}]$ on the active raw UAV camera view $V_{\text{src}}$:

1. **Perimeter and Centroid Sampling:**
   For a bounding box $[x_{\min}, y_{\min}, x_{\max}, y_{\max}]$, sample the 8 boundary points and centroid:

$$
\mathcal{B}_{\mathcal{S}} = \left\{ (x_{\min}, y_{\min}), \left(\frac{x_{\min} + x_{\max}}{2}, y_{\min}\right), (x_{\max}, y_{\min}), \dots, \left(\frac{x_{\min} + x_{\max}}{2}, \frac{y_{\min} + y_{\max}}{2}\right) \right\}
$$

2. **3D Surface Raycast:**
   Unproject each $\mathbf{x}_k \in \mathcal{B}_{\mathcal{S}}$ through the source camera intrinsics $\mathbf{K}_{\text{src}}$ and pose $(\mathbf{R}_{\text{src}}, \mathbf{t}_{\text{src}})$ to find surface intersection points $\mathbf{P}_k \in \mathbb{R}^3$ on the ODM local mesh:

$$
\mathbf{o}_{\text{src}} = -\mathbf{R}_{\text{src}}^\top \mathbf{t}_{\text{src}}, \quad \mathbf{d}_{\text{src}, k} = \mathbf{R}_{\text{src}}^\top \mathbf{K}_{\text{src}}^{-1} \tilde{\mathbf{x}}_k
$$

$$
\mathbf{P}_k = \mathbf{o}_{\text{src}} + t_k \mathbf{d}_{\text{src}, k}, \quad t_k = \operatorname{RaycastHit}(\mathbf{o}_{\text{src}}, \mathbf{d}_{\text{src}, k})
$$

3. **Candidate View Visibility Testing:**
   For each candidate overlapping camera view $V_j$ with pose $(\mathbf{R}_j, \mathbf{t}_j)$:

$$
\mathbf{p}_{j, k} = \mathbf{R}_j \mathbf{P}_k + \mathbf{t}_j = (X_c, Y_c, Z_c)^\top
$$

   A sample point $\mathbf{P}_k$ is visible in view $V_j$ if and only if:
   a. $Z_c > 0$ (point is in front of camera plane).
   b. The projected pixel coordinate $\mathbf{u}_{j, k} = \pi_j(\mathbf{p}_{j, k})$ satisfies $0 \le u \le W_j$ and $0 \le v \le H_j$.
   c. Reverse line-of-sight ray from camera center $\mathbf{o}_j = -\mathbf{R}_j^\top \mathbf{t}_j$ towards $\mathbf{P}_k$ is unoccluded:

$$
t_{\text{hit}} \ge \|\mathbf{P}_k - \mathbf{o}_j\|_2 - \varepsilon
$$

   View $V_j$ is included in the `"Overlap With Selected Feature"` filter if it either shares the shape's unique `link_id` or satisfies $\sum_k \mathbb{I}(\mathbf{P}_k \text{ is visible in } V_j) \ge 1$.

---

## 3. Pre-Commit Validation Proof

- **Typecheck (Pyright Strict Mode):** `0 errors, 0 warnings, 0 informations`. Zero `# type: ignore` comments outside `raylabel/_typed/`.
- **Linter & Formatter (Ruff):** `All checks passed!`, `64 files already formatted`.
- **Unit & GUI Test Suite (Pytest):** `tests/test_minimap_and_gui.py` (6 passed in 13.6s), complete pytest suite passed.
