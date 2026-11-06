"""Training, active learning, SSL, and model management CLI commands.

Provides commands for:
* DINOv3-first SSL distillation and training (`train-ssl`)
* Supervised segmentation model training (`train-model`)
* Semi-supervised pre-labeling with 3D consensus (`prelabel`)
* Label and FP/FN prediction auditing (`audit-labels`)
* Frozen embedding extraction (`embed`)
* Cosine similarity nearest neighbor search (`similar`)
* Meta DINOv3 model weight download (`download-weights`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, cast

import torch
import typer
from rich.table import Table

from raylabel._typed.odm import resolve_odm_paths
from raylabel.annotation.sidecar import TaskType
from raylabel.cli._common import app, console
from raylabel.tiers import GpuTier, resolve_profile
from raylabel.training import (
    AuditConfig,
    PrelabelConfig,
    SplitName,
    SslConfig,
    SslMethod,
    SupervisedConfig,
    audit_dataset_labels,
    prelabel_raw_images,
    query_similar,
    train_ssl,
    train_supervised_model,
)
from raylabel.training.trainer import (
    DINOV3_MODELS,
    read_hf_token,
    resolve_dinov3_variant,
)


@app.command("train-ssl")
def train_ssl_cmd(
    data_dir: Annotated[
        Path,
        typer.Option(
            "--data-dir",
            "-d",
            help="Directory containing sliced drone tiles.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save model checkpoints and embeddings.",
        ),
    ] = Path("checkpoints/ssl"),
    method: Annotated[
        str | None,
        typer.Option(
            "--method",
            "-m",
            help="SSL method ('dino', 'simclr', 'dinov2', 'distill', 'embed'). Auto-selected from GPU tier if omitted.",
        ),
    ] = None,
    backbone: Annotated[
        str,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = "dinov3",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    epochs: Annotated[
        int,
        typer.Option(
            "--epochs",
            "-e",
            help="Number of training epochs.",
        ),
    ] = 10,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size (overrides tier profile default).",
        ),
    ] = None,
    lr: Annotated[
        float,
        typer.Option(
            "--lr",
            help="Learning rate for AdamW optimizer.",
        ),
    ] = 1e-4,
    image_size: Annotated[
        int | None,
        typer.Option(
            "--image-size",
            help="Input image resolution in pixels.",
        ),
    ] = None,
    max_samples: Annotated[
        int | None,
        typer.Option(
            "--max-samples",
            help="Limit number of tiles used for training or embedding extraction.",
        ),
    ] = None,
) -> None:
    """Train self-supervised representation or distil DINOv3 into lightweight student."""
    valid_methods = {"dino", "simclr", "dinov2", "distill", "embed"}
    if method is not None and method not in valid_methods:
        console.print(
            f"[bold red]Error: Invalid SSL method '{method}'. Valid options: {valid_methods}[/bold red]"
        )
        raise typer.Exit(code=1)

    ssl_method = cast(SslMethod | None, method)
    config = SslConfig(
        data_dir=data_dir,
        output_dir=output_dir,
        method=ssl_method,
        backbone=backbone,
        gpu_tier=gpu_tier,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        image_size=image_size,
        max_samples=max_samples,
    )
    console.print(f"[bold]Starting SSL training on {data_dir}...[/bold]")
    try:
        summary = train_ssl(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="SSL Training / Feature Extraction Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("GPU Tier", summary.tier.value)
    table.add_row("Training Mode", summary.mode)
    table.add_row("Backbone", summary.backbone)
    table.add_row("Epochs Completed", str(summary.epochs))
    table.add_row("Tile Count", str(summary.num_images))
    table.add_row("Final Loss", f"{summary.final_loss:.4f}")
    table.add_row("Backbone Checkpoint", str(summary.backbone_path))
    table.add_row("Embeddings", str(summary.embeddings_path))
    console.print(table)


@app.command("embed")
def embed_cmd(
    data_dir: Annotated[
        Path,
        typer.Option(
            "--data-dir",
            "-d",
            help="Directory containing sliced drone tiles.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save precomputed embeddings.pt.",
        ),
    ] = Path("checkpoints/ssl"),
    backbone: Annotated[
        str,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = "dinov3",
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size for feature extraction.",
        ),
    ] = None,
    image_size: Annotated[
        int | None,
        typer.Option(
            "--image-size",
            help="Input image resolution.",
        ),
    ] = None,
    max_samples: Annotated[
        int | None,
        typer.Option(
            "--max-samples",
            help="Limit number of tiles to embed.",
        ),
    ] = None,
) -> None:
    """Extract L2-normalized feature embeddings from tiles and save embeddings.pt."""
    config = SslConfig(
        data_dir=data_dir,
        output_dir=output_dir,
        method="embed",
        backbone=backbone,
        gpu_tier=gpu_tier,
        epochs=1,
        batch_size=batch_size,
        image_size=image_size,
        max_samples=max_samples,
    )
    console.print(f"[bold]Extracting embeddings from {data_dir}...[/bold]")
    summary = train_ssl(config)
    console.print(f"[green]Successfully saved embeddings to[/green] {summary.embeddings_path}")


@app.command("similar")
def similar_cmd(
    embeddings: Annotated[
        Path,
        typer.Option(
            "--embeddings",
            "-e",
            help="Path to precomputed embeddings.pt file.",
        ),
    ],
    query: Annotated[
        Path,
        typer.Option(
            "--query",
            "-q",
            help="Path to query tile image.",
        ),
    ],
    top_k: Annotated[
        int,
        typer.Option(
            "--top-k",
            "-k",
            help="Number of nearest neighbor tiles to return.",
        ),
    ] = 5,
    backbone: Annotated[
        str | None,
        typer.Option(
            "--backbone",
            "-b",
            help="Backbone architecture name (vits16, convnext-tiny, vitb16, vitl16-lvd1689m, vitl16-sat493m (satellite), yolo-n, resnet18).",
        ),
    ] = None,
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
) -> None:
    """Find the most similar tiles to a query image using precomputed embeddings."""
    if not embeddings.exists():
        console.print(f"[bold red]Error: Embeddings file not found at {embeddings}[/bold red]")
        raise typer.Exit(code=1)
    if not query.exists():
        console.print(f"[bold red]Error: Query image not found at {query}[/bold red]")
        raise typer.Exit(code=1)

    console.print(f"[bold]Querying top-{top_k} nearest tiles for[/bold] {query.name}...")
    device: torch.device | None = None
    if gpu_tier is not None:
        _, dev = resolve_profile(override=gpu_tier)
        device = torch.device("cuda" if dev.cuda else "cpu")

    results = query_similar(
        embeddings_path=embeddings,
        query_image=query,
        top_k=top_k,
        device=device,
        backbone_override=backbone,
    )

    if not results:
        console.print("[yellow]No matching tiles found.[/yellow]")
        return

    table = Table(title=f"Top-{len(results)} Similar Tiles for {query.name}")
    table.add_column("Rank", style="cyan", justify="right")
    table.add_column("Tile Image Path", style="green")
    table.add_column("Cosine Similarity", style="magenta", justify="right")

    for rank, (tile_path, score) in enumerate(results, start=1):
        table.add_row(str(rank), tile_path, f"{score:.4f}")

    console.print(table)


# Backward-compatible function alias
similar = similar_cmd


@app.command("train-model")
def train_model_cmd(
    slices_dir: Annotated[
        Path,
        typer.Option(
            "--slices-dir",
            "-d",
            help="Directory containing sliced raw UAV tile pyramids.",
        ),
    ],
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to save trained supervised segmentation model checkpoint.",
        ),
    ] = Path("checkpoints/model_v1"),
    ssl_checkpoint: Annotated[
        Path | None,
        typer.Option(
            "--ssl-checkpoint",
            help="Optional path to pre-trained SSL backbone checkpoint (backbone.pt).",
        ),
    ] = None,
    gpu_tier: Annotated[
        GpuTier | None,
        typer.Option(
            "--gpu-tier",
            help="Override GPU tier profile.",
        ),
    ] = None,
    epochs: Annotated[
        int,
        typer.Option(
            "--epochs",
            "-e",
            help="Number of supervised training epochs.",
        ),
    ] = 8,
    batch_size: Annotated[
        int | None,
        typer.Option(
            "--batch-size",
            help="Batch size (overrides tier default if specified).",
        ),
    ] = None,
    lr: Annotated[
        float,
        typer.Option(
            "--lr",
            help="Learning rate for AdamW optimizer.",
        ),
    ] = 1e-3,
    image_size: Annotated[
        int,
        typer.Option(
            "--image-size",
            help="Tile training resolution in pixels.",
        ),
    ] = 224,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional path to spatial_split.json to partition dataset without spatial leakage.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Dataset partition to process ('train', 'val', or 'test').",
        ),
    ] = None,
) -> None:
    """Train supervised segmentation model on sliced raw UAV tiles with polygon sidecars."""
    config = SupervisedConfig(
        slices_dir=slices_dir,
        output_dir=output_dir,
        ssl_checkpoint=ssl_checkpoint,
        gpu_tier=gpu_tier,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        image_size=image_size,
        task_type=task_type,
        split_file=split_file,
        split=split,
    )
    console.print(f"[bold]Training supervised segmentation model on {slices_dir}...[/bold]")
    try:
        summary = train_supervised_model(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Supervised Segmentation Model Training Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Model Path", str(summary.model_path))
    table.add_row("Total Raw UAV Tiles", str(summary.num_tiles))
    table.add_row("Labeled Tiles", str(summary.num_labeled_tiles))
    table.add_row("Classes", ", ".join(summary.classes))
    table.add_row("Epochs", str(summary.epochs))
    table.add_row("Final Loss", f"{summary.final_loss:.4f}")
    console.print(table)


# Backward-compatible function alias
train_model = train_model_cmd


@app.command("prelabel")
def prelabel_cmd(
    model: Annotated[
        Path,
        typer.Option(
            "--model",
            "-m",
            help="Path to trained supervised segmentation model checkpoint (model.pt).",
        ),
    ],
    odm_dir: Annotated[
        Path | None,
        typer.Option(
            "--odm-dir",
            "-d",
            help="Path to ODM project directory (auto-resolves images, mesh, reconstruction, and annotations).",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing full-resolution raw UAV aerial survey images.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            help="Optional path to 3D surface mesh (mesh.ply) for 3D raycast multi-view consensus.",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--reconstruction",
            "--colmap-dir",
            "-c",
            help="Optional path to OpenSfM reconstruction.json or COLMAP sparse model directory for multi-view geometry.",
        ),
    ] = None,
    confidence_threshold: Annotated[
        float,
        typer.Option(
            "--confidence-threshold",
            help="Minimum prediction confidence threshold for polygon contour extraction.",
        ),
    ] = 0.50,
    min_area_px: Annotated[
        float,
        typer.Option(
            "--min-area-px",
            help="Minimum contour area in pixels to keep.",
        ),
    ] = 25.0,
    only_unlabeled: Annotated[
        bool,
        typer.Option(
            "--only-unlabeled/--all-images",
            help="Only generate predictions for images lacking manual polygon annotations.",
        ),
    ] = True,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional path to spatial_split.json to partition dataset without spatial leakage.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Dataset partition to process ('train', 'val', or 'test').",
        ),
    ] = None,
) -> None:
    """Pre-label raw UAV images using model inference and optional 3D raycast consensus."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        if mesh is None:
            mesh = odm_paths.mesh_path
        if colmap_dir is None:
            colmap_dir = odm_paths.reconstruction_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None:
        console.print("[red]Error:[/red] Provide --odm-dir or explicit --images-dir.")
        raise typer.Exit(code=1)

    config = PrelabelConfig(
        images_dir=images_dir,
        model_path=model,
        annotations_dir=annotations_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        confidence_threshold=confidence_threshold,
        min_area_px=min_area_px,
        only_unlabeled=only_unlabeled,
        task_type=task_type,
        split_file=split_file,
        split=split,
        odm_dir=odm_dir,
    )
    console.print(f"[bold]Pre-labeling raw UAV images in {images_dir} with {model}...[/bold]")
    try:
        summary = prelabel_raw_images(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Model Pre-Labeling Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Processed Raw Images", str(summary.processed_images))
    table.add_row("Prelabeled Images", str(summary.prelabeled_images))
    table.add_row("Model Predicted Polygons", str(summary.predicted_polygons))
    table.add_row("3D Raycast Consensus Polygons", str(summary.raycast_propagated_polygons))
    console.print(table)


# Backward-compatible function alias
prelabel = prelabel_cmd


@app.command("audit-labels")
def audit_labels_cmd(
    model: Annotated[
        Path,
        typer.Option(
            "--model",
            "-m",
            help="Path to trained segmentation model checkpoint (model.pt).",
        ),
    ],
    odm_dir: Annotated[
        Path | None,
        typer.Option(
            "--odm-dir",
            "-d",
            help="Path to ODM project directory (auto-resolves images, mesh, reconstruction, and annotations).",
        ),
    ] = None,
    images_dir: Annotated[
        Path | None,
        typer.Option(
            "--images-dir",
            "-i",
            help="Directory containing raw UAV aerial survey images.",
        ),
    ] = None,
    annotations_dir: Annotated[
        Path | None,
        typer.Option(
            "--annotations-dir",
            "-a",
            help="Directory for Labelme JSON sidecars (defaults to images_dir).",
        ),
    ] = None,
    mesh: Annotated[
        Path | None,
        typer.Option(
            "--mesh",
            help="Optional path to 3D surface mesh (mesh.ply) for 3D consensus verification.",
        ),
    ] = None,
    colmap_dir: Annotated[
        Path | None,
        typer.Option(
            "--reconstruction",
            "--colmap-dir",
            "-c",
            help="Optional path to OpenSfM reconstruction.json or COLMAP sparse model directory.",
        ),
    ] = None,
    fp_threshold: Annotated[
        float,
        typer.Option(
            "--fp-threshold",
            help="Model probability threshold below which a polygon without 3D consensus is flagged as FP.",
        ),
    ] = 0.35,
    fn_threshold: Annotated[
        float,
        typer.Option(
            "--fn-threshold",
            help="Model confidence threshold above which an unlabeled region is flagged as FN.",
        ),
    ] = 0.60,
    iou_threshold: Annotated[
        float,
        typer.Option(
            "--iou-threshold",
            help="IoU overlap threshold for matching annotations against model predictions or 3D consensus.",
        ),
    ] = 0.20,
    auto_correct: Annotated[
        bool,
        typer.Option(
            "--auto-correct/--flag-only",
            help="Automatically remove FP candidate shapes and accept FN / prelabeled shapes as verified.",
        ),
    ] = False,
    report_path: Annotated[
        Path | None,
        typer.Option(
            "--report-path",
            help="Custom path to save audit_report.json (defaults to images_dir/audit_report.json).",
        ),
    ] = None,
    task_type: Annotated[
        TaskType,
        typer.Option(
            "--task-type",
            "-t",
            help="Annotation & model task type: 'segmentation' (polygons) or 'bbox' (bounding boxes).",
        ),
    ] = "segmentation",
    split_file: Annotated[
        Path | None,
        typer.Option(
            "--split-file",
            help="Optional path to spatial_split.json to partition dataset without spatial leakage.",
        ),
    ] = None,
    split: Annotated[
        SplitName | None,
        typer.Option(
            "--split",
            help="Dataset partition to process ('train', 'val', or 'test').",
        ),
    ] = None,
) -> None:
    """Audit raw UAV images to flag and optionally correct False Positive and False Negative annotations."""
    if odm_dir is not None:
        odm_paths = resolve_odm_paths(
            odm_dir,
            images_dir=images_dir,
            mesh_path=mesh,
            reconstruction_path=colmap_dir,
            annotations_dir=annotations_dir,
        )
        images_dir = odm_paths.images_dir
        if mesh is None:
            mesh = odm_paths.mesh_path
        if colmap_dir is None:
            colmap_dir = odm_paths.reconstruction_path
        if annotations_dir is None and odm_paths.annotations_dir is not None:
            annotations_dir = odm_paths.annotations_dir

    if images_dir is None:
        console.print("[red]Error:[/red] Provide --odm-dir or explicit --images-dir.")
        raise typer.Exit(code=1)

    config = AuditConfig(
        images_dir=images_dir,
        model_path=model,
        annotations_dir=annotations_dir,
        mesh_path=mesh,
        colmap_dir=colmap_dir,
        fp_prob_threshold=fp_threshold,
        fn_prob_threshold=fn_threshold,
        iou_threshold=iou_threshold,
        auto_correct=auto_correct,
        report_path=report_path,
        task_type=task_type,
        split_file=split_file,
        split=split,
        odm_dir=odm_dir,
    )
    console.print(f"[bold]Auditing labels across raw UAV images in {images_dir}...[/bold]")
    try:
        summary = audit_dataset_labels(config)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Dataset Label Audit Summary")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Audited Raw Images", str(summary.audited_images))
    table.add_row("False Positive (FP) Candidates", str(summary.fp_candidates))
    table.add_row("False Negative (FN) Candidates", str(summary.fn_candidates))
    table.add_row("Auto-Corrected Shapes", str(summary.corrected_shapes))
    table.add_row("Audit Report Path", str(summary.report_path))
    console.print(table)


