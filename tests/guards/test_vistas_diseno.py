"""Plan UX v3 04: cabeceras consistentes y sin estilos en línea."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"

pytestmark = pytest.mark.plan27

SKIP_PARTS = ("components/", "partials/", "assistant/panel.html", "errors/_page.html")
SKIP_FILES = {
    "base.html",
    "sala.html",
    "home.html",
    "dashboard/hoy.html",
    "dashboard/_hoy_inner.html",
    "dashboard/_hoy_zone_detail.html",
    "_componentes.html",
    "ml/models.html",
    "ml/compare.html",
    "ml/train.html",
    "ml/model_detail.html",
    "stakeholders/interesado_alertas.html",
}

HEADER_MARKERS = (
    "page_header(",
    "status_banner(",
    "status_line",
    'class="login"',
    'class="hoy-head"',
    "empty_state(",
)

def _page_templates() -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = []
    for path in sorted(TEMPLATES.rglob("*.html")):
        rel = path.relative_to(TEMPLATES).as_posix()
        if rel.startswith("_") or rel in SKIP_FILES:
            continue
        if any(part in rel for part in SKIP_PARTS):
            continue
        if rel.startswith("errors/"):
            continue
        if rel.startswith("auth/"):
            continue
        out.append((rel, path))
    return out


def test_page_templates_use_shared_header_or_layout() -> None:
    missing: list[str] = []
    for rel, path in _page_templates():
        text = path.read_text(encoding="utf-8")
        if not text.strip().startswith("{% extends"):
            continue
        if any(marker in text for marker in HEADER_MARKERS):
            continue
        missing.append(rel)
    assert missing == [], "Falta page_header o layout acordado: " + ", ".join(missing)


def test_templates_no_inline_style_except_documented() -> None:
    hits: list[str] = []
    for rel, path in _page_templates():
        text = path.read_text(encoding="utf-8")
        if re.search(r'\sstyle\s*=\s*"', text):
            hits.append(rel)
    for rel in ("auth/login.html", "auth/recuperar.html", "auth/invitar.html"):
        text = (TEMPLATES / rel).read_text(encoding="utf-8")
        if re.search(r'\sstyle\s*=\s*"', text):
            hits.append(rel)
    assert hits == [], "style= en plantillas: " + ", ".join(hits)