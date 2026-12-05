"""Shared SVG palettes, escaping utilities, and XML validation helpers."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    card_bg: str
    panel_bg: str
    panel_bg_alt: str
    border: str
    header_bg: str
    text: str
    text_muted: str
    text_dim: str
    accent: str
    accent_soft: str
    green: str
    green_soft: str
    amber: str
    purple: str
    pink: str
    bar_track: str


DARK_THEME = Theme(
    name="dark",
    bg="#0d1117",
    card_bg="#0d1117",
    panel_bg="#161b22",
    panel_bg_alt="#1c2330",
    border="#30363d",
    header_bg="#161b22",
    text="#e6edf3",
    text_muted="#8b949e",
    text_dim="#6e7681",
    accent="#58a6ff",
    accent_soft="#1f3a5f",
    green="#3fb950",
    green_soft="#153823",
    amber="#d29922",
    purple="#a371f7",
    pink="#f778ba",
    bar_track="#21262d",
)

LIGHT_THEME = Theme(
    name="light",
    bg="#ffffff",
    card_bg="#ffffff",
    panel_bg="#f6f8fa",
    panel_bg_alt="#eef2f6",
    border="#d0d7de",
    header_bg="#f6f8fa",
    text="#1f2328",
    text_muted="#59636e",
    text_dim="#8c959f",
    accent="#0969da",
    accent_soft="#ddf4ff",
    green="#1a7f37",
    green_soft="#dafbe1",
    amber="#9a6700",
    purple="#8250df",
    pink="#bf3989",
    bar_track="#eaeef2",
)

THEMES = (DARK_THEME, LIGHT_THEME)

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "Dart": "#00b4ab",
    "JavaScript": "#f1e05a",
    "CSS": "#563d7c",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "PLpgSQL": "#336790",
    "Kotlin": "#a97bff",
    "HTML": "#e34c26",
    "Python": "#3572a5",
    "Jupyter Notebook": "#da5b0b",
}


def sanitize_text(value: str, max_len: int = 120) -> str:
    """Strip control characters, collapse whitespace, and truncate safely."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", str(value))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def xml_escape(value: str) -> str:
    """Escape XML special characters for safe embedding inside SVG text nodes."""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def validate_svg(svg_content: str) -> None:
    """Ensure generated SVG is well-formed XML."""
    ET.fromstring(svg_content.encode("utf-8"))
