"""El laboratorio separa por fecha, mide con muchas lecturas y no mezcla escalas de gases."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.modules.ml_training.service import _evaluation_origins, _score, _split_by_time
from ml_core.forecasting.adapters import make_forecaster
from ml_core.forecasting.problem import ProblemSpec

SPEC = ProblemSpec(lookback=60, horizons=(6, 12, 18), grid_step_minutes=6)


def _frame() -> pd.DataFrame:
    rng = np.random.default_rng(3)
    ds = pd.date_range("2025-01-01", periods=200, freq="6min", tz="UTC")
    parts = [
        pd.DataFrame({"unique_id": uid, "ds": ds, "y": base + rng.normal(0, noise, len(ds)).cumsum()})
        for uid, base, noise in (("E1|CO2", 9000.0, 300.0), ("E1|CH4", 0.4, 0.02), ("E2|O2", 20.9, 0.05))
    ]
    return pd.concat(parts, ignore_index=True)


def test_corte_por_fecha_y_contexto_sin_futuro() -> None:
    frame = _frame()
    cutoff = _split_by_time(frame)
    contexts, truth = _evaluation_origins(frame, cutoff, horizon_min=6, lookback=60)
    assert set(truth["gas"]) == {"CO2", "CH4", "O2"}
    assert len(truth) > 100
    assert contexts["unique_id"].nunique() == len(truth)
    # La última lectura del contexto es la conocida, nunca la que se quiere acertar.
    last = contexts.groupby("unique_id")["y"].last()
    assert np.allclose(last.loc[truth["unique_id"]].to_numpy(), truth["y_last"].to_numpy())
    assert (contexts.groupby("unique_id")["ds"].last() > cutoff).all()


@pytest.mark.parametrize("key", ["persistencia", "lgbm_q", "ets"])
def test_cada_gas_conserva_su_escala(key: str, tmp_path) -> None:
    pytest.importorskip({"lgbm_q": "lightgbm", "ets": "statsforecast"}.get(key, "numpy"))
    frame = _frame()
    cutoff = _split_by_time(frame)
    contexts, truth = _evaluation_origins(frame, cutoff, horizon_min=6, lookback=60)
    model = make_forecaster(key)
    model.fit(frame[frame["ds"] <= cutoff], SPEC)
    pred = model.predict_quantiles(contexts, SPEC)
    width = (pred["q90"] - pred["q10"]).groupby(pred["unique_id"].str.rsplit("|").str[-1]).median()
    assert width["CO2"] > 100
    assert width["CH4"] < 1
    metrics = _score(pred, truth, 6)
    assert metrics["n"] == len(truth)
    assert metrics["por_gas"]["CH4"]["mae"] < 0.5
    assert metrics["mase"] < 5
    # Guardar y cargar conserva el resultado.
    model.save(tmp_path / key)
    again = type(model).load(tmp_path / key).predict_quantiles(contexts, SPEC)
    assert np.allclose(again["q50"], pred["q50"]) and np.allclose(again["q90"], pred["q90"])
