"""Unit tests for Self-Supervised Learning (SSL) and DINOv3-First Distillation."""

from __future__ import annotations

from pathlib import Path

import pytest
import torch
from PIL import Image

from raylabel._typed.ssl_backends import (
    FallbackViT,
    build_ssl_heads_and_losses,
    load_dinov3_backbone,
    load_student_backbone,
)
from raylabel.tiers import GpuTier
from raylabel.training.trainer import (
    SslConfig,
    TileDataset,
    find_tile_images,
    query_similar,
    train_ssl,
)


@pytest.fixture
def synthetic_tiles_dir(tmp_path: Path) -> Path:
    """Create a temporary directory containing synthetic RGB image tiles."""
    img_dir = tmp_path / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    for i, col in enumerate(colors):
        img = Image.new("RGB", (64, 64), color=col)
        img.save(img_dir / f"tile_{i:03d}.png")
    return tmp_path


def test_fallback_vit_structure_and_freezing() -> None:
    vit = FallbackViT(embed_dim=192, num_layers=4, num_heads=3, patch_size=16, image_size=64)
    x = torch.randn(2, 3, 64, 64)

    # CLS token only
    cls_tok = vit(x, return_patches=False)
    assert isinstance(cls_tok, torch.Tensor)
    assert cls_tok.shape == (2, 192)

    # CLS + patch tokens
    cls_tok, patches = vit(x, return_patches=True)
    assert cls_tok.shape == (2, 192)
    # (64 // 16) ** 2 = 16 patches
    assert patches.shape == (2, 16, 192)

    # Test freezing blocks
    vit.freeze_blocks(2)
    assert not vit.cls_token.requires_grad
    assert not vit.pos_embed.requires_grad
    for param in vit.patch_embed.parameters():
        assert not param.requires_grad
    for param in vit.layers[0].parameters():
        assert not param.requires_grad
    for param in vit.layers[1].parameters():
        assert not param.requires_grad
    # Layers 2 and 3 should remain trainable
    assert any(p.requires_grad for p in vit.layers[2].parameters())


def test_load_dinov3_backbone_vits16() -> None:
    bundle = load_dinov3_backbone(size="vits16", frozen_blocks=12, allow_fallback=True)
    assert bundle.embed_dim == 384
    assert bundle.has_patch_tokens
    assert "dinov3-vits16" in bundle.name
    # All parameters should be frozen
    assert all(not p.requires_grad for p in bundle.module.parameters())


def test_load_dinov3_backbone_vitb16() -> None:
    bundle = load_dinov3_backbone(size="vitb16", frozen_blocks=0, allow_fallback=True)
    assert bundle.embed_dim == 768
    assert bundle.has_patch_tokens
    assert "dinov3-vitb16" in bundle.name


def test_load_student_backbone_architectures() -> None:
    # 1. YOLO-n (or MobileNetV3 fallback)
    s_yolo = load_student_backbone("yolo-n")
    assert s_yolo.embed_dim in (256, 576)
    x = torch.randn(2, 3, 64, 64)
    feat, spatial = s_yolo.module(x, return_spatial=True)
    assert feat.shape[0] == 2
    assert spatial.dim() == 4

    # 2. ResNet18
    s_r18 = load_student_backbone("resnet18")
    assert s_r18.embed_dim == 512
    feat, spatial = s_r18.module(x, return_spatial=True)
    assert feat.shape == (2, 512)

    # 3. ViT-S/16
    s_vit = load_student_backbone("vit_s_16")
    assert s_vit.embed_dim == 384
    assert s_vit.has_patch_tokens


