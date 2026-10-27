"""Typed adapter isolating untyped self-supervised learning libraries.

Isolates ``lightly``, ``transformers``, ``torchvision``, and optional ``ultralytics``.
All untyped calls and ``# type: ignore`` comments for SSL are restricted to this file.
"""

from __future__ import annotations

import logging
import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, cast

import torch
import torch.nn as nn
import torch.nn.functional as F  # noqa: N812
from PIL import Image

logger = logging.getLogger(__name__)

DinoSize = Literal["vits16", "vitb16"]


@dataclass(slots=True)
class BackboneBundle:
    """Encapsulates a neural network feature extractor with embedding dimensions and metadata."""

    module: nn.Module
    embed_dim: int
    name: str
    has_patch_tokens: bool


@dataclass(slots=True)
class SslBundle:
    """Encapsulates projection head(s) and loss function(s) for self-supervised training."""

    head: nn.Module
    loss_fn: nn.Module
    aux_loss_fn: nn.Module | None = None


# ---------------------------------------------------------------------------
# Fallback ViT Architecture (Compact, local, zero-network fallback)
# ---------------------------------------------------------------------------


class FallbackViT(nn.Module):
    """Compact Vision Transformer supporting CLS and spatial patch tokens."""

    def __init__(
        self,
        embed_dim: int = 384,
        num_layers: int = 12,
        num_heads: int = 6,
        patch_size: int = 16,
        image_size: int = 224,
    ) -> None:
        super().__init__()
        self.embed_dim = embed_dim
        self.patch_size = patch_size
        self.image_size = image_size
        num_patches = (image_size // patch_size) ** 2

        self.patch_embed = nn.Conv2d(3, embed_dim, kernel_size=patch_size, stride=patch_size)
        self.cls_token = nn.Parameter(torch.zeros(1, 1, embed_dim))
        self.pos_embed = nn.Parameter(torch.zeros(1, 1 + num_patches, embed_dim))
        nn.init.trunc_normal_(self.cls_token, std=0.02)
        nn.init.trunc_normal_(self.pos_embed, std=0.02)

        self.layers = nn.ModuleList(
            [
                nn.TransformerEncoderLayer(
                    d_model=embed_dim,
                    nhead=num_heads,
                    dim_feedforward=embed_dim * 4,
                    dropout=0.0,
                    activation="gelu",
                    batch_first=True,
                    norm_first=True,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm = nn.LayerNorm(embed_dim)
        self.grad_checkpointing: bool = False

    def freeze_blocks(self, num_blocks: int) -> None:
        """Freeze patch embedding, CLS token, position embeddings, and the first N transformer layers."""
        for param in self.patch_embed.parameters():
            param.requires_grad = False
        self.cls_token.requires_grad = False
        self.pos_embed.requires_grad = False
        limit = min(num_blocks, len(self.layers))
        for i in range(limit):
            for param in self.layers[i].parameters():
                param.requires_grad = False

    def forward(
        self, x: torch.Tensor, return_patches: bool = False
    ) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
        b = x.shape[0]
        p = self.patch_embed(x)
        p = p.flatten(2).transpose(1, 2)
        cls_tokens = self.cls_token.expand(b, -1, -1)
        tokens = torch.cat([cls_tokens, p], dim=1)

        if tokens.shape[1] == self.pos_embed.shape[1]:
            tokens = tokens + self.pos_embed
        else:
            # Interpolate 1D sequence or slice if token count differs
            pe = self.pos_embed
            if tokens.shape[1] < pe.shape[1]:
                tokens = tokens + pe[:, : tokens.shape[1]]
            else:
                pe_interp = F.interpolate(
                    pe.transpose(1, 2), size=tokens.shape[1], mode="linear", align_corners=False
                ).transpose(1, 2)
                tokens = tokens + pe_interp

        for layer in self.layers:
            if self.grad_checkpointing and self.training:
                tokens = torch.utils.checkpoint.checkpoint(layer, tokens, use_reentrant=False)  # type: ignore
            else:
                tokens = layer(tokens)

        tokens = self.norm(tokens)
        cls_token = tokens[:, 0]
        if not return_patches:
            return cls_token
        patch_tokens = tokens[:, 1:]
        return cls_token, patch_tokens


# ---------------------------------------------------------------------------
# DINOv3 HuggingFace Wrapper
# ---------------------------------------------------------------------------


class DinoV3HfWrapper(nn.Module):
    """Wrapper around HuggingFace DINOv3 model providing uniform CLS and patch token output."""

    def __init__(self, model: nn.Module, embed_dim: int) -> None:
        super().__init__()
        self.model = model
        self.embed_dim = embed_dim
        cfg = getattr(model, "config", None)
        self.num_register_tokens: int = getattr(cfg, "num_register_tokens", 4) if cfg else 4

    def freeze_blocks(self, num_blocks: int) -> None:
        """Freeze embeddings and the first N transformer encoder blocks."""
        if hasattr(self.model, "embeddings"):
            for param in self.model.embeddings.parameters():  # type: ignore
                param.requires_grad = False
        encoder = getattr(self.model, "model", None) or getattr(self.model, "encoder", None)
        if encoder is not None and hasattr(encoder, "layer"):
            layers: nn.ModuleList = encoder.layer  # type: ignore
            limit = min(num_blocks, len(layers))
            for i in range(limit):
                for param in layers[i].parameters():
                    param.requires_grad = False

    def forward(
        self, x: torch.Tensor, return_patches: bool = False
    ) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
        outputs = self.model(x)  # type: ignore
        last_hidden = outputs.last_hidden_state  # type: ignore
        cls_token: torch.Tensor = (
            outputs.pooler_output  # type: ignore
            if getattr(outputs, "pooler_output", None) is not None
            else last_hidden[:, 0]
        )
        if not return_patches:
            return cls_token
        patch_tokens: torch.Tensor = last_hidden[:, 1 + self.num_register_tokens :]
        return cls_token, patch_tokens


# ---------------------------------------------------------------------------
# Student Backbones & Convolutional Wrappers
# ---------------------------------------------------------------------------


class StudentConvWrapper(nn.Module):
    """Wraps a convolutional feature extractor to produce pooled global features and 2D spatial maps."""

    def __init__(self, feature_extractor: nn.Module, embed_dim: int) -> None:
        super().__init__()
        self.feature_extractor = feature_extractor
        self.embed_dim = embed_dim
        self.pool = nn.AdaptiveAvgPool2d((1, 1))

    def forward(
        self, x: torch.Tensor, return_spatial: bool = True
    ) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
        spatial_map: torch.Tensor = self.feature_extractor(x)  # (B, embed_dim, H_s, W_s)
        global_feat: torch.Tensor = self.pool(spatial_map).flatten(1)  # (B, embed_dim)
        if not return_spatial:
            return global_feat
        return global_feat, spatial_map


# ---------------------------------------------------------------------------
# Distillation Projector & Loss
# ---------------------------------------------------------------------------


class DistillProjector(nn.Module):
    """Projects student global representation and 2D spatial feature map to teacher embedding dimensions."""

    def __init__(self, student_dim: int, teacher_dim: int) -> None:
        super().__init__()
        self.cls_proj = nn.Linear(student_dim, teacher_dim)
        self.spatial_proj = nn.Conv2d(student_dim, teacher_dim, kernel_size=1)

    def forward(
        self, student_cls: torch.Tensor, student_spatial: torch.Tensor | None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        proj_cls = self.cls_proj(student_cls)
        proj_spatial = self.spatial_proj(student_spatial) if student_spatial is not None else None
        return proj_cls, proj_spatial


class DistillLoss(nn.Module):
    """Computes combined global CLS cosine distance + spatial patch-token cosine distance."""

    def __init__(self, cls_weight: float = 1.0, spatial_weight: float = 1.0) -> None:
        super().__init__()
        self.cls_weight = cls_weight
        self.spatial_weight = spatial_weight

    def forward(
        self,
        proj_student_cls: torch.Tensor,
        teacher_cls: torch.Tensor,
        proj_student_spatial: torch.Tensor | None = None,
        teacher_patches: torch.Tensor | None = None,
    ) -> torch.Tensor:
        cls_sim = F.cosine_similarity(proj_student_cls, teacher_cls, dim=-1)
        cls_loss = (1.0 - cls_sim).mean()

        if proj_student_spatial is not None and teacher_patches is not None:
            n_patches = teacher_patches.shape[1]
            grid_size = math.isqrt(n_patches)
            if grid_size * grid_size == n_patches:
                h_t, w_t = grid_size, grid_size
                student_interp = F.interpolate(
                    proj_student_spatial, size=(h_t, w_t), mode="bilinear", align_corners=False
                )
                student_patches = student_interp.flatten(2).transpose(1, 2)
                spatial_sim = F.cosine_similarity(student_patches, teacher_patches, dim=-1)
                spatial_loss = (1.0 - spatial_sim).mean()
            else:
                spatial_loss = torch.zeros((), device=proj_student_cls.device)
            return self.cls_weight * cls_loss + self.spatial_weight * spatial_loss
        return self.cls_weight * cls_loss


# ---------------------------------------------------------------------------
# Backbone Loaders
# ---------------------------------------------------------------------------


def load_dinov3_backbone(
    size: DinoSize = "vits16",
    frozen_blocks: int = 0,
    grad_checkpointing: bool = False,
    hf_token: str | None = None,
    allow_fallback: bool = True,
) -> BackboneBundle:
    """Load a DINOv3 backbone via HuggingFace or a local structural fallback.

    Args:
        size: Architecture size ("vits16" with 384-d or "vitb16" with 768-d).
        frozen_blocks: Number of transformer layers to freeze (>= 12 freezes all parameters).
        grad_checkpointing: Enable gradient checkpointing to reduce VRAM consumption.
        hf_token: HuggingFace access token (defaults to ``HF_TOKEN`` environment variable).
        allow_fallback: Build a matching local Vision Transformer if remote loading fails.

    Returns:
        ``BackboneBundle`` with the wrapped module and metadata.
    """
    model_name = (
        "facebook/dinov3-vits16-pretrain-lvd1689m"
        if size == "vits16"
        else "facebook/dinov3-vitb16-pretrain-lvd1689m"
    )
    embed_dim = 384 if size == "vits16" else 768
    token = hf_token or os.environ.get("HF_TOKEN")

    module: nn.Module | None = None
    try:
        from transformers import AutoModel  # type: ignore

        hf_model: Any = AutoModel.from_pretrained(model_name, token=token)  # type: ignore
        module = DinoV3HfWrapper(hf_model, embed_dim)  # type: ignore
        if grad_checkpointing and hasattr(hf_model, "gradient_checkpointing_enable"):  # type: ignore
            hf_model.gradient_checkpointing_enable()  # type: ignore
        logger.info("Loaded pretrained DINOv3 model '%s' from HuggingFace.", model_name)
    except Exception as err:
        if not allow_fallback:
            raise RuntimeError(
                f"Failed to load DINOv3 model '{model_name}' and allow_fallback=False: {err}"
            ) from err
        logger.warning(
            "Could not load HuggingFace model '%s' (%s). Building local structural ViT fallback.",
            model_name,
            err,
        )
        num_heads = 6 if size == "vits16" else 12
        fallback = FallbackViT(embed_dim=embed_dim, num_layers=12, num_heads=num_heads)
        fallback.grad_checkpointing = grad_checkpointing
        module = fallback

    if frozen_blocks >= 12:
        for param in module.parameters():
            param.requires_grad = False
    elif frozen_blocks > 0 and hasattr(module, "freeze_blocks"):
        module.freeze_blocks(frozen_blocks)  # type: ignore

    return BackboneBundle(
        module=module,
        embed_dim=embed_dim,
        name=f"dinov3-{size}",
        has_patch_tokens=True,
    )


def load_student_backbone(name: str = "yolo-n") -> BackboneBundle:
    """Load a student backbone for distillation or compact training.

    Supports:
        * ``"yolo-n"``: YOLO11n convolutional backbone via ``ultralytics``, or fallback to MobileNetV3-Small.
        * ``"resnet18"``: ResNet-18 feature extractor (512-d).
        * ``"resnet50"``: ResNet-50 feature extractor (2048-d).
        * ``"efficientnet_b0"``: EfficientNet-B0 feature extractor (1280-d).
        * ``"vit_s_16"``: Compact ViT-S/16 (384-d).
    """
    clean_name = name.lower()

    if clean_name in ("yolo-n", "yolon", "yolo11n", "yolo"):
        try:
            from ultralytics.nn.tasks import DetectionModel  # type: ignore

            yolo_det: Any = DetectionModel(cfg="yolo11n.yaml")  # type: ignore
            # Backbone consists of modules 0..9 in YOLO architecture
            backbone_layers = [yolo_det.model[i] for i in range(min(10, len(yolo_det.model)))]  # type: ignore
            extractor = nn.Sequential(*backbone_layers)  # type: ignore
            embed_dim = 256
            return BackboneBundle(
                module=StudentConvWrapper(extractor, embed_dim),
                embed_dim=embed_dim,
                name="yolo-n",
                has_patch_tokens=False,
            )
        except Exception:
            logger.info("Ultralytics not available or failed to load. Using MobileNetV3-Small.")
            import torchvision.models as models  # type: ignore

            mb = models.mobilenet_v3_small(weights=None)  # type: ignore
            embed_dim = 576
            return BackboneBundle(
                module=StudentConvWrapper(mb.features, embed_dim),  # type: ignore
                embed_dim=embed_dim,
                name="yolo-n-fallback",
                has_patch_tokens=False,
            )

    if clean_name == "resnet18":
        import torchvision.models as models  # type: ignore

        r18 = models.resnet18(weights=None)  # type: ignore
        extractor = nn.Sequential(
            r18.conv1,
            r18.bn1,
            r18.relu,
            r18.maxpool,
            r18.layer1,
            r18.layer2,
            r18.layer3,
            r18.layer4,
        )
        return BackboneBundle(
            module=StudentConvWrapper(extractor, 512),
            embed_dim=512,
            name="resnet18",
            has_patch_tokens=False,
        )

    if clean_name == "resnet50":
        import torchvision.models as models  # type: ignore

        r50 = models.resnet50(weights=None)  # type: ignore
        extractor = nn.Sequential(
            r50.conv1,
            r50.bn1,
            r50.relu,
            r50.maxpool,
            r50.layer1,
            r50.layer2,
            r50.layer3,
            r50.layer4,
        )
        return BackboneBundle(
            module=StudentConvWrapper(extractor, 2048),
            embed_dim=2048,
            name="resnet50",
            has_patch_tokens=False,
        )

    if clean_name == "efficientnet_b0":
        import torchvision.models as models  # type: ignore

        eff = models.efficientnet_b0(weights=None)  # type: ignore
        return BackboneBundle(
            module=StudentConvWrapper(eff.features, 1280),  # type: ignore
            embed_dim=1280,
            name="efficientnet_b0",
            has_patch_tokens=False,
        )

    if clean_name == "vit_s_16":
        vit = FallbackViT(embed_dim=384, num_layers=12, num_heads=6)
        return BackboneBundle(
            module=vit,
            embed_dim=384,
            name="vit_s_16",
            has_patch_tokens=True,
        )

    raise ValueError(
        f"Unsupported student backbone '{name}'. Expected one of: "
        "yolo-n, resnet18, resnet50, efficientnet_b0, vit_s_16"
    )


# ---------------------------------------------------------------------------
# SSL Heads & Losses Wrappers
# ---------------------------------------------------------------------------


def build_simclr_head(
    input_dim: int,
    hidden_dim: int = 2048,
    output_dim: int = 128,
    num_layers: int = 2,
    batch_norm: bool = True,
) -> nn.Module:
    """Build a SimCLR projection head."""
    from lightly.models.modules.heads import SimCLRProjectionHead  # type: ignore

    return SimCLRProjectionHead(  # type: ignore
        input_dim=input_dim,
        hidden_dim=hidden_dim,
        output_dim=output_dim,
        num_layers=num_layers,
        batch_norm=batch_norm,
    )


def build_ntxent_loss(temperature: float = 0.5) -> nn.Module:
    """Build a normalized temperature-scaled cross entropy loss."""
    from lightly.loss import NTXentLoss  # type: ignore

    return NTXentLoss(temperature=temperature)  # type: ignore


def build_dino_head(
    input_dim: int,
    hidden_dim: int = 2048,
    bottleneck_dim: int = 256,
    output_dim: int = 65536,
    batch_norm: bool = False,
) -> nn.Module:
    """Build a DINO projection head."""
    from lightly.models.modules.heads import DINOProjectionHead  # type: ignore

    return DINOProjectionHead(  # type: ignore
        input_dim=input_dim,
        hidden_dim=hidden_dim,
        bottleneck_dim=bottleneck_dim,
        output_dim=output_dim,
        batch_norm=batch_norm,
    )


def build_dino_loss(
    output_dim: int = 65536,
    warmup_teacher_temp: float = 0.04,
    teacher_temp: float = 0.04,
    warmup_teacher_temp_epochs: int = 30,
    student_temp: float = 0.1,
    center_momentum: float = 0.9,
) -> nn.Module:
    """Build a DINO cross-entropy loss with centering and sharpening."""
    from lightly.loss import DINOLoss  # type: ignore

    return DINOLoss(  # type: ignore
        output_dim=output_dim,
        warmup_teacher_temp=warmup_teacher_temp,
        teacher_temp=teacher_temp,
        warmup_teacher_temp_epochs=warmup_teacher_temp_epochs,
        student_temp=student_temp,
        center_momentum=center_momentum,
    )


def build_koleo_loss(p: float = 2.0, eps: float = 1e-8) -> nn.Module:
    """Build a Kozachenko-Leonenko differential entropy estimator loss (DINOv2 regularizer)."""
    from lightly.loss import KoLeoLoss  # type: ignore

    return KoLeoLoss(p=p, eps=eps)  # type: ignore


def build_ssl_heads_and_losses(
    method: Literal["dino", "simclr", "dinov2", "distill"],
    embed_dim: int,
    output_dim: int | None = None,
    temperature: float | None = None,
    teacher_embed_dim: int = 384,
) -> SslBundle:
    """Build projection heads and loss modules for the specified SSL method."""
    if method == "simclr":
        out_dim = output_dim or 128
        head = build_simclr_head(
            input_dim=embed_dim,
            hidden_dim=min(embed_dim * 2, 2048),
            output_dim=out_dim,
        )
        loss = build_ntxent_loss(temperature=temperature if temperature is not None else 0.5)
        return SslBundle(head=head, loss_fn=loss)

    if method == "dino":
        out_dim = output_dim or 65536
        head = build_dino_head(
            input_dim=embed_dim,
            hidden_dim=min(embed_dim * 4, 2048),
            bottleneck_dim=256,
            output_dim=out_dim,
        )
        loss = build_dino_loss(output_dim=out_dim)
        return SslBundle(head=head, loss_fn=loss)

    if method == "dinov2":
        out_dim = output_dim or 65536
        head = build_dino_head(
            input_dim=embed_dim,
            hidden_dim=min(embed_dim * 4, 2048),
            bottleneck_dim=256,
            output_dim=out_dim,
        )
        loss = build_dino_loss(output_dim=out_dim)
        aux_loss = build_koleo_loss()
        return SslBundle(head=head, loss_fn=loss, aux_loss_fn=aux_loss)

    if method == "distill":
        head = DistillProjector(student_dim=embed_dim, teacher_dim=teacher_embed_dim)
        loss = DistillLoss()
        return SslBundle(head=head, loss_fn=loss)

    raise ValueError(f"Unknown SSL method: {method}")


# ---------------------------------------------------------------------------
# Transforms
# ---------------------------------------------------------------------------


def build_simclr_transform(input_size: int = 224) -> Callable[[Image.Image], list[torch.Tensor]]:
    """Build a SimCLR two-view data transformation pipeline."""
    from lightly.transforms import SimCLRTransform  # type: ignore

    tf = SimCLRTransform(input_size=input_size)  # type: ignore
    return tf  # type: ignore


def build_dino_transform(
    global_crop_size: int = 224,
    local_crop_size: int = 96,
    n_local_views: int = 2,
) -> Callable[[Image.Image], list[torch.Tensor]]:
    """Build a multi-crop DINO transformation pipeline (2 global + N local views)."""
    from lightly.transforms import DINOTransform  # type: ignore

    tf = DINOTransform(  # type: ignore
        global_crop_size=global_crop_size,
        local_crop_size=local_crop_size,
        n_local_views=n_local_views,
    )
    return tf  # type: ignore


def build_eval_transform(image_size: int = 224) -> Callable[[Image.Image], torch.Tensor]:
    """Build a deterministic evaluation/embedding transform (Resize -> ToTensor -> Normalize)."""
    import torchvision.transforms as T  # type: ignore

    tf = T.Compose(
        [  # type: ignore
            T.Resize((image_size, image_size)),  # type: ignore
            T.ToTensor(),  # type: ignore
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),  # type: ignore
        ]
    )
    return tf  # type: ignore


# ---------------------------------------------------------------------------
# Training & Forward Execution Helpers
# ---------------------------------------------------------------------------


class AmpScaler:
    """Encapsulates gradient scaling for mixed-precision training."""

    def __init__(self, enabled: bool) -> None:
        self.scaler: Any = torch.amp.GradScaler("cuda", enabled=enabled)  # type: ignore

    def scale_backward(self, loss: torch.Tensor) -> None:
        """Scale loss and run backward pass."""
        scaled: Any = self.scaler.scale(loss)  # type: ignore
        scaled.backward()  # type: ignore

    def step_and_update(self, optimizer: torch.optim.Optimizer) -> None:
        """Step optimizer and update scaler state."""
        self.scaler.step(optimizer)  # type: ignore
        self.scaler.update()  # type: ignore


def autocast_context(device_type: str, dtype: torch.dtype, enabled: bool) -> Any:
    """Return an autocast context manager."""
    return torch.autocast(device_type=device_type, dtype=dtype, enabled=enabled)  # type: ignore


def forward_features(module: nn.Module, x: torch.Tensor) -> torch.Tensor:
    """Extract 2D pooled feature tensor (B, D) from any backbone."""
    res: Any = module(x)  # type: ignore
    if isinstance(res, tuple):
        return cast(torch.Tensor, res[0])
    return cast(torch.Tensor, res)


def forward_distill_teacher(
    module: nn.Module, x: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor | None]:
    """Extract CLS and patch tokens from teacher module."""
    res: Any = module(x, return_patches=True)  # type: ignore
    if isinstance(res, tuple):
        return cast(torch.Tensor, res[0]), cast(torch.Tensor | None, res[1])
    return cast(torch.Tensor, res), None


def forward_distill_student(
    module: nn.Module, x: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor | None]:
    """Extract CLS and spatial feature map from student module."""
    res: Any = module(x, return_spatial=True)  # type: ignore
    if isinstance(res, tuple):
        return cast(torch.Tensor, res[0]), cast(torch.Tensor | None, res[1])
    return cast(torch.Tensor, res), None


def forward_projector(
    projector: nn.Module, student_cls: torch.Tensor, student_spatial: torch.Tensor | None
) -> tuple[torch.Tensor, torch.Tensor | None]:
    """Forward student features through projection heads."""
    res: Any = projector(student_cls, student_spatial)  # type: ignore
    return cast(torch.Tensor, res[0]), cast(torch.Tensor | None, res[1])


def compute_distill_loss(
    loss_fn: nn.Module,
    p_cls: torch.Tensor,
    t_cls: torch.Tensor,
    p_spatial: torch.Tensor | None,
    t_patches: torch.Tensor | None,
) -> torch.Tensor:
    """Compute distillation loss."""
    loss: Any = loss_fn(p_cls, t_cls, p_spatial, t_patches)  # type: ignore
    return loss  # type: ignore


def forward_head(head: nn.Module, feat: torch.Tensor) -> torch.Tensor:
    """Forward feature through SSL projection head."""
    out: Any = head(feat)  # type: ignore
    return out  # type: ignore


def compute_simclr_loss(loss_fn: nn.Module, z1: torch.Tensor, z2: torch.Tensor) -> torch.Tensor:
    """Compute NTXent loss."""
    loss: Any = loss_fn(z1, z2)  # type: ignore
    return loss  # type: ignore


def compute_dino_loss(
    loss_fn: nn.Module,
    teacher_outputs: list[torch.Tensor],
    student_outputs: list[torch.Tensor],
    epoch: int,
) -> torch.Tensor:
    """Compute DINO cross-entropy loss."""
    loss: Any = loss_fn(teacher_outputs, student_outputs, epoch=epoch)  # type: ignore
    return loss  # type: ignore


def compute_koleo_loss(loss_fn: nn.Module, student_global_norm: torch.Tensor) -> torch.Tensor:
    """Compute KoLeo regularizer loss."""
    loss: Any = loss_fn(student_global_norm)  # type: ignore
    return loss  # type: ignore


# ---------------------------------------------------------------------------
# EMA Helpers
# ---------------------------------------------------------------------------


def update_ema_weights(teacher: nn.Module, student: nn.Module, momentum: float) -> None:
    """Update teacher weights via Exponential Moving Average (EMA) of student weights."""
    with torch.no_grad():
        for p_s, p_t in zip(student.parameters(), teacher.parameters(), strict=False):
            p_t.data.mul_(momentum).add_(p_s.data, alpha=1.0 - momentum)


def copy_weights(target: nn.Module, source: nn.Module) -> None:
    """Deep-copy weights from source to target and disable gradients on target."""
    with torch.no_grad():
        for p_s, p_t in zip(source.parameters(), target.parameters(), strict=False):
            p_t.data.copy_(p_s.data)
            p_t.requires_grad = False
