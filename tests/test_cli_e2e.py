"""End-to-End CLI Pipeline tests for the pure 3-command RayLabel CLI."""

from __future__ import annotations

import json
import re
from pathlib import Path

from typer.testing import CliRunner

from raylabel.cli import app
from tests.synthetic_odm import generate_synthetic_drone_dataset

runner = CliRunner()
_ANSI_CSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CLI_ENV = {"NO_COLOR": "1", "TERM": "dumb", "COLUMNS": "160"}


def _plain_output(text: str) -> str:
    """Strip Rich/ANSI escape sequences and collapse line wrapping for assertions."""
    return " ".join(_ANSI_CSI_RE.sub("", text).split())


def test_cli_exposes_only_three_commands() -> None:
    """CLI top-level help exposes strictly annotate, propagate, and export."""
    res = runner.invoke(app, ["--help"], env=_CLI_ENV)
    assert res.exit_code == 0
    out = _plain_output(res.output)
    for cmd in ("annotate", "propagate", "export"):
        assert re.search(rf"\b{cmd}\b", out)
    for removed in (
        "train-ssl",
        "train-model",
        "download-weights",
        "prelabel",
        "audit-labels",
        "eval-3d",
        "export-map",
        "spatial-split",
        "fetch-sample",
        "gpu-info",
    ):
        assert removed not in out


def test_cli_annotate_headless_and_missing_args(tmp_path: Path) -> None:
    """Test annotate validation errors and headless execution with --odm-dir."""
    res_fail = runner.invoke(app, ["annotate", "--headless"], env=_CLI_ENV)
    assert res_fail.exit_code != 0
    assert "Provide --odm-dir or explicit --images-dir" in _plain_output(res_fail.output)

    survey = tmp_path / "survey_ann"
    generate_synthetic_drone_dataset(survey, num_images=3, image_size=128)
    res_ok = runner.invoke(app, ["annotate", "--odm-dir", str(survey), "--headless"], env=_CLI_ENV)
    assert res_ok.exit_code == 0, res_ok.output


def test_cli_propagate_and_export_e2e(tmp_path: Path) -> None:
    """End-to-end test: synthetic ODM survey -> raylabel propagate -> raylabel export (--format all)."""
    survey = tmp_path / "survey_e2e"
    paths = generate_synthetic_drone_dataset(survey, num_images=6, image_size=200)
    ann_dir = paths["annotations"]

    # 1. Propagate annotations across camera views (default --task-type auto)
    res_prop = runner.invoke(
        app,
        [
            "propagate",
            "--odm-dir",
            str(survey),
            "--densify-step",
            "10.0",
            "--simplify-tol",
            "1.0",
            "--min-visible-ratio",
            "0.25",
        ],
        env=_CLI_ENV,
    )
    assert res_prop.exit_code == 0, res_prop.output
    assert "Propagated Shapes" in _plain_output(res_prop.output)
    assert len(list(ann_dir.glob("*.json"))) >= 3

    # 2. Export verified-only (manual + accepted) vs include-unverified with --format all and pad mode
    out_pad = tmp_path / "export_pad"
    res_exp_pad = runner.invoke(
        app,
        [
            "export",
            "--odm-dir",
            str(survey),
            "--output-dir",
            str(out_pad),
            "--format",
            "all",
            "--slice-size",
            "128",
            "--overlap",
            "0.2",
            "--boundary-mode",
            "pad",
            "--include-unverified",
        ],
        env=_CLI_ENV,
    )
    assert res_exp_pad.exit_code == 0, res_exp_pad.output
    assert (out_pad / "annotations" / "instances_train.json").is_file()
    assert (out_pad / "data.yaml").is_file()
    assert (out_pad / "footprints.geojson").is_file()
    assert (out_pad / "splits_map.png").is_file()
    assert (out_pad / "export_summary.json").is_file()

    summary = json.loads((out_pad / "export_summary.json").read_text(encoding="utf-8"))
    assert summary["cross_split_overlap_violations"] == 0
    assert summary["leaked_objects_count"] == 0
    assert sum(summary["annotations_by_split"].values()) >= 1

    # 3. Raw-UAV guard: passing orthophoto-only directory to export must fail cleanly
    ortho_dir = paths["ortho"].parent
    res_bad = runner.invoke(
        app,
        [
            "export",
            "--images-dir",
            str(ortho_dir),
            "--mesh",
            str(paths["mesh"]),
            "--reconstruction",
            str(paths["reconstruction"]),
            "--output-dir",
            str(tmp_path / "export_bad"),
        ],
        env=_CLI_ENV,
    )
    assert res_bad.exit_code != 0
    assert "raw UAV" in _plain_output(res_bad.output)
