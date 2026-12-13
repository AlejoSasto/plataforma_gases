"""Rasgos causales para el aviso anticipado.

Regla sin fuga: toda ventana móvil (media, máximo, desviación, retardos,
eventos previos) se calcula sobre la serie desplazada un paso (shift(1)), así
que en t solo usa lecturas ESTRICTAMENTE anteriores a t, dentro del mismo tramo.

La lectura de t sí se usa, pero solo en CURRENT_FEATURES: es lo que el
instrumento muestra en el instante en que se emite el aviso y la etiqueta mira
5–10 min hacia adelante, así que no contiene la respuesta. Las filas que ya
están en evento en t se excluyen del entrenamiento y de la evaluación.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WINDOWS: tuple[int, ...] = (3, 6, 12)
NO_EVENT_MINUTES = 720.0

CURRENT_FEATURES: tuple[str, ...] = ("prox_now", "delta_now", "dt_prev")
PAST_FEATURES: tuple[str, ...] = (
    "lag1",
    "lag2",
    "lag3",
    *(f"{stat}_{w}" for w in WINDOWS for stat in ("mean", "max", "std")),
    "slope_prev",
    "n_prev",
    "dt_mean_prev",
    "events_prev_12",
    "min_since_event",
)
# Sin identidad del gas ni hora del día: en validación (2025-10/11) bajaban el
# AUC de XGBoost de ~0,51 a 0,38, porque el entrenamiento (2024-11) está dominado
# por H2S y el patrón de gas/hora de una campaña no se traslada a la siguiente.
# La cercanía al umbral ya pone a todos los gases en la misma escala.
FEATURES: tuple[str, ...] = (*CURRENT_FEATURES, *PAST_FEATURES)
# Restricción monótona (+1) para XGBoost: más cerca del umbral, más riesgo.
MONOTONE_UP: frozenset[str] = frozenset(
    {"prox_now", "lag1", "lag2", "lag3", *(f"{s}_{w}" for w in WINDOWS for s in ("mean", "max"))}
)


def _segment_features(g: pd.DataFrame) -> pd.DataFrame:
    p = g["prox"].astype(float)
    t = g["t_min"].astype(float)
    ev = g["in_event"].astype(float)
    past = p.shift(1)  # solo lecturas anteriores a t
    out = pd.DataFrame(index=g.index)
    out["prox_now"] = p
    out["delta_now"] = p - past
    out["dt_prev"] = t - t.shift(1)
    out["lag1"] = past
    out["lag2"] = p.shift(2)
    out["lag3"] = p.shift(3)
    for w in WINDOWS:
        roll = past.rolling(w, min_periods=1)
        out[f"mean_{w}"] = roll.mean()
        out[f"max_{w}"] = roll.max()
        out[f"std_{w}"] = roll.std(ddof=0)
    out["slope_prev"] = (past - p.shift(3)) / 2.0
    out["n_prev"] = np.minimum(np.arange(len(g)), 12)
    out["dt_mean_prev"] = (t.shift(1) - t.shift(4)) / 3.0
    out["events_prev_12"] = ev.shift(1).rolling(12, min_periods=1).sum()
    last_ev_t = t.where(ev > 0).shift(1).ffill()
    out["min_since_event"] = (t - last_ev_t).clip(upper=NO_EVENT_MINUTES)
    return out


def build_features(series: pd.DataFrame) -> pd.DataFrame:
    """Devuelve `series` con las columnas FEATURES añadidas (mismo índice)."""
    parts = [_segment_features(g) for _, g in series.groupby("segment", sort=False)]
    feats = pd.concat(parts).reindex(series.index)
    feats["min_since_event"] = feats["min_since_event"].fillna(NO_EVENT_MINUTES)
    feats["n_prev"] = feats["n_prev"].fillna(0)
    out = series.copy()
    for col in FEATURES:
        out[col] = feats[col].astype(float)
    return out
