"""Scrape, convert and index API documentation for RayLabel's core dependencies.

Output:
    docs/knowledge_base/<package>.md   - Markdown of the scraped reference pages + local introspection
    docs/knowledge_base/INDEX.md       - symbol -> file/section catalogue
    docs/knowledge_base/raw/           - cached HTML (gitignored)

The scraper is polite (1 request/second per run, cached responses, custom User-Agent) and
never fails the whole run because one site is unreachable: failures are recorded in the
index instead. Even when offline or behind restricted sandboxes, local package introspection
provides comprehensive installed API signatures and documentation.

Usage:
    pixi run index-docs [--refresh] [--only open3d sahi ...]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import importlib.util
import inspect
import re
import site
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup, Tag

# Strip roaming user-site packages to prevent conflicts with conda-forge/pixi environment
_user_site = site.getusersitepackages()
if _user_site:
    sys.path = [p for p in sys.path if not p.lower().startswith(_user_site.lower())]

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
            "https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/_widgets/_canvas.py",
            "https://raw.githubusercontent.com/wkentaro/labelme/main/labelme/_label_file.py",
            "https://raw.githubusercontent.com/wkentaro/labelme/v5.5.0/labelme/widgets/canvas.py",
            "https://raw.githubusercontent.com/wkentaro/labelme/v5.5.0/labelme/label_file.py",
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
        (
            "https://huggingface.co/docs/transformers/main/en/model_doc/dinov2",
            "https://raw.githubusercontent.com/huggingface/transformers/main/docs/source/en/model_doc/dinov3.md",
        ),
    ),
    Source(
        "ultralytics",
        (
            "https://docs.ultralytics.com/models/yolo11/",
            "https://docs.ultralytics.com/reference/nn/tasks/",
        ),
    ),
    Source(
        "shapely",
        ("https://shapely.readthedocs.io/en/stable/manual.html",),
    ),
    Source(
        "pyproj",
        (
            "https://pyproj4.github.io/pyproj/stable/api/crs/crs.html",
            "https://pyproj4.github.io/pyproj/stable/api/transformer.html",
        ),
    ),
)

PACKAGE_INTROSPECTIONS: dict[str, list[str]] = {
    "open3d": [
        "open3d",
        "open3d.t.geometry.RaycastingScene",
        "open3d.t.geometry.TriangleMesh",
        "open3d.core.Tensor",
        "open3d.core.Dtype",
        "open3d.core.Device",
        "open3d.io.read_triangle_mesh",
        "open3d.io.write_triangle_mesh",
    ],
    "pycolmap": [
        "pycolmap",
        "pycolmap.Reconstruction",
        "pycolmap.Camera",
        "pycolmap.Image",
        "pycolmap.Rigid3d",
        "pycolmap.CameraModelId",
    ],
    "sahi": [
        "sahi",
        "sahi.slicing",
        "sahi.slicing.get_slice_bboxes",
        "sahi.slicing.slice_image",
    ],
    "lightly": [
        "lightly",
        "lightly.loss.DINOLoss",
        "lightly.loss.NTXentLoss",
        "lightly.models.modules.DINOProjectionHead",
        "lightly.models.modules.SimCLRProjectionHead",
    ],
    "labelme": [
        "labelme",
        "labelme.widgets.canvas.Canvas",
        "labelme.label_file.LabelFile",
        "labelme.shape.Shape",
        "labelme.app.MainWindow",
    ],
    "gdal": [
        "osgeo.gdal",
        "osgeo.gdal.Grid",
        "osgeo.gdal.Translate",
        "osgeo.gdal.Warp",
        "osgeo.gdal.GetDriverByName",
        "osgeo.gdal.Open",
        "osgeo.osr.SpatialReference",
    ],
    "transformers-dinov3": [
        "transformers",
        "transformers.AutoImageProcessor",
        "transformers.AutoModel",
        "transformers.Dinov2Model",
        "transformers.Dinov2Config",
    ],
    "ultralytics": [
        "ultralytics",
        "ultralytics.YOLO",
    ],
    "shapely": [
        "shapely",
        "shapely.geometry.Polygon",
        "shapely.geometry.MultiPolygon",
        "shapely.geometry.box",
        "shapely.make_valid",
        "shapely.union_all",
        "shapely.clip_by_rect",
    ],
    "pyproj": [
        "pyproj",
        "pyproj.CRS",
        "pyproj.Transformer",
        "pyproj.Transformer.from_crs",
    ],
}

SYMBOL_ALIASES: dict[str, list[str]] = {
    "labelme.widgets.canvas.Canvas": [
        "labelme._widgets._canvas.Canvas",
        "labelme.widgets.canvas.Canvas",
    ],
    "labelme.label_file.LabelFile": [
        "labelme._label_file.LabelFile",
        "labelme._label_file.Annotation",
        "labelme.label_file.LabelFile",
    ],
    "labelme.shape.Shape": [
        "labelme._shape._model.Shape",
        "labelme.shape.Shape",
    ],
    "labelme.app.MainWindow": [
        "labelme._app.MainWindow",
        "labelme.app.MainWindow",
    ],
}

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


def _resolve_symbol(name: str) -> Any | None:
    candidates = SYMBOL_ALIASES.get(name, [name])
    for cand in candidates:
        parts = cand.split(".")
        for i in range(len(parts), 0, -1):
            mod_name = ".".join(parts[:i])
            try:
                mod = importlib.import_module(mod_name)
                obj = mod
                for p in parts[i:]:
                    obj = getattr(obj, p)
                return obj
            except (ImportError, AttributeError, OSError):
                continue
    return None


def _get_signature_str(obj: Any) -> str:
    try:
        sig = inspect.signature(obj)
        return str(sig)
    except Exception:
        doc = getattr(obj, "__doc__", "") or ""
        first = doc.strip().splitlines()[0] if doc.strip() else ""
        if "(" in first and ")" in first:
            return first
        init = getattr(obj, "__init__", None)
        if init is not None:
            init_doc = getattr(init, "__doc__", "") or ""
            init_first = init_doc.strip().splitlines()[0] if init_doc.strip() else ""
            if "(" in init_first and ")" in init_first:
                return init_first
        return ""


def _ast_introspect_symbol(pkg_dir: Path, qualname: str) -> tuple[str, list[str]]:
    target_name = qualname.split(".")[-1]
    for py_file in pkg_dir.rglob("*.py"):
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == target_name:
                doc = ast.get_docstring(node) or ""
                methods: list[str] = []
                for item in node.body:
                    if isinstance(
                        item, (ast.FunctionDef, ast.AsyncFunctionDef)
                    ) and not item.name.startswith("_"):
                        args = [a.arg for a in item.args.args]
                        methods.append(f"{item.name}({', '.join(args)})")
                return doc, methods
            elif (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == target_name
            ):
                doc = ast.get_docstring(node) or ""
                args = [a.arg for a in node.args.args]
                return doc, [f"{node.name}({', '.join(args)})"]
    return "", []


def introspect_package(pkg_name: str) -> tuple[str, list[tuple[str, str, str]]]:
    """Introspect locally installed package attributes, classes, and method signatures."""
    symbols = PACKAGE_INTROSPECTIONS.get(pkg_name, [])
    if not symbols:
        return "", []

    root_mod_name = {
        "transformers-dinov3": "transformers",
        "gdal": "osgeo.gdal",
    }.get(pkg_name, pkg_name)

    spec = None
    try:
        spec = importlib.util.find_spec(root_mod_name)
    except Exception:
        spec = None

    pkg_dir: Path | None = None
    if spec is not None and spec.origin:
        origin_path = Path(spec.origin)
        pkg_dir = origin_path.parent if origin_path.name == "__init__.py" else origin_path

    mod_obj = None
    try:
        mod_obj = importlib.import_module(root_mod_name)
    except Exception:
        mod_obj = None

    ver = getattr(mod_obj, "__version__", None)
    lines: list[str] = [
        '\n\n<a id="installed-api-introspected"></a>\n',
        "## Installed Package API & Signatures (Introspected)\n",
    ]
    if ver:
        lines.append(f"**Installed Version:** `{ver}`  ")
    if pkg_dir:
        lines.append(f"**Local Package Path:** `{pkg_dir}`\n")
    else:
        lines.append(
            f"**Note:** Package `{pkg_name}` is an optional dependency or feature not loaded in this environment.\n"
        )

    index_rows: list[tuple[str, str, str]] = []

    for sym in symbols:
        anchor = "introspect-" + re.sub(r"[^a-z0-9]+", "-", sym.lower()).strip("-")
        index_rows.append((sym, f"{pkg_name}.md#{anchor}", pkg_name))
        lines.append(f'<a id="{anchor}"></a>')
        lines.append(f"### `{sym}`\n")

        obj = _resolve_symbol(sym)
        if obj is not None:
            sig = _get_signature_str(obj)
            if sig:
                lines.append(f"```python\n{sym}{sig if sig.startswith('(') else ': ' + sig}\n```\n")
            doc = getattr(obj, "__doc__", "") or ""
            clean_lines = [
                line
                for line in doc.splitlines()[:8]
                if not ("(" in line and ")" in line and "->" in line)
            ]
            clean_doc = "\n".join(clean_lines).strip()
            if clean_doc:
                lines.append(f"{clean_doc}\n")

            if isinstance(obj, type):
                public_members: list[str] = []
                for attr_name in sorted(dir(obj)):
                    if attr_name.startswith("_"):
                        continue
                    try:
                        attr_val = getattr(obj, attr_name)
                    except Exception:
                        continue
                    m_doc = getattr(attr_val, "__doc__", "") or ""
                    m_sig = ""
                    try:
                        m_sig = str(inspect.signature(attr_val))
                    except Exception:
                        m_first = m_doc.strip().splitlines()[0] if m_doc.strip() else ""
                        if "(" in m_first and ")" in m_first:
                            m_sig = m_first
                    if m_sig:
                        public_members.append(
                            f"- `{attr_name}{m_sig if m_sig.startswith('(') else ''}`"
                        )
                    else:
                        public_members.append(f"- `{attr_name}`")
                    index_rows.append((f"{sym}.{attr_name}", f"{pkg_name}.md#{anchor}", pkg_name))

                if public_members:
                    lines.append("**Key Attributes & Methods:**\n")
                    lines.append("\n".join(public_members[:20]))
                    lines.append("\n")
        elif pkg_dir and pkg_dir.exists():
            # AST fallback
            doc, methods = _ast_introspect_symbol(pkg_dir, sym)
            if doc:
                lines.append(f"{doc}\n")
            if methods:
                lines.append("**Declared Methods (AST Introspected):**\n")
                for m in methods[:20]:
                    lines.append(f"- `{m}`")
                    m_name = m.split("(")[0]
                    index_rows.append((f"{sym}.{m_name}", f"{pkg_name}.md#{anchor}", pkg_name))
                lines.append("\n")
            else:
                lines.append("*(Installed symbol present in source)*\n")
        else:
            lines.append("*(Symbol not currently imported or optional dependency)*\n")

    return "\n".join(lines), index_rows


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

        intro_md, intro_rows = introspect_package(src.package)
        if intro_md:
            sections.append(intro_md)
            index_rows.extend(intro_rows)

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
