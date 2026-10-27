"""Unit tests for GPU tiers and profile selection."""

from __future__ import annotations

import pytest

from raylabel.tiers import (
    PROFILES,
    DeviceInfo,
    GpuTier,
    resolve_profile,
    tier_for_vram,
)

GiB = 1024**3


@pytest.mark.parametrize(
    ("total_bytes", "expected_tier"),
    [
        (None, GpuTier.CPU),
        (0, GpuTier.CPU),
        (-1, GpuTier.CPU),
        (int(1.9 * GiB), GpuTier.LT2),
        (int(2.24 * GiB), GpuTier.LT2),
        (int(2.25 * GiB), GpuTier.LT4),
        (int(3.5 * GiB), GpuTier.LT4),
        (int(4.24 * GiB), GpuTier.LT4),
        (int(4.25 * GiB), GpuTier.LT8),
        (int(7.5 * GiB), GpuTier.LT8),
        (int(8.49 * GiB), GpuTier.LT8),
        (int(8.5 * GiB), GpuTier.LT12),
        (int(11.5 * GiB), GpuTier.LT12),
        (int(12.49 * GiB), GpuTier.LT12),
        (int(12.5 * GiB), GpuTier.LT16),
        (int(16.0 * GiB), GpuTier.LT16),
        (int(24.0 * GiB), GpuTier.LT16),
    ],
)
def test_tier_for_vram_boundaries(total_bytes: int | None, expected_tier: GpuTier) -> None:
    assert tier_for_vram(total_bytes) == expected_tier


def test_profiles_invariants() -> None:
    assert set(PROFILES.keys()) == set(GpuTier)

    for tier, profile in PROFILES.items():
        assert profile.tier == tier
        assert profile.batch_size > 0
        assert profile.grad_accum > 0
        assert profile.image_size > 0
        assert profile.colmap_max_image_size > 0
        assert profile.num_workers >= 0
        assert len(profile.description.strip()) > 0
        assert profile.mode in ("embed", "distill", "ssl")
        assert profile.dino_size in ("vits16", "vitb16")
        assert profile.precision in ("32-true", "16-mixed", "bf16-mixed")
        assert profile.frozen_blocks >= 0


def test_resolve_profile_cpu(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("raylabel.tiers.detect_device", lambda: DeviceInfo("cpu", 0, 0, False))
    profile, dev = resolve_profile(GpuTier.CPU)
    assert profile.tier == GpuTier.CPU
    assert not dev.cuda


def test_resolve_profile_missing_cuda_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("raylabel.tiers.detect_device", lambda: DeviceInfo("cpu", 0, 0, False))
    with pytest.raises(RuntimeError, match="no CUDA device is available"):
        resolve_profile(GpuTier.LT16)


def test_resolve_profile_auto_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    # Simulated 8GB GPU
    monkeypatch.setattr(
        "raylabel.tiers.detect_device",
        lambda: DeviceInfo("NVIDIA RTX 4060", int(8.0 * GiB), int(6.0 * GiB), True),
    )
    profile, dev = resolve_profile(None)
    assert profile.tier == GpuTier.LT8
    assert dev.cuda
