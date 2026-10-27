"""Self-Supervised Learning (SSL), Active Learning, and Model Training module."""

from __future__ import annotations

from raylabel.training.active_learning import (
    AuditConfig,
    AuditSummary,
    PrelabelConfig,
    PrelabelSummary,
    SupervisedConfig,
    SupervisedSummary,
    audit_dataset_labels,
    predict_raw_image,
    prelabel_raw_images,
    train_supervised_model,
)
from raylabel.training.trainer import (
    DINOV3_MODELS,
    SslConfig,
    SslMethod,
    TileDataset,
    TrainSummary,
    download_dinov3_weights,
    extract_embeddings,
    find_tile_images,
    query_similar,
    read_hf_token,
    resolve_dinov3_variant,
    train_ssl,
)

__all__ = [
    "DINOV3_MODELS",
    "AuditConfig",
    "AuditSummary",
    "PrelabelConfig",
    "PrelabelSummary",
    "SslConfig",
    "SslMethod",
    "SupervisedConfig",
    "SupervisedSummary",
    "TileDataset",
    "TrainSummary",
    "audit_dataset_labels",
    "download_dinov3_weights",
    "extract_embeddings",
    "find_tile_images",
    "predict_raw_image",
    "prelabel_raw_images",
    "query_similar",
    "read_hf_token",
    "resolve_dinov3_variant",
    "train_ssl",
    "train_supervised_model",
]
