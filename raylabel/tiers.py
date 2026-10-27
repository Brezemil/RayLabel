"""GPU tier detection and per-tier training/reconstruction profiles.

Tiers are chosen from *total* device memory (what the card can hold once nothing else is
running), with a small safety margin because drivers report slightly less than the
marketing size (a "2 GB" MX550 reports ~2048 MiB, a "4 GB" card ~3.9-4.0 GiB).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

GiB = 1024**3


class GpuTier(StrEnum):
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
    """Defaults for one tier. Every field can be overridden from the CLI."""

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
    """Map total device memory to a tier. ``None`` or ``0`` means no usable CUDA device."""
    if not total_bytes or total_bytes <= 0:
        return GpuTier.CPU
    gib = total_bytes / GiB
    for bound, tier in _BOUNDS:
        if gib < bound:
            return tier
    return GpuTier.LT16


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    name: str
    total_bytes: int
    free_bytes: int
    cuda: bool


def detect_device() -> DeviceInfo:
    """Inspect CUDA device 0 via PyTorch (imported lazily so CLI start-up stays fast)."""
    import torch

    if not torch.cuda.is_available():
        return DeviceInfo("cpu", 0, 0, False)
    free, total = torch.cuda.mem_get_info(0)
    return DeviceInfo(torch.cuda.get_device_name(0), int(total), int(free), True)


def resolve_profile(override: GpuTier | None = None) -> tuple[TierProfile, DeviceInfo]:
    """Return the profile for ``override`` or for the auto-detected device."""
    dev = detect_device()
    tier = override if override is not None else tier_for_vram(dev.total_bytes)
    if tier is not GpuTier.CPU and not dev.cuda:
        raise RuntimeError(f"--gpu-tier {tier.value} requested but no CUDA device is available")
    return PROFILES[tier], dev
