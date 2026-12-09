"""Guardias del sistema visual v3 (radio ≤ 4 px, tokens definidos)."""

from __future__ import annotations

import re
from pathlib import Path

CSS = list(Path("app/static/css").glob("*.css"))
TPL = list(Path("app/templates").rglob("*.html"))


def test_radio_maximo_4px():
    malos = []
    for p in CSS:
        text = p.read_text(encoding="utf-8")
        for m in re.finditer(r"border-radius\s*:\s*([^;]+);", text):
            val = m.group(1).strip()
            if "50%" in val or "var(--r-round)" in val:
                continue
            for num, unit in re.findall(r"(\d+(?:\.\d+)?)(px|rem|em)", val):
                px = float(num) * (16 if unit != "px" else 1)
                if px > 4:
                    malos.append((p.name, m.group(0)))
    assert not malos, malos


def test_tokens_bosque_definidos():
    tokens = Path("app/static/css/tokens.css").read_text(encoding="utf-8")
    for name in ("--c-bosque", "--font-title", "--r-panel", "--accent-press"):
        assert f"{name}:" in tokens or f"{name} :" in tokens, name


def test_lora_woff2_presente():
    root = Path("app/static/fonts/lora")
    assert (root / "lora-latin-600-normal.woff2").exists()
    assert (root / "OFL-Lora.txt").exists()


def test_curvas_nivel_presente():
    assert Path("app/static/img/curvas-nivel.svg").exists()


def test_sin_hx_vals_js():
    malos = []
    for p in TPL:
        text = p.read_text(encoding="utf-8")
        if "hx-vals='js:" in text or 'hx-vals="js:' in text:
            malos.append(p.name)
    assert not malos
