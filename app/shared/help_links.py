"""Mapa pantalla → página del manual. Única fuente de slugs de ayuda."""

from __future__ import annotations

HELP_SLUG: dict[str, str] = {
    "hoy": "hoy",
    "avisos": "avisos",
    "zonas": "equipos-historial",
    "historial": "equipos-historial",
    "informes": "informes",
    "resumen": "informes",
    "confiabilidad": "confiabilidad",
    "cargar": "cargar-datos",
    "calidad": "cargar-datos",
    "ajustes": "limites",
    "limites": "limites",
    "laboratorio": "laboratorio",
    "equipo": "equipo-y-roles",
    "contactos": "equipo-y-roles",
    "pantallas": "equipo-y-roles",
    "turno": "revisar-un-turno",
    "preguntar": "preguntar",
    "tablero": "equipos-historial",
    "cuenta": "ingresar",
    "bitacora": "equipo-y-roles",
}


def help_url(screen: str, role: str | None = None) -> str | None:
    """URL de ayuda si existe y el rol puede verla; si no, None."""
    from app.modules.assistant.manual_index import get_index

    slug = HELP_SLUG.get(screen)
    if not slug:
        return None
    role = role or "admin"
    for section in get_index().sections:
        if section.slug == slug and (role == "admin" or role in section.roles):
            return f"/ayuda/{slug}"
    return None
