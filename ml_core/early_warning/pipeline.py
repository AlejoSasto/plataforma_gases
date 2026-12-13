"""Entrenamiento y evaluación del aviso anticipado con split temporal.

Pliegues (de reports/diagnostico/diagnostico_g1.md):
- entrenamiento: 2023-03 … 2025-09
- validación: 2025-10 y 2025-11 (umbral de decisión y parada temprana)
- prueba final: 2025-12 (no se mira hasta evaluar)

Embargo: una fila de entrenamiento (o validación) solo entra si su ventana de
etiqueta [t+5, t+10] min termina antes del inicio del bloque siguiente.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from ml_core.early_warning import models as M
from ml_core.early_warning.features import build_features
from ml_core.early_warning.labels import GASES, LEAD_MAX, LEAD_MIN, prepare_series
from ml_core.early_warning.metrics import (
    build_event_index,
    choose_threshold,
    event_metrics,
    row_metrics,
)
from ml_core.validation.scaling import TrainOnlyScaler

TRAIN_END = pd.Timestamp("2025-10-01", tz="UTC")
VAL_END = pd.Timestamp("2025-12-01", tz="UTC")

GOALS = {"recall_event": 0.95, "precision_alert": 0.90, "f1_event": 0.92, "lead_min": LEAD_MIN}


@dataclass
class Splits:
    full: pd.DataFrame
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame
    train_fit: pd.DataFrame  # candidatas, observables, con embargo
    val_fit: pd.DataFrame
    trainval_fit: pd.DataFrame


def make_splits(raw: pd.DataFrame, train_raw: pd.DataFrame | None = None) -> Splits:
    """Split temporal. Con `train_raw` (p. ej. aumentado), el entrenamiento sale de
    ese marco y validación/prueba siguen saliendo de `raw` (lecturas reales)."""
    series = prepare_series(raw)
    full = build_features(series)
    emb = pd.Timedelta(minutes=LEAD_MAX)
    val = full[(full["ts"] >= TRAIN_END) & (full["ts"] < VAL_END)]
    test = full[full["ts"] >= VAL_END]
    if train_raw is None:
        train = full[full["ts"] < TRAIN_END]
    else:
        alt = build_features(prepare_series(train_raw))
        alt = alt[alt["ts"] < TRAIN_END].copy()
        alt["segment"] = "train:" + alt["segment"].astype(str)
        alt.index = pd.RangeIndex(len(full), len(full) + len(alt))
        full = pd.concat([full, alt])
        train = full.loc[alt.index]

    def fit_rows(df: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
        keep = (~df["in_event"]) & df["observable"] & (df["ts"] + emb < end)
        return df[keep]

    train_fit = fit_rows(train, TRAIN_END)
    val_fit = fit_rows(val, VAL_END)
    return Splits(full, train, val, test, train_fit, val_fit, pd.concat([train_fit, val_fit]))


@dataclass
class ModelResult:
    name: str
    params: dict[str, Any] = field(default_factory=dict)
    threshold: float | None = None
    val: dict[str, Any] = field(default_factory=dict)
    test: dict[str, Any] = field(default_factory=dict)
    test_by_gas: dict[str, dict[str, Any]] = field(default_factory=dict)
    test_refit: dict[str, Any] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)
    status: str = "evaluado"
    reason: str = ""
    seconds: float = 0.0
    scores: dict[str, np.ndarray] = field(default_factory=dict)


def evaluate(df: pd.DataFrame, scores: np.ndarray, threshold: float, *, by_gas: bool = False) -> tuple[dict, dict]:
    idx = build_event_index(df)
    alert = (np.asarray(scores) >= threshold) & idx.candidate
    m = event_metrics(idx, alert)
    obs = (~df["in_event"].to_numpy(bool)) & df["observable"].to_numpy(bool)
    m.update(row_metrics(df["y"].to_numpy(bool)[obs], alert[obs], scores=np.asarray(scores)[obs]))
    per_gas: dict[str, dict] = {}
    if by_gas:
        for gas in GASES:
            gm = event_metrics(idx, alert, gas=gas)
            if gm["n_episodes"] or gm["n_alerts"]:
                per_gas[gas] = gm
    return m, per_gas


def _run_scored(
    name: str,
    s: Splits,
    score_fn: Callable[[pd.DataFrame], np.ndarray],
    *,
    fixed_threshold: float | None = None,
    refit_score_fn: Callable[[pd.DataFrame], np.ndarray] | None = None,
) -> ModelResult:
    res = ModelResult(name=name)
    val_scores = score_fn(s.val)
    if fixed_threshold is None:
        choice = choose_threshold(build_event_index(s.val), val_scores)
        res.threshold = choice["threshold"]
    else:
        res.threshold = fixed_threshold
    res.val, _ = evaluate(s.val, val_scores, res.threshold)
    test_scores = score_fn(s.test)
    res.scores = {"val": np.asarray(val_scores, dtype=float), "test": np.asarray(test_scores, dtype=float)}
    res.test, res.test_by_gas = evaluate(s.test, test_scores, res.threshold, by_gas=True)
    if refit_score_fn is not None:
        res.test_refit, _ = evaluate(s.test, refit_score_fn(s.test), res.threshold)
    return res


def run_all(
    raw: pd.DataFrame,
    *,
    include_lstm: bool = True,
    log: Callable[[str], None] = print,
    train_raw: pd.DataFrame | None = None,
) -> tuple[Splits, list[ModelResult]]:
    s = make_splits(raw, train_raw)
    log(
        f"filas: train {len(s.train)} / val {len(s.val)} / test {len(s.test)}; "
        f"ajuste train {len(s.train_fit)} (pos {int(s.train_fit['y'].sum())}), "
        f"val {len(s.val_fit)} (pos {int(s.val_fit['y'].sum())})"
    )
    results: list[ModelResult] = []
    y_tr = s.train_fit["y"].to_numpy(int)
    y_tv = s.trainval_fit["y"].to_numpy(int)

    # Persistencia pura y con umbral elegido en validación.
    t0 = time.time()
    r = _run_scored("persistencia", s, M.score_persistence, fixed_threshold=1.0)
    r.params = {"regla": "avisa si la lectura de t ya cruza el umbral"}
    r.seconds = time.time() - t0
    results.append(r)
    t0 = time.time()
    r = _run_scored("persistencia_umbral_val", s, M.score_persistence)
    r.params = {"regla": "avisa si la cercanía actual al umbral >= umbral elegido en validación"}
    r.seconds = time.time() - t0
    results.append(r)

    # ETS (Holt) pura y con umbral elegido en validación.
    t0 = time.time()
    alpha, beta = M.fit_holt_params(s.train)
    alpha_tv, beta_tv = M.fit_holt_params(pd.concat([s.train, s.val]))
    for name, thr in (("ets", 1.0), ("ets_umbral_val", None)):
        r = _run_scored(
            name,
            s,
            lambda d: M.score_ets(d, alpha, beta),
            fixed_threshold=thr,
            refit_score_fn=lambda d: M.score_ets(d, alpha_tv, beta_tv),
        )
        r.params = {"alpha": alpha, "beta": beta, "horizontes_min": "6,12"}
        r.seconds = time.time() - t0
        results.append(r)

    # Tabulares.
    for name, fit in (("xgboost", M.fit_xgboost), ("random_forest", M.fit_random_forest)):
        t0 = time.time()
        model = fit(s.train_fit, y_tr)
        refit = fit(s.trainval_fit, y_tv)
        r = _run_scored(
            name,
            s,
            lambda d, m=model: M.score_tabular(m, d),
            refit_score_fn=lambda d, m=refit: M.score_tabular(m, d),
        )
        r.params = {k: v for k, v in model.get_params().items() if isinstance(v, (int, float, str)) and v is not None}
        r.extra["importances"] = M.importances(model)
        r.seconds = time.time() - t0
        results.append(r)
        log(f"{name}: test F1 eventos {r.test['f1_event']:.3f}")

    # Variante B (para mostrar la inflación): XGBoost entrenado y evaluado
    # incluyendo filas que ya están en evento en t. Solo métricas por fila.
    t0 = time.time()
    emb = pd.Timedelta(minutes=LEAD_MAX)
    tr_b = s.train[s.train["observable"] & (s.train["ts"] + emb < TRAIN_END)]
    model_b = M.fit_xgboost(tr_b, tr_b["y"].to_numpy(int))
    vb = s.val[s.val["observable"]]
    thr_b = _best_row_threshold(vb["y"].to_numpy(bool), M.score_tabular(model_b, vb))
    te_b = s.test[s.test["observable"]]
    rb = ModelResult(name="xgboost_variante_B_incluye_en_evento", threshold=thr_b)
    rb.test = row_metrics(te_b["y"].to_numpy(bool), M.score_tabular(model_b, te_b) >= thr_b)
    rb.status = "solo referencia"
    rb.reason = "incluye filas ya en evento en t: premia persistencia trivial"
    rb.seconds = time.time() - t0
    results.append(rb)

    if include_lstm:
        results.append(_run_lstm(s, log))
    return s, results


def _best_row_threshold(y: np.ndarray, scores: np.ndarray) -> float:
    best_thr, best_f1 = 0.5, -1.0
    for thr in np.unique(np.quantile(scores, np.linspace(0, 1, 200))):
        f1 = row_metrics(y, scores >= thr)["row_f1"]
        if f1 > best_f1:
            best_thr, best_f1 = float(thr), f1
    return best_thr


def _run_lstm(s: Splits, log: Callable[[str], None]) -> ModelResult:
    ok, reason = M.lstm_available()
    if not ok:
        return ModelResult(name="lstm", status="no evaluado", reason=reason)
    t0 = time.time()
    full = s.full
    scaler = TrainOnlyScaler().fit(np.log1p(s.train["prox"].to_numpy(float)))
    seq = M.build_sequences(full, scaler)
    pos = pd.Series(np.arange(len(full)), index=full.index)

    def take(df: pd.DataFrame, arr: np.ndarray) -> np.ndarray:
        return arr[pos.loc[df.index].to_numpy()]

    model, best_epoch = M.fit_lstm(
        take(s.train_fit, seq),
        s.train_fit["y"].to_numpy(int),
        seq_val=take(s.val_fit, seq),
        y_val=s.val_fit["y"].to_numpy(int),
    )
    # Reajuste con train+val: escalador de train+val y las épocas halladas.
    scaler_tv = TrainOnlyScaler().fit(np.log1p(pd.concat([s.train, s.val])["prox"].to_numpy(float)))
    seq_tv = M.build_sequences(full, scaler_tv)
    refit, _ = M.fit_lstm(take(s.trainval_fit, seq_tv), s.trainval_fit["y"].to_numpy(int), epochs=best_epoch)

    def score(df: pd.DataFrame) -> np.ndarray:
        return M.score_lstm(model, take(df, seq))

    def score_refit(df: pd.DataFrame) -> np.ndarray:
        return M.score_lstm(refit, take(df, seq_tv))

    r = _run_scored("lstm", s, score, refit_score_fn=score_refit)
    r.params = {"seq_len": M.SEQ_LEN, "units": 32, "best_epoch": best_epoch, "backend": "tensorflow.keras"}
    r.seconds = time.time() - t0
    log(f"lstm: test F1 eventos {r.test['f1_event']:.3f}")
    return r


def meets_goals(m: dict[str, Any]) -> dict[str, bool]:
    lead = m.get("lead_mean_min")
    return {
        "recall": m.get("recall_event", 0.0) >= GOALS["recall_event"],
        "precision": m.get("precision_alert", 0.0) >= GOALS["precision_alert"],
        "f1": m.get("f1_event", 0.0) >= GOALS["f1_event"],
        "lead": lead is not None and lead >= GOALS["lead_min"],
    }
