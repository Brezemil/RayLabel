"""Self-Supervised Learning (SSL) and DINOv3-First Distillation training pipelines.

Supports 4 core modes tailored across GPU tiers:
* ``"embed"`` (CPU default): Frozen backbone feature extraction and L2-normalized embedding store.
* ``"distill"`` (<2 GB default): Frozen fp16 DINOv3 ViT-S/16 teacher distilled into a compact
  student (YOLO-n or MobileNetV3-Small) matching CLS cosine distance and spatial patch tokens.
* ``"simclr"``: Lightly SimCLR with two augmented views and NTXent loss.
* ``"dino"`` / ``"dinov2"`` (>=4 GB default): Lightly DINO multi-crop with EMA teacher and KoLeo
  differential entropy regularization.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import torch
import torch.nn.functional as F  # noqa: N812
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from raylabel._typed.ssl_backends import (
    DINOV3_MODELS,
    AmpScaler,
    BackboneBundle,
    autocast_context,
    build_dino_transform,
    build_eval_transform,
    build_simclr_transform,
    build_ssl_heads_and_losses,
    compute_dino_loss,
    compute_distill_loss,
    compute_koleo_loss,
    compute_simclr_loss,
    copy_weights,
    download_dinov3_weights,
    forward_distill_student,
    forward_distill_teacher,
    forward_features,
    forward_head,
    forward_projector,
    is_dinov3_variant,
    load_dinov3_backbone,
    load_student_backbone,
    read_hf_token,
    resolve_dinov3_variant,
    update_ema_weights,
)
from raylabel.slicing import is_derived_geo_raster
from raylabel.tiers import GpuTier, resolve_profile

logger = logging.getLogger(__name__)

__all__ = [
    "DINOV3_MODELS",
    "IMAGE_EXTENSIONS",
    "SslConfig",
    "SslMethod",
    "TileDataset",
    "TrainSummary",
    "download_dinov3_weights",
    "extract_embeddings",
    "find_tile_images",
    "query_similar",
    "read_hf_token",
    "resolve_dinov3_variant",
    "train_ssl",
]

SslMethod = Literal["dino", "simclr", "dinov2", "distill", "embed"]
IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".tif", ".tiff")


@dataclass(slots=True)
class SslConfig:
    """Configuration for self-supervised training or feature extraction."""

    data_dir: Path
    output_dir: Path
    method: SslMethod | None = None
    backbone: str = "dinov3"
    gpu_tier: GpuTier | None = None
    epochs: int = 10
    batch_size: int | None = None
    lr: float = 1e-4
    image_size: int | None = None
    max_samples: int | None = None


@dataclass(slots=True)
class TrainSummary:
    """Summary of a completed training or feature extraction run."""

    tier: GpuTier
    mode: str
    backbone: str
    epochs: int
    num_images: int
    final_loss: float
    backbone_path: Path
    embeddings_path: Path


# ---------------------------------------------------------------------------
# Tile Dataset
# ---------------------------------------------------------------------------


def find_tile_images(data_dir: Path) -> list[Path]:
    """Recursively discover tile images in ``data_dir`` or ``data_dir / 'images'``, excluding derived rasters."""
    if is_derived_geo_raster(data_dir):
        raise ValueError(
            f"All model training must run on raw UAV input imagery, never on orthophotos or DSMs: '{data_dir}'"
        )
    if data_dir.is_file():
        if data_dir.suffix.lower() in IMAGE_EXTENSIONS:
            return [data_dir]
        return []

    search_dir = data_dir / "images" if (data_dir / "images").is_dir() else data_dir
    all_files: list[Path] = [
        p for p in search_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    valid_files: list[Path] = [p for p in all_files if not is_derived_geo_raster(p)]
    if not valid_files and all_files:
        raise ValueError(
            f"All model training must run on raw UAV input imagery, never on orthophotos or DSMs. "
            f"Found only derived rasters in '{data_dir}'."
        )
    valid_files.sort()
    return valid_files


class TileDataset(Dataset[tuple[Any, str]]):
    """Fast PyTorch dataset for sliced drone tile directories."""

    def __init__(
        self,
        image_paths: Sequence[Path],
        transform: Callable[[Image.Image], Any] | None = None,
    ) -> None:
        self.image_paths: list[Path] = list(image_paths)
        self.transform: Callable[[Image.Image], Any] | None = transform

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, idx: int) -> tuple[Any, str]:
        path = self.image_paths[idx]
        with Image.open(path) as img:
            rgb = img.convert("RGB")
        data = self.transform(rgb) if self.transform is not None else rgb
        return data, str(path)


# ---------------------------------------------------------------------------
# Embedding Extraction & Querying
# ---------------------------------------------------------------------------


def extract_embeddings(
    backbone: BackboneBundle,
    data_dir: Path,
    output_dir: Path,
    tier: GpuTier,
    batch_size: int = 16,
    image_size: int = 224,
    device: torch.device | None = None,
    max_samples: int | None = None,
) -> tuple[Path, torch.Tensor, list[str]]:
    """Extract L2-normalized embeddings for all tiles in ``data_dir`` and save to ``embeddings.pt``."""
    image_paths = find_tile_images(data_dir)
    if max_samples is not None and max_samples > 0:
        image_paths = image_paths[:max_samples]

    if not image_paths:
        raise ValueError(f"No valid tile images found in '{data_dir}'")

    dev = device if device is not None else torch.device("cpu")
    backbone.module.to(dev)
    backbone.module.eval()

    eval_tf = build_eval_transform(image_size=image_size)
    dataset = TileDataset(image_paths, transform=eval_tf)
    dataloader: DataLoader[tuple[Any, str]] = DataLoader(
        dataset, batch_size=batch_size, shuffle=False, num_workers=0
    )

    all_embeddings: list[torch.Tensor] = []
    all_paths: list[str] = []

    with torch.no_grad():
        for batch_data, batch_paths in dataloader:
            images_tensor: torch.Tensor = batch_data.to(dev)
            feats = forward_features(backbone.module, images_tensor)
            norm_feats = F.normalize(feats, p=2, dim=-1)
            all_embeddings.append(norm_feats.cpu())
            all_paths.extend(batch_paths)

    embeddings = torch.cat(all_embeddings, dim=0)
    output_dir.mkdir(parents=True, exist_ok=True)
    embeddings_path = output_dir / "embeddings.pt"

    payload: dict[str, Any] = {
        "paths": all_paths,
        "embeddings": embeddings,
        "backbone": backbone.name,
        "tier": tier.value,
    }
    torch.save(payload, embeddings_path)
    logger.info("Saved %d tile embeddings to '%s'", len(all_paths), embeddings_path)
    return embeddings_path, embeddings, all_paths


def query_similar(
    embeddings_path: Path,
    query_image: Path | str,
    top_k: int = 5,
    device: torch.device | None = None,
) -> list[tuple[str, float]]:
    """Query the most similar tiles using cosine similarity against precomputed embeddings."""
    if not embeddings_path.exists():
        raise FileNotFoundError(f"Embeddings file not found: {embeddings_path}")

    data: dict[str, Any] = torch.load(embeddings_path, map_location="cpu", weights_only=False)
    stored_embs: torch.Tensor = data["embeddings"]
    paths: list[str] = data["paths"]

    if not paths or stored_embs.shape[0] == 0:
        return []

    dev = device if device is not None else torch.device("cpu")
    stored_embs = stored_embs.to(dev)
    stored_embs = F.normalize(stored_embs, p=2, dim=-1)

    query_str = str(query_image)
    query_name = Path(query_image).name

    # Check if query matches a precomputed tile
    matched_idx: int | None = None
    if query_str in paths:
        matched_idx = paths.index(query_str)
    else:
        for idx, p in enumerate(paths):
            if Path(p).name == query_name:
                matched_idx = idx
                break

    if matched_idx is not None:
        query_vec = stored_embs[matched_idx : matched_idx + 1]
    else:
        # Image is external: run through saved backbone
        backbone_path = embeddings_path.parent / "backbone.pt"
        if not backbone_path.exists():
            raise FileNotFoundError(
                f"Cannot embed external query '{query_image}': backbone checkpoint not found at '{backbone_path}'"
            )

        ckpt: dict[str, Any] = torch.load(backbone_path, map_location="cpu", weights_only=False)
        backbone_name: str = ckpt.get("name", "dinov3-vits16")
        if is_dinov3_variant(backbone_name):
            canonical = resolve_dinov3_variant(backbone_name)
            backbone = load_dinov3_backbone(size=canonical, frozen_blocks=12)
        else:
            backbone = load_student_backbone(backbone_name)

        backbone.module.load_state_dict(ckpt["state_dict"])
        backbone.module.to(dev)
        backbone.module.eval()

        eval_tf = build_eval_transform(image_size=224)
        with Image.open(query_image) as img:
            rgb_tensor: torch.Tensor = eval_tf(img.convert("RGB")).unsqueeze(0).to(dev)

        with torch.no_grad():
            feat = forward_features(backbone.module, rgb_tensor)
            query_vec = F.normalize(feat, p=2, dim=-1)

    sims = torch.mv(stored_embs, query_vec.squeeze(0))
    k = min(top_k, len(paths))
    top_vals, top_indices = torch.topk(sims, k=k)

    idx_list: list[int] = [int(top_indices[i].item()) for i in range(k)]
    val_list: list[float] = [float(top_vals[i].item()) for i in range(k)]
    results: list[tuple[str, float]] = [(paths[idx_list[i]], val_list[i]) for i in range(k)]
    return results


# ---------------------------------------------------------------------------
# Main Training Function
# ---------------------------------------------------------------------------


def train_ssl(config: SslConfig) -> TrainSummary:
    """Execute Self-Supervised Learning, Distillation, or Embedding according to GPU tier and config."""
    profile, dev_info = resolve_profile(config.gpu_tier)
    tier = profile.tier

    # Resolve training method defaults
    method: SslMethod
    if config.method is not None:
        method = config.method
    elif tier == GpuTier.CPU:
        method = "embed"
    elif tier == GpuTier.LT2:
        method = "distill"
    else:
        method = "dino"

    batch_size = config.batch_size if config.batch_size is not None else profile.batch_size
    image_size = config.image_size if config.image_size is not None else profile.image_size
    epochs = config.epochs

    device = torch.device("cuda:0" if dev_info.cuda and tier != GpuTier.CPU else "cpu")
    device_type = "cuda" if device.type == "cuda" else "cpu"
    use_amp = dev_info.cuda and tier != GpuTier.CPU and profile.precision != "32-true"
    amp_dtype = torch.bfloat16 if profile.precision == "bf16-mixed" else torch.float16
    scaler = AmpScaler(enabled=(use_amp and amp_dtype == torch.float16))

    config.output_dir.mkdir(parents=True, exist_ok=True)
    backbone_path = config.output_dir / "backbone.pt"

    image_paths = find_tile_images(config.data_dir)
    if config.max_samples is not None and config.max_samples > 0:
        image_paths = image_paths[: config.max_samples]

    if not image_paths:
        raise ValueError(f"No valid tile images found in '{config.data_dir}'")

    num_images = len(image_paths)
    logger.info(
        "Starting RayLabel SSL (Tier: %s, Method: %s, Device: %s, Samples: %d, Epochs: %d)",
        tier.value,
        method,
        device,
        num_images,
        epochs,
    )

    final_loss: float = 0.0

    # 1. Embed Mode (CPU default)
    if method == "embed":
        if is_dinov3_variant(config.backbone):
            variant = resolve_dinov3_variant(config.backbone)
            if config.backbone.strip().lower() == "dinov3":
                variant = profile.dino_size
            backbone = load_dinov3_backbone(size=variant, frozen_blocks=12)
        else:
            backbone = load_student_backbone(config.backbone)

        torch.save(
            {
                "state_dict": backbone.module.state_dict(),
                "name": backbone.name,
                "embed_dim": backbone.embed_dim,
                "has_patch_tokens": backbone.has_patch_tokens,
            },
            backbone_path,
        )
        emb_path, _, _ = extract_embeddings(
            backbone=backbone,
            data_dir=config.data_dir,
            output_dir=config.output_dir,
            tier=tier,
            batch_size=batch_size,
            image_size=image_size,
            device=device,
            max_samples=config.max_samples,
        )
        return TrainSummary(
            tier=tier,
            mode=method,
            backbone=backbone.name,
            epochs=0,
            num_images=num_images,
            final_loss=0.0,
            backbone_path=backbone_path,
            embeddings_path=emb_path,
        )

    # 2. Distill Mode (<2 GB default)
    if method == "distill":
        if is_dinov3_variant(config.backbone):
            teacher_variant = resolve_dinov3_variant(config.backbone)
            if config.backbone.strip().lower() == "dinov3":
                teacher_variant = profile.dino_size
            teacher = load_dinov3_backbone(size=teacher_variant, frozen_blocks=12)
            student_name = "yolo-n"
        else:
            teacher = load_dinov3_backbone(size=profile.dino_size, frozen_blocks=12)
            student_name = config.backbone

        teacher.module.to(device)
        teacher.module.eval()
        for param in teacher.module.parameters():
            param.requires_grad = False

        student = load_student_backbone(student_name)
        student.module.to(device)
        student.module.train()

        ssl_bundle = build_ssl_heads_and_losses(
            method="distill",
            embed_dim=student.embed_dim,
            teacher_embed_dim=teacher.embed_dim,
        )
        projector = ssl_bundle.head.to(device)
        projector.train()
        loss_fn = ssl_bundle.loss_fn.to(device)

        opt_params = [p for p in student.module.parameters() if p.requires_grad] + list(
            projector.parameters()
        )
        optimizer = torch.optim.AdamW(opt_params, lr=config.lr, weight_decay=1e-4)

        eval_tf = build_eval_transform(image_size=image_size)
        dataset = TileDataset(image_paths, transform=eval_tf)
        dataloader: DataLoader[tuple[Any, str]] = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=True,
            drop_last=len(dataset) > batch_size,
            num_workers=0,
        )

        for epoch in range(epochs):
            epoch_loss = 0.0
            optimizer.zero_grad()
            for step, (images_tensor, _) in enumerate(dataloader):
                images = images_tensor.to(device, non_blocking=True)
                with autocast_context(device_type=device_type, dtype=amp_dtype, enabled=use_amp):
                    with torch.no_grad():
                        t_cls, t_patches = forward_distill_teacher(teacher.module, images)

                    s_cls, s_spatial = forward_distill_student(student.module, images)
                    p_cls, p_spatial = forward_projector(projector, s_cls, s_spatial)
                    loss = (
                        compute_distill_loss(loss_fn, p_cls, t_cls, p_spatial, t_patches)
                        / profile.grad_accum
                    )

                scaler.scale_backward(loss)
                epoch_loss += float(loss.item() * profile.grad_accum)

                if (step + 1) % profile.grad_accum == 0 or (step + 1) == len(dataloader):
                    scaler.step_and_update(optimizer)
                    optimizer.zero_grad()

            final_loss = epoch_loss / max(1, len(dataloader))
            logger.info("Distill Epoch [%d/%d] Loss: %.4f", epoch + 1, epochs, final_loss)

        torch.save(
            {
                "state_dict": student.module.state_dict(),
                "name": student.name,
                "embed_dim": student.embed_dim,
                "has_patch_tokens": student.has_patch_tokens,
            },
            backbone_path,
        )
        emb_path, _, _ = extract_embeddings(
            backbone=student,
            data_dir=config.data_dir,
            output_dir=config.output_dir,
            tier=tier,
            batch_size=batch_size,
            image_size=image_size,
            device=device,
            max_samples=config.max_samples,
        )
        return TrainSummary(
            tier=tier,
            mode=method,
            backbone=student.name,
            epochs=epochs,
            num_images=num_images,
            final_loss=final_loss,
            backbone_path=backbone_path,
            embeddings_path=emb_path,
        )

    # 3. SimCLR Mode
    if method == "simclr":
        if is_dinov3_variant(config.backbone):
            variant = resolve_dinov3_variant(config.backbone)
            if config.backbone.strip().lower() == "dinov3":
                variant = profile.dino_size
            backbone = load_dinov3_backbone(
                size=variant,
                frozen_blocks=profile.frozen_blocks,
                grad_checkpointing=profile.grad_checkpointing,
            )
        else:
            backbone = load_student_backbone(config.backbone)

        backbone.module.to(device)
        backbone.module.train()

        ssl_bundle = build_ssl_heads_and_losses(method="simclr", embed_dim=backbone.embed_dim)
        head = ssl_bundle.head.to(device)
        head.train()
        loss_fn = ssl_bundle.loss_fn.to(device)

        opt_params = [p for p in backbone.module.parameters() if p.requires_grad] + list(
            head.parameters()
        )
        optimizer = torch.optim.AdamW(opt_params, lr=config.lr, weight_decay=1e-4)

        simclr_tf = build_simclr_transform(input_size=image_size)
        dataset = TileDataset(image_paths, transform=simclr_tf)
        dataloader: DataLoader[tuple[Any, str]] = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=True,
            drop_last=len(dataset) > batch_size,
            num_workers=0,
        )

        for epoch in range(epochs):
            epoch_loss = 0.0
            optimizer.zero_grad()
            for step, (views, _) in enumerate(dataloader):
                v1: torch.Tensor = views[0].to(device, non_blocking=True)
                v2: torch.Tensor = views[1].to(device, non_blocking=True)

                with autocast_context(device_type=device_type, dtype=amp_dtype, enabled=use_amp):
                    f1 = forward_features(backbone.module, v1)
                    z1 = forward_head(head, f1)

                    f2 = forward_features(backbone.module, v2)
                    z2 = forward_head(head, f2)

                    loss = compute_simclr_loss(loss_fn, z1, z2) / profile.grad_accum

                scaler.scale_backward(loss)
                epoch_loss += float(loss.item() * profile.grad_accum)

                if (step + 1) % profile.grad_accum == 0 or (step + 1) == len(dataloader):
                    scaler.step_and_update(optimizer)
                    optimizer.zero_grad()

            final_loss = epoch_loss / max(1, len(dataloader))
            logger.info("SimCLR Epoch [%d/%d] Loss: %.4f", epoch + 1, epochs, final_loss)

        torch.save(
            {
                "state_dict": backbone.module.state_dict(),
                "name": backbone.name,
                "embed_dim": backbone.embed_dim,
                "has_patch_tokens": backbone.has_patch_tokens,
            },
            backbone_path,
        )
        emb_path, _, _ = extract_embeddings(
            backbone=backbone,
            data_dir=config.data_dir,
            output_dir=config.output_dir,
            tier=tier,
            batch_size=batch_size,
            image_size=image_size,
            device=device,
            max_samples=config.max_samples,
        )
        return TrainSummary(
            tier=tier,
            mode=method,
            backbone=backbone.name,
            epochs=epochs,
            num_images=num_images,
            final_loss=final_loss,
            backbone_path=backbone_path,
            embeddings_path=emb_path,
        )

    # 4. DINO & DINOv2 Mode (>=4 GB default)
    if method in ("dino", "dinov2"):
        if is_dinov3_variant(config.backbone):
            variant = resolve_dinov3_variant(config.backbone)
            if config.backbone.strip().lower() == "dinov3":
                variant = profile.dino_size
            student_backbone = load_dinov3_backbone(
                size=variant,
                frozen_blocks=profile.frozen_blocks,
                grad_checkpointing=profile.grad_checkpointing,
            )
            teacher_backbone = load_dinov3_backbone(size=variant, frozen_blocks=12)
        else:
            student_backbone = load_student_backbone(config.backbone)
            teacher_backbone = load_student_backbone(config.backbone)

        copy_weights(teacher_backbone.module, student_backbone.module)
        student_backbone.module.to(device)
        student_backbone.module.train()
        teacher_backbone.module.to(device)
        teacher_backbone.module.eval()

        student_bundle = build_ssl_heads_and_losses(
            method=method, embed_dim=student_backbone.embed_dim
        )
        student_head = student_bundle.head.to(device)
        student_head.train()

        teacher_bundle = build_ssl_heads_and_losses(
            method=method, embed_dim=student_backbone.embed_dim
        )
        teacher_head = teacher_bundle.head.to(device)
        copy_weights(teacher_head, student_head)
        teacher_head.eval()

        dino_loss_fn = student_bundle.loss_fn.to(device)
        aux_loss_fn = student_bundle.aux_loss_fn.to(device) if student_bundle.aux_loss_fn else None

        opt_params = [p for p in student_backbone.module.parameters() if p.requires_grad] + list(
            student_head.parameters()
        )
        optimizer = torch.optim.AdamW(opt_params, lr=config.lr, weight_decay=1e-4)

        dino_tf = build_dino_transform(
            global_crop_size=image_size,
            local_crop_size=max(32, int(image_size * 0.4)),
            n_local_views=2,
        )
        dataset = TileDataset(image_paths, transform=dino_tf)
        dataloader: DataLoader[tuple[Any, str]] = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=True,
            drop_last=len(dataset) > batch_size,
            num_workers=0,
        )

        for epoch in range(epochs):
            epoch_loss = 0.0
            optimizer.zero_grad()
            for step, (views, _) in enumerate(dataloader):
                device_views: list[torch.Tensor] = [v.to(device, non_blocking=True) for v in views]
                global_views = device_views[:2]

                with autocast_context(device_type=device_type, dtype=amp_dtype, enabled=use_amp):
                    with torch.no_grad():
                        teacher_outputs: list[torch.Tensor] = [
                            forward_head(
                                teacher_head, forward_features(teacher_backbone.module, gv)
                            )
                            for gv in global_views
                        ]

                    student_outputs: list[torch.Tensor] = [
                        forward_head(student_head, forward_features(student_backbone.module, v))
                        for v in device_views
                    ]

                    loss = compute_dino_loss(
                        dino_loss_fn, teacher_outputs, student_outputs, epoch=epoch
                    )
                    if aux_loss_fn is not None:
                        s_global_norm = F.normalize(student_outputs[0], dim=-1)
                        loss = loss + 0.1 * compute_koleo_loss(aux_loss_fn, s_global_norm)

                    loss = loss / profile.grad_accum

                scaler.scale_backward(loss)
                epoch_loss += float(loss.item() * profile.grad_accum)

                if (step + 1) % profile.grad_accum == 0 or (step + 1) == len(dataloader):
                    scaler.step_and_update(optimizer)
                    optimizer.zero_grad()
                    update_ema_weights(teacher_backbone.module, student_backbone.module, 0.996)
                    update_ema_weights(teacher_head, student_head, 0.996)

            final_loss = epoch_loss / max(1, len(dataloader))
            logger.info("DINO Epoch [%d/%d] Loss: %.4f", epoch + 1, epochs, final_loss)

        torch.save(
            {
                "state_dict": teacher_backbone.module.state_dict(),
                "name": teacher_backbone.name,
                "embed_dim": teacher_backbone.embed_dim,
                "has_patch_tokens": teacher_backbone.has_patch_tokens,
            },
            backbone_path,
        )
        emb_path, _, _ = extract_embeddings(
            backbone=teacher_backbone,
            data_dir=config.data_dir,
            output_dir=config.output_dir,
            tier=tier,
            batch_size=batch_size,
            image_size=image_size,
            device=device,
            max_samples=config.max_samples,
        )
        return TrainSummary(
            tier=tier,
            mode=method,
            backbone=teacher_backbone.name,
            epochs=epochs,
            num_images=num_images,
            final_loss=final_loss,
            backbone_path=backbone_path,
            embeddings_path=emb_path,
        )

    raise ValueError(f"Unsupported SSL method: {method}")
