"""Entrena y evalúa el aviso anticipado (XGBoost, bosque aleatorio, ETS, persistencia, LSTM).

Uso:
  python scripts/train_early_warning.py              # CSV consolidado, registra en MLflow
  python scripts/train_early_warning.py --no-lstm
  python scripts/train_early_warning.py --no-mlflow

Salidas: reports/thesis/aviso_anticipado.md y reports/thesis/aviso_anticipado.json
MLflow: experimento "vigia-aviso-anticipado" (MLFLOW_TRACKING_URI; si el servidor
no responde, file store ./mlruns).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if "--no-lstm" not in sys.argv:
    # En Windows, tensorflow falla al cargar su DLL si pandas/sklearn/mlflow
    # se importaron antes (conflicto de runtime). Se importa primero.
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
    try:
        import tensorflow  # noqa: F401
    except Exception:  # noqa: BLE001
        pass

import pandas as pd  # noqa: E402

from ml_core.data_io import load_processed_csv  # noqa: E402
from ml_core.early_warning.labels import LEAD_MAX, LEAD_MIN, PRECISION_HORIZON_MIN, SEGMENT_GAP_MIN  # noqa: E402
from ml_core.early_warning.pipeline import GOALS, TRAIN_END, VAL_END, meets_goals, run_all  # noqa: E402

CONSOLIDADO = ROOT / "data" / "processed" / "Procesamiento_de_Datos.csv"
OUT_DIR = ROOT / "reports" / "thesis"
EXPERIMENT = "vigia-aviso-anticipado"
LAST_URI = "no registrado"

LABELS = {
    "persistencia": "Persistencia (pura)",
    "persistencia_umbral_val": "Persistencia (cercanía, umbral en val.)",
    "ets": "ETS Holt (pura: pronóstico 6/12 min ≥ umbral)",
    "ets_umbral_val": "ETS Holt (umbral en val.)",
    "xgboost": "XGBoost",
    "random_forest": "Random Forest",
    "lstm": "LSTM",
    "xgboost_variante_B_incluye_en_evento": "XGBoost variante B (incluye filas en evento)",
}


def to_model_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Esquema processed → sensor_code, gas, ts, value (unidad canónica)."""
    from ml_core.diagnosis import prepare_frame

    # El catálogo de gases se hidrata desde la base al arrancar la app; aquí se
    # canonicaliza con la columna Descripción (CO, O2, LEL(CH4), NO2, …).
    raw = raw.assign(gas=raw["Descripción"])
    df = prepare_frame(raw)
    return df.rename(columns={"tiempo_inicio": "ts", "value_canonical": "value"})[["sensor_code", "gas", "ts", "value"]]


def load_raw() -> pd.DataFrame:
    return to_model_frame(load_processed_csv(CONSOLIDADO))


def _tracking_uri() -> str:
    uri = os.environ.get("MLFLOW_TRACKING_URI")
    if not uri:
        env = ROOT / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("MLFLOW_TRACKING_URI="):
                    uri = line.split("=", 1)[1].strip()
    if uri and uri.startswith("http"):
        try:
            urllib.request.urlopen(uri.rstrip("/") + "/health", timeout=3)
            return uri
        except Exception:  # noqa: BLE001
            pass
    return (ROOT / "mlruns").resolve().as_uri()


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        return "?"


