"""Plan 27.4 y 27.6: una sola jerarquía de botones, diálogos de Bootstrap y sin confirm/alert."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"
JS = ROOT / "app" / "static" / "js"
CSS = ROOT / "app" / "static" / "css"

pytestmark = pytest.mark.plan27


def _files(folder: Path, suffix: str):
    return [p for p in folder.rglob(f"*{suffix}") if p.is_file()]


def test_no_legacy_button_classes() -> None:
    pattern = re.compile(r"btn--|btn-ghost|btn-danger|icon-btn")
    hits = []
    for path in _files(TEMPLATES, ".html") + _files(JS, ".js"):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if pattern.search(line):
                hits.append(f"{path.relative_to(ROOT)}:{n}")
    assert hits == []


def test_no_custom_dialogs_or_browser_prompts() -> None:
    hits = []
    for path in _files(TEMPLATES, ".html"):
        if "<dialog" in path.read_text(encoding="utf-8"):
            hits.append(str(path.relative_to(ROOT)))
    for path in _files(JS, ".js"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"\b(window\.)?(confirm|alert|prompt)\(", text) or "showModal" in text:
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []


def test_icon_only_buttons_have_label() -> None:
    hits = []
    tag = re.compile(r"<(a|button)\b[^>]*\bbtn-icon\b[^>]*>", re.S)
    for path in _files(TEMPLATES, ".html"):
        for match in tag.finditer(path.read_text(encoding="utf-8")):
            if "aria-label" not in match.group(0):
                hits.append(f"{path.relative_to(ROOT)}: {match.group(0)[:80]}")
    assert hits == []


def test_motion_respects_reduced_motion_and_alerts() -> None:
    motion = (CSS / "motion.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion: reduce" in motion
    assert '[data-motion="reduce"]' in motion
    assert '[data-alert="on"]' in motion
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", motion)


def test_components_css_uses_tokens_only() -> None:
    css = (CSS / "components.css").read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css)
    assert not re.search(r"rgba?\(", css)


def test_mine3d_loads_three_on_demand() -> None:
    source = (JS / "mine3d.js").read_text(encoding="utf-8")
    assert "import(THREE_URL)" in source
    assert not re.search(r"^\s*import\s.+from\s", source, re.M)
    assert "/static/vendor/three/0.187.0/three.module.min.js" in source
