"""F7 v2: Bootstrap 5.3 local con tema Vigía; sin CDN, sin jQuery, sin Chart.js."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCAN = [
    ROOT / "app" / "templates",
    ROOT / "app" / "static",
]
VENDOR = ROOT / "app" / "static" / "vendor"
NEEDLES = (
    "chart.js",
    "chart.umd",
    "family=Inter",
    "theme.css",
    "jquery",
    "https://cdn",
    "cdn.jsdelivr",
    "unpkg.com",
    "cdnjs",
    "fonts.googleapis",
)
BOOTSTRAP_REF = re.compile(r"""["'(]([^"'()]*bootstrap[^"'()]*\.(?:css|js|svg))""", re.I)


def _own_files():
    for folder in SCAN:
        for path in folder.rglob("*"):
            if not path.is_file() or VENDOR in path.parents:
                continue
            if path.suffix.lower() in {".html", ".css", ".js"}:
                yield path


@pytest.mark.plan18
def test_no_cdn_jquery_chartjs_inter_theme() -> None:
    hits: list[str] = []
    for path in _own_files():
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for needle in NEEDLES:
            if needle.lower() in text:
                hits.append(f"{path.relative_to(ROOT)} → {needle}")
    assert hits == []


@pytest.mark.plan18
def test_sin_hx_vals_js_eval() -> None:
    """B5: hx-vals='js:…' viola CSP (unsafe-eval)."""
    hits: list[str] = []
    templates = ROOT / "app" / "templates"
    for path in templates.rglob("*.html"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "hx-vals='js:" in text or 'hx-vals="js:' in text:
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []


@pytest.mark.plan18
def test_bootstrap_only_from_local_vendor() -> None:
    hits: list[str] = []
    for path in _own_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for ref in BOOTSTRAP_REF.findall(text):
            ok = ref.startswith(
                (
                    "/static/vendor/bootstrap/",
                    "/static/vendor/bootstrap-icons/",
                    "/static/css/vigia-bootstrap",
                )
            )
            if not ok:
                hits.append(f"{path.relative_to(ROOT)} → {ref}")
    assert hits == []
