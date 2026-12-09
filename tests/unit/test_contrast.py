"""Contraste WCAG 2.1 de la paleta del Plan 27."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.shared.design_tokens import LIGHT, SALA, SALA_STATUS, STATUS, contrast_ratio

ROOT = Path(__file__).resolve().parents[2]
TOKENS_CSS = ROOT / "app" / "static" / "css" / "tokens.css"

# El regex del plan solo captura el sólido `--st-nombre: #HEX`, no -soft ni -ink.
_SOLID = re.compile(r"--st-([a-z]+):\s*(#[0-9A-Fa-f]{6})")
_CSS_KEY = {"sindatos": "sin_datos"}


@pytest.mark.plan18
def test_status_soft_text_aa() -> None:
    for name, colors in STATUS.items():
        ratio = contrast_ratio(colors["text"], colors["soft"])
        assert ratio >= 4.5, f"{name} texto/fondo suave = {ratio:.2f}"


@pytest.mark.plan18
def test_body_text_on_surfaces() -> None:
    assert contrast_ratio(LIGHT["text"], LIGHT["bg"]) >= 4.5
    assert contrast_ratio(LIGHT["text"], LIGHT["surface"]) >= 4.5
    assert contrast_ratio(LIGHT["text-2"], LIGHT["surface"]) >= 4.5
    assert contrast_ratio(SALA["text"], SALA["bg"]) >= 4.5
    assert contrast_ratio(SALA["text"], SALA["surface"]) >= 4.5
    assert contrast_ratio(SALA["accent"], SALA["bg"]) >= 4.5


@pytest.mark.plan27
def test_plan27_text_pairs() -> None:
    assert contrast_ratio(LIGHT["text"], LIGHT["bg"]) >= 7.0
    assert contrast_ratio(LIGHT["text-2"], LIGHT["bg"]) >= 7.0
    assert contrast_ratio(LIGHT["text-3"], LIGHT["bg"]) >= 4.5
    assert contrast_ratio(LIGHT["text-3"], LIGHT["surface-2"]) >= 4.5
    assert contrast_ratio(LIGHT["border-field"], LIGHT["surface"]) >= 3.0
    assert contrast_ratio(LIGHT["border-field"], LIGHT["bg"]) >= 3.0
    assert contrast_ratio(LIGHT["accent"], LIGHT["surface"]) >= 4.5
    assert contrast_ratio("#FFFFFF", LIGHT["accent"]) >= 4.5
    assert contrast_ratio(SALA["text-3"], SALA["surface"]) >= 4.5


@pytest.mark.plan27
def test_plan27_status_ink_and_solids() -> None:
    for name, colors in STATUS.items():
        ink = contrast_ratio(colors["text"], colors["soft"])
        assert ink >= 4.5, f"claro {name} tinta/suave = {ink:.2f}"
        solid = contrast_ratio(colors["solid"], LIGHT["bg"])
        assert solid >= 3.0, f"claro {name} sólido/fondo = {solid:.2f}"
    for name, colors in SALA_STATUS.items():
        ink = contrast_ratio(colors["text"], colors["soft"])
        assert ink >= 4.5, f"sala {name} tinta/suave = {ink:.2f}"
        solid = contrast_ratio(colors["solid"], SALA["surface"])
        assert solid >= 3.0, f"sala {name} sólido/superficie = {solid:.2f}"


@pytest.mark.plan27
def test_tokens_css_matches_python() -> None:
    css = TOKENS_CSS.read_text(encoding="utf-8")
    root = css.split("[data-theme", 1)[0]
    found = {_CSS_KEY.get(name, name): hx.upper() for name, hx in _SOLID.findall(root)}
    expected = {name: colors["solid"].upper() for name, colors in STATUS.items()}
    assert found == expected

    sala_block = css.split('[data-theme="sala"]', 1)[1].split("[data-theme", 1)[0]
    sala_found = {_CSS_KEY.get(name, name): hx.upper() for name, hx in _SOLID.findall(sala_block)}
    sala_expected = {name: colors["solid"].upper() for name, colors in SALA_STATUS.items()}
    assert sala_found == sala_expected
