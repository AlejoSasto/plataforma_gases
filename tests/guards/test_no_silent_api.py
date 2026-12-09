"""Ningún PG.api sin manejo visible de error (Plan 27.8 A)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JS_ROOT = ROOT / "app" / "static" / "js"

API_CALL = re.compile(r"await\s+PG\.api\s*\(")
EMPTY_CATCH = re.compile(r"\.catch\s*\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\)")


@pytest.mark.plan27
def test_no_silent_pg_api() -> None:
    bad: list[str] = []
    for path in JS_ROOT.rglob("*.js"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        # app.js define PG.api / PG.action: no se audita a sí mismo por llamadas internas de acción
        if path.name == "app.js":
            if EMPTY_CATCH.search(text) and "loadSessions" in text:
                bad.append(f"{path.relative_to(ROOT)} → catch vacío")
            continue
        for m in API_CALL.finditer(text):
            start = max(0, m.start() - 200)
            window = text[start : m.end() + 120]
            ok = (
                "PG.action(" in window
                or "try" in window
                or ".catch(" in text[m.end() : m.end() + 200]
                or "PG.handleError" in text[m.end() : m.end() + 200]
            )
            if not ok:
                line = text[: m.start()].count("\n") + 1
                bad.append(f"{path.relative_to(ROOT)}:{line}")
        if EMPTY_CATCH.search(text):
            bad.append(f"{path.relative_to(ROOT)} → .catch(() => {{}})")
    assert bad == [], "PG.api sin manejo visible:\n" + "\n".join(bad)
