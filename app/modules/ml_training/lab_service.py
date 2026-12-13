"""Laboratorio de aviso anticipado: modelos entrenados con datos reales vs aumentados.

Lee lab_model_runs (scripts/train_lab_variants.py) y cuenta lecturas por mes
de cada fuente con consultas calificadas por esquema, así que no depende del
modo global de la sesión.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.data_variant import AUG_SCHEMA, AUMENTADO, REAL
from app.modules.ml_training.models import LabModelRun

MODEL_ORDER = (
    "persistencia",
    "persistencia_umbral_val",
    "ets",
    "ets_umbral_val",
    "xgboost",
    "random_forest",
    "lstm",
)
GOALS = {"recall_event": 0.95, "precision_alert": 0.90, "f1_event": 0.92, "lead_min": 5.0}


def _goals(m: dict[str, Any]) -> dict[str, bool]:
    lead = m.get("lead_mean_min")
    return {
        "recall": (m.get("recall_event") or 0) >= GOALS["recall_event"],
        "precision": (m.get("precision_alert") or 0) >= GOALS["precision_alert"],
        "f1": (m.get("f1_event") or 0) >= GOALS["f1_event"],
        "lead": lead is not None and lead >= GOALS["lead_min"],
    }


def latest_runs(db: Session, variant: str) -> list[dict[str, Any]]:
    batch = (
        db.query(LabModelRun.batch)
        .filter(LabModelRun.dataset_variant == variant)
        .order_by(LabModelRun.created_at.desc(), LabModelRun.id.desc())
        .limit(1)
        .scalar()
    )
    if batch is None:
        return []
    runs = db.query(LabModelRun).filter(LabModelRun.dataset_variant == variant, LabModelRun.batch == batch).all()
    order = {name: i for i, name in enumerate(MODEL_ORDER)}
    runs.sort(key=lambda r: order.get(r.model, 99))
    out = []
    for r in runs:
        test = r.metrics_test or {}
        out.append(
            {
                "model": r.model,
                "status": r.status,
                "reason": r.reason,
                "threshold": r.threshold,
                "batch": r.batch,
                "test": test,
                "val": r.metrics_val or {},
                "by_gas": r.metrics_test_by_gas or {},
                "goals": _goals(test) if test else {},
                "data_summary": r.data_summary or {},
                "mlflow_run_id": r.mlflow_run_id,
            }
        )
    return out


def monthly_counts(db: Session, variant: str) -> list[dict[str, Any]]:
    schema = AUG_SCHEMA if variant == AUMENTADO else "public"
    try:
        rows = db.execute(
            text(
                f"SELECT to_char(tiempo_inicio AT TIME ZONE 'UTC', 'YYYY-MM') AS month, "
                f"count(*) FILTER (WHERE NOT is_synthetic) AS real, "
                f"count(*) FILTER (WHERE is_synthetic) AS synthetic "
                f"FROM {schema}.gas_readings GROUP BY 1 ORDER BY 1"
            )
        ).fetchall()
    except Exception:  # noqa: BLE001 — esquema aún sin crear
        db.rollback()
        return []
    return [{"month": m, "real": int(r), "synthetic": int(s)} for m, r, s in rows]


def lab_context(db: Session, variant: str) -> dict[str, Any]:
    chosen = variant if variant in (REAL, AUMENTADO) else REAL
    runs = latest_runs(db, chosen)
    other = latest_runs(db, AUMENTADO if chosen == REAL else REAL)
    other_by_model = {r["model"]: r for r in other}
    for r in runs:
        twin = other_by_model.get(r["model"])
        r["other_f1"] = (twin or {}).get("test", {}).get("f1_event") if twin else None
    months = monthly_counts(db, chosen)
    summary = runs[0]["data_summary"] if runs else {}
    return {
        "variant": chosen,
        "runs": runs,
        "months": months,
        "totals": {
            "real": sum(m["real"] for m in months),
            "synthetic": sum(m["synthetic"] for m in months),
        },
        "summary": summary,
        "goals": GOALS,
    }
