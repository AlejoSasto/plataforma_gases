"""Menú único para escritorio, móvil y migas (Plan 27.4)."""

from __future__ import annotations

from app.shared.icons import NAV_ICON

# any_perm vacío = todos. any_role vacío = no exige rol.
# Si hay permisos y roles, basta con cumplir uno de los dos grupos.
_ITEMS: tuple[dict, ...] = (
    {"key": "hoy", "href": "/", "group": "turno", "any_perm": (), "any_role": ()},
    {"key": "avisos", "href": "/avisos", "group": "turno", "any_perm": ("alerts.view",), "any_role": ()},
    {"key": "zonas", "href": "/zonas", "group": "turno", "any_perm": ("status.view", "predictions.view"), "any_role": ()},
    {"key": "preguntar", "href": "/preguntar", "group": "turno", "any_perm": ("status.view",), "any_role": ()},
    {"key": "tablero", "href": "/tablero", "group": "turno", "any_perm": ("status.view", "history.view", "predictions.view"), "any_role": ()},
    {"key": "historial", "href": "/historial", "group": "turno", "any_perm": ("history.view", "status.view", "predictions.view"), "any_role": ()},
    {"key": "informes", "href": "/informes", "group": "informes", "any_perm": ("reports.export",), "any_role": ()},
    {"key": "resumen", "href": "/resumen", "group": "informes", "any_perm": ("reports.export",), "any_role": ("gerencia", "admin")},
    {"key": "confiabilidad", "href": "/confiabilidad", "group": "informes", "any_perm": (), "any_role": ("gerencia", "analista", "admin")},
    {"key": "cargar", "href": "/datos/cargar", "group": "datos", "any_perm": ("data.upload", "sensors.manage"), "any_role": ()},
    {"key": "calidad", "href": "/datos/calidad", "group": "datos", "any_perm": ("data.quality.view", "sensors.manage"), "any_role": ()},
    {"key": "ajustes", "href": "/ajustes/limites", "group": "datos", "any_perm": ("thresholds.manage", "sensors.manage"), "any_role": ()},
    {"key": "laboratorio", "href": "/laboratorio", "group": "datos", "any_perm": ("models.train",), "any_role": ()},
    {"key": "equipo", "href": "/equipo", "group": "admin", "any_perm": ("users.manage",), "any_role": ()},
    {"key": "contactos", "href": "/contactos", "group": "admin", "any_perm": ("stakeholders.manage",), "any_role": ()},
    {"key": "pantallas", "href": "/pantallas", "group": "admin", "any_perm": ("kiosk.manage",), "any_role": ()},
    {"key": "bitacora", "href": "/bitacora", "group": "admin", "any_perm": ("audit.view",), "any_role": ()},
)

_GROUP_ORDER = ("turno", "informes", "datos", "admin")


def _allowed(item: dict, permissions: set[str], roles: set[str]) -> bool:
    perms = item["any_perm"]
    need_roles = item["any_role"]
    perm_ok = (not perms) or bool(permissions.intersection(perms))
    role_ok = (not need_roles) or bool(roles.intersection(need_roles))
    if perms and need_roles:
        return perm_ok or role_ok
    if need_roles and not perms:
        return role_ok
    return perm_ok


def nav_for(permissions: set[str] | list[str], roles: set[str] | list[str]) -> list[dict]:
    from app.shared.access import canonical_role

    perm_set = set(permissions)
    role_set = {canonical_role(role) for role in roles} | set(roles)
    grouped: dict[str, list[dict]] = {key: [] for key in _GROUP_ORDER}
    for item in _ITEMS:
        if not _allowed(item, perm_set, role_set):
            continue
        grouped[item["group"]].append(
            {
                "key": item["key"],
                "href": item["href"],
                "icon": NAV_ICON[item["key"]],
                "technical": item["key"] == "laboratorio",
            }
        )
    return [{"key": key, "items": grouped[key]} for key in _GROUP_ORDER if grouped[key]]
