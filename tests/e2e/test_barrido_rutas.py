"""Barrido de rutas por rol (Plan 01 v3). Se omite si la app no está en vivo."""

from __future__ import annotations

import os
import re

import pytest

pytest.importorskip("playwright")

BASE = os.environ.get("E2E_BASE_URL", "").rstrip("/")
PASSWORD = os.environ.get("E2E_PASSWORD", "VigiaE2E!2026")

RUTAS_FIJAS = [
    "/",
    "/avisos",
    "/avisos?status=abierta&site_id=&origin=",
    "/historial?site_id=&hours=24",
    "/informes",
    "/mi-cuenta",
    "/zonas",
]

ROLES = [
    ("admin@vigia.e2e", "admin"),
    ("operador@vigia.e2e", "operador"),
    ("gerencia@vigia.e2e", "gerencia"),
]


def app_is_live() -> bool:
    if not BASE:
        return False
    try:
        import urllib.request

        with urllib.request.urlopen(BASE + "/ingresar", timeout=2) as r:
            return r.status < 500
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not app_is_live(), reason="App no en vivo (E2E_BASE_URL)")


@pytest.mark.e2e
@pytest.mark.parametrize("email,_role", ROLES)
def test_barrido_basico(page, email, _role):
    page.goto(f"{BASE}/ingresar")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.click('button[type="submit"]')
    page.wait_for_timeout(800)
    bad = re.compile(r"Traceback|\{\{|\{%|\[object Object\]|>nan<|undefined", re.I)
    for path in RUTAS_FIJAS:
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{BASE}{path}", wait_until="domcontentloaded")
        page.wait_for_timeout(800)
        assert page.url.startswith(BASE)
        html = page.content()
        assert not bad.search(html), f"HTML sospechoso en {path}: {bad.search(html)}"
        assert not errors, f"pageerror en {path}: {errors}"
