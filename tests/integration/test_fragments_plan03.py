"""Fragmentos de modales Plan UX 03."""

from __future__ import annotations

from fastapi.testclient import TestClient

import pytest
from app.modules.users.models import User

pytestmark = pytest.mark.plan27


def test_fragment_metricas_and_gases(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    metric = client.get("/fragmentos/metricas/recall")
    assert metric.status_code == 200
    assert "recall" in metric.text.casefold() or "Avisó" in metric.text
    gas = client.get("/fragmentos/gases/CH4")
    assert gas.status_code == 200
    assert "Metano" in gas.text
    nivel = client.get("/fragmentos/niveles/vigilar")
    assert nivel.status_code == 200
    assert "Vigilar" in nivel.text


def test_fragment_sin_datos(client: TestClient, admin_user: tuple[User, str]) -> None:
    _, password = admin_user
    assert client.post("/auth/login", json={"email": admin_user[0].email, "password": password}).status_code == 200
    res = client.get("/fragmentos/sin-datos")
    assert res.status_code == 200
    assert "gateway" in res.text.casefold() or "conexión" in res.text.casefold()