def test_build_ssl_heads_and_losses() -> None:
    # 1. SimCLR
    sim_bundle = build_ssl_heads_and_losses("simclr", embed_dim=384, output_dim=128)
    head_sim = sim_bundle.head
    z1 = head_sim(torch.randn(2, 384))
    z2 = head_sim(torch.randn(2, 384))
    loss_sim = sim_bundle.loss_fn(z1, z2)
    assert isinstance(loss_sim, torch.Tensor)

    # 2. DINO
    dino_bundle = build_ssl_heads_and_losses("dino", embed_dim=384, output_dim=1024)
    head_dino = dino_bundle.head
    t1 = head_dino(torch.randn(2, 384))
    t2 = head_dino(torch.randn(2, 384))
    s1 = head_dino(torch.randn(2, 384))
    s2 = head_dino(torch.randn(2, 384))
    loss_dino = dino_bundle.loss_fn([t1, t2], [s1, s2], epoch=0)
    assert isinstance(loss_dino, torch.Tensor)

    # 3. DINOv2 with KoLeo
    dinov2_bundle = build_ssl_heads_and_losses("dinov2", embed_dim=384, output_dim=1024)
    assert dinov2_bundle.aux_loss_fn is not None
    koleo_loss = dinov2_bundle.aux_loss_fn(torch.nn.functional.normalize(s1, dim=-1))
    assert isinstance(koleo_loss, torch.Tensor)

    # 4. Distill
    distill_bundle = build_ssl_heads_and_losses("distill", embed_dim=512, teacher_embed_dim=384)
    proj = distill_bundle.head
    p_cls, p_spat = proj(torch.randn(2, 512), torch.randn(2, 512, 4, 4))
    assert p_cls.shape == (2, 384)
    assert p_spat.shape == (2, 384, 4, 4)
    loss_dist = distill_bundle.loss_fn(p_cls, torch.randn(2, 384), p_spat, torch.randn(2, 16, 384))
    assert isinstance(loss_dist, torch.Tensor)


def test_tile_dataset_and_find(synthetic_tiles_dir: Path) -> None:
    images = find_tile_images(synthetic_tiles_dir)
    assert len(images) == 4

    ds = TileDataset(images)
    assert len(ds) == 4
    img, path_str = ds[0]
    assert isinstance(img, Image.Image)
    assert "tile_000.png" in path_str


def test_train_ssl_embed_mode(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_embed"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="embed",
        gpu_tier=GpuTier.CPU,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)
    assert summary.mode == "embed"
    assert summary.num_images == 4
    assert summary.backbone_path.exists()
    assert summary.embeddings_path.exists()

    # Verify embeddings payload
    payload = torch.load(summary.embeddings_path, map_location="cpu", weights_only=False)
    assert "paths" in payload
    assert "embeddings" in payload
    assert payload["embeddings"].shape[0] == 4
    assert payload["embeddings"].shape[1] == 384  # ViT-S/16 embed dim


def test_train_ssl_distill_mode(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_distill"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="distill",
        backbone="yolo-n",
        gpu_tier=GpuTier.CPU,
        epochs=1,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)
    assert summary.mode == "distill"
    assert summary.epochs == 1
    assert summary.backbone_path.exists()
    assert summary.embeddings_path.exists()


def test_train_ssl_simclr_mode(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_simclr"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="simclr",
        backbone="resnet18",
        gpu_tier=GpuTier.CPU,
        epochs=1,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)
    assert summary.mode == "simclr"
    assert summary.epochs == 1
    assert summary.backbone_path.exists()
    assert summary.embeddings_path.exists()


def test_train_ssl_dino_mode(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_dino"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="dino",
        backbone="vit_s_16",
        gpu_tier=GpuTier.CPU,
        epochs=1,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)
    assert summary.mode == "dino"
    assert summary.epochs == 1
    assert summary.backbone_path.exists()
    assert summary.embeddings_path.exists()


def test_query_similar(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_query"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="embed",
        gpu_tier=GpuTier.CPU,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)

    # 1. Query an existing tile
    first_tile = find_tile_images(synthetic_tiles_dir)[0]
    results = query_similar(summary.embeddings_path, first_tile, top_k=2)
    assert len(results) == 2
    # Top match should be the query image itself with cosine similarity ~ 1.0
    top_path, top_sim = results[0]
    assert Path(top_path).name == first_tile.name
    assert pytest.approx(top_sim, abs=1e-3) == 1.0

    # 2. Query an external image
    ext_img_path = tmp_path / "external.png"
    Image.new("RGB", (64, 64), color=(255, 0, 0)).save(ext_img_path)
    ext_results = query_similar(summary.embeddings_path, ext_img_path, top_k=2)
    assert len(ext_results) == 2
    # Red external tile should be closest to red tile_000
    assert "tile_000.png" in ext_results[0][0]
