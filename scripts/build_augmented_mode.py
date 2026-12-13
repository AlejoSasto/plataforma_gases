"""Llena el modo de datos aumentados (esquema `aumentado`) con el dataset _24m.

Mismo recorrido que scripts/build_real_platform.py, pero escribiendo solo en el
esquema aumentado:
  1. recrea el esquema aumentado vacío (copia sitios, equipos, sensores y límites reales)
  2. ETL del CSV _24m (mismas etapas que el consolidado real)
  3. marca is_synthetic = true en las filas que no están en public.gas_readings
  4. rejilla, eventos de umbral, equipos y benchmark de persistencia

No escribe en `public` salvo leer. No toca app_settings ni reports/diagnostico.

  python scripts/build_augmented_mode.py --confirm
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# Todo lo que abra sesión en este proceso escribe en el esquema aumentado.
os.environ["VIGIA_BATCH_VARIANT"] = "aumentado"

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
from sqlalchemy import insert, text  # noqa: E402

CSV_24M = ROOT / "data" / "processed" / "Procesamiento_de_Datos_24m.csv"


def _log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def _readings_frame(db) -> pd.DataFrame:  # type: ignore[no-untyped-def]
    from app.modules.sensors_ingestion.models import GasReading, Sensor

    rows = (
        db.query(
            Sensor.code.label("sensor_code"),
            Sensor.gas_type.label("gas"),
            GasReading.tiempo_inicio.label("ts"),
            GasReading.value_canonical.label("value"),
        )
        .join(Sensor, Sensor.id == GasReading.sensor_id)
        .all()
    )
    df = pd.DataFrame([r._mapping for r in rows])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna(subset=["value", "ts"])


def _align_with_public(db) -> dict[str, int]:  # type: ignore[no-untyped-def]
    """Deja las lecturas en las mismas unidades y columnas que el modo real.

    El ETL actual pasa CO2 a ppm, pero public.gas_readings (y los límites que usa
    la plataforma) guardan CO2 en %vol; además el ETL no llena value_canonical.
    Se convierte CO2 ppm -> %vol (/10 000) y value_canonical = leyendo, como en public.
    """
    from app.core import data_variant as dv

    co2 = db.execute(
        text(
            f"UPDATE {dv.AUG_SCHEMA}.gas_readings g SET leyendo = g.leyendo / 10000.0, unidad = '%vol' "
            f"FROM {dv.AUG_SCHEMA}.sensors s WHERE s.id = g.sensor_id AND s.gas_type = 'CO2' "
            "AND g.unidad = 'ppm'"
        )
    ).rowcount
    canon = db.execute(
        text(f"UPDATE {dv.AUG_SCHEMA}.gas_readings SET value_canonical = leyendo WHERE value_canonical IS NULL")
    ).rowcount
    db.commit()
    return {"co2_ppm_a_vol": int(co2), "value_canonical": int(canon)}


def _copy_grid(db, grid: pd.DataFrame) -> int:  # type: ignore[no-untyped-def]
    """COPY a aumentado.reading_grid (miles de veces más rápido que INSERT fila a fila)."""
    from app.core import data_variant as dv

    raw = db.connection().connection  # conexión psycopg 3
    cols = "sensor_id, ts, value, is_imputed, is_missing"
    n = 0
    with raw.cursor() as cur, cur.copy(f"COPY {dv.AUG_SCHEMA}.reading_grid ({cols}) FROM STDIN") as cp:
        for r in grid.itertuples(index=False):
            value = None if pd.isna(r.value) else float(r.value)
            cp.write_row((int(r.sensor_id), r.ts.to_pydatetime(), value, bool(r.is_imputed), bool(r.is_missing)))
            n += 1
    return n


def build(confirm: bool, skip_etl: bool = False) -> dict[str, object]:
    if not confirm:
        raise SystemExit("falta --confirm (borra y recrea el esquema aumentado)")
    from app.core import data_variant as dv
    from app.core.database import SessionLocal, engine
    from app.modules.ingestion.pipeline.run import run_pipeline
    from app.modules.ingestion.rebuild import rebuild_events_frame, rebuild_grid_frame
    from app.modules.sensors_ingestion.instruments import backfill_instruments
    from app.modules.sensors_ingestion.models import Sensor
    from scripts.rebuild_events import persist_events

    assert dv.active_variant() == dv.AUMENTADO
    t0 = time.time()
    summary: dict[str, object] = {}

    db = SessionLocal()
    try:
        if skip_etl:
            _log("ETL omitido: se reutilizan las lecturas ya cargadas", t0)
        else:
            with engine.begin() as conn:
                dv.build_aug_schema(conn)
            _log("esquema aumentado recreado", t0)
            result = run_pipeline(CSV_24M, db=db, persist=True, step_minutes=1)
            db.commit()
            summary["etl"] = {s["name"]: s["rows_out"] for s in result["stages"]}
            _log(f"ETL 24m: {summary['etl']}", t0)

        summary["units"] = _align_with_public(db)
        _log(f"unidades alineadas con public: {summary['units']}", t0)

        db.execute(
            text(
                f"UPDATE {dv.AUG_SCHEMA}.gas_readings g SET is_synthetic = NOT EXISTS ("
                "SELECT 1 FROM public.gas_readings r "
                "WHERE r.sensor_id = g.sensor_id AND r.tiempo_inicio = g.tiempo_inicio "
                "AND abs(r.leyendo - g.leyendo) < 0.0001)"
            )
        )
        db.commit()
        marked = db.execute(text(f"SELECT count(*) FROM {dv.AUG_SCHEMA}.gas_readings WHERE is_synthetic")).scalar()
        db.execute(text(f"DELETE FROM {dv.AUG_SCHEMA}.reading_grid"))
        db.commit()
        total = db.execute(text(f"SELECT count(*) FROM {dv.AUG_SCHEMA}.gas_readings")).scalar()
        summary["readings"] = {"total": int(total), "synthetic": int(marked), "real": int(total - marked)}
        _log(f"lecturas: {summary['readings']}", t0)

        frame = _readings_frame(db)
        grid = rebuild_grid_frame(
            frame.rename(columns={"value": "value_canonical", "ts": "Tiempo de Inicio"}), step_minutes=6
        )
        sensors = {(s.code, s.gas_type): s.id for s in db.query(Sensor).all()}
        grid["sensor_id"] = [sensors.get((str(a), str(b))) for a, b in zip(grid["sensor_code"], grid["gas"])]
        grid = grid.dropna(subset=["sensor_id"])
        # El dataset _24m cubre 24 meses: la rejilla completa a 6 min serían ~8 M de
        # filas casi todas vacías. Se guardan solo los pasos con valor (medidos o
        # imputados); un paso ausente se lee igual que is_missing = true.
        grid = grid[~grid["is_missing"].astype(bool)]
        n_rows = _copy_grid(db, grid)
        db.commit()
        summary["grid"] = n_rows
        _log(f"rejilla: {n_rows} filas con valor", t0)

        backfill_instruments(db)
        db.commit()
    finally:
        db.close()

    # Igual que el real (rebuild_events.py --from-db): episodios sobre las lecturas.
    events = rebuild_events_frame(frame)
    summary["events"] = persist_events(events)
    _log(f"eventos de umbral: {summary['events']}", t0)

    summary["benchmark_rows"] = _benchmark(frame)
    _log(f"benchmark persistencia: {summary['benchmark_rows']} filas", t0)
    return summary


def _benchmark(frame: pd.DataFrame) -> int:
    """Pronósticos de persistencia sobre el conjunto aumentado (igual que el real)."""
    import json

    from app.core.database import SessionLocal
    from app.modules.forecasting.models import BacktestForecast, BenchmarkRun
    from app.modules.sensors_ingestion.models import Sensor
    from ml_core.experiments.real_benchmark import run_real_benchmark

    g1 = json.loads((ROOT / "reports" / "diagnostico" / "diagnostico_g1.json").read_text(encoding="utf-8"))
    result = run_real_benchmark(frame, model_keys=list(g1["parameters"]["eligible_models"]))
    db = SessionLocal()
    try:
        run = BenchmarkRun(
            g1_params=g1["parameters"],
            is_final_test=False,
            selection_report=result["report"],
            promoted_algorithm="persistencia",
            manifest={
                "available": result["available"],
                "unavailable": result["unavailable"],
                "dataset_variant": "aumentado",
            },
        )
        db.add(run)
        db.flush()
        sensors = {s.code: s.id for s in db.query(Sensor).all()}
        payload = []
        for row in result["rows"]:
            sid = sensors.get(row["sensor_code"])
            if sid is None:
                continue
            payload.append(
                {
                    "run_id": run.id,
                    "model_key": row["model"],
                    "fold_index": row["fold_index"],
                    "sensor_id": sid,
                    "issued_at": row["issued_at"],
                    "horizon_min": row["horizon_min"],
                    "q10": row["q10"],
                    "q50": row["q50"],
                    "q90": row["q90"],
                    "q95": row["q95"],
                    "y_true": row["y_true"],
                    "decided_level": row["decided_level"],
                    "train_end": row["train_end"],
                }
            )
        for i in range(0, len(payload), 20000):
            db.execute(insert(BacktestForecast), payload[i : i + 20000])
        db.commit()
        return len(payload)
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--skip-etl", action="store_true", help="reutiliza las lecturas ya cargadas")
    args = parser.parse_args()
    print(build(args.confirm, skip_etl=args.skip_etl))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
