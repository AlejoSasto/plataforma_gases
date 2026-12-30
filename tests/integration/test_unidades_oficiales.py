"""La migración a8c9d0e1f2b3 y la reconstrucción de avisos con unidades oficiales."""

from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
from sqlalchemy import text

from app.modules.alerts.models import Alert
from app.modules.ingestion.rebuild import rebuild_events_frame
from app.modules.sensors_ingestion.models import ReadingGrid, ThresholdEvent
from scripts.backfill_historical_alerts import backfill
from tests import factories as f

START = datetime(2025, 6, 1, 8, 0, tzinfo=timezone.utc)
MIGRATION = Path(__file__).resolve().parents[2] / "migrations/versions/a8c9d0e1f2b3_unidades_oficiales.py"


def _migration(db, monkeypatch):
    spec = importlib.util.spec_from_file_location("unidades_oficiales", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "op", SimpleNamespace(get_bind=db.connection))
    return module


def test_convierte_una_sola_vez_y_respeta_lo_demas(db, monkeypatch) -> None:
    co2 = f.sensor(db, code="UNI#CO2", gas_type="CO2", unit="%vol")
    lel = f.sensor(db, code="UNI#LEL", gas_type="CH4", unit="%lel")
    co = f.sensor(db, code="UNI#CO", gas_type="CO", unit="ppm")
    rows = [
        f.reading(db, sensor_row=co2, leyendo=0.6, when=START),
        f.reading(db, sensor_row=lel, leyendo=20.0, when=START),
        f.reading(db, sensor_row=co, leyendo=30.0, when=START),
    ]
    grid = ReadingGrid(sensor_id=co2.id, ts=START, value=0.6, is_imputed=False, is_missing=False)
    db.add(grid)
    db.flush()
    module = _migration(db, monkeypatch)
    for _ in range(2):
        module._convert("public")
    db.expire_all()
    assert [(r.leyendo, r.unidad, float(r.value_canonical), r.unit_canonical) for r in rows] == [
        (6000.0, "ppm", 6000.0, "ppm"),
        (1.0, "%vol", 1.0, "%vol"),
        (30.0, "ppm", 30.0, "ppm"),
    ]
    assert (co2.unit, lel.unit, co.unit) == ("ppm", "%vol", "ppm")
    assert float(grid.value) == 6000.0


def test_co2_alto_genera_aviso_y_no_duplica(db) -> None:
    row = f.sensor(db, code="UNI#AV", gas_type="CO2", unit="ppm")
    for i, value in enumerate((800.0, 6000.0, 12000.0, 900.0)):
        f.reading(db, sensor_row=row, leyendo=value, when=START + timedelta(minutes=6 * i))
    frame = pd.DataFrame(
        db.execute(
            text(
                "SELECT s.code sensor_code, s.gas_type gas, r.tiempo_inicio ts, r.value_canonical::float value "
                "FROM gas_readings r JOIN sensors s ON s.id = r.sensor_id WHERE s.id = :i"
            ),
            {"i": row.id},
        ).mappings()
    )
    events = rebuild_events_frame(frame)
    assert len(events) == 1
    ev = events.iloc[0]
    event = ThresholdEvent(
        sensor_id=row.id,
        gas_code="CO2",
        level=ev.level,
        started_at=ev.started_at,
        ended_at=ev.ended_at,
        peak_value=ev.peak_value,
        peak_at=ev.peak_at,
        detected_by="etl",
    )
    db.add(event)
    db.flush()
    backfill(db)
    alerts = db.query(Alert).filter(Alert.sensor_id == row.id).all()
    assert [(a.level, a.status) for a in alerts] == [("actuar", "resuelta")]
    assert "12000 ppm" in alerts[0].message
    event.peak_value = 12500
    db.flush()
    assert backfill(db)["refreshed"] == 1
    assert db.query(Alert).filter(Alert.sensor_id == row.id).count() == 1
