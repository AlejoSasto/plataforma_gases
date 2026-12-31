"""Avisos del modo aumentado: abiertos, anticipados y su desenlace.

Escribe solo en el esquema `aumentado` y no notifica a nadie. Tres pasos:

1. Abiertos: el último aviso de cada sensor en los últimos 7 días del conjunto queda
   como si el turno siguiera en curso (origin = "aumentado").
2. Anticipados: la tendencia de Holt (ETS) se ajusta con lecturas reales anteriores a
   octubre de 2025 y su umbral se elige con las reales de octubre y noviembre. Luego se
   recorre diciembre de 2025 del conjunto aumentado y se guarda cada aviso que habría dado.
3. Desenlace: cada episodio de ese mes queda como avisado a tiempo (5 a 10 min antes) o no
   avisado, y cada aviso sin episodio detrás, como falsa alarma. No se descarta ninguno.

Requiere los avisos históricos de scripts/backfill_historical_alerts.py --variant aumentado.

  python scripts/build_augmented_alerts.py --confirm
  python scripts/build_augmented_alerts.py --confirm --delete   # deja el esquema como estaba
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ml_core.early_warning import models as M  # noqa: E402
from ml_core.early_warning.features import build_features  # noqa: E402
from ml_core.early_warning.labels import prepare_series, specs_for  # noqa: E402
from ml_core.early_warning.metrics import build_event_index, choose_threshold  # noqa: E402
from ml_core.early_warning.pipeline import TRAIN_END, VAL_END  # noqa: E402

OPEN_DAYS = 7
MERGE_MIN = 10  # dos avisos más cerca que esto son el mismo para quien los recibe
OPEN_ORIGIN = "aumentado"
HISTORIC = "historico"
EVENT_MARKER = "backfill_eventos"
EARLY_MARKER = "aviso_anticipado"


def readings_frame(db) -> pd.DataFrame:  # type: ignore[no-untyped-def]
    from app.modules.sensors_ingestion.models import GasReading, Sensor
    from app.shared.gas_catalog import canonicalize_gas_type

    rows = (
        db.query(
            GasReading.id,
            Sensor.id,
            Sensor.gas_type,
            GasReading.tiempo_inicio,
            GasReading.leyendo,
            GasReading.is_synthetic,
        )
        .join(Sensor, Sensor.id == GasReading.sensor_id)
        .all()
    )
    df = pd.DataFrame(rows, columns=["reading_id", "sensor_code", "gas", "ts", "value", "synthetic"])
    df["gas"] = df["gas"].map(canonicalize_gas_type)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df


def features(raw: pd.DataFrame) -> pd.DataFrame:
    return build_features(prepare_series(raw))


def alert_runs(index, alert: np.ndarray) -> list[np.ndarray]:  # type: ignore[no-untyped-def]
    """Filas con aviso del mismo tramo separadas menos de MERGE_MIN: para la persona es un solo aviso."""
    rows = np.where(alert)[0]
    if rows.size == 0:
        return []
    # Un tramo nuevo empieza donde la fila no continúa la anterior.
    segment = np.cumsum(~np.asarray(index.prev_same_segment, dtype=bool))
    gap = np.diff(np.asarray(index.t_min)[rows])
    cut = np.where((np.diff(segment[rows]) != 0) | (gap >= MERGE_MIN))[0] + 1
    return np.split(rows, cut)


def nearest_level(gas: str, value: float) -> str:
    """Nivel del límite más cercano a la lectura."""
    return min(specs_for(gas), key=lambda s: abs(s.value - value)).level


def open_recent(db) -> int:  # type: ignore[no-untyped-def]
    from sqlalchemy import func

    from app.modules.alerts.models import Alert

    base = db.query(Alert).filter(Alert.closed_by == EVENT_MARKER)
    last = base.with_entities(func.max(Alert.created_at)).scalar()
    if last is None:
        return 0
    newest: dict[int, Alert] = {}
    for a in base.filter(Alert.created_at >= last - timedelta(days=OPEN_DAYS)).order_by(Alert.created_at, Alert.id):
        newest[a.sensor_id] = a
    for a in newest.values():
        a.origin, a.status = OPEN_ORIGIN, "abierta"
        a.resolved_at = a.resolution_note = None
    return len(newest)


def early_alerts(db) -> dict[str, float | int]:  # type: ignore[no-untyped-def]
    from app.modules.alerts.models import Alert, AlertOutcome
    from app.modules.alerts.recommendations import recommendation_for_gas
    from app.modules.sensors_ingestion.models import ThresholdEvent
    from app.shared import copy
    from app.shared.gas_catalog import display_gas

    raw = readings_frame(db)
    real = features(raw[~raw["synthetic"].astype(bool)])
    alpha, beta = M.fit_holt_params(real[real["ts"] < TRAIN_END])
    val = real[(real["ts"] >= TRAIN_END) & (real["ts"] < VAL_END)]
    threshold = choose_threshold(build_event_index(val), M.score_ets(val, alpha, beta))["threshold"]

    full = features(raw[raw["ts"] >= VAL_END])
    index = build_event_index(full)
    alert = (M.score_ets(full, alpha, beta) >= threshold) & index.candidate
    sensor = full["sensor_code"].astype(int).to_numpy()
    ts = list(full["ts"])
    values = full["value"].to_numpy(float)
    reading_ids = {
        (int(s), t): int(i) for s, t, i in zip(raw["sensor_code"], raw["ts"], raw["reading_id"], strict=True)
    }
    now = datetime.now(UTC)

    def when(row: int) -> datetime:
        return ts[row].to_pydatetime()

    events = {(e.sensor_id, e.started_at): e for e in db.query(ThresholdEvent).order_by(ThresholdEvent.level.desc())}
    confirmed = {
        (a.sensor_id, a.created_at): a
        for a in db.query(Alert).filter(Alert.closed_by == EVENT_MARKER).order_by(Alert.level.desc())
    }
    timely = missed = unmatched = 0
    for onset, window in zip(index.onset_rows, index.onset_windows, strict=True):
        key = (int(sensor[onset]), when(onset))
        shown = confirmed.get(key)
        if shown is None:
            unmatched += 1
            continue
        hits = window[alert[window]]
        lead = None
        if hits.size:
            first = int(hits[0])
            while first > 0 and index.prev_same_segment[first] and alert[first - 1]:
                first -= 1
            lead = float(index.t_min[onset] - index.t_min[first])
        event = events.get(key)
        db.add(
            AlertOutcome(
                alert_id=shown.id,
                outcome="acertado" if hits.size else "omitido",
                event_id=event.id if event else None,
                lead_minutes=lead,
                evaluated_at=now,
            )
        )
        timely, missed = timely + bool(hits.size), missed + (not hits.size)

    runs = alert_runs(index, alert)
    false = 0
    for run in runs:
        first, last = int(run[0]), int(run[-1])
        gas = str(index.gas[first])
        text = copy.AUG_EARLY_MESSAGE.format(gas=display_gas(gas))
        advice = recommendation_for_gas(gas)
        row = Alert(
            sensor_id=int(sensor[first]),
            gas_reading_id=reading_ids.get((int(sensor[first]), ts[first])),
            kind="anticipado",
            level=nearest_level(gas, values[first]),
            message=text,
            plain_message=text,
            recommendation=advice,
            plain_recommendation=advice,
            status="resuelta",
            created_at=when(first),
            resolved_at=when(last),
            resolution_note=copy.AUG_EARLY_NOTE,
            origin=HISTORIC,
            human_handled=False,
            closed_by=EARLY_MARKER,
        )
        if not index.row_correct[run].any():
            row.outcome = AlertOutcome(outcome="falsa_alarma", evaluated_at=now)
            false += 1
        db.add(row)
    return {
        "alpha": alpha,
        "beta": beta,
        "threshold": round(float(threshold), 4),
        "episodes": timely + missed,
        "timely": timely,
        "missed": missed,
        "unmatched": unmatched,
        "early_alerts": len(runs),
        "false_alarms": false,
    }


def delete(db) -> dict[str, int]:  # type: ignore[no-untyped-def]
    from app.modules.alerts.models import Alert, AlertOutcome
    from app.modules.sensors_ingestion.models import ThresholdEvent

    outcomes = db.query(AlertOutcome).delete(synchronize_session=False)
    early = db.query(Alert).filter(Alert.closed_by == EARLY_MARKER).delete(synchronize_session=False)
    reopened = db.query(Alert).filter(Alert.origin == OPEN_ORIGIN).all()
    ends = {(e.sensor_id, e.level, e.started_at): e.ended_at or e.peak_at for e in db.query(ThresholdEvent)}
    for a in reopened:
        a.origin, a.status, a.human_handled, a.closed_by = HISTORIC, "resuelta", False, EVENT_MARKER
        a.acknowledged_by = a.acknowledged_at = a.resolved_by = None
        a.resolved_at = ends.get((a.sensor_id, a.level, a.created_at), a.created_at)
        a.resolution_note = "Aviso histórico reconstruido desde el episodio de umbral."
    return {"outcomes": outcomes, "early": early, "restored": len(reopened)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--delete", action="store_true", help="quita solo lo que creó este script")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("falta --confirm")
    # Antes de abrir cualquier sesión: todo este proceso escribe en el esquema aumentado.
    os.environ["VIGIA_BATCH_VARIANT"] = "aumentado"
    from app.core import data_variant as dv
    from app.core.database import SessionLocal

    if not dv.is_augmented():
        raise SystemExit("este script solo escribe en el esquema aumentado")
    db = SessionLocal()
    try:
        result: dict[str, object] = {"limpieza": delete(db)}
        db.flush()
        if not args.delete:
            result["anticipados"] = early_alerts(db)
            db.flush()
            result["abiertos"] = open_recent(db)
        db.commit()
    finally:
        db.close()
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
