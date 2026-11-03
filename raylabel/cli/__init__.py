"""RayLabel Command Line Interface (CLI) modular package.

Provides commands for:
* Hardware inspection and GPU tier profiles (`gpu-info`)
* Sample dataset fetching / synthetic survey generation (`fetch-sample`)
* Incremental COLMAP SfM and Open3D Poisson meshing (`reconstruct`)
* GPS EXIF extraction and UTM similarity alignment (`georef`)
* True orthophoto and DSM generation (`ortho`)
* Interactive Labelme annotation GUI with live raycasting (`annotate`)
* Batch headless polygon propagation across views (`propagate`)
* Leakage-free 3D raycast spatial dataset partitioning (`spatial-split`)
* Offline multi-scale SAHI slicing and COCO dataset export (`slice`)
* DINOv3-first SSL distillation and training (`train-ssl`)
* Supervised segmentation model training (`train-model`)
* Semi-supervised pre-labeling with 3D consensus (`prelabel`)
* Label and FP/FN prediction auditing (`audit-labels`)
* 3D DBSCAN consensus model evaluation (`eval-3d`)
* Standalone map creation and spatial overlays (`export-map`)
* Frozen embedding extraction (`embed`)
* Cosine similarity nearest neighbor search (`similar`)
* Official Meta DINOv3 weight downloading (`download-weights`)
"""

from __future__ import annotations

from raylabel.cli._common import app, console
from raylabel.cli.annotation import annotate, propagate, slice_cmd
from raylabel.cli.evaluation import eval_3d_cmd, export_map_cmd, spatial_split_cmd
from raylabel.cli.photogrammetry import fetch_sample, georef, gpu_info, ortho, reconstruct
from raylabel.cli.training import (
    audit_labels,
    audit_labels_cmd,
    cmd_download_weights,
    download_weights_cmd,
    embed_cmd,
    prelabel,
    prelabel_cmd,
    similar,
    similar_cmd,
    train_model,
    train_model_cmd,
    train_ssl_cmd,
)
from raylabel.training.trainer import download_dinov3_weights

__all__ = [
    "annotate",
    "app",
    "audit_labels",
    "audit_labels_cmd",
    "cmd_download_weights",
    "console",
    "download_dinov3_weights",
    "download_weights_cmd",
    "embed_cmd",
    "eval_3d_cmd",
    "export_map_cmd",
    "fetch_sample",
    "georef",
    "gpu_info",
    "ortho",
    "prelabel",
    "prelabel_cmd",
    "propagate",
    "reconstruct",
    "similar",
    "similar_cmd",
    "slice_cmd",
    "spatial_split_cmd",
    "train_model",
    "train_model_cmd",
    "train_ssl_cmd",
]
