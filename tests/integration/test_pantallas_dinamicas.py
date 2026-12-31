"""36.0.6: avisos del rango en Tablero, zonas con detalle, títulos y límite correcto."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.modules.alerts.models import Alert, AlertOutcome
from app.modules.alerts.service import alert_to_dict
from app.modules.dashboard.service import executive_kpis
from app.shared import copy, present
from app.shared.limits import limit_for_reading
from tests import factories as f

START = datetime(2024, 10, 1, 8, 0, tzinfo=UTC)
RANGE = "desde=2024-10-01&hasta=2024-10-02"


@pytest.fixture()
def logged(client: TestClient, admin_user) -> TestClient:
    user, password = admin_user
    assert client.post("/auth/login", json={"email": user.email, "password": password}).status_code == 200
    return client


@pytest.fixture()
def oxygen(db):
    sensor = f.sensor(db, code="DIN900#S0020", gas_type="O2", unit="%vol")
    rows = [
        f.reading(db, sensor_row=sensor, leyendo=v, when=START + timedelta(minutes=i))
        for i, v in enumerate((20.9, 19.4, 19.0, 20.8))
    ]
    alert = Alert(
        sensor_id=sensor.id,
        gas_reading_id=rows[1].id,
        kind="confirmado",
        level="evacuar",
        message="x",
        recommendation="y",
        status="resuelta",
        created_at=START + timedelta(minutes=1),
        resolved_at=START + timedelta(minutes=3),
        origin="historico",
    )
    db.add(alert)
    db.commit()
    return SimpleNamespace(sensor=sensor, alert=alert)


def test_tablero_muestra_los_avisos_cerrados_del_rango(logged: TestClient, oxygen) -> None:
    site = oxygen.sensor.site_id
    data = logged.get(f"/dashboard/api/tablero/serie?site_id={site}&gas=O2&{RANGE}").json()
    marks = [a for g in data["gases"] for a in g["avisos"]]
    assert any(level == "evacuar" and count >= 1 for _t, _v, level, count in marks)
    html = logged.get(f"/tablero?vista=tablero&site_id={site}&{RANGE}").text
    assert copy.TABLERO_UI["list_title"] in html
    assert f"/avisos/{oxygen.alert.id}" in html
    assert "01/10/2024 08:01" in html and "2 min" in html


def test_zona_con_titulos_y_filas_que_abren_el_detalle(logged: TestClient, oxygen) -> None:
    html = logged.get(f"/zonas/{oxygen.sensor.site_id}").text
    assert copy.ZONAS_UI["gases_title"] in html
    assert copy.ZONAS_UI["code_title"] in html
    ficha = f"/fragmentos/equipos/{oxygen.sensor.id}/ficha"
    assert f'data-modal="{ficha}"' in html
    detail = logged.get(ficha)
    assert detail.status_code == 200
    assert "chart-figure__title" in detail.text


def test_aviso_de_oxigeno_bajo_usa_el_limite_que_cruzo(db, oxygen) -> None:
    low = limit_for_reading(db, "O2", "%vol", "evacuar", 19.4)
    high = limit_for_reading(db, "O2", "%vol", "evacuar", 24.0)
    if low is None:
        pytest.skip("sin límites de oxígeno en la base de pruebas")
    assert low["direction"] == "below" and high["direction"] == "above"
    shown = present.present_alert(alert_to_dict(db, oxygen.alert))
    assert "por debajo" in shown["headline"]


def test_grafico_del_aviso_se_centra_en_el_aviso(db, oxygen) -> None:
    payload = present.chart_around_alert(db, oxygen.alert)
    assert payload["now"].startswith("2024-10-01T08:01")
    assert len(payload["measured"]) == 4
    assert payload["title"]


def test_confiabilidad_cuenta_las_falsas_alarmas(db, oxygen) -> None:
    before = present.reliability_snapshot(db)
    db.add(AlertOutcome(alert_id=oxygen.alert.id, outcome="falsa_alarma", evaluated_at=START))
    db.flush()
    after = present.reliability_snapshot(db)
    assert after["unnecessary"] == before["unnecessary"] + 1
    assert after["total"] == before["total"]


def test_resumen_separa_los_niveles(db, oxygen) -> None:
    kpis = executive_kpis(db, days=30)
    assert {"by_level", "trend", "period_label", "anchored"} <= set(kpis)
    assert kpis["total"] == sum(kpis["by_level"].values())


def test_avisos_anticipados_cercanos_son_uno_solo() -> None:
    from scripts.build_augmented_alerts import alert_runs

    index = SimpleNamespace(
        t_min=np.array([0, 2, 4, 9, 30, 0, 2], dtype=float),
        prev_same_segment=np.array([False, True, True, True, True, False, True]),
    )
    alert = np.array([True, False, True, True, True, True, True])
    assert [list(r) for r in alert_runs(index, alert)] == [[0, 2, 3], [4], [5, 6]]
