"""Tablero, Historial, Avisos, Informes y Laboratorio con datos de años anteriores."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.modules.reports.models import Report
from tests import factories as f

RANGE = "desde=2024-01-01&hasta=2026-12-29"
START = datetime(2024, 10, 1, 8, 0, tzinfo=timezone.utc)


@pytest.fixture()
def logged(client: TestClient, admin_user) -> TestClient:
    user, password = admin_user
    res = client.post("/auth/login", json={"email": user.email, "password": password})
    assert res.status_code == 200
    return client


@pytest.fixture()
def co2(db):
    row = f.sensor(db, code="PER#CO2", gas_type="CO2", unit="%vol")
    for i in range(6):
        f.reading(db, sensor_row=row, leyendo=0.1 * (i + 1), when=START + timedelta(days=i))
    db.commit()
    return row


@pytest.mark.parametrize("api", ["kpis", "serie", "avisos-por-dia", "calor", "ranking"])
def test_tablero_acepta_todas_las_zonas(logged: TestClient, co2, api: str) -> None:
    # El formulario manda site_id= y hours= vacíos: antes respondía 422 y no dibujaba.
    res = logged.get(f"/dashboard/api/tablero/{api}?site_id=&hours=&gas=&{RANGE}")
    assert res.status_code == 200


def test_tablero_serie_y_limite_en_la_misma_unidad(logged: TestClient, co2) -> None:
    data = logged.get(f"/dashboard/api/tablero/serie?site_id={co2.site_id}&gas=CO2&{RANGE}").json()
    gas = next(g for g in data["gases"] if g["unidad"] == "%vol")
    assert gas["puntos"]
    assert all(limit["value"] <= 10 for limit in gas["limites"])


def test_tablero_excel_con_lecturas(logged: TestClient, co2) -> None:
    res = logged.get(f"/dashboard/api/tablero/exportar.xlsx?site_id=&{RANGE}")
    assert res.status_code == 200
    assert "Datos" in load_workbook(BytesIO(res.content)).sheetnames


def test_historial_por_fechas_y_por_horas(logged: TestClient, co2) -> None:
    html = logged.get("/historial?site_id=&hours=&desde=2024-10-01&hasta=2024-10-06").text
    assert 'data-chart="history"' in html
    assert 'data-chart="history"' in logged.get("/historial?site_id=&hours=24").text


def test_historial_sin_datos_ofrece_el_registro(logged: TestClient, co2) -> None:
    html = logged.get("/historial?desde=1999-01-01&hasta=1999-01-02").text
    assert "No hay lecturas en ese periodo" in html
    assert "Todo el registro" in html


@pytest.mark.parametrize("tipo", ["alertas", "ejecutivo"])
def test_vista_previa_no_guarda_informe(logged: TestClient, db, co2, tipo: str) -> None:
    before = db.query(Report).count()
    qs = f"tipo={tipo}&desde=2024-10-01&hasta=2024-10-06"
    html = logged.get(f"/fragmentos/informes/previa?{qs}").text
    assert "data-preview-empty" not in html
    assert "/api/reports/previa.pdf?" in html
    pdf = logged.get(f"/api/reports/previa.pdf?{qs}")
    assert pdf.content.startswith(b"%PDF")
    assert pdf.headers["x-frame-options"] == "SAMEORIGIN"
    assert logged.get(f"/fragmentos/informes/previa-excel?{qs}").status_code == 200
    assert db.query(Report).count() == before


def test_vista_previa_sin_lecturas_explica_el_rango(logged: TestClient, co2) -> None:
    html = logged.get("/fragmentos/informes/previa?tipo=alertas&desde=1999-01-01&hasta=1999-01-02").text
    assert "data-preview-empty" in html
    assert "Hay lecturas entre" in html


def test_vista_previa_exige_permiso(client: TestClient, operador_user) -> None:
    user, password = operador_user
    client.post("/auth/login", json={"email": user.email, "password": password})
    res = client.get("/api/reports/previa.pdf?tipo=alertas&desde=2024-10-01&hasta=2024-10-06")
    assert res.status_code == 403


def test_laboratorio_entrena_y_reporta_los_que_faltan(logged: TestClient, db, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    row = f.sensor(db, code="PER#CO", gas_type="CO", unit="ppm")
    for i in range(60):
        f.reading(db, sensor_row=row, leyendo=5 + i % 7, when=START + timedelta(minutes=6 * i))
    db.commit()
    res = logged.post("/api/ml/train", json={"algorithms": ["persistencia", "lstm"]})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["job"]["status"] == "success"
    assert [m["algorithm"] for m in body["models"]] == ["persistencia"]
    assert body["skipped"][0]["algorithm"] == "lstm"

    res = logged.post("/api/ml/train", json={"algorithms": ["lstm"]})
    assert res.status_code == 422 or res.status_code == 400
