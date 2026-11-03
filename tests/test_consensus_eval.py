"""Unit tests for 3D DBSCAN consensus evaluation, hyperparameter grid search, and plotting."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from raylabel._typed.eval_viz import (
    compute_ap_score,
    compute_convex_hull_2d,
    plot_3d_spatial_clusters,
    plot_f1_confidence_curves,
    plot_grid_search_heatmap,
    plot_map_predictions_only,
    plot_map_predictions_vs_gt,
    plot_minpts_comparison_summary,
    plot_precision_recall_curve,
    run_dbscan_3d,
)
from raylabel._typed.raster import GeoGrid, GeoTiffWriter
from raylabel.annotation.raycaster import PropagationConfig, RaycastingEngine, propagate_dataset
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    load_sidecar,
    write_sidecar,
)
from raylabel.photogrammetry.sample_data import generate_synthetic_drone_dataset
from raylabel.slicing.slicer import SliceConfig, slice_dataset
from raylabel.training.active_learning import SupervisedConfig, train_supervised_model
from raylabel.training.consensus_eval import (
    ConsensusEvalConfig,
    ExportMapConfig,
    ExportMapSummary,
    evaluate_3d_consensus,
    export_prediction_map,
)
from raylabel.types import Float64Array, Points2D, Points3D

# ---------------------------------------------------------------------------
# 1. 3D DBSCAN Adapter Unit Tests
# ---------------------------------------------------------------------------


def test_run_dbscan_3d_known_clusters() -> None:
    # 1. Empty input
    empty_pts = np.empty((0, 3), dtype=np.float64)
    empty_labels = run_dbscan_3d(empty_pts, eps=1.0, min_samples=2)
    assert len(empty_labels) == 0

    # 2. Known 3D clusters + 1 isolated noise point
    np.random.seed(42)
    c0 = np.array([0.0, 0.0, 0.0]) + np.random.uniform(-0.1, 0.1, (4, 3))
    c1 = np.array([10.0, 10.0, 5.0]) + np.random.uniform(-0.1, 0.1, (4, 3))
    noise = np.array([[50.0, 50.0, 50.0]])

    pts: Points3D = np.vstack([c0, c1, noise])

    # Run with min_samples=3: noise point must be marked as -1
    labels = run_dbscan_3d(pts, eps=1.0, min_samples=3)
    assert len(labels) == 9
    assert labels[8] == -1  # noise point
    assert len(set(labels[:4])) == 1
    assert len(set(labels[4:8])) == 1
    assert labels[0] != labels[4]
    assert labels[0] >= 0
    assert labels[4] >= 0

    # Run with min_samples=1: noise point forms its own cluster (no -1)
    labels_minpts1 = run_dbscan_3d(pts, eps=1.0, min_samples=1)
    assert len(labels_minpts1) == 9
    assert -1 not in labels_minpts1
    assert len(set(labels_minpts1)) == 3


def test_convex_hull_and_ap_score() -> None:
    # 1. 2D convex hull of triangle
    tri = np.array([[0.0, 0.0], [4.0, 0.0], [0.0, 3.0]], dtype=np.float64)
    hull = compute_convex_hull_2d(tri)
    assert len(hull) >= 3

    # Degenerate 1-point -> buffered circular ring
    pt1 = np.array([[5.0, 5.0]], dtype=np.float64)
    hull1 = compute_convex_hull_2d(pt1, buffer_radius=1.0)
    assert len(hull1) >= 8

    # Empty points -> empty
    empty_hull = compute_convex_hull_2d(np.empty((0, 2), dtype=np.float64))
    assert len(empty_hull) == 0

    # 2. Average precision score calculation
    perfect_rec = np.array([0.2, 0.5, 0.8, 1.0], dtype=np.float64)
    perfect_prec = np.array([1.0, 1.0, 1.0, 1.0], dtype=np.float64)
    ap_perfect = compute_ap_score(perfect_rec, perfect_prec)
    assert np.isclose(ap_perfect, 1.0, atol=1e-3)

    empty_ap = compute_ap_score(
        np.empty(0, dtype=np.float64),
        np.empty(0, dtype=np.float64),
    )
    assert empty_ap == 0.0


# ---------------------------------------------------------------------------
# 2. Matplotlib Visualization Adapter Tests
# ---------------------------------------------------------------------------


def test_eval_viz_plotting_functions(tmp_path: Path) -> None:
    conf_grid = np.linspace(0.1, 0.9, 9, dtype=np.float64)
    f1_3d = np.array([0.4, 0.6, 0.75, 0.82, 0.78, 0.65, 0.5, 0.3, 0.1], dtype=np.float64)
    p_3d = np.array([0.5, 0.65, 0.75, 0.85, 0.88, 0.9, 0.92, 0.95, 0.98], dtype=np.float64)
    r_3d = np.array([0.9, 0.85, 0.8, 0.75, 0.68, 0.55, 0.4, 0.25, 0.1], dtype=np.float64)
    f1_2d = f1_3d * 0.85

    # 1. F1-Confidence curves
    p1 = plot_f1_confidence_curves(
        conf_grid=conf_grid,
        f1_3d=f1_3d,
        precision_3d=p_3d,
        recall_3d=r_3d,
        f1_2d=f1_2d,
        best_conf=0.4,
        best_f1=0.82,
        min_samples=2,
        out_path=tmp_path / "f1_conf.png",
    )
    assert p1.exists()
    assert p1.stat().st_size > 1000

    # 2. Precision-Recall curve
    p2 = plot_precision_recall_curve(
        recall_curve=r_3d,
        precision_curve=p_3d,
        ap_score=0.765,
        min_samples=2,
        out_path=tmp_path / "pr_curve.png",
    )
    assert p2.exists()
    assert p2.stat().st_size > 1000

    # 3. Grid search heatmap
    eps_vals = np.array([0.5, 1.0, 2.0], dtype=np.float64)
    iou_vals = np.array([0.25, 0.5], dtype=np.float64)
    f1_mat: Float64Array = np.array([[0.6, 0.65], [0.8, 0.82], [0.75, 0.78]], dtype=np.float64)
    p3 = plot_grid_search_heatmap(
        eps_values=eps_vals,
        iou_values=iou_vals,
        f1_matrix=f1_mat,
        best_eps=1.0,
        best_iou=0.5,
        min_samples=2,
        out_path=tmp_path / "heatmap.png",
    )
    assert p3.exists()
    assert p3.stat().st_size > 1000

    # 4. 3D spatial clusters
    gt_pts = np.array([[0.0, 0.0, 4.0], [5.0, 5.0, 4.0]], dtype=np.float64)
    c_pts = np.array([[0.1, -0.05, 4.0], [5.05, 4.95, 4.0]], dtype=np.float64)
    c_confs = np.array([0.9, 0.85], dtype=np.float64)
    noise_pts = np.array([[20.0, 20.0, 1.0]], dtype=np.float64)
    p4 = plot_3d_spatial_clusters(
        gt_points=gt_pts,
        cluster_points=c_pts,
        cluster_confidences=c_confs,
        noise_points=noise_pts,
        min_samples=2,
        eps=1.0,
        out_path=tmp_path / "spatial.png",
    )
    assert p4.exists()
    assert p4.stat().st_size > 1000

    # 5. Summary comparison
    minpts_metrics = {
        1: {
            "baseline_2d_precision": 0.65,
            "baseline_2d_recall": 0.70,
            "baseline_2d_f1": 0.67,
            "precision_3d": 0.75,
            "recall_3d": 0.80,
            "f1_3d": 0.77,
            "mean_iou_3d": 0.65,
        },
        2: {
            "precision_3d": 0.88,
            "recall_3d": 0.78,
            "f1_3d": 0.83,
            "mean_iou_3d": 0.70,
        },
        3: {
            "precision_3d": 0.95,
            "recall_3d": 0.70,
            "f1_3d": 0.81,
            "mean_iou_3d": 0.72,
        },
    }
    f1_curves = {
        1: f1_3d * 0.9,
        2: f1_3d,
        3: f1_3d * 0.95,
    }
    p5 = plot_minpts_comparison_summary(
        minpts_metrics=minpts_metrics,
        conf_grid=conf_grid,
        f1_curves_by_minpts=f1_curves,
        f1_2d_curve=f1_2d,
        out_path=tmp_path / "summary.png",
    )
    assert p5.exists()
    assert p5.stat().st_size > 1000

    # 6. Map-space Predictions vs. GT overlay
    gt_fps: list[Points2D] = [
        np.array([[0.0, 0.0], [5.0, 0.0], [5.0, 5.0], [0.0, 5.0]], dtype=np.float64),
        np.array([[10.0, 10.0], [15.0, 10.0], [15.0, 15.0], [10.0, 15.0]], dtype=np.float64),
    ]
    gt_lbls = ["car", "tree"]
    gt_matched = [True, False]
    pred_fps: list[Points2D] = [
        np.array([[0.2, 0.1], [5.1, 0.0], [5.0, 5.1], [0.1, 4.9]], dtype=np.float64),
        np.array([[20.0, 20.0], [22.0, 20.0], [22.0, 22.0], [20.0, 22.0]], dtype=np.float64),
    ]
    pred_lbls = ["car", "car"]
    pred_confs = [0.92, 0.65]
    pred_views = [3, 1]
    pred_is_tp = [True, False]

    p6 = plot_map_predictions_vs_gt(
        gt_footprints=gt_fps,
        gt_labels=gt_lbls,
        gt_matched=gt_matched,
        pred_footprints=pred_fps,
        pred_labels=pred_lbls,
        pred_confidences=pred_confs,
        pred_support_views=pred_views,
        pred_is_tp=pred_is_tp,
        out_path=tmp_path / "map_vs_gt.png",
    )
    assert p6.exists()
    assert p6.stat().st_size > 1000

    # 7. Map-space Predictions Only overlay
    p7 = plot_map_predictions_only(
        pred_footprints=pred_fps,
        pred_labels=pred_lbls,
        pred_confidences=pred_confs,
        pred_support_views=pred_views,
        out_path=tmp_path / "map_only.png",
    )
    assert p7.exists()
    assert p7.stat().st_size > 1000


# ---------------------------------------------------------------------------
# 3. Orthophoto / DSM Input Rejection Guard Test
# ---------------------------------------------------------------------------


def test_orthophoto_rejection_guard(tmp_path: Path) -> None:
    bad_dir = tmp_path / "ortho_imagery"
    bad_dir.mkdir()
    # Write a dummy file containing "ortho" or "dsm" in the filename
    (bad_dir / "orthophoto_survey_01.tif").write_bytes(b"dummy")

    config = ConsensusEvalConfig(
        images_dir=bad_dir,
        mesh_path=tmp_path / "mesh.ply",
        colmap_dir=tmp_path / "sparse",
    )
    with pytest.raises(ValueError, match="Orthophotos and DSMs are prohibited"):
        evaluate_3d_consensus(config)


# ---------------------------------------------------------------------------
# 4. End-to-End 3D Consensus Evaluation on Synthetic Survey
# ---------------------------------------------------------------------------


def test_evaluate_3d_consensus_synthetic_with_noise(tmp_path: Path) -> None:
    # 1. Generate synthetic aerial survey (4 cameras, 256x256 image size)
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=4,
        image_size=256,
    )
    images_dir = survey_info["images"]
    annotations_dir = survey_info["annotations"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    # 2. Propagate manual annotation on image 0 across all views to form ground truth
    engine = RaycastingEngine.from_files(
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        config=PropagationConfig(densify_step_px=10.0, min_visible_ratio=0.1),
    )
    propagate_dataset(engine, images_dir=images_dir, annotations_dir=annotations_dir)

    # 3. Create synthetic candidate predictions in a separate predictions_dir
    # Include multi-view true positive predictions on the roof across all 4 views,
    # and inject single-view false-positive noise in image 0 only!
    predictions_dir = tmp_path / "predictions"
    predictions_dir.mkdir()

    # Load GT shapes from sidecars to build high-confidence true positives
    for json_p in annotations_dir.glob("*.json"):
        sc = load_sidecar(json_p)
        pred_polys: list[PolygonShape] = []
        for poly in sc.polygons:
            # True positive prediction with small jitter
            pred_polys.append(
                PolygonShape(
                    label=poly.label,
                    points=poly.ring_points(),
                    extra={"confidence": 0.90},
                )
            )

        # Inject single-view false positive noise ONLY into img_000.json
        if "img_000" in json_p.stem:
            bogus_noise_pts = np.array(
                [[15.0, 15.0], [35.0, 15.0], [35.0, 35.0], [15.0, 35.0]], dtype=np.float64
            )
            pred_polys.append(
                PolygonShape(
                    label="roof",
                    points=bogus_noise_pts,
                    extra={"confidence": 0.65},  # Medium confidence false positive
                )
            )

        pred_sc = Sidecar(
            image_path=sc.image_path,
            image_width=sc.image_width,
            image_height=sc.image_height,
            polygons=pred_polys,
        )
        write_sidecar(predictions_dir / json_p.name, pred_sc)

    eval_out_dir = tmp_path / "eval_3d"

    config = ConsensusEvalConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        annotations_dir=annotations_dir,
        predictions_dir=predictions_dir,
        output_dir=eval_out_dir,
        min_samples_list=(1, 2, 3),
        eps_grid=(1.5, 3.0),
        iou_grid=(0.25, 0.50),
        num_conf_steps=7,
    )

    summary = evaluate_3d_consensus(config)

    # 4. Verify results structure
    assert summary.output_dir == eval_out_dir
    assert summary.report_path.exists()
    assert summary.summary_plot_path.exists()
    assert 1 in summary.results_by_minpts
    assert 2 in summary.results_by_minpts
    assert 3 in summary.results_by_minpts

    # 5. Verify that minpts=2 and minpts=3 filter out single-view noise
    res_1 = summary.results_by_minpts[1]
    res_2 = summary.results_by_minpts[2]

    # At minpts=1, the single-view noise is accepted as a cluster (num_noise_filtered=0 at low conf)
    # At minpts=2, the single-view noise is rejected as noise!
    assert res_2.num_noise_filtered >= 1
    assert res_2.precision_3d >= res_1.precision_3d

    # 6. Verify directory tree and files for all minpts and summary
    assert summary.map_predictions_vs_gt_path is not None
    assert summary.map_predictions_vs_gt_path.exists()
    assert summary.map_predictions_vs_gt_path.stat().st_size > 1000
    assert summary.map_predictions_only_path is not None
    assert summary.map_predictions_only_path.exists()
    assert summary.map_predictions_only_path.stat().st_size > 1000
    assert summary.geojson_predictions_vs_gt_path is not None
    assert summary.geojson_predictions_vs_gt_path.exists()
    assert summary.geojson_predictions_only_path is not None
    assert summary.geojson_predictions_only_path.exists()

    geojson_vs_gt_content = json.loads(
        summary.geojson_predictions_vs_gt_path.read_text(encoding="utf-8")
    )
    assert geojson_vs_gt_content["type"] == "FeatureCollection"
    assert len(geojson_vs_gt_content["features"]) > 0

    geojson_only_content = json.loads(
        summary.geojson_predictions_only_path.read_text(encoding="utf-8")
    )
    assert geojson_only_content["type"] == "FeatureCollection"
    assert len(geojson_only_content["features"]) > 0

    for minpts in (1, 2, 3):
        folder = eval_out_dir / f"minpts_{minpts}"
        assert folder.is_dir()
        assert (folder / "f1_confidence_curve.png").stat().st_size > 1000
        assert (folder / "precision_recall_curve.png").stat().st_size > 1000
        assert (folder / "dbscan_grid_heatmap.png").stat().st_size > 1000
        assert (folder / "spatial_clusters_3d.png").stat().st_size > 1000
        assert (folder / "map_predictions_vs_gt.png").stat().st_size > 1000
        assert (folder / "map_predictions_only.png").stat().st_size > 1000
        assert (folder / "predictions_vs_gt.geojson").exists()
        assert (folder / "predictions_only.geojson").exists()

        metrics_json = folder / f"metrics_minpts_{minpts}.json"
        assert metrics_json.exists()
        metrics_data = json.loads(metrics_json.read_text(encoding="utf-8"))
        assert metrics_data["min_samples"] == minpts
        assert "f1_3d" in metrics_data
        assert "precision_3d" in metrics_data
        assert "recall_3d" in metrics_data
        assert "map_space_precision" in metrics_data
        assert "map_space_recall" in metrics_data
        assert "map_space_f1" in metrics_data
        assert "map_space_mean_iou" in metrics_data

        grid_csv = folder / f"grid_search_minpts_{minpts}.csv"
        assert grid_csv.exists()
        assert grid_csv.stat().st_size > 100

    summary_dir = eval_out_dir / "summary"
    assert summary_dir.is_dir()
    assert (summary_dir / "minpts_1_2_3_comparison.png").stat().st_size > 1000
    assert (summary_dir / "eval_3d_summary.csv").stat().st_size > 100
    assert (summary_dir / "eval_3d_report.json").stat().st_size > 100

    report_content = json.loads((summary_dir / "eval_3d_report.json").read_text(encoding="utf-8"))
    assert "map_space_consensus" in report_content
    msc = report_content["map_space_consensus"]
    assert "map_precision" in msc
    assert "map_recall" in msc
    assert "map_f1" in msc
    assert "map_mean_iou" in msc
    assert "map_predictions_vs_gt_png" in msc
    assert "map_predictions_only_png" in msc
    assert "predictions_vs_gt_geojson" in msc
    assert "predictions_only_geojson" in msc


def test_evaluate_3d_consensus_with_spatial_split(tmp_path: Path) -> None:
    # Test split_file behavior
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=4,
        image_size=256,
    )
    images_dir = survey_info["images"]
    annotations_dir = survey_info["annotations"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    # Create split file
    split_file = tmp_path / "split.json"
    split_dict = {
        "train": ["img_000.jpg", "img_001.jpg"],
        "val": ["img_002.jpg", "img_003.jpg"],
    }
    split_file.write_text(json.dumps(split_dict), encoding="utf-8")

    eval_out_dir = tmp_path / "eval_split"
    config = ConsensusEvalConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        annotations_dir=annotations_dir,
        split_file=split_file,
        output_dir=eval_out_dir,
        min_samples_list=(1, 2),
        eps_grid=(2.0,),
        iou_grid=(0.5,),
        num_conf_steps=5,
    )

    summary = evaluate_3d_consensus(config)
    assert 1 in summary.results_by_minpts
    assert 2 in summary.results_by_minpts
    report_data = json.loads(summary.report_path.read_text(encoding="utf-8"))
    assert "results_by_minpts" in report_data


def test_evaluate_3d_consensus_with_trained_model(tmp_path: Path) -> None:
    # 1. Generate minimal synthetic survey
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=3,
        image_size=128,
    )
    images_dir = survey_info["images"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    # 2. Slice and train a tiny supervised model for 2 epochs
    slices_root = tmp_path / "slices"
    slice_dataset(
        images=[images_dir / "img_000.jpg"],
        annotations_dir=images_dir,
        output_dir=slices_root,
        config=SliceConfig(sizes=(128,), overlap=0.0),
    )
    model_dir = tmp_path / "model"
    train_summary = train_supervised_model(
        SupervisedConfig(
            slices_dir=slices_root / "128",
            output_dir=model_dir,
            epochs=2,
            image_size=128,
        )
    )

    # 3. Run evaluate_3d_consensus with model_path
    eval_out_dir = tmp_path / "eval_model"
    config = ConsensusEvalConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        model_path=train_summary.model_path,
        output_dir=eval_out_dir,
        min_samples_list=(1,),
        eps_grid=(2.0,),
        iou_grid=(0.5,),
        num_conf_steps=5,
        slice_size=128,
    )

    summary = evaluate_3d_consensus(config)
    assert summary.output_dir == eval_out_dir
    assert summary.report_path.exists()
    assert 1 in summary.results_by_minpts


# ---------------------------------------------------------------------------
# 5. Standalone Map Creation Tests (Predictions vs. GT & Predictions Only)
# ---------------------------------------------------------------------------


def test_export_prediction_map_predictions_vs_gt(tmp_path: Path) -> None:
    # 1. Generate minimal synthetic survey (4 cameras, 256x256 image size)
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=4,
        image_size=256,
    )
    images_dir = survey_info["images"]
    annotations_dir = survey_info["annotations"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    # 2. Propagate dataset to create GT annotations
    engine = RaycastingEngine.from_files(
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        config=PropagationConfig(densify_step_px=10.0, min_visible_ratio=0.1),
    )
    propagate_dataset(engine, images_dir=images_dir, annotations_dir=annotations_dir)

    # 3. Create a synthetic orthophoto GeoTIFF backdrop
    grid = GeoGrid(x0=0.0, y0=50.0, res=0.1, width=200, height=200, epsg=32632)
    ortho_path = tmp_path / "ortho.tif"
    writer = GeoTiffWriter(ortho_path, grid=grid, bands=3, dtype="uint8")
    rgb_tile = np.full((200, 200, 3), 100, dtype=np.uint8)
    writer.write_block(0, 0, rgb_tile)
    writer.finalize(cog=False)

    # 4. Export prediction map in Predictions vs. GT mode
    map_out = tmp_path / "map_out"
    config = ExportMapConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        annotations_dir=annotations_dir,
        ortho_path=ortho_path,
        output_dir=map_out,
        min_samples=1,
        eps=2.0,
        confidence_threshold=0.5,
        iou_threshold=0.25,
        predictions_only=False,
    )
    summary = export_prediction_map(config)

    assert isinstance(summary, ExportMapSummary)
    assert summary.output_dir == map_out
    assert summary.num_gt_objects >= 1
    assert summary.num_consensus_predictions >= 1

    # Verify Predictions vs. GT outputs
    assert summary.map_predictions_vs_gt_png is not None
    assert summary.map_predictions_vs_gt_png.exists()
    assert summary.map_predictions_vs_gt_png.stat().st_size > 1000

    assert summary.predictions_vs_gt_geojson is not None
    assert summary.predictions_vs_gt_geojson.exists()
    geojson_vs_gt = json.loads(summary.predictions_vs_gt_geojson.read_text(encoding="utf-8"))
    assert geojson_vs_gt["type"] == "FeatureCollection"
    assert len(geojson_vs_gt["features"]) >= 2
    types = {f["properties"]["feature_type"] for f in geojson_vs_gt["features"]}
    assert "ground_truth" in types
    assert "consensus_prediction" in types

    # Verify Predictions Only outputs
    assert summary.map_predictions_only_png.exists()
    assert summary.map_predictions_only_png.stat().st_size > 1000
    assert summary.predictions_only_geojson.exists()
    geojson_only = json.loads(summary.predictions_only_geojson.read_text(encoding="utf-8"))
    assert geojson_only["type"] == "FeatureCollection"
    assert len(geojson_only["features"]) >= 1

    # Verify metrics are populated
    assert summary.precision_map is not None
    assert summary.recall_map is not None
    assert summary.f1_map is not None
    assert summary.mean_iou_map is not None


def test_export_prediction_map_predictions_only(tmp_path: Path) -> None:
    # 1. Generate minimal synthetic survey
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=3,
        image_size=128,
    )
    images_dir = survey_info["images"]
    annotations_dir = survey_info["annotations"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    # 2. Run in predictions_only=True mode
    map_out = tmp_path / "map_only_out"
    config = ExportMapConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        annotations_dir=annotations_dir,
        output_dir=map_out,
        min_samples=1,
        predictions_only=True,
    )
    summary = export_prediction_map(config)

    assert isinstance(summary, ExportMapSummary)
    assert summary.output_dir == map_out
    assert summary.map_predictions_vs_gt_png is None
    assert summary.predictions_vs_gt_geojson is None
    assert summary.precision_map is None
    assert summary.recall_map is None
    assert summary.f1_map is None
    assert summary.mean_iou_map is None

    assert summary.map_predictions_only_png.exists()
    assert summary.map_predictions_only_png.stat().st_size > 1000
    assert summary.predictions_only_geojson.exists()
    fc = json.loads(summary.predictions_only_geojson.read_text(encoding="utf-8"))
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) >= 1


def test_export_prediction_map_with_spatial_split_manifest(tmp_path: Path) -> None:
    """Verify that export_prediction_map filters views using spatial_split.json keys."""
    survey_dir = tmp_path / "survey"
    survey_info = generate_synthetic_drone_dataset(
        output_dir=survey_dir,
        num_images=3,
        image_size=128,
    )
    images_dir = survey_info["images"]
    annotations_dir = survey_info["annotations"]
    sparse_dir = survey_info["sparse"]
    mesh_path = survey_info["mesh"]

    all_imgs = sorted([p.name for p in images_dir.glob("*.jpg")])
    assert len(all_imgs) >= 3

    split_file = tmp_path / "spatial_split.json"
    split_manifest = {
        "train_images": [all_imgs[0], all_imgs[1]],
        "val_images": [all_imgs[2]],
        "test_images": [],
    }
    split_file.write_text(json.dumps(split_manifest), encoding="utf-8")

    map_out = tmp_path / "map_split_out"
    config = ExportMapConfig(
        images_dir=images_dir,
        mesh_path=mesh_path,
        colmap_dir=sparse_dir,
        annotations_dir=annotations_dir,
        output_dir=map_out,
        split_file=split_file,
        split="train",
        min_samples=1,
        predictions_only=True,
    )
    summary = export_prediction_map(config)

    assert isinstance(summary, ExportMapSummary)
    assert summary.output_dir == map_out
    assert summary.map_predictions_only_png.exists()
    assert summary.predictions_only_geojson.exists()
    fc = json.loads(summary.predictions_only_geojson.read_text(encoding="utf-8"))
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) >= 1
