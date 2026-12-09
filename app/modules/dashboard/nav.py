"""Helpers de navegación y contexto de plantillas."""

from __future__ import annotations

from app.modules.users.models import User


def template_context(user: User, *, title: str = "", active_nav: str = "") -> dict:
    from app.shared.freshness import data_freshness, open_alert_badge
    from app.shared.navigation import nav_for
    from app.shared.access import canonical_role

    permissions = set(user.permission_codes)
    roles = {canonical_role(role) for role in user.role_names} | set(user.role_names)
    fresh = data_freshness()
    return {
        "current_user": user,
        "permissions": permissions,
        "roles": roles,
        "title": title,
        "active_nav": active_nav,
        "nav_groups": nav_for(permissions, roles),
        "freshness": fresh,
        "alert_badge": open_alert_badge(),
    }


def home_path_for_user(user: User) -> str:
    from app.shared.access import canonical_role

    roles = {canonical_role(r) for r in user.role_names}
    if "gerencia" in roles and "admin" not in roles:
        return "/resumen"
    if "analista" in roles and "admin" not in roles and "operador" not in roles:
        return "/?view=ingeniero"
    if "auditor" in roles and "admin" not in roles and "operador" not in roles:
        return "/bitacora"
    return "/"
