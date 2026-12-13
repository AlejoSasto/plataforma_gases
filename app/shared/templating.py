"""Jinja2 con copy y filtros de la operación."""

from __future__ import annotations

from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.shared import copy
from app.shared.access import user_has_permission
from app.shared.formatting import nombre_equipo, nombre_zona
from app.shared.freshness import data_as_of_label
from app.shared.help_links import help_url
from app.shared.icons import ICONS

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


def _can(user, permission: str) -> bool:
    if user is None:
        return False
    return user_has_permission(user, permission)


def _primary_role(user) -> str:
    if user is None:
        return "operador"
    roles = list(getattr(user, "role_names", None) or [])
    if "admin" in roles:
        return "admin"
    return roles[0] if roles else "operador"


def make_templates() -> Jinja2Templates:
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    templates.env.globals["copy"] = copy
    templates.env.globals["C"] = copy
    templates.env.globals["ICONS"] = ICONS
    templates.env.globals["data_as_of_label"] = data_as_of_label
    from app.core.data_variant import REQUIRED_PERMISSION, current_variant

    templates.env.globals["data_variant"] = current_variant.get
    templates.env.globals["variant_permission"] = REQUIRED_PERMISSION
    from app.modules.assistant.providers import assistant_status

    templates.env.globals["assistant_on"] = lambda: True
    templates.env.globals["assistant_status"] = assistant_status
    templates.env.globals["help_url"] = help_url
    templates.env.globals["can"] = _can
    templates.env.globals["primary_role"] = _primary_role
    templates.env.filters["status_word"] = copy.status_word
    templates.env.filters["status_key"] = copy.status_key
    templates.env.filters["status_icon"] = copy.status_icon
    templates.env.filters["es_num"] = copy.number_es
    templates.env.filters["entero"] = lambda v: (
        f"{int(v):,}".replace(",", ".") if isinstance(v, (int, float)) else "—"
    )
    templates.env.filters["nombre_zona"] = nombre_zona
    templates.env.filters["nombre_equipo"] = nombre_equipo
    return templates
