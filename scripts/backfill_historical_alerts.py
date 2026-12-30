"""Avisos históricos reconstruidos desde los episodios de umbral (threshold_events).

Un aviso por episodio, con las reglas de los avisos históricos de Vigía
(app/modules/forecasting/replay.py y ml_core/domain/guards25.py):
origen «historico», ya resuelto, cerrado por el sistema y sin notificación.

Idempotente: un episodio que ya tiene su aviso no se vuelve a crear.
Todos llevan closed_by = «backfill_eventos», para poder borrarlos con --delete.

  python scripts/backfill_historical_alerts.py --variant real --confirm
  python scripts/backfill_historical_alerts.py --variant aumentado --confirm
  python scripts/backfill_historical_alerts.py --variant aumentado --delete --confirm
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MARKER = "backfill_eventos"
ORIGIN = "historico"


def _set_variant(variant: str) -> None:
    """Fija la variante antes de abrir cualquier sesión (un solo punto: data_variant)."""
    from app.core import data_variant as dv

    if variant == dv.AUMENTADO:
        os.environ[dv.BATCH_ENV] = dv.AUMENTADO
    else:
        os.environ.pop(dv.BATCH_ENV, None)
    if dv.active_variant() != variant:
        raise SystemExit(f"variante activa {dv.active_variant()} ≠ pedida {variant}")


def backfill(db) -> dict[str, int]:  # type: ignore[no-untyped-def]
    """Crea los avisos que falten. No envía nada: no llama al despacho de notificaciones."""
    from app.modules.alerts.models import Alert
    from app.modules.alerts.recommendations import recommendation_for_gas
    from app.modules.sensors_ingestion.models import GasReading, Sensor, ThresholdEvent
    from ml_core.domain.guards25 import historic_presented_as_open, should_email

    if should_email(ORIGIN):
        raise RuntimeError("un aviso histórico no se notifica")
    sensors = {s.id: s for s in db.query(Sensor).all()}
    done = {
        (a.sensor_id, a.level, a.created_at): a
        for a in db.query(Alert).filter(Alert.origin == ORIGIN, Alert.closed_by == MARKER)
    }
    seen: set[tuple[int, str, object]] = set()
    created = skipped = refreshed = 0
    for ev in db.query(ThresholdEvent).order_by(ThresholdEvent.started_at, ThresholdEvent.id):
        key = (ev.sensor_id, ev.level, ev.started_at)
        if key in seen:
            skipped += 1
            continue
        seen.add(key)
        sensor = sensors.get(ev.sensor_id)
        if sensor is None:
            continue
        peak_ts = ev.peak_at or ev.started_at
        reading = (
            db.query(GasReading)
            .filter(GasReading.sensor_id == ev.sensor_id, GasReading.tiempo_inicio == peak_ts)
            .first()
        )
        unit = (reading.unidad if reading is not None else None) or sensor.unit or ""
        gas = sensor.gas_type or ev.gas_code
        peak = "" if ev.peak_value is None else f"{float(ev.peak_value):g}"
        message = f"Riesgo {ev.level} en sensor {sensor.code} ({gas}): pico={peak} {unit}".strip()
        existing = done.get(key)
        if existing is not None:
            skipped += 1
            if existing.message != message:
                # El episodio se recalculó (p. ej. cambió la unidad): mismo aviso, cifra al día.
                existing.message = existing.plain_message = message
                refreshed += 1
            continue
        rec = recommendation_for_gas(gas)
        status = "resuelta"
        if historic_presented_as_open(ORIGIN, status):
            raise RuntimeError("un aviso histórico no puede quedar abierto")
        db.add(
            Alert(
                sensor_id=ev.sensor_id,
                gas_reading_id=reading.id if reading is not None else None,
                kind="confirmado",
                level=ev.level,
                threshold_id=ev.threshold_id,
                message=message,
                recommendation=rec,
                plain_message=message,
                plain_recommendation=rec,
                status=status,
                created_at=ev.started_at,
                resolved_at=ev.ended_at or peak_ts,
                resolution_note="Aviso histórico reconstruido desde el episodio de umbral.",
                origin=ORIGIN,
                human_handled=False,
                closed_by=MARKER,
            )
        )
        created += 1
    db.flush()
    return {"created": created, "already_present": skipped, "refreshed": refreshed}


def delete(db) -> int:  # type: ignore[no-untyped-def]
    from app.modules.alerts.models import Alert

    return db.query(Alert).filter(Alert.origin == ORIGIN, Alert.closed_by == MARKER).delete(synchronize_session=False)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=["real", "aumentado"], required=True)
    parser.add_argument("--delete", action="store_true", help="borra solo los avisos de este script")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("falta --confirm")
    _set_variant(args.variant)
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        result = {"deleted": delete(db)} if args.delete else backfill(db)
        db.commit()
    finally:
        db.close()
    print(f"{args.variant}: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
