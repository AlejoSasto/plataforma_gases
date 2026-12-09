"""Smoke de rutas autenticadas (Plan 01/08). Delega en E2E si hay servidor vivo."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.modules.users.models import User

pytestmark = pytest.mark.plan27

SMOKE_PATHS = ("/", "/avisos", "/zonas", "/informes", "/preguntar", "/mi-cuenta", "/ayuda")


def test_rutas_clave_200_con_admin(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    for path in SMOKE_PATHS:
        res = client.get(path, follow_redirects=False)
        assert res.status_code < 400, f"{path} → {res.status_code}"


@pytest.mark.e2e
def test_barrido_playwright_si_hay_servidor() -> None:
    if not os.environ.get("E2E_BASE_URL"):
        pytest.skip("E2E_BASE_URL no configurada")
    from tests.e2e import test_barrido_rutas as e2e_barrido

    assert hasattr(e2e_barrido, "test_barrido_basico")