def log_mlflow(results, splits, batch: str, extra_tags: dict[str, str] | None = None) -> dict[str, str]:
    """Registra cada modelo; devuelve {modelo: run_id}. El URI queda en LAST_URI."""
    import mlflow

    uri = _tracking_uri()
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(EXPERIMENT)
    global LAST_URI
    LAST_URI = uri
    run_ids: dict[str, str] = {}
    for r in results:
        with mlflow.start_run(run_name=r.name):
            mlflow.set_tags(
                {
                    "batch": batch,
                    "git_sha": _git_sha(),
                    "status": r.status,
                    "reason": r.reason[:250],
                    "etiqueta": f"evento en [t+{LEAD_MIN:g}, t+{LEAD_MAX:g}] min, sin filas en evento en t",
                    "dataset_variant": "real",
                    **(extra_tags or {}),
                }
            )
            run_ids[r.name] = mlflow.active_run().info.run_id
            params = {
                "model": r.name,
                "lead_min": LEAD_MIN,
                "lead_max": LEAD_MAX,
                "precision_horizon_min": PRECISION_HORIZON_MIN,
                "segment_gap_min": SEGMENT_GAP_MIN,
                "train_end": TRAIN_END.date().isoformat(),
                "val_end": VAL_END.date().isoformat(),
                "n_train_fit": len(splits.train_fit),
                "n_val_fit": len(splits.val_fit),
                "decision_threshold": r.threshold,
            }
            params.update({f"hp_{k}": v for k, v in list(r.params.items())[:60]})
            mlflow.log_params({k: str(v)[:250] for k, v in params.items()})
            for prefix, block in (("val", r.val), ("test", r.test), ("test_refit", r.test_refit)):
                for k, v in block.items():
                    if isinstance(v, (int, float)) and v is not None:
                        mlflow.log_metric(f"{prefix}_{k}", float(v))
            for gas, block in r.test_by_gas.items():
                for k, v in block.items():
                    if isinstance(v, (int, float)) and v is not None:
                        mlflow.log_metric(f"test_{gas}_{k}", float(v))
            mlflow.log_metric("train_seconds", r.seconds)
            mlflow.log_dict(
                {"val": r.val, "test": r.test, "test_by_gas": r.test_by_gas, "test_refit": r.test_refit, **r.extra},
                "aviso_anticipado_metricas.json",
            )
    return run_ids


