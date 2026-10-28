# feat(training): integrate leakage-free 3D raycast spatial dataset splitter and 3D DBSCAN consensus model evaluator

## 1. Summary of Functional Changes

This pull request integrates the 3D raycast spatial dataset splitter (`raylabel/training/spatial_split.py`) and 3D DBSCAN consensus model evaluator & hyperparameter grid search engine (`raylabel/training/consensus_eval.py`) across the RayLabel CLI, Pixi environment, package exports, test suite, and documentation:

- **Leakage-Free 3D Raycast Spatial Dataset Splitter (`raylabel spatial-split`)**:
  - Adds `@app.command("spatial-split")` in [cli.py](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/cli.py) with options `--images-dir` (`-i`), `--mesh` (`-m`), `--colmap-dir` (`-c`), `--annotations-dir` (`-a`), `--output` (`-o`), `--train-ratio`, `--val-ratio`, `--test-ratio`, `--buffer-m`, and `--object-cluster-eps-m`.
  - Raycasts camera viewports to calculate continuous 3D ground footprints, projects centroids onto the dominant horizontal principal axis via 2D PCA, clusters 2D sidecar shapes into unique 3D ground objects via Union-Find, and enforces a strict Euclidean safety buffer (default 2.0 m) between partitions to guarantee zero 3D object leakage across `train`, `val`, and `test`.
  - Emits a Rich summary table displaying Train Views, Val Views, Test Views, 3D Objects Tracked, Buffer (m), Cross-Split Leaked Objects (`0`), and Manifest Path.
- **2D + 3D DBSCAN Consensus Model Evaluator & Hyperparameter Grid Search (`raylabel eval-3d`)**:
  - Adds `@app.command("eval-3d")` in [cli.py](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/cli.py) with options `--images-dir` (`-i`), `--mesh` (`-m`), `--colmap-dir` (`-c`), `--model`, `--annotations-dir` (`-a`), `--predictions-dir` (`-p`), `--output-dir` (`-o`), `--split-file`, `--eps`, `--iou`, `--num-conf-steps`, `--slice-size`, `--overlap`, `--task-type` (`-t`), and `--gpu-tier`.
  - Performs an exhaustive grid search over radius $\epsilon \in [0.5, 5.0]\text{ m}$, confidence threshold $\tau_{\mathrm{conf}} \in [0.05, 0.95]$ (19 steps), and 3D IoU threshold $\tau_{\mathrm{IoU}} \in \{0.25, 0.50, 0.75\}$ across density settings $\min\_samples \in \{1, 2, 3\}$.
  - Generates dedicated subfolders `eval_3d/minpts_{1,2,3}/` containing `f1_confidence_curve.png`, `precision_recall_curve.png`, `dbscan_grid_heatmap.png`, `spatial_clusters_3d.png`, `metrics_minpts_{m}.json`, and `grid_search_minpts_{m}.csv`, plus `eval_3d/summary/` with `minpts_1_2_3_comparison.png`, `eval_3d_summary.csv`, and `eval_3d_report.json`.
  - Renders dual Rich outputs: Table 1 (`2D Baseline vs. 3D DBSCAN Consensus Performance (minpts = 1, 2, 3)`) and Summary Panel highlighting the overall best setting and report paths.
- **Partition-Aware Workflow Across Slicing & Active Learning**:
  - Added `--split-file` (`Path | None = None`) and `--split` (`SplitName | None = None`, `"train"`, `"val"`, or `"test"`) to:
    - `slice` (passes `split_file=split_file, split=split` to `SliceConfig`)
    - `train-model` (passes `split_file=split_file, split=split` to `SupervisedConfig`)
    - `prelabel` (passes `split_file=split_file, split=split` to `PrelabelConfig`)
    - `audit-labels` (passes `split_file=split_file, split=split` to `AuditConfig`)
