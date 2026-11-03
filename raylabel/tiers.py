"""GPU tier detection and per-tier training and reconstruction profiles.

This module categorises execution hardware into memory tiers based on total device
VRAM, applying safety margins for driver-reported memory overhead. Each tier is
configured with balanced batch sizes, gradient accumulation factors, precision,
checkpointing flags, and backbone architectures.

Hardware Tiers:
- CPU: Embedding extraction only (no training).
- LT2 (<2 GB): Knowledge distillation from frozen fp16 DINOv3 ViT-S/16 teacher into YOLO-n student.
- LT4 (<4 GB): DINOv3 ViT-S/16 continued self-supervised learning with first 8 blocks frozen and gradient checkpointing.
- LT8 (<8 GB): Full uncheckpointed DINOv3 ViT-S/16 continued SSL.
- LT12 (<12 GB): DINOv3 ViT-B/16 continued SSL with first 6 blocks frozen.
- LT16 (>=16 GB): Full DINOv3 ViT-B/16 continued SSL with larger batch sizing.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

GiB: int = 1024**3


class GpuTier(StrEnum):
    """Enumeration of hardware compute and VRAM tiers."""

    CPU = "cpu"
    LT2 = "lt2"
    LT4 = "lt4"
    LT8 = "lt8"
    LT12 = "lt12"
    LT16 = "lt16"


TrainMode = Literal["embed", "distill", "ssl"]
DinoSize = Literal["vits16", "convnext-tiny", "vitb16", "vitl16-lvd1689m", "vitl16-sat493m"]


@dataclass(frozen=True, slots=True)
class TierProfile:
    """Hardware profile configuration parameters for reconstruction and training.

    Attributes:
        tier: Associated GPU hardware tier.
        mode: Primary training mode ('embed', 'distill', or 'ssl').
        dino_size: Foundation DINOv3 model architecture.
        frozen_blocks: Number of initial transformer blocks frozen during fine-tuning.
        batch_size: Per-step batch size for data loaders.
        grad_accum: Number of gradient accumulation steps before optimizer step.
        image_size: Input spatial dimension for vision backbone tensors.
        precision: Numeric precision mode ('32-true', '16-mixed', or 'bf16-mixed').
        grad_checkpointing: Whether activation checkpointing is enabled to save VRAM.
        colmap_max_image_size: Maximum resolution for COLMAP feature extraction.
        num_workers: Number of background data loader processes.
        description: Human-readable description of tier defaults.
    """

    tier: GpuTier
    mode: TrainMode
    dino_size: DinoSize
    frozen_blocks: int
    batch_size: int
    grad_accum: int
    image_size: int
    precision: Literal["32-true", "16-mixed", "bf16-mixed"]
    grad_checkpointing: bool
    colmap_max_image_size: int
    num_workers: int
    description: str


PROFILES: dict[GpuTier, TierProfile] = {
    GpuTier.CPU: TierProfile(
        GpuTier.CPU, "embed", "vits16", 12, 8, 1, 224, "32-true", False, 1600, 2,
        "CPU: frozen DINOv3 ViT-S/16 embeddings only (no training).",
    ),
    GpuTier.LT2: TierProfile(
        GpuTier.LT2, "distill", "vits16", 12, 16, 4, 224, "16-mixed", False, 1600, 4,
        "<2 GB: distil frozen fp16 DINOv3 ViT-S/16 teacher into a YOLO-n student.",
    ),
    GpuTier.LT4: TierProfile(
        GpuTier.LT4, "ssl", "vits16", 8, 16, 4, 224, "16-mixed", True, 2400, 4,
        "<4 GB: DINOv3 ViT-S/16 continued SSL, first 8 blocks frozen, grad checkpointing.",
    ),
    GpuTier.LT8: TierProfile(
        GpuTier.LT8, "ssl", "vits16", 0, 32, 2, 224, "16-mixed", False, 3200, 6,
        "<8 GB: full DINOv3 ViT-S/16 continued SSL.",
    ),
    GpuTier.LT12: TierProfile(
        GpuTier.LT12, "ssl", "vitb16", 6, 32, 2, 224, "16-mixed", False, 4000, 8,
        "<12 GB: DINOv3 ViT-B/16 continued SSL, first 6 blocks frozen.",
    ),
    GpuTier.LT16: TierProfile(
        GpuTier.LT16, "ssl", "vitb16", 0, 48, 1, 224, "16-mixed", False, 5000, 8,
        "<16 GB (and larger): full DINOv3 ViT-B/16 continued SSL.",
    ),
}  # fmt: skip

# Upper bounds (exclusive, in GiB) with ~6 % headroom for driver-reported sizes.
_BOUNDS: list[tuple[float, GpuTier]] = [
    (2.25, GpuTier.LT2),
    (4.25, GpuTier.LT4),
    (8.5, GpuTier.LT8),
    (12.5, GpuTier.LT12),
]


def tier_for_vram(total_bytes: int | None) -> GpuTier:
    """Map total device memory in bytes to an appropriate GpuTier.

    Args:
        total_bytes: Total available GPU memory in bytes, or None/0 for CPU.

    Returns:
        The resolved GpuTier enumeration member.
    """
    if not total_bytes or total_bytes <= 0:
        return GpuTier.CPU
    gib = total_bytes / GiB
    for bound, tier in _BOUNDS:
        if gib < bound:
            return tier
    return GpuTier.LT16


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    """Detected hardware accelerator diagnostic parameters.

    Attributes:
        name: Hardware device name (e.g. 'NVIDIA GeForce RTX 4090').
        total_bytes: Total physical device memory in bytes.
        free_bytes: Currently unallocated device memory in bytes.
        cuda: Whether a usable CUDA device is present.
    """

    name: str
    total_bytes: int
    free_bytes: int
    cuda: bool


def detect_device() -> DeviceInfo:
    """Inspect primary CUDA device via PyTorch, returning DeviceInfo summary.

    PyTorch is imported lazily to ensure that CLI startup and lightweight commands
    remain fast when GPU introspection is not required.

    Returns:
        DeviceInfo describing primary CUDA accelerator or CPU fallback.
    """
    import torch

    if not torch.cuda.is_available():
        return DeviceInfo("cpu", 0, 0, False)
    free, total = torch.cuda.mem_get_info(0)
    return DeviceInfo(torch.cuda.get_device_name(0), int(total), int(free), True)


def resolve_profile(override: GpuTier | None = None) -> tuple[TierProfile, DeviceInfo]:
    """Resolve the active TierProfile from CLI override or automatic hardware detection.

    Args:
        override: Optional explicit GpuTier requested by the user.

    Returns:
        Tuple of (resolved_profile, device_info).

    Raises:
        RuntimeError: If a GPU tier is requested but no CUDA device is available.
    """
    dev = detect_device()
    tier = override if override is not None else tier_for_vram(dev.total_bytes)
    if tier is not GpuTier.CPU and not dev.cuda:
        raise RuntimeError(f"--gpu-tier {tier.value} requested but no CUDA device is available")
    return PROFILES[tier], dev