# Backward-compatible function alias
audit_labels = audit_labels_cmd


@app.command("download-weights")
def download_weights_cmd(
    variants: Annotated[
        list[str] | None,
        typer.Option(
            "--variant",
            "-v",
            help=(
                "DINOv3 model variant(s) or alias(es) to download "
                "(vits16, convnext-tiny, vitl16-lvd1689m, vitl16-sat493m, or 'all')."
            ),
        ),
    ] = None,
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir", "-o", help="Root directory for downloaded DINOv3 checkpoints."
        ),
    ] = Path("checkpoints/dinov3"),
    env_file: Annotated[
        Path,
        typer.Option("--env-file", help="Path to .env file containing HF_TOKEN."),
    ] = Path(".env"),
) -> None:
    """Download official Meta DINOv3 weights (satellite, large, convnext-tiny, vits16) from Hugging Face."""
    import raylabel.cli as _cli_pkg

    token = read_hf_token(env_file)
    console.print(f"[bold]Downloading DINOv3 weights to {output_dir}...[/bold]")
    try:
        saved = _cli_pkg.download_dinov3_weights(
            variants=variants, output_root=output_dir, token=token
        )
    except Exception as exc:
        console.print(f"[bold red]Error downloading weights: {exc}[/bold red]")
        raise typer.Exit(code=1) from None

    table = Table(title="Downloaded DINOv3 Checkpoints")
    table.add_column("Variant", style="cyan")
    table.add_column("Hugging Face Repo", style="green")
    table.add_column("Local Path", style="magenta")

    for variant_name, local_p in saved.items():
        canonical = resolve_dinov3_variant(variant_name)
        repo = DINOV3_MODELS.get(canonical, "")
        table.add_row(canonical, repo, str(local_p))

    console.print(table)


# Backward-compatible function alias
cmd_download_weights = download_weights_cmd
