"""Iterative Active-Learning Model Loop for RayLabel.

Enables supervised segmentation training on sliced raw UAV tiles, pre-labeling of
unlabeled raw UAV imagery with 3D raycast multi-view consensus, and auditing of
false-positive / false-negative predictions across raw UAV datasets.

All training, inference, pre-labeling, and auditing operate strictly on raw UAV imagery.
Orthophotos, DSMs, and DEMs are strictly rejected.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F  # noqa: N812
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from raylabel._typed.masks import (
    extract_mask_polygons,
    mean_polygon_probability,
    numpy_to_tensor,
    polygon_iou,
    rasterize_polygons,
    run_backward_and_step,
)
from raylabel._typed.raster import RasterReader
from raylabel._typed.sahi_grid import slice_grid
from raylabel._typed.shapes import simplify_ring
from raylabel._typed.ssl_backends import (
    forward_distill_student,
    is_dinov3_variant,
    load_dinov3_backbone,
    load_student_backbone,
    resolve_dinov3_variant,
)
from raylabel.annotation.raycaster import (
    RaycastingEngine,
    propagate_dataset,
)
from raylabel.annotation.sidecar import (
    PolygonShape,
    Sidecar,
    TaskType,
    load_or_create_sidecar,
    load_sidecar,
    sidecar_path,
    write_sidecar,
)
from raylabel.slicing.slicer import DERIVED_RASTER_STEMS, is_derived_geo_raster
from raylabel.tiers import DinoSize, GpuTier, resolve_profile
from raylabel.types import Float32Array, Points2D

logger = logging.getLogger(__name__)

PROHIBITED_ORTHO_TERMS: tuple[str, ...] = DERIVED_RASTER_STEMS
IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".tif", ".tiff")


# ---------------------------------------------------------------------------
# Raw UAV Input Guards
# ---------------------------------------------------------------------------


def is_raw_uav_path(path: Path) -> bool:
    """Return True if path represents a raw UAV image and not an orthophoto or DSM.

    Validates that the file has a supported image extension and does not match
    derived geospatial raster stems (such as orthophoto, orthomosaic, DSM, DEM, DTM).

    Args:
        path: Path to the image file candidate.

    Returns:
        True if the path corresponds to a raw UAV perspective frame, False otherwise.
    """
    if is_derived_geo_raster(path):
        return False
    return path.suffix.lower() in IMAGE_EXTENSIONS


def validate_raw_uav_images(images_dir: Path) -> list[Path]:
    """Find and validate raw UAV images in ``images_dir``."""
    if not images_dir.is_dir():
        raise ValueError(f"Images directory '{images_dir}' does not exist or is not a directory.")

    all_files = [
        p for p in images_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    raw_files = [p for p in all_files if is_raw_uav_path(p)]
    if not raw_files:
        raise ValueError(
            f"No valid raw UAV images found in '{images_dir}'. "
            "Model training, pre-labeling, and auditing operate strictly on raw UAV imagery. "
            "Orthophotos and DSMs are prohibited."
        )
    return sorted(raw_files)


def validate_raw_uav_slices(slices_dir: Path) -> list[Path]:
    """Find and validate raw UAV sliced tile images in ``slices_dir`` (or ``slices_dir / 'images'``)."""
    search_dir = slices_dir / "images" if (slices_dir / "images").is_dir() else slices_dir
    if not search_dir.is_dir():
        raise ValueError(f"Slices directory '{slices_dir}' does not exist.")

    all_files = [
        p for p in search_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    raw_files = [p for p in all_files if is_raw_uav_path(p)]
    if not raw_files:
        raise ValueError(
            f"No valid raw UAV tile images found in '{slices_dir}'. "
            "Model training operates strictly on raw UAV slices. "
            "Orthophotos and DSMs are prohibited."
        )
    return sorted(raw_files)


def _resolve_view_key(views: Mapping[str, Any], json_path: Path, sc: Sidecar) -> str | None:
    """Match a sidecar JSON document to a view key in ``views``."""
    if sc.image_path and sc.image_path in views:
        return sc.image_path
    if sc.image_path:
        name_only = Path(sc.image_path).name
        if name_only in views:
            return name_only
    if json_path.stem in views:
        return json_path.stem
    if json_path.name in views:
        return json_path.name
    stem_lower = json_path.stem.lower()
    for v_key in views:
        if Path(v_key).stem.lower() == stem_lower:
            return v_key
    return None


# ---------------------------------------------------------------------------
# Supervised Segmentation Model Architecture
# ---------------------------------------------------------------------------


class SegHead(nn.Module):
    """Lightweight multi-scale segmentation head with RGB texture refinement skip block."""

    def __init__(self, in_channels: int, num_classes: int) -> None:
        super().__init__()
        self.deep_head = nn.Sequential(
            nn.Conv2d(in_channels, 128, kernel_size=3, padding=1),
            nn.GroupNorm(8, 128),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 64, kernel_size=3, padding=1),
            nn.GroupNorm(8, 64),
            nn.ReLU(inplace=True),
        )
        self.rgb_skip = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.GroupNorm(4, 32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.GroupNorm(8, 64),
            nn.ReLU(inplace=True),
        )
        self.classifier = nn.Sequential(
            nn.Conv2d(128, 64, kernel_size=3, padding=1),
            nn.GroupNorm(8, 64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, num_classes, kernel_size=1),
        )

    def forward(self, spatial_map: torch.Tensor, rgb: torch.Tensor) -> torch.Tensor:
        h, w = rgb.shape[2], rgb.shape[3]
        deep = self.deep_head(spatial_map)
        deep_up = F.interpolate(deep, size=(h, w), mode="bilinear", align_corners=False)
        rgb_feat = self.rgb_skip(rgb)
        fused = torch.cat([deep_up, rgb_feat], dim=1)
        return self.classifier(fused)


class SupervisedSegModel(nn.Module):
    """Supervised segmentation model fusing backbone spatial features with raw RGB details."""

    def __init__(self, backbone: nn.Module, embed_dim: int, num_classes: int) -> None:
        super().__init__()
        self.backbone = backbone
        self.embed_dim = embed_dim
        self.num_classes = num_classes
        self.head = SegHead(embed_dim, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h, w = x.shape[2], x.shape[3]
        pad_h = (32 - (h % 32)) % 32
        pad_w = (32 - (w % 32)) % 32
        x_pad = F.pad(x, (0, pad_w, 0, pad_h), mode="reflect") if (pad_h > 0 or pad_w > 0) else x

        _, spatial_map = forward_distill_student(self.backbone, x_pad)
        if spatial_map is None:
            raise RuntimeError("Backbone did not output a 2D spatial feature map.")

        logits_pad = self.head(spatial_map, x_pad)
        if pad_h > 0 or pad_w > 0:
            return logits_pad[:, :, :h, :w]
        return logits_pad


def load_seg_model(
    model_path: Path, device: torch.device
) -> tuple[SupervisedSegModel, list[str], int]:
    """Load a trained SupervisedSegModel checkpoint."""
    ckpt: dict[str, Any] = torch.load(model_path, map_location=device, weights_only=False)
    classes = cast(list[str], ckpt["classes"])
    image_size = int(ckpt.get("image_size", 224))
    embed_dim = int(ckpt["embed_dim"])
    backbone_name = str(ckpt.get("backbone_name", "resnet18"))

    if is_dinov3_variant(backbone_name):
        canonical = resolve_dinov3_variant(backbone_name)
        bundle = load_dinov3_backbone(size=cast(DinoSize, canonical), frozen_blocks=12)
    elif "dino" in backbone_name.lower() or "vit" in backbone_name.lower():
        fallback_var = "vitb16" if "vitb" in backbone_name.lower() else "vits16"
        canonical = resolve_dinov3_variant(fallback_var)
        bundle = load_dinov3_backbone(size=cast(DinoSize, canonical), frozen_blocks=12)
    else:
        bundle = load_student_backbone(backbone_name)

    model = SupervisedSegModel(bundle.module, embed_dim=embed_dim, num_classes=len(classes) + 1)
    model.backbone.load_state_dict(ckpt["backbone_state"])
    model.head.load_state_dict(ckpt["head_state"])
    model.to(device)
    model.eval()
    return model, classes, image_size


# ---------------------------------------------------------------------------
# Supervised Dataset & Loss
# ---------------------------------------------------------------------------


class SupervisedTileDataset(Dataset[tuple[torch.Tensor, torch.Tensor]]):
    """PyTorch Dataset loading sliced tiles and rasterizing sidecar polygons to class masks."""

    def __init__(
        self,
        tile_paths: list[Path],
        label_to_id: dict[str, int],
        image_size: int,
    ) -> None:
        self.tile_paths = tile_paths
        self.label_to_id = label_to_id
        self.image_size = image_size
        self.mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        self.std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    def __len__(self) -> int:
        return len(self.tile_paths)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        p = self.tile_paths[idx]
        with Image.open(p) as img:
            rgb = img.convert("RGB")
        w_orig, h_orig = rgb.size

        sc_path = p.with_suffix(".json")
        poly_tuples: list[tuple[Points2D, int]] = []
        if sc_path.exists():
            sc = load_sidecar(sc_path)
            for poly in sc.polygons:
                cid = self.label_to_id.get(poly.label)
                if cid is not None:
                    poly_tuples.append((poly.ring_points(), cid))

        mask = rasterize_polygons(poly_tuples, width=w_orig, height=h_orig)

        if (w_orig, h_orig) != (self.image_size, self.image_size):
            rgb = rgb.resize((self.image_size, self.image_size), Image.Resampling.BILINEAR)
            mask_pil = Image.fromarray(mask.astype(np.int32))
            mask_resized = mask_pil.resize(
                (self.image_size, self.image_size), Image.Resampling.NEAREST
            )
            mask = np.asarray(mask_resized, dtype=np.int64)

        rgb_norm = (np.asarray(rgb, dtype=np.float32) / 255.0 - self.mean) / self.std
        img_tensor = numpy_to_tensor(rgb_norm).permute(2, 0, 1).float()
        mask_tensor = numpy_to_tensor(mask.astype(np.int64))
        return img_tensor, mask_tensor


def compute_seg_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    num_classes: int,
) -> torch.Tensor:
    r"""Compute balanced focal cross-entropy and soft Dice loss with foreground weighting.

    The total segmentation loss combines a class-weighted focal cross-entropy loss
    and a multi-class soft Dice loss:

    $$
    \mathcal{L}_{\text{total}} = \mathcal{L}_{\text{focal}} + 2.0 \cdot \mathcal{L}_{\text{dice}}
    $$

    where the focal cross-entropy component is computed as:

    $$
    \mathcal{L}_{\text{focal}} = \frac{1}{HW} \sum_{i,j} (1 - p_t(i, j))^2 \cdot \text{CE}(y(i, j), \hat{y}(i, j))
    $$

    and the soft Dice loss across foreground classes $c \in \{1, \dots, C-1\}$ is:

    $$
    \mathcal{L}_{\text{dice}} = \frac{1}{C - 1} \sum_{c=1}^{C-1} \left( 1 - \frac{2 \sum p_c t_c + \varepsilon}{\sum p_c + \sum t_c + \varepsilon} \right)
    $$

    Args:
        logits: Unnormalized class logits of shape `(B, C, H, W)`.
        targets: Ground truth class index mask of shape `(B, H, W)`.
        num_classes: Total number of classes (including background at index 0).

    Returns:
        Scalar PyTorch loss tensor.
    """
    device = logits.device
    weights = torch.ones(num_classes, device=device, dtype=torch.float32)
    if num_classes > 1:
        weights[0] = 0.25
        weights[1:] = 4.0
    ce_raw = F.cross_entropy(logits, targets, weight=weights, reduction="none")
    pt = torch.exp(-ce_raw)
    focal_loss = ((1.0 - pt) ** 2.0 * ce_raw).mean()

    probs = F.softmax(logits, dim=1)
    dice_loss = torch.tensor(0.0, device=device)
    if num_classes > 1:
        for c in range(1, num_classes):
            p_c = probs[:, c]
            t_c = (targets == c).float()
            inter = (p_c * t_c).sum(dim=(-2, -1))
            card = (p_c + t_c).sum(dim=(-2, -1))
            dice = (2.0 * inter + 1e-5) / (card + 1e-5)
            dice_loss = dice_loss + (1.0 - dice.mean())
        dice_loss = dice_loss / (num_classes - 1)

    return focal_loss + 2.0 * dice_loss


# ---------------------------------------------------------------------------
# 1. Supervised Model Training
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class SupervisedConfig:
    """Configuration for supervised segmentation model training."""

    slices_dir: Path
    output_dir: Path
    ssl_checkpoint: Path | None = None
    gpu_tier: GpuTier | None = None
    epochs: int = 8
    batch_size: int | None = None
    lr: float = 1e-3
    image_size: int = 224
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: Literal["train", "val", "test"] | None = None
    split_name: Literal["train", "val", "test"] | None = None

    def __post_init__(self) -> None:
        normalized = self.split or self.split_name
        self.split = normalized
        self.split_name = normalized


@dataclass(slots=True)
class SupervisedSummary:
    """Summary of supervised segmentation model training."""

    model_path: Path
    num_tiles: int
    num_labeled_tiles: int
    classes: list[str]
    epochs: int
    final_loss: float


def train_supervised_model(config: SupervisedConfig) -> SupervisedSummary:
    """Train a supervised segmentation model on sliced raw UAV tiles."""
    tile_paths = validate_raw_uav_slices(config.slices_dir)
    target_split = config.split if config.split is not None else config.split_name
    if config.split_file is not None and target_split is not None:
        from raylabel.training.spatial_split import load_spatial_split

        manifest = load_spatial_split(config.split_file)
        allowed_stems = {Path(img).stem for img in manifest.images_for_split(target_split)}
        tile_paths = [
            tp
            for tp in tile_paths
            if any(tp.stem.startswith(f"{stem}_s") or tp.stem == stem for stem in allowed_stems)
        ]
        if not tile_paths:
            raise ValueError(
                f"No sliced raw UAV tiles matched split '{target_split}' from '{config.split_file}'."
            )
    num_tiles = len(tile_paths)

    # Discover classes and count labeled tiles
    discovered_labels: set[str] = set()
    num_labeled = 0
    for tp in tile_paths:
        sc_p = tp.with_suffix(".json")
        if sc_p.exists():
            sc = load_sidecar(sc_p)
            if sc.polygons:
                num_labeled += 1
                for poly in sc.polygons:
                    if poly.label:
                        discovered_labels.add(poly.label)

    classes = ["building"] if not discovered_labels else sorted(discovered_labels)

    label_to_id: dict[str, int] = {lbl: idx + 1 for idx, lbl in enumerate(classes)}
    num_classes = len(classes) + 1

    profile, dev_info = resolve_profile(config.gpu_tier)
    device = torch.device("cuda:0" if dev_info.cuda and profile.tier != GpuTier.CPU else "cpu")

    # Load backbone bundle
    backbone_name = "resnet18"
    if config.ssl_checkpoint is not None and config.ssl_checkpoint.exists():
        ckpt: dict[str, Any] = torch.load(
            config.ssl_checkpoint, map_location="cpu", weights_only=False
        )
        backbone_name = str(ckpt.get("name", "resnet18"))
        if is_dinov3_variant(backbone_name):
            canonical = resolve_dinov3_variant(backbone_name)
            bundle = load_dinov3_backbone(size=cast(DinoSize, canonical), frozen_blocks=12)
        elif "dino" in backbone_name.lower() or "vit" in backbone_name.lower():
            fallback_var = "vitb16" if "vitb" in backbone_name.lower() else "vits16"
            canonical = resolve_dinov3_variant(fallback_var)
            bundle = load_dinov3_backbone(size=cast(DinoSize, canonical), frozen_blocks=12)
        else:
            bundle = load_student_backbone(backbone_name)
        bundle.module.load_state_dict(ckpt["state_dict"])
    else:
        bundle = load_student_backbone(backbone_name)

    model = SupervisedSegModel(bundle.module, embed_dim=bundle.embed_dim, num_classes=num_classes)
    model.to(device)
    model.train()

    batch_size = config.batch_size if config.batch_size is not None else min(8, profile.batch_size)
    dataset = SupervisedTileDataset(tile_paths, label_to_id, image_size=config.image_size)
    dataloader: DataLoader[tuple[torch.Tensor, torch.Tensor]] = DataLoader(
        dataset, batch_size=batch_size, shuffle=True, drop_last=False
    )

    optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr, weight_decay=1e-4)

    final_loss: float = 0.0
    for epoch in range(config.epochs):
        epoch_loss = 0.0
        for batch_imgs, batch_masks in dataloader:
            imgs = batch_imgs.to(device)
            masks = batch_masks.to(device)

            optimizer.zero_grad()
            logits = model(imgs)
            loss = compute_seg_loss(logits, masks, num_classes=num_classes)
            run_backward_and_step(loss, optimizer)

            epoch_loss += float(loss.item())

        final_loss = epoch_loss / max(1, len(dataloader))
        logger.info("Supervised Seg Epoch [%d/%d] Loss: %.4f", epoch + 1, config.epochs, final_loss)

    config.output_dir.mkdir(parents=True, exist_ok=True)
    model_path = config.output_dir / "model.pt"
    save_payload: dict[str, Any] = {
        "backbone_name": bundle.name,
        "embed_dim": bundle.embed_dim,
        "classes": classes,
        "image_size": config.image_size,
        "backbone_state": model.backbone.state_dict(),
        "head_state": model.head.state_dict(),
        "task_type": config.task_type,
    }
    torch.save(save_payload, model_path)
    logger.info("Saved trained supervised model to '%s'", model_path)

    return SupervisedSummary(
        model_path=model_path,
        num_tiles=num_tiles,
        num_labeled_tiles=num_labeled,
        classes=classes,
        epochs=config.epochs,
        final_loss=final_loss,
    )


# ---------------------------------------------------------------------------
# 2. Sliding-Window Raw UAV Frame Inference
# ---------------------------------------------------------------------------


def predict_raw_image(
    model: SupervisedSegModel,
    image_path: Path,
    classes: list[str],
    device: torch.device,
    tile_size: int = 512,
    overlap: float = 0.2,
    confidence_threshold: float = 0.50,
    min_area_px: float = 25.0,
    task_type: TaskType = "segmentation",
) -> tuple[list[PolygonShape], Float32Array]:
    r"""Run seamless sliding-window inference across a full-resolution raw UAV image.

    Tiles the raw UAV frame into overlapping tiles, evaluates the segmentation
    network, and applies Hann / sinusoidal 2D weighting to blend predictions across
    tile boundaries without seam artifacts:

    $$
    w(y, x) = \sin\left(\frac{(2x + 1)\pi}{2W_{\text{tile}}}\right) \cdot \sin\left(\frac{(2y + 1)\pi}{2H_{\text{tile}}}\right)
    $$

    Accumulated probabilities are normalized across tile overlaps:

    $$
    P(c, y, x) = \frac{\sum_k P_k(c, y, x) \cdot w_k(y, x)}{\sum_k w_k(y, x) + \varepsilon}
    $$

    Args:
        model: Trained segmentation model in eval mode.
        image_path: Path to the raw UAV image.
        classes: List of foreground class names.
        device: PyTorch device.
        tile_size: Size of sliding evaluation tiles.
        overlap: Overlap fraction between tiles.
        confidence_threshold: Minimum contour probability to extract.
        min_area_px: Minimum polygon area in pixels.
        task_type: Target annotation format ("segmentation" or "bbox").

    Returns:
        A tuple of `(shapes, prob_map)` where `shapes` are extracted polygon or
        bounding-box annotations and `prob_map` is a `(C, H, W)` probability array.
    """
    if not is_raw_uav_path(image_path):
        raise ValueError(
            f"Invalid raw UAV image '{image_path}': orthophotos and DSMs are prohibited."
        )

    with RasterReader(image_path) as reader:
        width, height = reader.width, reader.height
        num_classes = len(classes) + 1

        prob_accum = np.zeros((num_classes, height, width), dtype=np.float32)
        weight_accum = np.zeros((height, width), dtype=np.float32)

        tiles = slice_grid(width, height, tile_size, overlap)
        if not tiles:
            tiles = [(0, 0, width, height)]

        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

        for x0, y0, x1, y1 in tiles:
            w, h = x1 - x0, y1 - y0
            rgb = reader.read_rgb(x0, y0, w, h)
            rgb_norm = (rgb.astype(np.float32) / 255.0 - mean) / std
            tensor = numpy_to_tensor(rgb_norm).permute(2, 0, 1).unsqueeze(0).float().to(device)

            with torch.no_grad():
                logits = model(tensor)
                probs = F.softmax(logits, dim=1).squeeze(0).cpu().numpy()

            if len(tiles) > 1:
                wy = np.sin(
                    np.linspace(np.pi / (2 * h), np.pi - np.pi / (2 * h), h, dtype=np.float32)
                )
                wx = np.sin(
                    np.linspace(np.pi / (2 * w), np.pi - np.pi / (2 * w), w, dtype=np.float32)
                )
                tile_weight = np.maximum(np.outer(wy, wx), 1e-3)
            else:
                tile_weight = np.ones((h, w), dtype=np.float32)

            prob_accum[:, y0:y1, x0:x1] += probs * tile_weight[None, :, :]
            weight_accum[y0:y1, x0:x1] += tile_weight

    full_prob_map: Float32Array = (
        prob_accum / np.maximum(weight_accum[None, :, :], np.float32(1e-6))
    ).astype(np.float32)

    shapes: list[PolygonShape] = []
    for c_idx, class_name in enumerate(classes, start=1):
        class_prob = full_prob_map[c_idx]
        extracted = extract_mask_polygons(
            class_prob, threshold=confidence_threshold, min_area_px=min_area_px
        )
        for pts, conf in extracted:
            simplified = simplify_ring(pts, tolerance=1.0)
            if len(simplified) < 3:
                continue
            shapes.append(
                PolygonShape(
                    label=class_name,
                    points=simplified,
                    flags={"prelabeled": True},
                    extra={"confidence": round(float(conf), 4)},
                )
            )

    if task_type == "bbox":
        shapes = [s.as_task_type("bbox") for s in shapes]

    return shapes, full_prob_map


# ---------------------------------------------------------------------------
# 3. Pre-Labeling Unlabeled Raw UAV Images
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class PrelabelConfig:
    """Configuration for pre-labeling unlabeled raw UAV images."""

    images_dir: Path = Path("images")
    model_path: Path = Path("model.pt")
    annotations_dir: Path | None = None
    mesh_path: Path | None = None
    colmap_dir: Path | None = None
    confidence_threshold: float = 0.50
    min_area_px: float = 25.0
    only_unlabeled: bool = True
    engine: RaycastingEngine | None = None
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: Literal["train", "val", "test"] | None = None
    split_name: Literal["train", "val", "test"] | None = None
    odm_dir: Path | None = None
    reconstruction_path: Path | None = None

    def __post_init__(self) -> None:
        normalized = self.split or self.split_name
        self.split = normalized
        self.split_name = normalized

        if self.odm_dir is not None:
            from raylabel._typed.odm import resolve_odm_paths

            paths = resolve_odm_paths(
                self.odm_dir,
                images_dir=self.images_dir if self.images_dir != Path("images") else None,
                mesh_path=self.mesh_path,
                reconstruction_path=(
                    self.reconstruction_path
                    if self.reconstruction_path is not None
                    else self.colmap_dir
                ),
                annotations_dir=self.annotations_dir,
            )
            self.images_dir = paths.images_dir
            if self.mesh_path is None:
                self.mesh_path = paths.mesh_path
            if self.colmap_dir is None:
                self.colmap_dir = paths.reconstruction_path
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                self.annotations_dir = paths.annotations_dir

        if self.reconstruction_path is not None and self.colmap_dir is None:
            self.colmap_dir = self.reconstruction_path


@dataclass(slots=True)
class PrelabelSummary:
    """Summary of pre-labeling run."""

    processed_images: int
    prelabeled_images: int
    predicted_polygons: int
    raycast_propagated_polygons: int


def prelabel_raw_images(config: PrelabelConfig) -> PrelabelSummary:
    r"""Pre-label unlabeled raw UAV images using model inference and multi-view raycast consensus.

    Executes sliding-window inference across each raw UAV perspective frame,
    optionally projects predictions across 3D terrain relief via the surface mesh,
    and writes out sidecar annotations tagged with `flags.prelabeled = True`.

    Args:
        config: Prelabeling configuration specifying images, model, thresholds, and geometry engine.

    Returns:
        PrelabelSummary containing counts of processed images, prelabeled images, and emitted shapes.

    Raises:
        ValueError: If no valid raw UAV images are found or match the split filter.
    """
    raw_images = validate_raw_uav_images(config.images_dir)
    target_split = config.split if config.split is not None else config.split_name
    if config.split_file is not None and target_split is not None:
        from raylabel.training.spatial_split import load_spatial_split

        manifest = load_spatial_split(config.split_file)
        allowed_names = manifest.images_for_split(target_split)
        raw_images = [p for p in raw_images if p.name in allowed_names]
        if not raw_images:
            raise ValueError(
                f"No raw UAV images matched split '{target_split}' from '{config.split_file}'."
            )
    processed_count = len(raw_images)

    _profile, dev_info = resolve_profile()
    device = torch.device("cuda:0" if dev_info.cuda else "cpu")
    model, classes, _ = load_seg_model(config.model_path, device)

    prelabeled_count = 0
    predicted_polygons_count = 0
    sidecars: dict[str, tuple[Path, Sidecar]] = {}

    for img_p in raw_images:
        sc_p = sidecar_path(img_p, annotations_dir=config.annotations_dir)
        img_sc = img_p.with_suffix(".json")
        alt_sc: Path | None = None
        if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
            alt_sc = config.images_dir.parent / "annotations" / f"{img_p.stem}.json"
        elif (
            config.annotations_dir is not None
            and img_sc.exists()
            and img_sc.resolve() != sc_p.resolve()
        ):
            alt_sc = img_sc

        effective_read_p = sc_p
        if sc_p.exists():
            if (
                alt_sc is not None
                and alt_sc.exists()
                and alt_sc.stat().st_mtime > sc_p.stat().st_mtime
            ):
                effective_read_p = alt_sc
        elif alt_sc is not None and alt_sc.exists():
            effective_read_p = alt_sc

        with RasterReader(img_p) as r:
            w, h = r.width, r.height
        sc = load_or_create_sidecar(effective_read_p, img_p, width=w, height=h)

        has_manual = any(
            not p.propagated and not p.flags.get("prelabeled", False) for p in sc.polygons
        )
        if config.only_unlabeled and has_manual:
            sidecars[img_p.name] = (sc_p, sc)
            continue

        pred_shapes, _ = predict_raw_image(
            model=model,
            image_path=img_p,
            classes=classes,
            device=device,
            confidence_threshold=config.confidence_threshold,
            min_area_px=config.min_area_px,
            task_type=config.task_type,
        )

        if pred_shapes:
            sc.polygons = [p for p in sc.polygons if not p.flags.get("prelabeled", False)] + (
                pred_shapes
            )
            prelabeled_count += 1
            predicted_polygons_count += len(pred_shapes)

        sidecars[img_p.name] = (sc_p, sc)

    # 3D Raycast Multi-View Consensus
    engine = config.engine
    if engine is None and config.mesh_path is not None and config.colmap_dir is not None:
        engine = RaycastingEngine.from_files(config.mesh_path, config.colmap_dir)

    raycast_count = 0
    if engine is not None:
        engine.config.task_type = config.task_type
        for _src_name, (src_sc_p, src_sc) in sidecars.items():
            v_key = _resolve_view_key(engine.views, src_sc_p, src_sc)
            if v_key is None:
                continue

            for poly in list(src_sc.polygons):
                if poly.propagated:
                    continue
                is_manual = not poly.flags.get("prelabeled", False)
                conf = float(poly.extra.get("confidence", 0.0))
                is_high_conf = conf >= (config.confidence_threshold + 0.1)
                if not (is_manual or is_high_conf):
                    continue

                propagated = engine.propagate_polygon(v_key, poly)
                for tgt_name, target_shapes in propagated.items():
                    tgt_match: str | None = None
                    for name in sidecars:
                        if name == tgt_name or Path(name).stem == Path(tgt_name).stem:
                            tgt_match = name
                            break
                    if tgt_match is None:
                        continue

                    _, tgt_sc = sidecars[tgt_match]
                    for cand_shape in target_shapes:
                        max_iou = max(
                            (
                                polygon_iou(cand_shape.ring_points(), ex.ring_points())
                                for ex in tgt_sc.polygons
                                if ex.label == cand_shape.label
                            ),
                            default=0.0,
                        )
                        if max_iou < 0.30:
                            out_cand = (
                                cand_shape.as_task_type("bbox")
                                if config.task_type == "bbox"
                                else cand_shape
                            )
                            out_cand.flags["prelabeled"] = True
                            out_cand.flags["propagated"] = True
                            tgt_sc.polygons.append(out_cand)
                            raycast_count += 1

    for sc_p, sc in sidecars.values():
        write_sidecar(sc_p, sc)
        if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
            alt_p = config.images_dir.parent / "annotations" / sc_p.name
            write_sidecar(alt_p, sc)
        elif (
            config.annotations_dir is not None
            and (config.images_dir / sc_p.name).exists()
            and (config.images_dir / sc_p.name).resolve() != sc_p.resolve()
        ):
            write_sidecar(config.images_dir / sc_p.name, sc)

    return PrelabelSummary(
        processed_images=processed_count,
        prelabeled_images=prelabeled_count,
        predicted_polygons=predicted_polygons_count,
        raycast_propagated_polygons=raycast_count,
    )


# ---------------------------------------------------------------------------
# 4. Auditing Labels & FP/FN Predictions
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class AuditConfig:
    """Configuration for auditing dataset labels and active-learning candidates."""

    images_dir: Path = Path("images")
    model_path: Path = Path("model.pt")
    annotations_dir: Path | None = None
    mesh_path: Path | None = None
    colmap_dir: Path | None = None
    fp_prob_threshold: float = 0.35
    fn_prob_threshold: float = 0.60
    iou_threshold: float = 0.20
    auto_correct: bool = False
    report_path: Path | None = None
    engine: RaycastingEngine | None = None
    task_type: TaskType = "segmentation"
    split_file: Path | None = None
    split: Literal["train", "val", "test"] | None = None
    split_name: Literal["train", "val", "test"] | None = None
    odm_dir: Path | None = None
    reconstruction_path: Path | None = None

    def __post_init__(self) -> None:
        normalized = self.split or self.split_name
        self.split = normalized
        self.split_name = normalized

        if self.odm_dir is not None:
            from raylabel._typed.odm import resolve_odm_paths

            paths = resolve_odm_paths(
                self.odm_dir,
                images_dir=self.images_dir if self.images_dir != Path("images") else None,
                mesh_path=self.mesh_path,
                reconstruction_path=(
                    self.reconstruction_path
                    if self.reconstruction_path is not None
                    else self.colmap_dir
                ),
                annotations_dir=self.annotations_dir,
            )
            self.images_dir = paths.images_dir
            if self.mesh_path is None:
                self.mesh_path = paths.mesh_path
            if self.colmap_dir is None:
                self.colmap_dir = paths.reconstruction_path
            if (
                self.annotations_dir is None
                and paths.annotations_dir is not None
                and paths.annotations_dir.exists()
            ):
                self.annotations_dir = paths.annotations_dir

        if self.reconstruction_path is not None and self.colmap_dir is None:
            self.colmap_dir = self.reconstruction_path


@dataclass(slots=True)
class AuditSummary:
    """Summary of auditing run."""

    audited_images: int
    fp_candidates: int
    fn_candidates: int
    corrected_shapes: int
    report_path: Path


def audit_dataset_labels(config: AuditConfig) -> AuditSummary:
    r"""Audit all raw UAV images in the dataset for False Positive and False Negative labels.

    Evaluates model probabilities on annotated polygons to flag false positives:

    $$
    P(\text{label}) < \tau_{\text{FP}}
    $$

    and detects false negatives where high-confidence model predictions have low
    intersection-over-union with existing manual annotations:

    $$
    P(\text{pred}) \ge \tau_{\text{FN}} \quad \text{and} \quad \text{IoU}(\text{pred}, \text{manual}) < \tau_{\text{IoU}}
    $$

    Args:
        config: Audit configuration specifying thresholds, model checkpoint, and dataset directories.

    Returns:
        AuditSummary with candidate counts and the output path of the JSON audit report.

    Raises:
        ValueError: If no valid raw UAV images are found or match the split filter.
    """
    raw_images = validate_raw_uav_images(config.images_dir)
    target_split = config.split if config.split is not None else config.split_name
    if config.split_file is not None and target_split is not None:
        from raylabel.training.spatial_split import load_spatial_split

        manifest = load_spatial_split(config.split_file)
        allowed_names = manifest.images_for_split(target_split)
        raw_images = [p for p in raw_images if p.name in allowed_names]
        if not raw_images:
            raise ValueError(
                f"No raw UAV images matched split '{target_split}' from '{config.split_file}'."
            )
    audited_images = len(raw_images)

    report_path = (
        config.report_path
        if config.report_path is not None
        else (config.annotations_dir or config.images_dir) / "audit_report.json"
    )

    _profile, dev_info = resolve_profile()
    device = torch.device("cuda:0" if dev_info.cuda else "cpu")
    model, classes, _ = load_seg_model(config.model_path, device)
    class_to_idx = {c: idx + 1 for idx, c in enumerate(classes)}

    sidecars: dict[str, tuple[Path, Sidecar]] = {}
    for img_p in raw_images:
        sc_p = sidecar_path(img_p, annotations_dir=config.annotations_dir)
        img_sc = img_p.with_suffix(".json")
        alt_sc: Path | None = None
        if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
            alt_sc = config.images_dir.parent / "annotations" / f"{img_p.stem}.json"
        elif (
            config.annotations_dir is not None
            and img_sc.exists()
            and img_sc.resolve() != sc_p.resolve()
        ):
            alt_sc = img_sc

        effective_read_p = sc_p
        if sc_p.exists():
            if (
                alt_sc is not None
                and alt_sc.exists()
                and alt_sc.stat().st_mtime > sc_p.stat().st_mtime
            ):
                effective_read_p = alt_sc
        elif alt_sc is not None and alt_sc.exists():
            effective_read_p = alt_sc

        with RasterReader(img_p) as r:
            w, h = r.width, r.height
        sc = load_or_create_sidecar(effective_read_p, img_p, width=w, height=h)
        cleaned_polys: list[PolygonShape] = []
        for poly in sc.polygons:
            if poly.flags.get("audit_fn_candidate", False):
                continue
            if "audit_fp_candidate" in poly.flags:
                del poly.flags["audit_fp_candidate"]
            if "audit_reason" in poly.extra:
                del poly.extra["audit_reason"]
            cleaned_polys.append(poly)
        sc.polygons = cleaned_polys
        sidecars[img_p.name] = (sc_p, sc)

    engine = config.engine
    if engine is None and config.mesh_path is not None and config.colmap_dir is not None:
        engine = RaycastingEngine.from_files(config.mesh_path, config.colmap_dir)

    if engine is not None:
        engine.config.task_type = config.task_type

    projections_by_view: dict[str, list[PolygonShape]] = {}
    if engine is not None:
        for _src_name, (src_sc_p, src_sc) in sidecars.items():
            v_key = _resolve_view_key(engine.views, src_sc_p, src_sc)
            if v_key is None:
                continue
            for poly in src_sc.polygons:
                if (
                    poly.propagated
                    or poly.flags.get("audit_fp_candidate", False)
                    or poly.flags.get("audit_fn_candidate", False)
                ):
                    continue
                is_manual = not poly.flags.get("prelabeled", False) and not poly.flags.get(
                    "audit_fn_candidate", False
                )
                conf = float(poly.extra.get("confidence", 0.0))
                is_high_conf = conf >= (config.fp_prob_threshold + 0.2)
                if not (is_manual or is_high_conf):
                    continue
                propagated = engine.propagate_polygon(v_key, poly)
                for tgt_name, tgt_shapes in propagated.items():
                    projections_by_view.setdefault(tgt_name, []).extend(tgt_shapes)

    fp_candidates = 0
    fn_candidates = 0
    corrected_shapes = 0
    per_image_report: dict[str, Any] = {}

    for img_p in raw_images:
        sc_p, sc = sidecars[img_p.name]
        predicted_polys, full_prob_map = predict_raw_image(
            model=model,
            image_path=img_p,
            classes=classes,
            device=device,
            confidence_threshold=config.fp_prob_threshold,
            task_type=config.task_type,
        )

        v_key = _resolve_view_key(engine.views, sc_p, sc) if engine is not None else None
        consensus_polys = projections_by_view.get(v_key, []) if v_key is not None else []

        img_fp_list: list[dict[str, Any]] = []
        img_fn_list: list[dict[str, Any]] = []

        # A. False Positive Auditing
        for poly in sc.polygons:
            c_idx = class_to_idx.get(poly.label)
            if c_idx is not None and c_idx < full_prob_map.shape[0]:
                class_prob = full_prob_map[c_idx]
            else:
                class_prob = (
                    np.max(full_prob_map[1:], axis=0)
                    if full_prob_map.shape[0] > 1
                    else full_prob_map[0]
                )

            model_prob = mean_polygon_probability(class_prob, poly.ring_points())

            max_consensus_iou = max(
                (
                    polygon_iou(poly.ring_points(), cp.ring_points())
                    for cp in consensus_polys
                    if cp.label == poly.label
                ),
                default=0.0,
            )
            has_consensus = max_consensus_iou >= config.iou_threshold

            if model_prob < config.fp_prob_threshold and not has_consensus:
                poly.flags["audit_fp_candidate"] = True
                poly.extra["audit_reason"] = f"low_model_prob ({model_prob:.2f})"
                fp_candidates += 1
                img_fp_list.append(
                    {
                        "label": poly.label,
                        "model_prob": round(model_prob, 4),
                        "has_consensus": False,
                        "reason": poly.extra["audit_reason"],
                    }
                )

        # B. False Negative Auditing (Missed Objects)
        # 1. High-confidence model predictions
        for pred in predicted_polys:
            conf = float(pred.extra.get("confidence", 0.0))
            if conf >= config.fn_prob_threshold:
                max_iou = max(
                    (polygon_iou(pred.ring_points(), ex.ring_points()) for ex in sc.polygons),
                    default=0.0,
                )
                if max_iou < config.iou_threshold:
                    fn_shape = PolygonShape(
                        label=pred.label,
                        points=pred.points,
                        flags={"audit_fn_candidate": True},
                        extra={"confidence": round(conf, 4), "audit_reason": "missed_object_fn"},
                        shape_type=pred.shape_type,
                    )
                    if config.task_type == "bbox":
                        fn_shape = fn_shape.as_task_type("bbox")
                    sc.polygons.append(fn_shape)
                    fn_candidates += 1
                    img_fn_list.append(
                        {
                            "label": fn_shape.label,
                            "confidence": round(conf, 4),
                            "source": "model_prediction",
                            "reason": "missed_object_fn",
                        }
                    )

        # 2. Multi-view consensus polygons
        for cp in consensus_polys:
            max_iou = max(
                (polygon_iou(cp.ring_points(), ex.ring_points()) for ex in sc.polygons), default=0.0
            )
            if max_iou < config.iou_threshold:
                fn_shape = PolygonShape(
                    label=cp.label,
                    points=cp.points,
                    flags={"audit_fn_candidate": True},
                    extra={"confidence": 1.0, "audit_reason": "multiview_consensus_fn"},
                    shape_type=cp.shape_type,
                )
                if config.task_type == "bbox":
                    fn_shape = fn_shape.as_task_type("bbox")
                sc.polygons.append(fn_shape)
                fn_candidates += 1
                img_fn_list.append(
                    {
                        "label": fn_shape.label,
                        "confidence": 1.0,
                        "source": "multiview_consensus",
                        "reason": "multiview_consensus_fn",
                    }
                )

        # C. Auto-Correction
        if config.auto_correct:
            surviving: list[PolygonShape] = []
            for p in sc.polygons:
                if p.flags.get("audit_fp_candidate", False):
                    corrected_shapes += 1
                    continue
                if p.flags.get("audit_fn_candidate", False) or p.flags.get("prelabeled", False):
                    p.flags = {"verified": True}
                    if "audit_reason" in p.extra:
                        del p.extra["audit_reason"]
                    corrected_shapes += 1
                    surviving.append(p)
                else:
                    surviving.append(p)
            sc.polygons = surviving

        write_sidecar(sc_p, sc)
        if config.annotations_dir is None and (config.images_dir.parent / "annotations").is_dir():
            alt_p = config.images_dir.parent / "annotations" / sc_p.name
            write_sidecar(alt_p, sc)
        elif (
            config.annotations_dir is not None
            and (config.images_dir / sc_p.name).exists()
            and (config.images_dir / sc_p.name).resolve() != sc_p.resolve()
        ):
            write_sidecar(config.images_dir / sc_p.name, sc)
        per_image_report[img_p.name] = {
            "fp_candidates": len(img_fp_list),
            "fn_candidates": len(img_fn_list),
            "fp_details": img_fp_list,
            "fn_details": img_fn_list,
        }

    # Re-propagate cleaned annotations across views if auto_correct is active
    if config.auto_correct and engine is not None:
        propagate_dataset(
            engine,
            config.images_dir,
            annotations_dir=config.annotations_dir,
            task_type=config.task_type,
        )

    report_data: dict[str, Any] = {
        "summary": {
            "audited_images": audited_images,
            "fp_candidates": fp_candidates,
            "fn_candidates": fn_candidates,
            "corrected_shapes": corrected_shapes,
        },
        "images": per_image_report,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    return AuditSummary(
        audited_images=audited_images,
        fp_candidates=fp_candidates,
        fn_candidates=fn_candidates,
        corrected_shapes=corrected_shapes,
        report_path=report_path,
    )
