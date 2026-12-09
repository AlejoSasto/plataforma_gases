"""Plan UX v3 07: asistente visible y ruta /preguntar."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.users.models import User
from app.shared import copy as vigia_copy


def test_nav_preguntar_en_base(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    home = client.get("/")
    assert home.status_code == 200
    assert vigia_copy.NAV["preguntar"] in home.text
    assert "data-ask-open" in home.text
    assert 'id="ask-panel"' in home.text
    assert "assistant.js" in home.text
    assert 'id="ask-mic"' in home.text


def test_preguntar_page_ok(client: TestClient, operador_user: tuple[User, str]) -> None:
    user, password = operador_user
    assert client.post("/auth/login", json={"email": user.email, "password": password}).status_code == 200
    res = client.get("/preguntar")
    assert res.status_code == 200
    assert vigia_copy.NAV["preguntar"] in res.text
    assert vigia_copy.ASK_DISCLAIMER in res.text
    assert 'id="ask-page-thread"' in res.text
    assert 'id="ask-page-mic"' in res.text


def test_asistente_estado_json(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    res = client.get("/api/asistente/estado")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] in {"listo", "sin_clave", "apagado", "sin_conexion"}