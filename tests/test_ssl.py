"""Unit tests for Self-Supervised Learning (SSL) and DINOv3-First Distillation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import torch
import torch.nn as nn
from PIL import Image

from raylabel._typed.ssl_backends import (
    DINOV3_MODELS,
    FallbackConvNeXt,
    FallbackViT,
    build_ssl_heads_and_losses,
    download_dinov3_weights,
    forward_distill_teacher,
    forward_features,
    is_dinov3_variant,
    load_dinov3_backbone,
    load_student_backbone,
    read_hf_token,
    resolve_dinov3_variant,
)
from raylabel.tiers import GpuTier
from raylabel.training.trainer import (
    DINOV3_MODELS as TRAINER_DINOV3_MODELS,
)
from raylabel.training.trainer import (
    SslConfig,
    TileDataset,
    find_tile_images,
    query_similar,
    train_ssl,
)
from raylabel.training.trainer import (
    download_dinov3_weights as trainer_download_dinov3_weights,
)
from raylabel.training.trainer import (
    read_hf_token as trainer_read_hf_token,
)
from raylabel.training.trainer import (
    resolve_dinov3_variant as trainer_resolve_dinov3_variant,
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


def test_resolve_dinov3_variant_aliases() -> None:
    # 1. vits16 aliases
    for alias in (
        "vits16",
        "dinov3-vits16",
        "small",
        "dinov3",
        "facebook/dinov3-vits16-pretrain-lvd1689m",
    ):
        assert resolve_dinov3_variant(alias) == "vits16"
        assert trainer_resolve_dinov3_variant(alias) == "vits16"
        assert is_dinov3_variant(alias)

    # 2. convnext-tiny aliases
    for alias in (
        "convnext-tiny",
        "dinov3-convnext-tiny",
        "tiny",
        "dinov3-tiny",
        "convnext",
        "dinov3-convnext",
    ):
        assert resolve_dinov3_variant(alias) == "convnext-tiny"
        assert is_dinov3_variant(alias)

    # 3. vitb16 aliases
    for alias in ("vitb16", "dinov3-vitb16", "base", "dinov3-base"):
        assert resolve_dinov3_variant(alias) == "vitb16"
        assert is_dinov3_variant(alias)

    # 4. vitl16-lvd1689m aliases
    for alias in ("vitl16", "vitl16-lvd1689m", "dinov3-vitl16", "large", "dinov3-large"):
        assert resolve_dinov3_variant(alias) == "vitl16-lvd1689m"
        assert is_dinov3_variant(alias)

    # 5. vitl16-sat493m aliases
    for alias in (
        "sat493m",
        "vitl16-sat493m",
        "dinov3-sat",
        "satellite",
        "dinov3-vitl16-sat493m",
        "sat",
        "dinov3-satellite",
    ):
        assert resolve_dinov3_variant(alias) == "vitl16-sat493m"
        assert is_dinov3_variant(alias)

    # Invalid names
    with pytest.raises(ValueError, match="Unknown DINOv3 variant"):
        resolve_dinov3_variant("unknown_model_foo")

    assert not is_dinov3_variant("unknown_model_foo")
    assert not is_dinov3_variant("resnet18")


def test_dinov3_models_dictionary() -> None:
    expected_variants = {"vits16", "convnext-tiny", "vitb16", "vitl16-lvd1689m", "vitl16-sat493m"}
    assert set(DINOV3_MODELS.keys()) == expected_variants
    assert set(TRAINER_DINOV3_MODELS.keys()) == expected_variants
    assert DINOV3_MODELS["vitl16-sat493m"] == "facebook/dinov3-vitl16-pretrain-sat493m"
    assert DINOV3_MODELS["convnext-tiny"] == "facebook/dinov3-convnext-tiny-pretrain-lvd1689m"


def test_read_hf_token_from_env_and_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = tmp_path / ".env"

    # Case 1: os.environ has precedence
    monkeypatch.setenv("HF_TOKEN", "env_token_val_123")
    assert read_hf_token(env_file) == "env_token_val_123"
    assert trainer_read_hf_token(env_file) == "env_token_val_123"

    # Case 2: os.environ is unset, .env exists with double quotes
    monkeypatch.delenv("HF_TOKEN", raising=False)
    env_file.write_text('HF_TOKEN="quoted_hf_token_456"\nOTHER_VAR=abc\n', encoding="utf-8")
    assert read_hf_token(env_file) == "quoted_hf_token_456"

    # Case 3: single quotes and surrounding whitespace
    env_file.write_text("  HF_TOKEN = 'single_quoted_789'  \n", encoding="utf-8")
    assert read_hf_token(env_file) == "single_quoted_789"

    # Case 4: unquoted with comments
    env_file.write_text("# This is a comment\nexport HF_TOKEN=raw_token_xyz\n", encoding="utf-8")
    assert read_hf_token(env_file) == "raw_token_xyz"

    # Case 5: file does not exist and env unset
    missing_file = tmp_path / "nonexistent.env"
    assert read_hf_token(missing_file) is None


def test_forward_features_and_distill_teacher_vit_and_convnext() -> None:
    # 1. 3D ViT model output: (B=2, N=197, D=384)
    class DummyViT(nn.Module):
        def forward(self, x: torch.Tensor, return_patches: bool = False) -> Any:
            b = x.shape[0]
            cls_tok = torch.ones(b, 384) * 2.0
            patch_toks = torch.ones(b, 196, 384) * 3.0
            if return_patches:
                return cls_tok, patch_toks
            return cls_tok

    vit_mod = DummyViT()
    feat = forward_features(vit_mod, torch.randn(2, 3, 64, 64))
    assert feat.shape == (2, 384)
    assert torch.allclose(feat, torch.ones(2, 384) * 2.0)

    t_cls, t_patches = forward_distill_teacher(vit_mod, torch.randn(2, 3, 64, 64))
    assert t_cls.shape == (2, 384)
    assert t_patches is not None
    assert t_patches.shape == (2, 196, 384)

    # 2. Raw HF-like 3D ViT ModelOutput with last_hidden_state
    class MockHfViTOutput:
        def __init__(self, hidden: torch.Tensor, pooler: torch.Tensor | None = None) -> None:
            self.last_hidden_state = hidden
            self.pooler_output = pooler

    class DummyHfViT(nn.Module):
        def forward(self, x: torch.Tensor) -> Any:
            b = x.shape[0]
            # [CLS, 4 registers, 192 patches] -> 197 tokens
            hidden = torch.ones(b, 197, 384)
            pooler = torch.ones(b, 384) * 5.0
            return MockHfViTOutput(hidden, pooler)

    hf_vit = DummyHfViT()
    feat_hf = forward_features(hf_vit, torch.randn(2, 3, 64, 64))
    assert feat_hf.shape == (2, 384)
    assert torch.allclose(feat_hf, torch.ones(2, 384) * 5.0)

    cls_hf, patches_hf = forward_distill_teacher(hf_vit, torch.randn(2, 3, 64, 64))
    assert cls_hf.shape == (2, 384)
    assert patches_hf is not None
    assert patches_hf.shape == (2, 192, 384)

    # 3. 4D ConvNeXT Fallback model: (B=2, C=768, H=2, W=2) for 64x64 input
    conv_fallback = FallbackConvNeXt(embed_dim=768)
    feat_conv = forward_features(conv_fallback, torch.randn(2, 3, 64, 64))
    assert feat_conv.shape == (2, 768)

    cls_conv, patches_conv = forward_distill_teacher(conv_fallback, torch.randn(2, 3, 64, 64))
    assert cls_conv.shape == (2, 768)
    assert patches_conv is not None
    # 64 // 32 = 2 -> 2*2 = 4 patches
    assert patches_conv.shape == (2, 4, 768)

    # 4. Raw HF-like 4D ConvNeXT ModelOutput with last_hidden_state
    class MockHfConvOutput:
        def __init__(self, hidden: torch.Tensor, pooler: torch.Tensor | None = None) -> None:
            self.last_hidden_state = hidden
            self.pooler_output = pooler

    class DummyHfConvNeXt(nn.Module):
        def __init__(self, with_pooler: bool = True) -> None:
            super().__init__()
            self.with_pooler = with_pooler

        def forward(self, x: torch.Tensor) -> Any:
            b = x.shape[0]
            # (B, C=768, H=7, W=7)
            hidden = torch.ones(b, 768, 7, 7) * 4.0
            pooler = torch.ones(b, 768) * 8.0 if self.with_pooler else None
            return MockHfConvOutput(hidden, pooler)

    hf_conv_pool = DummyHfConvNeXt(with_pooler=True)
    assert forward_features(hf_conv_pool, torch.randn(2, 3, 224, 224)).shape == (2, 768)
    cls_p, spat_p = forward_distill_teacher(hf_conv_pool, torch.randn(2, 3, 224, 224))
    assert cls_p.shape == (2, 768)
    assert torch.allclose(cls_p, torch.ones(2, 768) * 8.0)
    assert spat_p is not None
    assert spat_p.shape == (2, 49, 768)

    hf_conv_nopool = DummyHfConvNeXt(with_pooler=False)
    assert forward_features(hf_conv_nopool, torch.randn(2, 3, 224, 224)).shape == (2, 768)
    cls_np, spat_np = forward_distill_teacher(hf_conv_nopool, torch.randn(2, 3, 224, 224))
    assert cls_np.shape == (2, 768)
    assert torch.allclose(cls_np, torch.ones(2, 768) * 4.0)
    assert spat_np is not None
    assert spat_np.shape == (2, 49, 768)


def test_load_dinov3_backbone_expanded_variants() -> None:
    # 1. convnext-tiny
    b_conv = load_dinov3_backbone(size="convnext-tiny", allow_fallback=True)
    assert b_conv.embed_dim == 768
    assert b_conv.has_patch_tokens
    assert b_conv.name == "dinov3-convnext-tiny"

    # 2. vitl16-sat493m
    b_sat = load_dinov3_backbone(size="sat493m", allow_fallback=True)
    assert b_sat.embed_dim == 1024
    assert b_sat.has_patch_tokens
    assert b_sat.name == "dinov3-vitl16-sat493m"

    # 3. vitl16-lvd1689m
    b_lvd = load_dinov3_backbone(size="vitl16", allow_fallback=True)
    assert b_lvd.embed_dim == 1024
    assert b_lvd.has_patch_tokens
    assert b_lvd.name == "dinov3-vitl16-lvd1689m"


def test_load_dinov3_backbone_local_weights_dir(tmp_path: Path) -> None:
    # Setup mock local checkpoint directory with config.json
    local_dir = tmp_path / "dinov3" / "vits16"
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / "config.json").write_text('{"hidden_size": 384}', encoding="utf-8")

    bundle = load_dinov3_backbone(
        size="vits16",
        weights_dir=tmp_path / "dinov3",
        allow_fallback=True,
    )
    assert bundle.embed_dim == 384
    assert bundle.name == "dinov3-vits16"


def test_download_dinov3_weights(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, Any]] = []

    def fake_snapshot_download(**kwargs: Any) -> str:
        calls.append(kwargs)
        local_dir = Path(kwargs["local_dir"])
        local_dir.mkdir(parents=True, exist_ok=True)
        (local_dir / "config.json").write_text("{}", encoding="utf-8")
        return str(local_dir)

    import huggingface_hub  # type: ignore

    monkeypatch.setattr(huggingface_hub, "snapshot_download", fake_snapshot_download)

    # 1. Default download ("all")
    results = download_dinov3_weights(output_root=tmp_path, token="test_token_123")
    assert len(results) == 4
    assert "vits16" in results
    assert "convnext-tiny" in results
    assert "vitl16-lvd1689m" in results
    assert "vitl16-sat493m" in results
    assert len(calls) == 4
    assert calls[0]["token"] == "test_token_123"

    # 2. Specific variant download via alias
    calls.clear()
    spec_results = trainer_download_dinov3_weights(
        variants=["sat493m", "tiny"], output_root=tmp_path, token="test_tok"
    )
    assert len(spec_results) == 2
    assert "vitl16-sat493m" in spec_results
    assert "convnext-tiny" in spec_results
    assert len(calls) == 2


def test_train_ssl_distill_with_satellite_teacher(
    synthetic_tiles_dir: Path, tmp_path: Path
) -> None:
    out_dir = tmp_path / "out_distill_sat"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="distill",
        backbone="sat493m",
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


def test_train_ssl_embed_with_convnext_tiny(synthetic_tiles_dir: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out_embed_conv"
    config = SslConfig(
        data_dir=synthetic_tiles_dir,
        output_dir=out_dir,
        method="embed",
        backbone="convnext-tiny",
        gpu_tier=GpuTier.CPU,
        batch_size=2,
        image_size=64,
    )
    summary = train_ssl(config)
    assert summary.mode == "embed"
    assert summary.backbone == "dinov3-convnext-tiny"
    assert summary.num_images == 4

    payload = torch.load(summary.embeddings_path, map_location="cpu", weights_only=False)
    assert payload["embeddings"].shape[1] == 768
