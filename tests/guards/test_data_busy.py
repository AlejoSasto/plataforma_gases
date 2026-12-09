"""Plan UX 03: botones que llaman al servidor deben declarar data-busy."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"

pytestmark = pytest.mark.plan27


def _template_paths():
    return [p for p in TEMPLATES.rglob("*.html") if p.is_file()]


def test_buttons_with_server_actions_have_data_busy() -> None:
    """Escaneo suave: informa botones hx-* o data-download sin data-busy."""
    button_re = re.compile(r"<button\b[^>]*>", re.IGNORECASE | re.DOTALL)
    needs_busy = re.compile(r"\b(hx-post|hx-put|hx-delete|data-download|data-action)\b", re.IGNORECASE)
    has_busy = re.compile(r"\bdata-busy\b", re.IGNORECASE)
    missing: list[str] = []
    for path in _template_paths():
        text = path.read_text(encoding="utf-8")
        for match in button_re.finditer(text):
            tag = match.group(0)
            if not needs_busy.search(tag):
                continue
            if has_busy.search(tag):
                continue
            missing.append(f"{path.relative_to(ROOT)}: {tag[:100]}")
    assert not missing, "Botones sin data-busy:\n" + "\n".join(missing[:30])