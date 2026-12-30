"""ETS real con statsforecast: horizontes distintos y serie corta sin ajuste."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from ml_core.forecasting.adapters import make_forecaster
from ml_core.forecasting.base import assert_prediction_frame
from ml_core.forecasting.problem import ProblemSpec

pytest.importorskip("statsforecast")


def test_ets_pronostica_y_recarga(tmp_path) -> None:
    start = datetime(2024, 2, 1, tzinfo=timezone.utc)

    def series(uid: str, n: int) -> pd.DataFrame:
        y = 1 + 0.05 * np.arange(n) + np.random.default_rng(1).normal(0, 0.02, n)
        return pd.DataFrame(
            {"unique_id": uid, "ds": [start + timedelta(minutes=6 * i) for i in range(n)], "y": y}
        )

    frame = pd.concat([series("larga", 60), series("corta", 5)])
    spec = ProblemSpec(lookback=60, horizons=(6, 12, 18), grid_step_minutes=6)
    model = make_forecaster("ets")
    model.fit(frame, spec)
    pred = model.predict_quantiles(frame, spec)
    assert_prediction_frame(pred)
    assert len(pred) == 6
    q50 = pred[pred["unique_id"] == "larga"]["q50"].to_numpy()
    assert q50[2] > q50[0]
    model.save(tmp_path / "ets")
    again = type(model).load(tmp_path / "ets").predict_quantiles(frame, spec)
    assert np.allclose(again["q50"], pred["q50"])