def _fmt(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def render_markdown(results, splits, uri: str, batch: str) -> str:
    s = splits
    n_ep = {k: int(build_n_episodes(d)) for k, d in (("train", s.train), ("val", s.val), ("test", s.test))}
    lines = [
        "# Aviso anticipado: comparación de modelos",
        "",
        f"Generado: `{batch}` · commit base `{_git_sha()}` · MLflow `{uri}` · experimento `{EXPERIMENT}`",
        "",
        "## Qué se mide",
        "",
        "- **Evento**: una lectura supera un umbral normativo de su gas (Decreto 1886, `THRESHOLD_SEED`), comparando la lectura del momento (convención del diagnóstico G1).",
        f"- **Etiqueta** y(t)=1 si hay evento del mismo sensor y gas en **[t+{LEAD_MIN:g}, t+{LEAD_MAX:g}] min**. "
        "Las filas que ya están en evento en t se excluyen del entrenamiento y la evaluación (no se premia la persistencia trivial).",
        f"- **Sin fuga**: medias, máximos, desviaciones y retardos usan `shift(1)` (solo lecturas anteriores a t) dentro de tramos continuos (huecos > {SEGMENT_GAP_MIN:g} min cortan la serie). La lectura de t solo entra como `prox_now`/`delta_now`.",
        f"- **Split temporal** (pliegues G1): entrenamiento < {TRAIN_END.date()}, validación hasta {VAL_END.date()} (umbral de decisión, parada temprana), prueba final 2025-12. Embargo de {LEAD_MAX:g} min antes de cada corte.",
        f"- **Recall de eventos**: episodios con un aviso emitido entre {LEAD_MAX:g} y {LEAD_MIN:g} min antes del inicio / todos los episodios. "
        f"**Precisión de avisos**: avisos seguidos de evento en ≤{PRECISION_HORIZON_MIN:g} min. **Anticipación**: desde el primer aviso de la racha que cubre el episodio.",
        "",
        f"Filas: entrenamiento {len(s.train)} ({len(s.train_fit)} usadas, {int(s.train_fit['y'].sum())} positivas), "
        f"validación {len(s.val)}, prueba {len(s.test)}. Episodios: entrenamiento {n_ep['train']}, validación {n_ep['val']}, prueba {n_ep['test']}.",
        "",
        "## Resultado en la prueba final (2025-12)",
        "",
        f"Metas: recall ≥ {GOALS['recall_event']}, precisión ≥ {GOALS['precision_alert']}, F1 ≥ {GOALS['f1_event']}, anticipación ≥ {LEAD_MIN:g} min (ventana 5–10).",
        "",
        "| Modelo | Precisión | Recall | F1 | Anticipación media (min) | Mediana (min) | Avisos (% filas) | Episodios avisados | Cumple metas |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in results:
        if r.name.startswith("xgboost_variante_B") or r.status == "no evaluado":
            continue
        m = r.test
        g = meets_goals(m)
        flags = ", ".join(k for k, ok in g.items() if ok) or "ninguna"
        verdict = "sí" if all(g.values()) else f"no (cumple: {flags})"
        lines.append(
            f"| {LABELS.get(r.name, r.name)} | {_fmt(m['precision_alert'])} | {_fmt(m['recall_event'])} | {_fmt(m['f1_event'])} | "
            f"{_fmt(m['lead_mean_min'], 1)} | {_fmt(m['lead_median_min'], 1)} | {m['n_alerts']} ({100 * m['alert_rate']:.0f} %) | {m['hits']}/{m['n_episodes']} | {verdict} |"
        )
    for r in results:
        if r.status == "no evaluado":
            lines.append(f"| {LABELS.get(r.name, r.name)} | — | — | — | — | — | — | — | no evaluado: {r.reason} |")
    lines += [
        "",
        "## Detalle",
        "",
        "| Modelo | Umbral decisión | Recall anticipables | AUC fila val | AUC fila test | P fila | R fila | F1 fila | Val F1 eventos | Test F1 (reajuste train+val) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        if r.status == "no evaluado":
            continue
        m = r.test
        lines.append(
            f"| {LABELS.get(r.name, r.name)} | {_fmt(r.threshold, 4)} | {_fmt(m.get('recall_anticipable'))} | "
            f"{_fmt(r.val.get('row_auc'))} | {_fmt(m.get('row_auc'))} | "
            f"{_fmt(m.get('row_precision'))} | {_fmt(m.get('row_recall'))} | {_fmt(m.get('row_f1'))} | "
            f"{_fmt(r.val.get('f1_event'))} | {_fmt(r.test_refit.get('f1_event'))} |"
        )
    lines += [
        "",
        "La variante B entrena y evalúa incluyendo filas que ya están en evento en t (como el esquema anterior): "
        "su F1 por fila alto viene de reconocer que el evento sigue, no de anticiparlo. Se deja solo como referencia.",
        "",
        "## Por gas (prueba final)",
        "",
        "| Modelo | Gas | Episodios | Avisados | Recall | Avisos | Precisión | F1 | Anticipación media |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        if r.name not in {"xgboost", "random_forest", "lstm", "ets_umbral_val", "persistencia_umbral_val"}:
            continue
        for gas, m in sorted(r.test_by_gas.items()):
            lines.append(
                f"| {LABELS.get(r.name, r.name)} | {gas} | {m['n_episodes']} | {m['hits']} | {_fmt(m['recall_event'])} | "
                f"{m['n_alerts']} | {_fmt(m['precision_alert'])} | {_fmt(m['f1_event'])} | {_fmt(m['lead_mean_min'], 1)} |"
            )
    lines += [
        "",
        "CH4: casi sin episodios en todo el histórico (2 inicios, ninguno en la prueba final); no hay soporte para medir el aviso de metano.",
        "",
    ]
    lines += _conclusions(results)
    imp = next((r.extra.get("importances") for r in results if r.name == "xgboost"), None)
    if imp:
        lines += ["## Rasgos más usados (XGBoost)", ""]
        for k, v in list(imp.items())[:10]:
            lines.append(f"- `{k}`: {v:.3f}")
        lines.append("")
    lines += [
        "## Cómo reproducir",
        "",
        "```",
        "python scripts/train_early_warning.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def _conclusions(results) -> list[str]:
    evaluated = [r for r in results if r.status == "evaluado" and r.test]
    by = {r.name: r for r in results}
    best = max(evaluated, key=lambda r: r.test["f1_event"])
    any_ok = [r.name for r in evaluated if all(meets_goals(r.test).values())]
    out = ["## Lectura de los resultados", ""]
    if any_ok:
        out.append(f"- Cumplen todas las metas: {', '.join(LABELS.get(n, n) for n in any_ok)}.")
    else:
        out.append("- **Ningún modelo cumple las metas** de recall, precisión y F1 en la prueba final.")
    out.append(
        f"- Mejor F1 de eventos: **{LABELS.get(best.name, best.name)}** ({best.test['f1_event']:.3f}, "
        f"precisión {best.test['precision_alert']:.3f}, recall {best.test['recall_event']:.3f}, "
        f"avisos en el {100 * best.test['alert_rate']:.0f} % de las lecturas)."
    )
    for name in ("xgboost", "random_forest"):
        r = by.get(name)
        if r and r.test:
            out.append(
                f"- {LABELS[name]}: AUC por fila {_fmt(r.val.get('row_auc'))} en validación y {_fmt(r.test.get('row_auc'))} en prueba "
                f"(0,5 = azar). El umbral elegido en validación termina avisando en el {100 * r.test['alert_rate']:.0f} % "
                "de las lecturas: su recall alto sale de avisar casi siempre, no de anticipar."
            )
    out += [
        "- Causa principal: cambio de régimen entre bloques. El entrenamiento (2024-11) es casi todo H2S; validación y prueba "
        "(2025-10 a 2025-12) son sobre todo O2 bajo y CO2 alto. Lo aprendido de una campaña no se traslada a la siguiente; "
        "la cercanía al umbral (persistencia/ETS) sí conserva señal (AUC ≈ 0,68–0,78), pero con poco recall.",
        "- La variante B muestra de dónde venía el 0,99 anterior: incluir lecturas que ya están en evento hace que el "
        "modelo solo tenga que reconocer que el evento sigue.",
        "- LSTM: es un clasificador Keras (tensorflow) sobre las últimas 12 lecturas, entrenado aquí. El adaptador LSTM "
        "de pronóstico de Vigía (`ml_core/forecasting/adapters/neural.py`) sigue sin poder evaluarse: necesita torch, "
        "que no está instalado, y la compuerta G1 (w=12) lo excluye por contexto mínimo 30.",
        "- Lo que más ayudaría: más meses con eventos de cada gas, marcar las pruebas funcionales (bump tests) para "
        "excluirlas, y validar con más de un bloque por gas.",
        "",
    ]
    return out


def build_n_episodes(df: pd.DataFrame) -> int:
    from ml_core.early_warning.metrics import build_event_index

    return int(build_event_index(df).onset_rows.size)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-lstm", action="store_true")
    ap.add_argument("--no-mlflow", action="store_true")
    args = ap.parse_args()

    batch = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    raw = load_raw()
    splits, results = run_all(raw, include_lstm=not args.no_lstm)
    uri = "no registrado"
    if not args.no_mlflow:
        log_mlflow(results, splits, batch)
        uri = LAST_URI
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "aviso_anticipado.md").write_text(render_markdown(results, splits, uri, batch), encoding="utf-8")
    payload = [
        {
            "model": r.name,
            "status": r.status,
            "reason": r.reason,
            "threshold": r.threshold,
            "params": {k: str(v) for k, v in r.params.items()},
            "val": r.val,
            "test": r.test,
            "test_by_gas": r.test_by_gas,
            "test_refit": r.test_refit,
            "goals": meets_goals(r.test) if r.test and "recall_event" in r.test else None,
        }
        for r in results
    ]
    (OUT_DIR / "aviso_anticipado.json").write_text(
        json.dumps(
            {"generated_at": batch, "mlflow": uri, "experiment": EXPERIMENT, "results": payload},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"OK → {OUT_DIR / 'aviso_anticipado.md'} · MLflow {uri}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
