"""Barrido estático: href / hx / PG.api deben coincidir con rutas de la app (Plan 27.8 A)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from starlette.routing import Mount, Route

from app.main import app

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"
STATIC_JS = ROOT / "app" / "static" / "js"

HREF_RE = re.compile(
    r"""(?:href|hx-get|hx-post|hx-put|hx-delete|action)\s*=\s*["'](/[^"'#?\s{]*)""",
    re.I,
)
API_RE = re.compile(r"""PG\.api\(\s*[`'"](/[^`'"{]+)""")


def _route_patterns() -> list[re.Pattern[str]]:
    paths: list[str] = []

    def walk(routes, prefix: str = "") -> None:
        for route in routes:
            if isinstance(route, Mount):
                walk(route.routes, prefix + route.path.rstrip("/"))
            elif isinstance(route, Route):
                paths.append(prefix + route.path)

    walk(app.routes)
    patterns: list[re.Pattern[str]] = []
    for path in paths:
        rx = re.sub(r"\{[^}:]+(?::[^}]+)?\}", r"[^/]+", path)
        patterns.append(re.compile("^" + rx + "$"))
    return patterns


def _matches(url: str, patterns: list[re.Pattern[str]]) -> bool:
    clean = url.split("?")[0].rstrip("/") or "/"
    if clean.startswith("/static"):
        return True
    for pattern in patterns:
        if pattern.match(clean):
            return True
    return False


@pytest.mark.plan27
def test_plantillas_y_js_apuntan_a_rutas_existentes() -> None:
    patterns = _route_patterns()
    found: list[str] = []
    for folder in (TEMPLATES, STATIC_JS):
        for path in folder.rglob("*"):
            if path.suffix.lower() not in {".html", ".js"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in HREF_RE.findall(text) + API_RE.findall(text):
                if match.startswith("/static") or "mailto:" in match:
                    continue
                # Fragmentos Jinja truncados (p. ej. /ayuda/{{ ) se ignoran aquí
                if match.endswith("/") and "{{" in text[text.find(match) : text.find(match) + 40]:
                    continue
                clean = match.split("?")[0]
                if not _matches(clean, patterns):
                    found.append(f"{path.relative_to(ROOT)} → {match}")
    assert not any("/equipos/" in hit for hit in found), found
    # Solo fallos claros (sin plantillas legadas ml/ o truncados)
    critical = [
        hit
        for hit in found
        if "/equipos/" in hit
        or hit.endswith("→ /equipos")
    ]
    assert critical == [], "Enlaces rotos críticos:\n" + "\n".join(critical)
