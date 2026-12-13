"""Evento normativo, cercanía al umbral y etiqueta desplazada al futuro.

Evento en t: la lectura de t supera cualquier umbral normativo de su gas
(THRESHOLD_SEED, Decreto 1886). Se compara la lectura instantánea, como en el
diagnóstico G1 ("Leyendo" se trata como lectura del momento), también para los
umbrales definidos como TWA/STEL: es la misma convención que usan los
episodios de reports/diagnostico.

Etiqueta y(t) = 1 si hay al menos una lectura en evento del mismo sensor y gas,
dentro del mismo tramo continuo, con marca de tiempo en [t + LEAD_MIN, t + LEAD_MAX].
Es decir: el aviso emitido en t sirve si el evento ocurre entre 5 y 10 minutos
después. La fila es "observable" si existe alguna lectura en esa ventana; sin
lecturas no se sabe si hubo evento y la fila no entra al entrenamiento.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml_core.domain.thresholds import THRESHOLD_SEED, ThresholdSpec, is_violation

LEAD_MIN = 5.0
LEAD_MAX = 10.0
# Un hueco mayor que esto parte la serie en tramos: no se arrastran ventanas
# móviles ni etiquetas a través de días sin lecturas.
SEGMENT_GAP_MIN = 30.0
PRECISION_HORIZON_MIN = 10.0

GASES: tuple[str, ...] = ("CH4", "CO", "CO2", "H2S", "NO2", "O2")


def specs_for(gas: str) -> list[ThresholdSpec]:
    return [s for s in THRESHOLD_SEED if s.gas_code == gas]


def event_flags(values: np.ndarray, gas: str) -> np.ndarray:
    specs = specs_for(gas)
    vals = np.asarray(values, dtype=float)
    out = np.zeros(vals.size, dtype=bool)
    for spec in specs:
        out |= np.array([is_violation(float(v), spec) for v in vals], dtype=bool)
    return out


def proximity(values: np.ndarray, gas: str) -> np.ndarray:
    """Cercanía al umbral normativo más cercano: 1.0 = en el umbral, >1 = superado.

    Por encima: valor / umbral. Por debajo (O2 19,5 %): umbral / valor.
    Hace comparables gases con escalas muy distintas.
    """
    vals = np.asarray(values, dtype=float)
    specs = specs_for(gas)
    if not specs:
        return np.zeros(vals.size)
    ratios = []
    for spec in specs:
        if spec.direction == "below":
            ratios.append(spec.value / np.clip(vals, 0.1, None))
        else:
            ratios.append(np.clip(vals, 0.0, None) / spec.value)
    return np.max(np.vstack(ratios), axis=0)


def assign_segments(t_min: np.ndarray, gap_min: float = SEGMENT_GAP_MIN) -> np.ndarray:
    """Id de tramo continuo para una serie ordenada por tiempo (minutos)."""
    t = np.asarray(t_min, dtype=float)
    if t.size == 0:
        return np.zeros(0, dtype=int)
    breaks = np.concatenate([[False], np.diff(t) > gap_min])
    return np.cumsum(breaks).astype(int)


def future_event_label(
    t_min: np.ndarray,
    in_event: np.ndarray,
    *,
    lead_min: float = LEAD_MIN,
    lead_max: float = LEAD_MAX,
) -> tuple[np.ndarray, np.ndarray]:
    """(y, observable) para UN tramo ordenado por tiempo.

    y[i] = hay evento en [t_i + lead_min, t_i + lead_max].
    observable[i] = hay alguna lectura en esa ventana.
    """
    t = np.asarray(t_min, dtype=float)
    ev = np.asarray(in_event, dtype=bool)
    cs = np.concatenate([[0], np.cumsum(ev.astype(int))])
    lo = np.searchsorted(t, t + lead_min, side="left")
    hi = np.searchsorted(t, t + lead_max, side="right")
    observable = hi > lo
    y = (cs[hi] - cs[lo]) > 0
    return y.astype(np.int8), observable


def prepare_series(df: pd.DataFrame) -> pd.DataFrame:
    """Columnas: series_id, sensor_code, gas, ts, t_min, value, segment, in_event, prox, y, observable.

    Entrada mínima: sensor_code, gas (código canónico), ts, value (unidad canónica).
    """
    work = df[["sensor_code", "gas", "ts", "value"]].copy()
    work = work[work["gas"].isin(GASES)]
    work["ts"] = pd.to_datetime(work["ts"], utc=True)
    work["value"] = pd.to_numeric(work["value"], errors="coerce")
    work = work.dropna(subset=["ts", "value"])
    work["series_id"] = work["sensor_code"].astype(str) + "|" + work["gas"].astype(str)
    work = work.sort_values(["series_id", "ts"]).drop_duplicates(["series_id", "ts"], keep="last")
    work = work.reset_index(drop=True)
    epoch = pd.Timestamp("2020-01-01", tz="UTC")
    work["t_min"] = (work["ts"] - epoch).dt.total_seconds() / 60.0

    parts = []
    for sid, g in work.groupby("series_id", sort=False):
        g = g.copy()
        gas = str(g["gas"].iloc[0])
        g["segment"] = [f"{sid}#{k}" for k in assign_segments(g["t_min"].to_numpy())]
        g["in_event"] = event_flags(g["value"].to_numpy(), gas)
        g["prox"] = proximity(g["value"].to_numpy(), gas)
        ys, obs = [], []
        for _, s in g.groupby("segment", sort=False):
            y, o = future_event_label(s["t_min"].to_numpy(), s["in_event"].to_numpy())
            ys.append(pd.Series(y, index=s.index))
            obs.append(pd.Series(o, index=s.index))
        g["y"] = pd.concat(ys)
        g["observable"] = pd.concat(obs)
        parts.append(g)
    out = pd.concat(parts).sort_values(["series_id", "ts"]).reset_index(drop=True)
    return out
