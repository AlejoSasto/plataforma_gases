"""Plan 27.6 B: los textos visibles salen de copy.py, no de las plantillas.

Quita etiquetas, expresiones Jinja y atributos que no se leen; falla si queda una
palabra de 3 o más letras. Excluye laboratorio/ y _componentes.html.
PENDING_PLAN_07 lista las pantallas que el plan 07 rehace; la lista solo puede bajar.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "app" / "templates"
EXCLUDED_PARTS = ("laboratorio/", "ml/", "illustrations/")
EXCLUDED_FILES = {"_componentes.html"}
READABLE_ATTRS = ("aria-label", "placeholder", "title", "alt")

PENDING_PLAN_07: set[str] = {
    "ajustes/limites.html",
    "alerts/list.html",
    "audit/list.html",
    "auth/invitar.html",
    "auth/recuperar.html",
    "dashboard/confiabilidad.html",
    "dashboard/ejecutivo.html",
    "dashboard/ingeniero.html",
    "datos/calidad.html",
    "historial.html",
    "home.html",
    "ingestion/panel.html",
    "kiosk/list.html",
    "operacion/turno.html",
    "profile/index.html",
    "reports/index.html",
    "roles/list.html",
    "sala.html",
    "sites/detail.html",
    "sites/list.html",
    "sites/sensor_detail.html",
    "stakeholders/interesado_alertas.html",
    "stakeholders/list.html",
    "users/list.html",
}

pytestmark = pytest.mark.plan27


def visible_words(html: str) -> list[str]:
    text = re.sub(r"\{#.*?#\}", " ", html, flags=re.S)
    text = re.sub(r"\{\{.*?\}\}", " ", text, flags=re.S)
    text = re.sub(r"\{%.*?%\}", " ", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<(script|style|template)\b[\s\S]*?</\1>", " ", text, flags=re.I)
    attrs: list[str] = []
    for tag in re.findall(r"<[^>]+>", text):
        for name, value in re.findall(r'([\w:-]+)\s*=\s*"([^"]*)"', tag):
            if name.lower() in READABLE_ATTRS:
                attrs.append(value)
    text = re.sub(r"<[^>]+>", " ", text)
    text = " ".join([text, *attrs])
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{3,}", text)


def _templates():
    for path in sorted(TEMPLATES.rglob("*.html")):
        rel = path.relative_to(TEMPLATES).as_posix()
        if rel in EXCLUDED_FILES or any(part in rel for part in EXCLUDED_PARTS):
            continue
        yield rel, path


def test_templates_have_no_literal_text() -> None:
    hits = []
    for rel, path in _templates():
        if rel in PENDING_PLAN_07:
            continue
        words = visible_words(path.read_text(encoding="utf-8"))
        if words:
            hits.append(f"{rel}: {' '.join(words[:8])}")
    assert hits == []


def test_pending_list_only_shrinks() -> None:
    clean = []
    for rel, path in _templates():
        if rel in PENDING_PLAN_07 and not visible_words(path.read_text(encoding="utf-8")):
            clean.append(rel)
    assert clean == [], "Quita de PENDING_PLAN_07 las plantillas que ya no tienen textos en duro"