- **Pixi Dependencies and Tasks ([pixi.toml](file:///C:/Users/emilb/Documents/GitHub/RayLabel/pixi.toml))**:
  - Added `scikit-learn = ">=1.5"` and `matplotlib-base = ">=3.9"` to `[dependencies]`.
  - Added `spatial-split = "raylabel spatial-split"` and `eval-3d = "raylabel eval-3d"` to `[tasks]`.
- **Package Exports ([raylabel/training/__init__.py](file:///C:/Users/emilb/Documents/GitHub/RayLabel/raylabel/training/__init__.py))**:
  - Exported `SpatialSplitConfig`, `SpatialSplitManifest`, `ViewFootprint3D`, `ObjectFootprint3D`, `SplitName`, `compute_spatial_split`, and `load_spatial_split` from `raylabel.training.spatial_split`.
  - Exported `ConsensusEvalConfig`, `MinPtsEvalResult`, `ConsensusEvalSummary`, and `evaluate_3d_consensus` from `raylabel.training.consensus_eval`.
- **End-to-End Test Suite ([tests/test_cli_e2e.py](file:///C:/Users/emilb/Documents/GitHub/RayLabel/tests/test_cli_e2e.py))**:
  - Added `test_cli_spatial_split_and_eval_3d_workflow`: tests procedural synthetic survey generation, `raylabel spatial-split` validation (`leaked_objects_count == 0`), partitioned slicing (`raylabel slice --split-file ... --split train`), and `raylabel eval-3d` execution, asserting all subdirectories and artifact files (`minpts_1`, `minpts_2`, `minpts_3`, `summary`) are generated.
- **Updated Documentation**:
  - [AGENTS.md](file:///C:/Users/emilb/Documents/GitHub/RayLabel/AGENTS.md): Added strict rules on raw-UAV training invariants, selectable task types, official DINOv3 variants with safe token handling, 3D spatial splitting, 3D DBSCAN consensus evaluation, and GitHub-native MathJax rules.
  - [README.md](file:///C:/Users/emilb/Documents/GitHub/RayLabel/README.md): Updated Mermaid flowchart, ODM lifecycle diagram, added Step 3 (Spatial Dataset Split) and Step 7 (3D Consensus Evaluation), added Subsection 6 under Mathematical Foundations, and updated the CLI reference table.

---

## 2. Mathematical Description of Geometric Transformations

### A. Horizontal Viewport Raycasting & 2D PCA Principal Axis
For camera view $v$, a uniform $K \times K$ grid of pixel coordinates $\{u_k, v_k\}_{k=1}^{K^2}$ across the image plane is raycast against the 3D surface mesh. Using camera center $C_v$ and world ray directions $d_k = R_v^T d_{\mathrm{cam}, k}$, the surface hit point is:

$$
P_k = C_v + t_k \, d_k
$$

The horizontal ground centroid $\bar{P}_v \in \mathbb{R}^2$ is computed by averaging the horizontal coordinates of all unoccluded ray hits:

$$
\bar{P}_v = \frac{1}{|\mathcal{K}_{\mathrm{hit}}|} \sum_{k \in \mathcal{K}_{\mathrm{hit}}} \begin{bmatrix} P_{k, x} \\ P_{k, y} \end{bmatrix}
$$

For $N$ views with mean centroid $\mu = \frac{1}{N} \sum_{v=1}^N \bar{P}_v$, the $2 \times 2$ horizontal spatial covariance matrix is:

$$
\Sigma = \frac{1}{N} \sum_{v=1}^N (\bar{P}_v - \mu)(\bar{P}_v - \mu)^T
$$

The dominant horizontal principal axis $w_1 \in \mathbb{R}^2$ ($\|w_1\|_2 = 1$) is the eigenvector of $\Sigma$ corresponding to the maximum eigenvalue $\lambda_1$:

$$
\Sigma \, w_1 = \lambda_1 \, w_1
$$

Each camera view $v$ is assigned a scalar spatial coordinate along this axis:

$$
z_v = (\bar{P}_v - \mu)^T w_1
$$

Sorting views by $z_v$ establishes a contiguous 1D spatial ordering partitioned into non-overlapping index ranges according to target train, validation, and test split ratios.

### B. 3D Object Proximity Clustering & Buffer Enforcement
2D annotation polygons are raycast onto the mesh to compute 3D object centroids $c_i \in \mathbb{R}^3$. Annotations are grouped into unique 3D reference objects $\mathcal{O}_m$ via Union-Find clustering if their link IDs match or if their 3D Euclidean distance satisfies:

$$
\|c_i - c_j\|_2 \le \epsilon_{\mathrm{cluster}}
$$

where $\epsilon_{\mathrm{cluster}} = 1.5\text{ m}$. To prevent cross-split spatial leakage, a 3D Euclidean safety buffer $B$ (default 2.0 m) is enforced between split boundaries:

$$
\|c_i - c_j\|_2 > B \quad \forall \, \mathcal{O}_i \in \mathrm{Split}_A, \, \mathcal{O}_j \in \mathrm{Split}_B \quad (A \neq B)
$$

Any shape observing a 3D object that spans multiple splits or lies within buffer distance $B$ of a foreign split is recorded in `excluded_shape_indices` and excluded from training sidecars, guaranteeing:

$$
N_{\mathrm{leaked}} = 0
$$

### C. Multi-View 3D DBSCAN Consensus Clustering & Hyperparameter Optimization
Candidate 2D predictions with model confidence $c_d \ge \tau_{\mathrm{conf}}$ are raycast into 3D, yielding centroid points $p_d \in \mathbb{R}^3$. For each class, 3D DBSCAN groups points using neighborhood radius $\epsilon$ and minimum density threshold $N_{\min}$:

$$
\mathcal{N}_\epsilon(p) = \{q \in \mathcal{P} \mid \|p - q\|_2 \le \epsilon\}
$$

$$
\mathrm{Core}(p) \iff |\mathcal{N}_\epsilon(p)| \ge N_{\min}
$$

For each consensus cluster $\mathcal{C}_k$, the confidence-weighted 3D centroid is computed as:

$$
C_k = \frac{\sum_{d \in \mathcal{C}_k} c_d \, p_d}{\sum_{d \in \mathcal{C}_k} c_d}
$$

and its ground footprint is represented by the 2D convex hull $\Omega(\mathcal{C}_k)$. Consensus clusters are matched greedily against ground-truth 3D objects $\mathcal{G}_m$ using footprint Intersection-over-Union:

$$
\mathrm{IoU}_{\mathrm{3D}}(\mathcal{C}_k, \mathcal{G}_m) = \frac{\mathrm{Area}(\Omega(\mathcal{C}_k) \cap \Omega(\mathcal{G}_m))}{\mathrm{Area}(\Omega(\mathcal{C}_k) \cup \Omega(\mathcal{G}_m))}
$$

A true positive match requires:

$$
\mathrm{IoU}_{\mathrm{3D}} \ge \tau_{\mathrm{IoU}}
$$

The grid search identifies the optimal parameter tuple:

$$
(\epsilon^*, \tau_{\mathrm{conf}}^*, \tau_{\mathrm{IoU}}^*) = \arg\max_{\epsilon, \tau_{\mathrm{conf}}, \tau_{\mathrm{IoU}}} F_1(\epsilon, \tau_{\mathrm{conf}}, \tau_{\mathrm{IoU}}; N_{\min})
$$

evaluated independently across $N_{\min} \in \{1, 2, 3\}$.

---

## 3. Proof of Passing Quality Checks

### A. Ruff Linter & Formatter (`pixi run lint-check`)
```
All checks passed!
51 files already formatted
```

### B. Pyright Strict Mode (`pixi run typecheck`)
```
0 errors, 0 warnings, 0 informations
```

### C. Pytest Test Suite (`pixi run test`)
Targeted integration suite:
```
tests/test_cli_e2e.py
tests/test_spatial_split.py
tests/test_consensus_eval.py

23 passed in 155.24s (0:02:35)
115 total tests collected across full repository
```
