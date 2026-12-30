# ruff: noqa: I001  (tensorflow debe importarse antes que pandas en Windows)
"""Compara todos los modelos de aviso anticipado según con qué se entrenan.

Tres entrenamientos, siempre medidos sobre las mismas lecturas reales (umbral elegido en
2025-10/11 y prueba en 2025-12):

- real: solo lecturas reales.
- aumentado: reales más los meses clonados (sin los que copian o caen en la evaluación).
- variado: reales más copias con variaciones de magnitud, ruido y ritmo, con la etiqueta
  recalculada. Solo se generan desde el entrenamiento.

Las redes se repiten con varias semillas para separar el efecto de los datos del azar.

  python scripts/compare_models_real_vs_aumentado.py --variant real --out carpeta
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.train_early_warning as tew  # noqa: E402  (importa tensorflow antes que pandas)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ml_core.early_warning import models as M  # noqa: E402
from ml_core.early_warning.labels import prepare_series  # noqa: E402
from ml_core.early_warning.metrics import build_event_index, choose_threshold  # noqa: E402
from ml_core.early_warning.pipeline import TRAIN_END, evaluate, make_splits  # noqa: E402
from ml_core.validation.scaling import TrainOnlyScaler  # noqa: E402

NETS = ("lstm", "gru", "cnn1d", "transformer")
VARIANTS = ("real", "aumentado", "variado")
COPIES = 9  # mismo tamaño aproximado que el conjunto de meses clonados


def varied_copies(real: pd.DataFrame, *, copies: int = COPIES, seed: int = 42) -> pd.DataFrame:
    """Copias del entrenamiento con magnitud (±20 %), ruido (5 %) y ritmo (±15 %) distintos por tramo."""
    base = prepare_series(real)
    base = base[base["ts"] < TRAIN_END]
    rng = np.random.default_rng(seed)
    parts = []
    for i, (_, seg) in enumerate(base.groupby("segment", sort=False)):
        v = seg["value"].to_numpy(float)
        t = seg["t_min"].to_numpy(float)
        # El oxígeno se mueve alrededor del aire normal; los demás gases, desde cero.
        center = 20.9 if seg["gas"].iloc[0] == "O2" else 0.0
        for k in range(copies):
            scale, pace = rng.uniform(0.8, 1.2), rng.uniform(0.85, 1.15)
            noise = rng.normal(0.0, 0.05, v.size) * np.abs(v - center)
            parts.append(
                pd.DataFrame(
                    {
                        "sensor_code": seg["sensor_code"].astype(str).to_numpy() + f"~{i}.{k}",
                        "gas": seg["gas"].to_numpy(),
                        "ts": seg["ts"].iloc[0] + pd.to_timedelta((t - t[0]) * pace, unit="m"),
                        "value": center + (v - center) * scale + noise,
                    }
                )
            )
    out = pd.concat(parts, ignore_index=True)
    return out[pd.to_datetime(out["ts"], utc=True) < TRAIN_END]


def sequences(frame: pd.DataFrame, scaler: TrainOnlyScaler) -> np.ndarray:
    """Igual que models.build_sequences, sin recorrer fila por fila."""
    n = len(frame)
    prev = frame.groupby("segment", sort=False)["in_event"].shift(1)
    chan = np.stack(
        [
            scaler.transform(np.log1p(frame["prox"].to_numpy(float))),
            np.clip(np.nan_to_num(frame["dt_prev"].to_numpy(float), nan=0.0) / 10.0, 0, 3),
            np.nan_to_num(prev.astype(float).to_numpy(), nan=0.0),
            np.ones(n),
        ],
        axis=1,
    ).astype(np.float32)
    rank = frame.groupby("segment", sort=False).cumcount().to_numpy()
    order = np.argsort(frame.groupby("segment", sort=False).ngroup().to_numpy(), kind="stable")
    place = np.empty(n, dtype=int)
    place[order] = np.arange(n)
    ordered = chan[order]
    out = np.zeros((n, M.SEQ_LEN, 4), dtype=np.float32)
    for back in range(M.SEQ_LEN):
        ok = rank >= back
        out[ok, M.SEQ_LEN - 1 - back] = ordered[place[ok] - back]
    return out


def row(name: str, seed: int | None, s, val: np.ndarray, test: np.ndarray, seconds: float, **extra) -> dict:  # type: ignore[no-untyped-def]
    from sklearn.metrics import average_precision_score

    thr = choose_threshold(build_event_index(s.val), val)["threshold"]
    mv, _ = evaluate(s.val, val, thr)
    mt, gas = evaluate(s.test, test, thr, by_gas=True)
    obs = ~s.test["in_event"].to_numpy(bool) & s.test["observable"].to_numpy(bool)
    mt["row_ap"] = float(average_precision_score(s.test["y"].to_numpy(int)[obs], np.nan_to_num(test[obs], nan=-1.0)))
    mt["row_base_rate"] = float(s.test["y"].to_numpy(int)[obs].mean())
    res = {"model": name, "seed": seed, "threshold": float(thr), "val": mv, "test": mt, "test_by_gas": gas}
    print(name, seed, f"F1 {mt['f1_event']:.3f} AUC {mt['row_auc']:.3f} avisos {mt['alert_rate']:.2f} {seconds:.0f}s", flush=True)
    return {**res, "seconds": seconds, **extra}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--threads", type=int, default=3)
    args = ap.parse_args()
    import tensorflow as tf

    tf.config.threading.set_intra_op_parallelism_threads(args.threads)
    tf.config.threading.set_inter_op_parallelism_threads(1)
    real = tew.load_raw()
    real["ts"] = pd.to_datetime(real["ts"], utc=True)
    train_raw = None
    if args.variant == "aumentado":
        from scripts.train_lab_variants import augmented_training_frame

        train_raw, _ = augmented_training_frame(real)
    elif args.variant == "variado":
        train_raw = pd.concat([real, varied_copies(real)], ignore_index=True)
    s = make_splits(real, train_raw)
    y = s.train_fit["y"].to_numpy(int)
    # Cuántos ejemplos de peligro son de verdad distintos (redondeo a milésimas).
    uniq = s.train_fit.loc[y == 1, list(M.FEATURES)].round(3).drop_duplicates()
    data = {
        "train_rows": int(len(s.train_fit)),
        "train_positive": int(y.sum()),
        "train_positive_distinct": int(len(uniq)),
        "test_rows": int(len(s.test)),
    }
    print(args.variant, data, flush=True)
    rows: list[dict] = []


    idx_all, _ = evaluate(s.test, np.ones(len(s.test)), 0.5)
    rows.append({"model": "avisar_siempre", "seed": None, "threshold": 0.0, "test": idx_all, "val": {}, "seconds": 0.0})
    rows.append(row("persistencia", None, s, M.score_persistence(s.val), M.score_persistence(s.test), 0.0))
    t0 = time.time()
    a, b = M.fit_holt_params(s.train)
    rows.append(row("ets", None, s, M.score_ets(s.val, a, b), M.score_ets(s.test, a, b), time.time() - t0, params=[a, b]))
    for name, fit in (("xgboost", M.fit_xgboost), ("random_forest", M.fit_random_forest)):
        t0 = time.time()
        model = fit(s.train_fit, y)
        rows.append(row(name, None, s, M.score_tabular(model, s.val), M.score_tabular(model, s.test), time.time() - t0))

    scaler = TrainOnlyScaler().fit(np.log1p(s.train["prox"].to_numpy(float)))
    seq = sequences(s.full, scaler)
    if args.variant == "real":
        assert np.allclose(seq, M.build_sequences(s.full, scaler)), "las secuencias no coinciden"
    pos = pd.Series(np.arange(len(s.full)), index=s.full.index)

    def take(df: pd.DataFrame) -> np.ndarray:
        return seq[pos.loc[df.index].to_numpy()]

    xtr, xvf, xv, xt = take(s.train_fit), take(s.val_fit), take(s.val), take(s.test)
    yv = s.val_fit["y"].to_numpy(int)
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"{args.variant}.json"
    for k in range(args.seeds):
        for arch in NETS:
            t0 = time.time()
            net, epoch = M.fit_lstm(xtr, y, seq_val=xvf, y_val=yv, arch=arch, seed=M.SEED + k)
            rows.append(row(arch, M.SEED + k, s, M.score_lstm(net, xv), M.score_lstm(net, xt), time.time() - t0, best_epoch=epoch))
            tf.keras.backend.clear_session()
            target.write_text(json.dumps({"variant": args.variant, "data": data, "rows": rows}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
