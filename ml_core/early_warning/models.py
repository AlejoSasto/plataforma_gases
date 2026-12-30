"""Modelos de aviso anticipado. Todos devuelven una puntuación por fila (más alta = más riesgo).

- xgboost / random_forest: clasificadores tabulares sobre FEATURES.
- persistencia: la cercanía actual al umbral (prox_now). Versión pura: avisa
  si la lectura de t ya cruza el umbral, que en filas sin evento nunca ocurre.
- ets: Holt aditivo (como ETSForecaster de Vigía) sobre la cercanía; puntuación
  = máxima cercanía pronosticada a 6 y 12 min. Versión pura: avisa si supera 1.
- lstm: red recurrente (Keras) sobre las últimas 12 lecturas del tramo.

Hiperparámetros elegidos en validación (2025-10/11), nunca en la prueba final.
"""

from __future__ import annotations

import os
from typing import Any

import numpy as np
import pandas as pd

from ml_core.early_warning.features import FEATURES, MONOTONE_UP
from ml_core.validation.scaling import TrainOnlyScaler

SEED = 17
SEQ_LEN = 12


# --- tabulares ---------------------------------------------------------------


def fit_xgboost(x: pd.DataFrame, y: np.ndarray) -> Any:
    from xgboost import XGBClassifier

    pos = max(int(y.sum()), 1)
    neg = max(int((1 - y).sum()), 1)
    model = XGBClassifier(
        n_estimators=300,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=10,
        scale_pos_weight=neg / pos,
        monotone_constraints=tuple(1 if f in MONOTONE_UP else 0 for f in FEATURES),
        eval_metric="logloss",
        random_state=SEED,
        n_jobs=-1,
    )
    model.fit(x[list(FEATURES)], y)
    return model


def fit_random_forest(x: pd.DataFrame, y: np.ndarray) -> Any:
    from sklearn.ensemble import RandomForestClassifier

    model = RandomForestClassifier(
        n_estimators=500,
        min_samples_leaf=20,
        max_features="sqrt",
        class_weight="balanced_subsample",
        random_state=SEED,
        n_jobs=-1,
    )
    model.fit(x[list(FEATURES)], y)
    return model


def score_tabular(model: Any, x: pd.DataFrame) -> np.ndarray:
    return model.predict_proba(x[list(FEATURES)])[:, 1]


def importances(model: Any) -> dict[str, float]:
    vals = getattr(model, "feature_importances_", None)
    if vals is None:
        return {}
    pairs = sorted(zip(FEATURES, vals), key=lambda kv: -kv[1])
    return {k: float(v) for k, v in pairs}


# --- referencias -------------------------------------------------------------


def score_persistence(frame: pd.DataFrame) -> np.ndarray:
    return frame["prox_now"].to_numpy(dtype=float)


def fit_holt_params(frame: pd.DataFrame) -> tuple[float, float]:
    """alpha, beta por error a un paso en los tramos de entrenamiento."""
    best = (0.4, 0.1, float("inf"))
    segs = [g["prox"].to_numpy(dtype=float) for _, g in frame.groupby("segment", sort=False)]
    segs = [s for s in segs if s.size >= 3]
    for alpha in (0.2, 0.4, 0.6, 0.8):
        for beta in (0.05, 0.1, 0.2, 0.4):
            err = 0.0
            for y in segs:
                level, trend = float(y[0]), 0.0
                for t in range(1, y.size):
                    err += (y[t] - (level + trend)) ** 2
                    prev = level
                    level = alpha * y[t] + (1 - alpha) * (level + trend)
                    trend = beta * (level - prev) + (1 - beta) * trend
            if err < best[2]:
                best = (alpha, beta, err)
    return best[0], best[1]


def score_ets(
    frame: pd.DataFrame, alpha: float, beta: float, horizons_min: tuple[float, ...] = (6.0, 12.0)
) -> np.ndarray:
    """Pronóstico Holt de la cercanía con lecturas hasta t (inclusive) del tramo.

    Pasos por horizonte = horizonte / mediana expansiva del intervalo de la serie.
    """
    out = pd.Series(np.nan, index=frame.index)
    dt_med = (
        frame.groupby("series_id", sort=False)["dt_prev"]
        .transform(lambda s: s.expanding().median())
        .fillna(6.0)
        .clip(lower=0.5)
        .to_numpy()
    )
    pos = {idx: k for k, idx in enumerate(frame.index)}
    for _, g in frame.groupby("segment", sort=False):
        y = g["prox"].to_numpy(dtype=float)
        level, trend = float(y[0]), 0.0
        vals = []
        for t in range(y.size):
            if t > 0:
                prev = level
                level = alpha * y[t] + (1 - alpha) * (level + trend)
                trend = beta * (level - prev) + (1 - beta) * trend
            dtm = dt_med[pos[g.index[t]]]
            fc = [level + max(1, round(h / dtm)) * trend for h in horizons_min]
            vals.append(max(fc))
        out.loc[g.index] = vals
    return out.to_numpy(dtype=float)


