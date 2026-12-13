"""Avisos para el operador: tipo legible sin color, datos completos y dos fechas."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.shared import copy
from app.shared.present import present_alert
from app.shared.reading_dates import day_relation, reading_dates

pytestmark = pytest.mark.plan27


def test_day_relation_same_previous_and_older() -> None:
    assert day_relation(date(2026, 12, 12), date(2026, 12, 12)) == copy.READING_DATES["same_day"]
    assert day_relation(date(2026, 12, 11), date(2026, 12, 12)) == copy.READING_DATES["previous_day"]
    assert "3 días" in day_relation(date(2026, 12, 9), date(2026, 12, 12))


def test_reading_loaded_today_with_yesterday_measurement() -> None:
    # Medida ayer 23:50 (hora de pared); cargada hoy 08:15 hora Colombia (13:15 UTC).
    measured = datetime(2026, 12, 11, 23, 50, tzinfo=UTC)
    loaded = datetime(2026, 12, 12, 13, 15, tzinfo=UTC)
    out = reading_dates(measured, loaded)
    assert out["measured_txt"] == "11/12/2026 23:50"
    assert out["loaded_txt"] == "12/12/2026 08:15"
    assert out["is_previous_day"] is True
    assert out["relation_txt"] == copy.READING_DATES["previous_day"]


def test_reading_dates_empty_without_measurement() -> None:
    assert reading_dates(None, None) == {}


def _alert(kind: str) -> dict:
    return {
        "id": 7,
        "kind": kind,
        "level": "ALERTA",
        "status": "abierta",
        "gas_type": "Metano",
        "sensor_code": "P20",
        "site_name": "Frente 3",
        "now_value": 0.82,
        "expected_value": 1.1,
        "limit_value": 1.0,
        "unit": "%vol",
        "horizon_min": 12,
        "plain_recommendation": "Suspender labores y ventilar",
        "measured_at": datetime(2026, 12, 11, 22, 0, tzinfo=UTC),
        "loaded_at": datetime(2026, 12, 12, 13, 0, tzinfo=UTC),
    }


def test_anticipated_alert_has_label_estimate_and_horizon() -> None:
    a = present_alert(_alert("anticipado"))
    assert a["kind_label"] == "Aviso anticipado"
    assert a["now_unit_txt"] == "0,82 %vol"
    assert a["limit_unit_txt"] == "1 %vol"
    assert a["expected_unit_txt"] == "1,1 %vol"
    assert a["horizon_txt"] == "en 12 min"
    assert a["dates"]["is_previous_day"] is True
    assert a["action_text"] == "Suspender labores y ventilar"


def test_confirmed_alert_label_and_no_estimate() -> None:
    a = present_alert(_alert("confirmado"))
    assert a["kind_label"] == "Cruce confirmado por lectura"
    assert a["expected_unit_txt"] is None
    assert a["horizon_txt"] is None
    # Íconos distintos: el tipo no depende solo del color.
    assert copy.ALERT_KIND["anticipado"]["icon"] != copy.ALERT_KIND["confirmado"]["icon"]
