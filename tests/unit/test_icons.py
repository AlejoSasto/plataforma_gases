"""Íconos de menú únicos y estados reservados (Plan 27.3)."""

from __future__ import annotations

import pytest

from app.shared.icons import ICONS, NAV_ICON, STATUS_ICONS


@pytest.mark.plan27
def test_nav_icons_unique() -> None:
    values = [ICONS[NAV_ICON[k]] for k in NAV_ICON if k not in {"volver", "preguntar", "menu", "salir", "cuenta", "ayuda"}]
    # Solo entradas de navegación principal
    keys = [
        "hoy",
        "avisos",
        "zonas",
        "historial",
        "informes",
        "resumen",
        "confiabilidad",
        "cargar",
        "calidad",
        "ajustes",
        "laboratorio",
        "equipo",
        "contactos",
        "pantallas",
        "bitacora",
    ]
    mapped = [ICONS[NAV_ICON[k]] for k in keys]
    assert len(mapped) == len(set(mapped)), mapped


@pytest.mark.plan27
def test_status_icons_reserved() -> None:
    for key in ("st_normal", "st_vigilar", "st_actuar", "st_evacuar", "st_sin_datos"):
        assert key in STATUS_ICONS
        assert key in ICONS