# --- LSTM --------------------------------------------------------------------


def lstm_available() -> tuple[bool, str]:
    try:
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
        import tensorflow  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        return False, f"tensorflow no disponible ({type(exc).__name__})"
    return True, ""


def build_sequences(frame: pd.DataFrame, scaler: TrainOnlyScaler) -> np.ndarray:
    """Secuencias de las últimas SEQ_LEN lecturas del tramo hasta t (inclusive).

    Canales: log1p(cercanía) escalada, intervalo previo, evento en lecturas
    anteriores, marca de lectura válida. El evento de t no entra (en filas
    candidatas es 0 por definición y en el resto se enmascara).
    """
    n = len(frame)
    seq = np.zeros((n, SEQ_LEN, 4), dtype=np.float32)
    lp = scaler.transform(np.log1p(frame["prox"].to_numpy(dtype=float)))
    dt = np.clip(np.nan_to_num(frame["dt_prev"].to_numpy(dtype=float), nan=0.0) / 10.0, 0, 3)
    ev_prev = frame.groupby("segment", sort=False)["in_event"].shift(1).fillna(False).astype(float).to_numpy()
    for _, g in frame.groupby("segment", sort=False):
        m = len(g)
        idx = np.array([frame.index.get_loc(i) for i in g.index])
        for k in range(m):
            lo = max(0, k - SEQ_LEN + 1)
            rows = idx[lo : k + 1]
            L = rows.size
            seq[idx[k], SEQ_LEN - L :, 0] = lp[rows]
            seq[idx[k], SEQ_LEN - L :, 1] = dt[rows]
            seq[idx[k], SEQ_LEN - L :, 2] = ev_prev[rows]
            seq[idx[k], SEQ_LEN - L :, 3] = 1.0
    return seq


def _sequence_body(tf: Any, inp: Any, arch: str) -> Any:
    """Red recurrente (lstm, gru) o no recurrente (cnn1d, transformer) de tamaño parecido."""
    layers = tf.keras.layers
    if arch in {"lstm", "gru"}:
        cell = layers.LSTM if arch == "lstm" else layers.GRU
        return cell(32)(layers.Masking(mask_value=0.0)(inp))
    if arch == "cnn1d":
        h = layers.Conv1D(32, 3, padding="causal", activation="relu")(inp)
        h = layers.Conv1D(32, 3, padding="causal", activation="relu")(h)
        return layers.GlobalMaxPooling1D()(h)
    if arch == "transformer":
        pos = layers.Embedding(SEQ_LEN, 32)(tf.range(SEQ_LEN))
        h = layers.Dense(32)(inp) + pos
        h = layers.LayerNormalization()(h + layers.MultiHeadAttention(2, 16)(h, h))
        h = layers.LayerNormalization()(h + layers.Dense(32, activation="relu")(h))
        return layers.GlobalAveragePooling1D()(h)
    raise ValueError(f"arquitectura desconocida: {arch}")


def fit_lstm(
    seq_tr: np.ndarray,
    y_tr: np.ndarray,
    *,
    seq_val: np.ndarray | None = None,
    y_val: np.ndarray | None = None,
    epochs: int = 40,
    arch: str = "lstm",
    seed: int = SEED,
) -> tuple[Any, int]:
    import tensorflow as tf

    tf.keras.utils.set_random_seed(seed)
    inp_seq = tf.keras.Input(shape=(SEQ_LEN, 4))
    h = _sequence_body(tf, inp_seq, arch)
    h = tf.keras.layers.Dense(16, activation="relu")(h)
    out = tf.keras.layers.Dense(1, activation="sigmoid")(h)
    model = tf.keras.Model(inp_seq, out)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy")
    pos = max(float(y_tr.sum()), 1.0)
    neg = max(float(len(y_tr) - y_tr.sum()), 1.0)
    cw = {0: 1.0, 1: neg / pos}
    callbacks = []
    val_data = None
    if seq_val is not None and y_val is not None and y_val.sum() > 0:
        val_data = (seq_val, y_val.astype(np.float32))
        callbacks.append(tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True))
    hist = model.fit(
        seq_tr,
        y_tr.astype(np.float32),
        validation_data=val_data,
        epochs=epochs,
        batch_size=256,
        class_weight=cw,
        callbacks=callbacks,
        verbose=0,
    )
    losses = hist.history.get("val_loss") or hist.history["loss"]
    best_epoch = int(np.argmin(losses)) + 1
    return model, best_epoch


def score_lstm(model: Any, seq: np.ndarray) -> np.ndarray:
    return model.predict(seq, batch_size=1024, verbose=0).ravel()
