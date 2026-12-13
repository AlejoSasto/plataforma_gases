# ruff: noqa: I001  (tensorflow debe importarse antes que pandas en Windows)
"""Aviso anticipado entrenado con datos reales y con datos aumentados (_24m).

Validación (2025-10/11) y prueba (2025-12) son SIEMPRE las mismas lecturas
reales. En la variante aumentada se añaden al entrenamiento solo las filas
clonadas permitidas (ver ml_core/early_warning/augmented.py).

Guarda en MLflow (experimento vigia-aviso-anticipado, tag dataset_variant), en
PostgreSQL (lab_model_runs, lab_predictions) y en
reports/thesis/aviso_anticipado_real_vs_aumentado.{md,json}.

  python scripts/train_lab_variants.py                # requiere DATABASE_URL
  python scripts/train_lab_variants.py --no-db --no-mlflow

Corre con el Python que tenga tensorflow (el .venv de la app no lo trae); por
eso escribe en la base con SQLAlchemy core, sin importar la app.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.train_early_warning as tew  # noqa: E402  (importa tensorflow antes que pandas)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ml_core.data_io import load_processed_csv  # noqa: E402
from ml_core.early_warning.augmented import load_manifest, mark_synthetic, training_rows  # noqa: E402
from ml_core.early_warning.pipeline import TRAIN_END, meets_goals, run_all  # noqa: E402

CSV_24M = ROOT / "data" / "processed" / "Procesamiento_de_Datos_24m.csv"
MANIFEST = ROOT / "legacy" / "augmentation_manifest.json"
OUT_MD = ROOT / "reports" / "thesis" / "aviso_anticipado_real_vs_aumentado.md"
OUT_JSON = ROOT / "reports" / "thesis" / "aviso_anticipado_real_vs_aumentado.json"
MAIN_MODELS = ("persistencia_umbral_val", "ets_umbral_val", "xgboost", "random_forest", "lstm")


def augmented_training_frame(real_frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    real_raw = load_processed_csv(tew.CONSOLIDADO)
    aug_raw = load_processed_csv(CSV_24M)
    marked = mark_synthetic(aug_raw, real_raw, load_manifest(MANIFEST))
    kept, summary = training_rows(marked)
    # prepare_frame descarta filas con is_synthetic=True: se quita la marca para
    # convertir unidades; las filas ya están filtradas por training_rows.
    syn = tew.to_model_frame(kept.drop(columns=["is_synthetic", "target_month", "source_month"]))
    syn["ts"] = pd.to_datetime(syn["ts"], utc=True)
    # Choque en hora con una lectura real del mismo sensor y gas: gana la real.
    real_keys = set(zip(real_frame["sensor_code"], real_frame["gas"], pd.to_datetime(real_frame["ts"], utc=True)))
    clash = np.array([k in real_keys for k in zip(syn["sensor_code"], syn["gas"], syn["ts"])], dtype=bool)
    syn = syn[~clash]
    syn = syn[syn["ts"] < TRAIN_END]
    summary["excluded_clash_with_real"] = int(clash.sum())
    summary["synthetic_used_in_training"] = int(len(syn))
    summary["aug_rows_total"] = int(len(aug_raw))
    summary["aug_real_rows"] = int((~marked["is_synthetic"]).sum())
    train_raw = pd.concat([real_frame, syn], ignore_index=True)
    return train_raw, summary


def _rows_for_db(run_id: int, splits, result) -> list[dict]:  # type: ignore[no-untyped-def]
    out = []
    for split in ("val", "test"):
        scores = result.scores.get(split)
        if scores is None:
            continue
        df = getattr(splits, split)
        alert = (scores >= (result.threshold if result.threshold is not None else np.inf)) & ~df["in_event"].to_numpy(bool)
        y = df["y"].to_numpy(int)
        obs = df["observable"].to_numpy(bool)
        for i, row in enumerate(df.itertuples(index=False)):
            out.append(
                {
                    "run_id": run_id,
                    "split": split,
                    "sensor_code": str(row.sensor_code),
                    "gas": str(row.gas),
                    "ts": row.ts.to_pydatetime(),
                    "score": None if not np.isfinite(scores[i]) else float(scores[i]),
                    "alert": bool(alert[i]),
                    "y_true": int(y[i]) if obs[i] else None,
                    "in_event": bool(row.in_event),
                }
            )
    return out


def _clean(obj):  # type: ignore[no-untyped-def]
    """JSON válido para jsonb: numpy -> float y NaN/inf -> null."""

    def _fix(v):  # type: ignore[no-untyped-def]
        if isinstance(v, dict):
            return {k: _fix(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [_fix(x) for x in v]
        if isinstance(v, float) and not np.isfinite(v):
            return None
        return v

    raw = json.loads(json.dumps(obj, default=lambda v: float(v) if isinstance(v, np.floating) else str(v)))
    return _fix(raw)


def save_db(url: str, batch: str, variant: str, splits, results, data_summary: dict, run_ids: dict) -> int:  # type: ignore[no-untyped-def]
    from sqlalchemy import create_engine, text

    engine = create_engine(url)
    n = 0
    with engine.begin() as conn:
        for r in results:
            if r.name.startswith("xgboost_variante_B"):
                continue
            rid = conn.execute(
                text(
                    "INSERT INTO public.lab_model_runs (batch, dataset_variant, model, status, reason, threshold, "
                    "metrics_val, metrics_test, metrics_test_by_gas, params, data_summary, mlflow_run_id) VALUES "
                    "(:batch, :variant, :model, :status, :reason, :thr, CAST(:mv AS jsonb), CAST(:mt AS jsonb), "
                    "CAST(:mg AS jsonb), CAST(:p AS jsonb), CAST(:ds AS jsonb), :mlf) RETURNING id"
                ),
                {
                    "batch": batch,
                    "variant": variant,
                    "model": r.name,
                    "status": r.status,
                    "reason": r.reason,
                    "thr": r.threshold,
                    "mv": json.dumps(_clean(r.val)),
                    "mt": json.dumps(_clean(r.test)),
                    "mg": json.dumps(_clean(r.test_by_gas)),
                    "p": json.dumps(_clean(r.params)),
                    "ds": json.dumps(_clean(data_summary)),
                    "mlf": run_ids.get(r.name),
                },
            ).scalar_one()
            rows = _rows_for_db(rid, splits, r)
            if rows:
                conn.execute(
                    text(
                        "INSERT INTO public.lab_predictions (run_id, split, sensor_code, gas, ts, score, alert, y_true, in_event) "
                        "VALUES (:run_id, :split, :sensor_code, :gas, :ts, :score, :alert, :y_true, :in_event)"
                    ),
                    rows,
                )
                n += len(rows)
    return n


def render(batch: str, uri: str, out: dict) -> str:
    def f(v, nd=3):  # type: ignore[no-untyped-def]
        return "—" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))

    s = out["aumentado"]["data_summary"]
    lines = [
        "# Aviso anticipado: entrenamiento con datos reales vs con data augmentation",
        "",
        f"Generado: `{batch}` · MLflow `{uri}` · experimento `{tew.EXPERIMENT}` (tag `dataset_variant`)",
        "",
        "Validación (2025-10/11) y prueba (2025-12) son las **mismas lecturas reales** en las dos variantes; "
        "solo cambia el conjunto de entrenamiento. El umbral de decisión se elige en la validación real.",
        "",
        "## Filas sintéticas",
        "",
        f"- Dataset `_24m`: {s['aug_rows_total']} filas, {s['aug_real_rows']} reales y {s['synthetic_total']} sintéticas.",
        f"- Excluidas por mes destino en validación/prueba o después: {s['excluded_target_in_eval']}.",
        f"- Excluidas por mes origen en validación/prueba (copias de lo evaluado): {s['excluded_source_in_eval']}.",
        f"- Excluidas sin bloque en el manifiesto: {s['excluded_no_manifest_block']}.",
        f"- Excluidas por chocar en hora con una lectura real: {s['excluded_clash_with_real']}.",
        f"- **Usadas en el entrenamiento: {s['synthetic_used_in_training']}** (más las lecturas reales de entrenamiento).",
        "",
        "## Prueba final (2025-12, lecturas reales)",
        "",
        "Metas: recall ≥ 0.95, precisión ≥ 0.90, F1 ≥ 0.92, anticipación ≥ 5 min.",
        "",
        "| Modelo | Entrenado con | Precisión | Recall | F1 | Anticipación media (min) | Avisos (% lecturas) | Cumple metas |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for name in MAIN_MODELS:
        for variant in ("real", "aumentado"):
            r = out[variant]["results"].get(name)
            if not r:
                continue
            if r["status"] == "no evaluado":
                lines.append(f"| {tew.LABELS.get(name, name)} | {variant} | — | — | — | — | — | no evaluado: {r['reason']} |")
                continue
            m = r["test"]
            g = meets_goals(m)
            ok = ", ".join(k for k, v in g.items() if v) or "ninguna"
            verdict = "sí" if all(g.values()) else f"no (cumple: {ok})"
            lines.append(
                f"| {tew.LABELS.get(name, name)} | {variant} | {f(m['precision_alert'])} | {f(m['recall_event'])} | "
                f"{f(m['f1_event'])} | {f(m['lead_mean_min'], 1)} | {100 * m['alert_rate']:.0f} % | {verdict} |"
            )
    lines += ["", "## AUC por fila (validación / prueba)", "", "| Modelo | Real | Aumentado |", "|---|---|---|"]
    for name in MAIN_MODELS:
        cells = []
        for variant in ("real", "aumentado"):
            r = out[variant]["results"].get(name)
            cells.append("—" if not r or not r.get("test") else f"{f(r['val'].get('row_auc'))} / {f(r['test'].get('row_auc'))}")
        lines.append(f"| {tew.LABELS.get(name, name)} | {cells[0]} | {cells[1]} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-db", action="store_true")
    ap.add_argument("--no-mlflow", action="store_true")
    ap.add_argument("--no-lstm", action="store_true")
    args = ap.parse_args()
    batch = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    real = tew.load_raw()
    train_aug, summary = augmented_training_frame(real)
    print("filas sintéticas:", summary, flush=True)
    out: dict = {}
    uri = "no registrado"
    for variant, train_raw in (("real", None), ("aumentado", train_aug)):
        print(f"== {variant} ==", flush=True)
        splits, results = run_all(real, include_lstm=not args.no_lstm, train_raw=train_raw)
        ds = summary if variant == "aumentado" else {"synthetic_used_in_training": 0}
        ds = {**ds, "n_train_rows": int(len(splits.train)), "n_train_fit": int(len(splits.train_fit)),
              "n_train_positive": int(splits.train_fit["y"].sum())}
        run_ids: dict = {}
        if not args.no_mlflow:
            run_ids = tew.log_mlflow(results, splits, batch, extra_tags={"dataset_variant": variant, "lab_batch": batch})
            uri = tew.LAST_URI
        if not args.no_db:
            url = os.environ.get("DATABASE_URL")
            if not url:
                raise SystemExit("falta DATABASE_URL para guardar en la base (o usa --no-db)")
            n = save_db(url, batch, variant, splits, results, ds, run_ids)
            print(f"{variant}: {n} predicciones guardadas", flush=True)
        out[variant] = {
            "data_summary": ds,
            "results": {
                r.name: {"status": r.status, "reason": r.reason, "threshold": r.threshold, "val": r.val, "test": r.test}
                for r in results
            },
        }
    out["aumentado"]["data_summary"] = {**summary, **out["aumentado"]["data_summary"]}
    OUT_MD.write_text(render(batch, uri, out), encoding="utf-8")
    OUT_JSON.write_text(json.dumps(_clean({"batch": batch, **out}), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK → {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
