"""Scrape, convert and index API documentation for RayLabel's core dependencies.

Output:
    docs/knowledge_base/<package>.md   - Markdown of the scraped reference pages
    docs/knowledge_base/INDEX.md       - symbol -> file/section catalogue
    docs/knowledge_base/raw/           - cached HTML (gitignored)

The scraper is polite (1 request/second per run, cached responses, custom User-Agent) and
never fails the whole run because one site is unreachable: failures are recorded in the
index instead.

Usage:
    pixi run index-docs [--refresh] [--only open3d sahi ...]
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from raylabel._typed.html import html_to_markdown  # noqa: E402

KB = ROOT / "docs" / "knowledge_base"
RAW = KB / "raw"
USER_AGENT = "RayLabel-docs-indexer/0.1 (+https://github.com/Brezemil/RayLabel)"
MAX_CHARS_PER_PAGE = 120_000


@dataclass(frozen=True, slots=True)
class Source:
    package: str
    urls: tuple[str, ...]
    main_selectors: tuple[str, ...] = ("div[role=main]", "article", "main", "div.body")


SOURCES: tuple[Source, ...] = (
    Source(
        "open3d",
        (
            "https://www.open3d.org/docs/release/python_api/open3d.t.geometry.RaycastingScene.html",
            "https://www.open3d.org/docs/release/python_api/open3d.t.geometry.TriangleMesh.html",
            "https://www.open3d.org/docs/release/python_api/open3d.io.read_triangle_mesh.html",
            "https://www.open3d.org/docs/release/tutorial/geometry/ray_casting.html",
        ),
    ),
    Source(
        "pycolmap",
        (
            "https://colmap.github.io/pycolmap/pycolmap.html",
            "https://colmap.github.io/pycolmap/index.html",
            "https://colmap.github.io/cli.html",
            "https://colmap.github.io/cameras.html",
            "https://colmap.github.io/format.html",
        ),
    ),
    Source(
        "sahi",
        (
            "https://raw.githubusercontent.com/obss/sahi/main/docs/slicing.md",
            "https://raw.githubusercontent.com/obss/sahi/main/sahi/slicing.py",
        ),
    ),
    Source(
        "lightly",
        (
            "https://docs.lightly.ai/self-supervised-learning/examples/dino.html",
            "https://docs.lightly.ai/self-supervised-learning/examples/simclr.html",
            "https://docs.lightly.ai/self-supervised-learning/examples/dinov2.html",
            "https://docs.lightly.ai/self-supervised-learning/lightly.loss.html",
            "https://docs.lightly.ai/self-supervised-learning/lightly.models.html",
        ),
    ),
    Source(
        "labelme",
        (
            "https://raw.githubusercontent.com/wkentaro/labelme/main/README.md",
            "https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/widgets/canvas.py",
            "https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/label_file.py",
        ),
    ),
    Source(
        "gdal",
        (
            "https://gdal.org/en/stable/api/python/utilities.html",
            "https://gdal.org/en/stable/programs/gdal_grid.html",
            "https://gdal.org/en/stable/drivers/raster/cog.html",
        ),
    ),
    Source(
        "transformers-dinov3",
        ("https://huggingface.co/docs/transformers/main/en/model_doc/dinov3",),
    ),
    Source(
        "ultralytics",
        (
            "https://docs.ultralytics.com/models/yolo11/",
            "https://docs.ultralytics.com/reference/nn/tasks/",
        ),
    ),
)

_SYMBOL_PATTERNS = (
    re.compile(r"^#{1,4}\s+`?(?:class\s+)?([A-Za-z_][\w.]*(?:\.[A-Za-z_]\w*)+)", re.M),
    re.compile(r"^\s*(?:class|def)\s+([A-Za-z_]\w*)", re.M),
    re.compile(r"\*\*([A-Za-z_][\w.]+)\*\*\s*\(", re.M),
)


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()[:16]
    return RAW / f"{digest}.html"


def fetch(session: requests.Session, url: str, refresh: bool) -> str:
    cache = _cache_path(url)
    if cache.exists() and not refresh:
        return cache.read_text(encoding="utf-8")
    time.sleep(1.0)
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(resp.text, encoding="utf-8")
    return resp.text


def to_markdown(url: str, body: str, selectors: tuple[str, ...]) -> str:
    if url.endswith((".md", ".py")):
        if url.endswith(".py"):
            return f"```python\n{body}\n```\n"
        return body
    soup = BeautifulSoup(body, "html.parser")
    main: Tag | None = None
    for sel in selectors:
        found = soup.select_one(sel)
        if found is not None:
            main = found
            break
    fragment = str(main) if main is not None else str(soup.body or soup)
    md = html_to_markdown(fragment)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md[:MAX_CHARS_PER_PAGE]


def extract_symbols(markdown: str) -> list[str]:
    found: set[str] = set()
    for pat in _SYMBOL_PATTERNS:
        for m in pat.finditer(markdown):
            sym = m.group(1).strip("`")
            if 2 < len(sym) < 100:
                found.add(sym)
    return sorted(found)


def build(only: set[str] | None, refresh: bool) -> int:
    KB.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    index_rows: list[tuple[str, str, str]] = []
    failures: list[str] = []
    for src in SOURCES:
        if only and src.package not in only:
            continue
        sections: list[str] = [f"# {src.package} — local API reference\n"]
        for url in src.urls:
            try:
                body = fetch(session, url, refresh)
            except requests.RequestException as exc:
                failures.append(f"- `{src.package}`: {url} — {exc.__class__.__name__}: {exc}")
                print(f"[warn] {url}: {exc}", file=sys.stderr)
                continue
            md = to_markdown(url, body, src.main_selectors)
            anchor = re.sub(r"[^a-z0-9]+", "-", url.lower()).strip("-")[-60:]
            sections.append(f'\n\n<a id="{anchor}"></a>\n\n## Source: {url}\n\n{md}')
            for sym in extract_symbols(md):
                index_rows.append((sym, f"{src.package}.md#{anchor}", src.package))
            print(f"[ok] {src.package}: {url}")
        (KB / f"{src.package}.md").write_text("".join(sections), encoding="utf-8")

    lines = [
        "# Knowledge base index",
        "",
        "Generated by `scripts/fetch_docs.py`. Symbols map to the local Markdown section "
        "where they are documented.",
        "",
        "| Symbol | Package | Location |",
        "|---|---|---|",
    ]
    seen: set[tuple[str, str]] = set()
    for sym, loc, pkg in sorted(index_rows, key=lambda r: (r[2], r[0].lower())):
        if (sym, pkg) in seen:
            continue
        seen.add((sym, pkg))
        lines.append(f"| `{sym}` | {pkg} | [{loc}]({loc}) |")
    if failures:
        lines += ["", "## Fetch failures", "", *failures]
    (KB / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"indexed {len(seen)} symbols; {len(failures)} failures")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--refresh", action="store_true", help="ignore the HTML cache")
    parser.add_argument("--only", nargs="*", help="restrict to these packages")
    args = parser.parse_args(argv)
    only_raw: list[str] | None = args.only
    refresh: bool = args.refresh
    return build(set(only_raw) if only_raw else None, refresh)


if __name__ == "__main__":
    raise SystemExit(main())
