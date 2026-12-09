"""Prohíbe success/warning/danger/info de Bootstrap en UI (confundibles con estados de gas)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCAN = [ROOT / "app" / "templates", ROOT / "app" / "static" / "js"]
NEEDLE = re.compile(
    r"\b(?:btn|bg|text|alert|border|text-bg)-(?:success|warning|danger|info)\b"
)


@pytest.mark.plan27
def test_no_bootstrap_semantic_colors() -> None:
    hits: list[str] = []
    for folder in SCAN:
        for path in folder.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".html", ".js"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for m in NEEDLE.finditer(text):
                hits.append(f"{path.relative_to(ROOT)} → {m.group(0)}")
    assert hits == []
