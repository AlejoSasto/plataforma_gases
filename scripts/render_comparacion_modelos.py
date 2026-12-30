"""Informe de scripts/compare_models_real_vs_aumentado.py: un JSON por entrenamiento → tabla en Markdown.

  python scripts/render_comparacion_modelos.py carpeta
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "thesis" / "comparacion_modelos_real_aumentado"
NAMES = {
    "avisar_siempre": "Avisar siempre (referencia)",
    "persistencia": "Persistencia",
    "ets": "ETS (Holt)",
    "xgboost": "XGBoost",
    "random_forest": "Random Forest",
    "lstm": "LSTM (recurrente)",
    "gru": "GRU (recurrente)",
    "cnn1d": "CNN 1D",
    "transformer": "Transformer",
}
VARIANTS = ("real", "aumentado", "variado")


def cell(rows: list[dict], key: str, nd: int = 2, split: str = "test") -> str:
    vals = [r[split].get(key) for r in rows]
    vals = [v for v in vals if v is not None]
    if not vals:
        return "—"
    mean = f"{np.mean(vals):.{nd}f}"
    return f"{mean} ± {np.std(vals, ddof=1):.{nd}f}" if len(vals) > 1 else mean


def main(folder: Path) -> None:
    data = {v: json.loads((folder / f"{v}.json").read_text(encoding="utf-8")) for v in VARIANTS}
    n = max(sum(r["model"] == "lstm" for r in d["rows"]) for d in data.values())
    lines = [
        "# Todos los modelos: datos reales, meses clonados y copias con variaciones",
        "",
        "Unidades oficiales del Decreto 1886. El umbral se elige en 2025-10/11 y la prueba es 2025-12, siempre con",
        f"las mismas lecturas reales ({data['real']['data']['test_rows']} lecturas, 17 episodios). Las redes se repitieron {n} veces con semillas",
        "distintas: se muestra media ± desviación. Etiqueta: evento entre 5 y 10 minutos después.",
        "",
        "## Con qué se entrenó",
        "",
        "| Entrenamiento | Filas | Ejemplos de peligro | De ellos, distintos |",
        "|---|---:|---:|---:|",
    ]
    label = {"real": "Real", "aumentado": "Aumentado (meses clonados)", "variado": "Copias con variaciones"}
    for v in VARIANTS:
        d = data[v]["data"]
        lines.append(f"| {label[v]} | {d['train_rows']} | {d['train_positive']} | {d['train_positive_distinct']} |")
    for key, title, nd in (
        ("f1_event", "F1 por episodio", 3),
        ("recall_event", "Episodios avisados a tiempo (recall)", 2),
        ("precision_alert", "Precisión de los avisos", 2),
        ("alert_rate", "Proporción de lecturas con aviso", 2),
        ("row_auc", "AUC por lectura (0,5 = azar; no depende del umbral)", 3),
        ("row_ap", f"Precisión media por lectura (azar = {data['real']['rows'][1]['test']['row_base_rate']:.3f})", 3),
        ("lead_mean_min", "Anticipación media, minutos", 1),
    ):
        lines += ["", f"## {title}", "", "| Modelo | Real | Aumentado | Con variaciones |", "|---|---:|---:|---:|"]
        for m in NAMES:
            cells = [cell([r for r in data[v]["rows"] if r["model"] == m], key, nd) for v in VARIANTS]
            lines.append(f"| {NAMES[m]} | {' | '.join(cells)} |")
    lines += [
        "",
        "## Diferencia del aumento en las redes (F1 aumentado − real)",
        "",
        "| Red | Clonado − real | Variado − real |",
        "|---|---:|---:|",
    ]
    rng = np.random.default_rng(0)
    for m in ("lstm", "gru", "cnn1d", "transformer"):
        f1 = {v: np.array([r["test"]["f1_event"] for r in data[v]["rows"] if r["model"] == m]) for v in VARIANTS}
        cells = []
        for v in ("aumentado", "variado"):
            diffs = [
                rng.choice(f1[v], f1[v].size).mean() - rng.choice(f1["real"], f1["real"].size).mean() for _ in range(5000)
            ]
            lo, hi = np.percentile(diffs, [2.5, 97.5])
            cells.append(f"{f1[v].mean() - f1['real'].mean():+.3f} [{lo:+.3f}, {hi:+.3f}]")
        lines.append(f"| {NAMES[m]} | {cells[0]} | {cells[1]} |")
    lines += [
        "",
        "Entre corchetes, intervalo del 95 % según las semillas. No incluye la incertidumbre de tener solo 17",
        "episodios de prueba: un episodio más o menos cambia el recall en 6 puntos.",
        "",
        "## Límites",
        "",
        "- Los meses clonados que caen en validación o prueba, o que copian esos meses, se excluyen. Usarlos inflaría el resultado.",
        "- «Con variaciones» es un ensayo con parámetros fijados de antemano (magnitud ±20 %, ruido 5 %, ritmo ±15 %).",
        "- Las corridas de septiembre (GRU con F1 0,45) contaban por lectura, no por episodio, y no son comparables.",
        "",
    ]
    OUT.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")
    OUT.with_suffix(".json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
