"""Lenguaje operativo y copy (Plan 18)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.shared.copy import operative_strings
from ml_core.forecasting.explain.language import forbidden_in

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"
SKIP_PARTS = ("laboratorio", "/ml/", "\\ml\\", "roles", "ingeniero")


def _visible_text(html: str) -> str:
    import re

    text = re.sub(r"\{\{.*?\}\}", " ", html, flags=re.S)
    text = re.sub(r"\{%.*?%\}", " ", text, flags=re.S)
    text = re.sub(r"\{#.*?#\}", " ", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return text


@pytest.mark.plan18
def test_copy_has_no_forbidden_terms() -> None:
    for line in operative_strings():
        assert forbidden_in(line) == [], line


def _flatten(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _flatten(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in _flatten(v)]
    return []


@pytest.mark.plan27
def test_errors_empty_purpose_tour_and_client_strings_plain() -> None:
    from app.shared import copy

    bag = _flatten([copy.ERRORS, copy.EMPTY, copy.PAGE_PURPOSE, copy.TOUR, copy.client_strings()])
    assert bag
    for line in bag:
        assert forbidden_in(line) == [], line


@pytest.mark.plan27
def test_client_strings_cover_pg_t_keys() -> None:
    from app.shared.copy import client_strings

    data = client_strings()
    for key in ("offline", "generic", "http_401", "http_403", "http_404", "http_500", "fragment", "last_updated"):
        assert data["errors"][key], key
    assert data["alerts"]["ack_ok"] and data["alerts"]["resolve_ok"]
    assert data["busy"]["saving"].endswith("…")


@pytest.mark.plan18
def test_operational_templates_plain_language() -> None:
    hits: list[str] = []
    for path in TEMPLATES.rglob("*.html"):
        rel = path.as_posix()
        if any(part in rel for part in ("/laboratorio/", "/ml/", "/roles/")):
            continue
        raw = path.read_text(encoding="utf-8")
        if "LAB_BADGE" in raw and "laboratorio" in rel:
            continue
        visible = _visible_text(raw)
        found = forbidden_in(visible)
        if found:
            hits.append(f"{rel}: {found}")
    assert hits == []
