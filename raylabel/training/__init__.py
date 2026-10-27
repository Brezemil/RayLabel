"""Self-Supervised Learning (SSL) and DINOv3-First Distillation module."""

from __future__ import annotations

from raylabel.training.trainer import (
    SslConfig,
    SslMethod,
    TileDataset,
    TrainSummary,
    extract_embeddings,
    find_tile_images,
    query_similar,
    train_ssl,
)

__all__ = [
    "SslConfig",
    "SslMethod",
    "TileDataset",
    "TrainSummary",
    "extract_embeddings",
    "find_tile_images",
    "query_similar",
    "train_ssl",
]
