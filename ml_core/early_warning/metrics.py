"""Métricas del aviso anticipado: por episodio y por fila.

Episodio: racha contigua de lecturas en evento dentro de un tramo de un
sensor y gas. Su inicio es la primera lectura de la racha.

- Recall de eventos: episodios con al menos un aviso emitido entre LEAD_MAX y
  LEAD_MIN minutos antes del inicio (anticipación de 5 a 10 min).
  Denominador: todos los episodios. También se informa el recall sobre los
  episodios "anticipables" (los que tienen alguna lectura sin evento en esa
  ventana; sin lectura no hay instante en que avisar).
- Precisión de avisos: avisos seguidos de una lectura en evento en
  (t, t + PRECISION_HORIZON_MIN].
- F1 de eventos: media armónica de las dos anteriores.
- Anticipación: para cada episodio avisado, minutos entre el primer aviso de la
  racha continua de avisos que lo cubre y el inicio del episodio.
- Por fila: precisión, recall y F1 de y(t) sobre filas observables sin evento en t.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from ml_core.early_warning.labels import LEAD_MAX, LEAD_MIN, PRECISION_HORIZON_MIN


@dataclass
class EventIndex:
    """Estructura precalculada para evaluar muchos umbrales rápido."""

    n_rows: int
    onset_rows: np.ndarray  # índice posicional del inicio
    onset_gas: np.ndarray
    onset_windows: list[np.ndarray]  # filas candidatas en [t_on-LEAD_MAX, t_on-LEAD_MIN]
    row_correct: np.ndarray  # un aviso en esta fila sería correcto
    candidate: np.ndarray  # fila sin evento en t
    prev_same_segment: np.ndarray  # la fila anterior es del mismo tramo
    t_min: np.ndarray
    gas: np.ndarray


def build_event_index(
    frame: pd.DataFrame,
    *,
    lead_min: float = LEAD_MIN,
    lead_max: float = LEAD_MAX,
    precision_horizon: float = PRECISION_HORIZON_MIN,
) -> EventIndex:
    """`frame` ordenado por serie y tiempo; usa segment, t_min, in_event, gas."""
    seg = frame["segment"].to_numpy()
    t = frame["t_min"].to_numpy(dtype=float)
    ev = frame["in_event"].to_numpy(dtype=bool)
    gas = frame["gas"].astype(str).to_numpy()
    n = len(frame)
    prev_same = np.concatenate([[False], seg[1:] == seg[:-1]])
    prev_ev = np.concatenate([[False], ev[:-1]]) & prev_same
    onsets = np.where(ev & ~prev_ev)[0]
    candidate = ~ev

    # Límites de tramo (posiciones) para búsquedas por tiempo.
    starts = np.where(~prev_same)[0]
    ends = np.concatenate([starts[1:], [n]])
    seg_of_row = np.repeat(np.arange(starts.size), ends - starts)

    windows: list[np.ndarray] = []
    for o in onsets:
        s, e = starts[seg_of_row[o]], o
        ts = t[s:e]
        lo = np.searchsorted(ts, t[o] - lead_max, side="left")
        hi = np.searchsorted(ts, t[o] - lead_min, side="right")
        idx = np.arange(s + lo, s + hi)
        windows.append(idx[candidate[idx]])

    row_correct = np.zeros(n, dtype=bool)
    cs = np.concatenate([[0], np.cumsum(ev.astype(int))])
    for k in range(starts.size):
        s, e = starts[k], ends[k]
        ts = t[s:e]
        lo = np.searchsorted(ts, ts, side="right")  # estrictamente después de t
        hi = np.searchsorted(ts, ts + precision_horizon, side="right")
        row_correct[s:e] = (cs[s + hi] - cs[s + lo]) > 0

    return EventIndex(
        n_rows=n,
        onset_rows=onsets,
        onset_gas=gas[onsets] if onsets.size else np.array([], dtype=str),
        onset_windows=windows,
        row_correct=row_correct,
        candidate=candidate,
        prev_same_segment=prev_same,
        t_min=t,
        gas=gas,
    )


def _f1(p: float, r: float) -> float:
    return float(2 * p * r / (p + r)) if (p + r) > 0 else 0.0


def event_metrics(
    index: EventIndex, alert: np.ndarray, *, gas: str | None = None, with_lead: bool = True
) -> dict[str, Any]:
    a = np.asarray(alert, dtype=bool) & index.candidate
    if gas is not None:
        row_mask = index.gas == gas
        onset_sel = [i for i, g in enumerate(index.onset_gas) if g == gas]
    else:
        row_mask = np.ones(index.n_rows, dtype=bool)
        onset_sel = list(range(index.onset_rows.size))

    n_ep = len(onset_sel)
    anticipable = 0
    hits = 0
    leads: list[float] = []
    for i in onset_sel:
        w = index.onset_windows[i]
        if w.size:
            anticipable += 1
        hit_rows = w[a[w]]
        if hit_rows.size == 0:
            continue
        hits += 1
        if not with_lead:
            continue
        j = int(hit_rows[0])  # aviso más temprano dentro de la ventana 5–10 min
        while j - 1 >= 0 and index.prev_same_segment[j] and a[j - 1]:
            j -= 1
        leads.append(float(index.t_min[index.onset_rows[i]] - index.t_min[j]))

    am = a & row_mask
    n_alerts = int(am.sum())
    ok = int((am & index.row_correct).sum())
    precision = ok / n_alerts if n_alerts else 0.0
    recall = hits / n_ep if n_ep else 0.0
    recall_ant = hits / anticipable if anticipable else 0.0
    return {
        "n_episodes": n_ep,
        "n_anticipable": anticipable,
        "hits": hits,
        "recall_event": float(recall),
        "recall_anticipable": float(recall_ant),
        "n_alerts": n_alerts,
        "alert_rate": float(n_alerts / max(int((index.candidate & row_mask).sum()), 1)),
        "alerts_ok": ok,
        "precision_alert": float(precision),
        "f1_event": _f1(precision, recall),
        "lead_mean_min": float(np.mean(leads)) if leads else None,
        "lead_median_min": float(np.median(leads)) if leads else None,
    }


def row_metrics(y_true: np.ndarray, y_pred: np.ndarray, *, scores: np.ndarray | None = None) -> dict[str, Any]:
    yt = np.asarray(y_true, dtype=bool)
    yp = np.asarray(y_pred, dtype=bool)
    tp = int((yt & yp).sum())
    fp = int((~yt & yp).sum())
    fn = int((yt & ~yp).sum())
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    auc = None
    if scores is not None and 0 < yt.sum() < yt.size:
        from sklearn.metrics import roc_auc_score

        sc = np.nan_to_num(np.asarray(scores, dtype=float), nan=-1.0)
        auc = float(roc_auc_score(yt, sc))
    return {
        "row_auc": auc,
        "row_precision": float(p),
        "row_recall": float(r),
        "row_f1": _f1(p, r),
        "row_support_pos": int(yt.sum()),
        "row_n": int(yt.size),
    }


def choose_threshold(index: EventIndex, scores: np.ndarray, *, n_grid: int = 300) -> dict[str, float]:
    """Umbral de decisión que maximiza el F1 de eventos (desempate: más recall).

    Solo debe llamarse con datos de validación.
    """
    s = np.asarray(scores, dtype=float)
    cand = s[index.candidate & np.isfinite(s)]
    if cand.size == 0:
        return {"threshold": 0.5, "f1_event": 0.0, "recall_event": 0.0, "precision_alert": 0.0}
    qs = np.unique(np.quantile(cand, np.linspace(0.0, 1.0, n_grid)))
    best = {"threshold": float(qs[-1]), "f1_event": -1.0, "recall_event": 0.0, "precision_alert": 0.0}
    for thr in qs:
        m = event_metrics(index, s >= thr, with_lead=False)
        key = (m["f1_event"], m["recall_event"])
        if key > (best["f1_event"], best["recall_event"]):
            best = {
                "threshold": float(thr),
                "f1_event": m["f1_event"],
                "recall_event": m["recall_event"],
                "precision_alert": m["precision_alert"],
            }
    return best
