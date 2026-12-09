"""B2/B3: slugs de ayuda existen y page_header no inventa rutas."""

from __future__ import annotations

import re
from pathlib import Path

from app.modules.assistant.manual_index import get_index
from app.shared.help_links import HELP_SLUG


def test_todos_los_slugs_existen():
    reales = {s.slug for s in get_index().sections}
    faltan = {k: v for k, v in HELP_SLUG.items() if v not in reales}
    assert not faltan, f"Slugs de ayuda sin página: {faltan}"


def test_page_header_no_usa_slug_literal():
    malos = []
    for p in Path("app/templates").rglob("*.html"):
        text = p.read_text(encoding="utf-8")
        for m in re.finditer(r'page_header\([^)]*help_slug\s*=\s*"([^"]+)"', text):
            if m.group(1) not in HELP_SLUG:
                malos.append((str(p), m.group(1)))
    assert not malos, malos
