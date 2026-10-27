"""markdownify adapter."""

from __future__ import annotations

from markdownify import markdownify  # type: ignore[import-untyped]


def html_to_markdown(html: str) -> str:
    """Convert an HTML fragment to ATX-heading Markdown."""
    md: str = markdownify(html, heading_style="ATX", strip=["script", "style", "nav"])
    return md
