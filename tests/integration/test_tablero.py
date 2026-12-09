"""Tablero: KPIs relativos a la última lectura."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.users.models import User


def test_tablero_kpis_sin_params(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    res = client.get("/dashboard/api/tablero/kpis")
    assert res.status_code == 200
    data = res.json()
    assert "lecturas" in data
    assert "hasta" in data or data.get("empty") is True


def test_tablero_site_id_vacio_ok(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    res = client.get("/tablero?site_id=&hours=24")
    assert res.status_code == 200


def test_historial_es_ruta_propia(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    res = client.get("/historial", follow_redirects=False)
    assert res.status_code == 200
    assert not (res.headers.get("location") or "")
    body = res.text
    assert 'href="/historial"' in body
    assert 'data-page="historial"' in body
    assert 'href="/tablero"' in body
    # Solo Historial lleva aria-current, no Tablero
    assert 'href="/historial"' in body
    historial_active = 'href="/historial"' in body and body.split('href="/historial"')[1].startswith(
        ' title='
    )
    assert historial_active or 'aria-current="page"' in body
    # El enlace a tablero no debe estar marcado como página actual
    tablero_chunk = body.split('href="/tablero"', 1)[1].split("</a>", 1)[0]
    assert 'aria-current="page"' not in tablero_chunk
    historial_chunk = body.split('href="/historial"', 1)[1].split("</a>", 1)[0]
    assert 'aria-current="page"' in historial_chunk


def test_tablero_apis_graficos(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    for path in ("serie", "avisos-por-dia", "calor", "ranking"):
        res = client.get(f"/dashboard/api/tablero/{path}?hours=24")
        assert res.status_code == 200
        assert "empty" in res.json()


def test_tablero_serie_max_puntos(client: TestClient, admin_user: tuple[User, str]) -> None:
    admin, password = admin_user
    assert client.post("/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    res = client.get("/dashboard/api/tablero/serie?hours=720")
    assert res.status_code == 200
    data = res.json()
    for gas in data.get("gases") or []:
        assert len(gas.get("puntos") or []) <= 1500
