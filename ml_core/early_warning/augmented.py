"""Conjunto de entrenamiento aumentado sin fuga hacia validación y prueba.

El dataset `Procesamiento_de_Datos_24m.csv` clona bloques de meses reales en
meses sin datos (legacy/augmentation_manifest.json: mes origen → mes destino,
por sensor y gas). Para entrenar con él sin inflar la evaluación:

- Se identifican las filas sintéticas: las que no están en el consolidado real
  (sensor, gas, hora y lectura).
- Se descarta todo bloque sintético cuyo mes DESTINO cae en validación o prueba
  (o después): no entra nada en el periodo evaluado.
- Se descarta todo bloque sintético cuyo mes ORIGEN es un mes de validación o
  prueba: serían copias de las lecturas con que se evalúa.
- Se descartan filas sintéticas sin bloque en el manifiesto (origen desconocido)
  y las que chocan en hora con una lectura real del mismo sensor.

Validación y prueba siguen siendo las mismas lecturas reales.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

EVAL_START_MONTH = "2025-10"  # primer mes de validación (pliegues G1)
KEY = ["Sensor", "Descripción", "Tiempo de Inicio", "Leyendo"]


def load_manifest(path: Path | str) -> pd.DataFrame:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    blocks = pd.DataFrame(data.get("synthetic_blocks") or [])
    if blocks.empty:
        return pd.DataFrame(columns=["target_month", "sensor", "gas", "source_month"])
    return blocks[["target_month", "sensor", "gas", "source_month"]].drop_duplicates(["target_month", "sensor", "gas"])


def mark_synthetic(aug: pd.DataFrame, real: pd.DataFrame, manifest: pd.DataFrame) -> pd.DataFrame:
    """Añade is_synthetic, target_month y source_month a las filas del dataset aumentado."""
    out = aug.copy()
    left = out[KEY].astype(str)
    right = real[KEY].astype(str).drop_duplicates()
    merged = left.merge(right, on=KEY, how="left", indicator=True)
    out["is_synthetic"] = (merged["_merge"] == "left_only").to_numpy()
    out["target_month"] = pd.to_datetime(out["Tiempo de Inicio"], errors="coerce").dt.strftime("%Y-%m")
    keyed = out[["target_month", "Sensor", "Gas"]].merge(
        manifest.rename(columns={"sensor": "Sensor", "gas": "Gas"}),
        on=["target_month", "Sensor", "Gas"],
        how="left",
    )
    out["source_month"] = keyed["source_month"].to_numpy()
    out.loc[~out["is_synthetic"], "source_month"] = None
    return out


def training_rows(
    marked: pd.DataFrame, *, eval_start_month: str = EVAL_START_MONTH
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Filas sintéticas admitidas al entrenamiento y el conteo de las descartadas."""
    syn = marked[marked["is_synthetic"]]
    no_block = syn["source_month"].isna()
    target_eval = syn["target_month"] >= eval_start_month
    source_eval = syn["source_month"].fillna("") >= eval_start_month
    keep = ~(no_block | target_eval | source_eval)
    summary = {
        "synthetic_total": int(len(syn)),
        "excluded_target_in_eval": int(target_eval.sum()),
        "excluded_source_in_eval": int((source_eval & ~target_eval).sum()),
        "excluded_no_manifest_block": int((no_block & ~target_eval & ~source_eval).sum()),
    }
    kept = syn[keep]
    summary["synthetic_kept"] = int(len(kept))
    return kept, summary
