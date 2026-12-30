"""Referencias: persistencia y ETS (Plan 17)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ml_core.forecasting.adapters._common import (
    dump_json,
    gas_of,
    horizon_steps,
    last_y,
    load_json,
    point_to_quantiles,
    prediction_rows,
    residual_scale,
    series_by_id,
    spreads_by_gas,
    train_values,
)
from ml_core.forecasting.base import Family
from ml_core.forecasting.problem import ProblemSpec


class PersistenceForecaster:
    name = "persistencia"
    family: Family = "baseline"
    backend = "native"

    def __init__(self) -> None:
        self.spreads: dict[str, float] = residual_scale(np.array([0.0, 0.1]))
        self.by_gas: dict[str, dict[str, float]] = {}

    def fit(self, train: pd.DataFrame, spec: ProblemSpec) -> None:
        del spec
        self.spreads = residual_scale(train_values(train))
        self.by_gas = spreads_by_gas(train)

    def predict_quantiles(self, context: pd.DataFrame, spec: ProblemSpec) -> pd.DataFrame:
        groups = series_by_id(context)

        def yhat(g: pd.DataFrame, _spec: ProblemSpec) -> float:
            return last_y(g)

        return prediction_rows(groups, spec, yhat, self.spreads, self.by_gas)

    def save(self, path: Path) -> None:
        dump_json(path, {"name": self.name, "spreads": self.spreads, "by_gas": self.by_gas})

    @classmethod
    def load(cls, path: Path) -> "PersistenceForecaster":
        payload = load_json(path)
        obj = cls()
        obj.spreads = {k: float(v) for k, v in payload["spreads"].items()}
        obj.by_gas = payload.get("by_gas") or {}
        return obj


class ETSForecaster:
    """Suavizado exponencial automático (AutoETS de statsforecast).

    Es un método local: elige la forma y los parámetros sobre el contexto de cada serie
    al momento de pronosticar. ``fit`` solo comprueba la librería y mide la dispersión
    que se usa cuando la serie es demasiado corta o constante para ajustar.
    """

    name = "ets"
    family: Family = "baseline"
    backend = "statsforecast"
    MIN_POINTS = 12

    def __init__(self) -> None:
        self.spreads: dict[str, float] = residual_scale(np.array([0.0, 0.1]))
        self.by_gas: dict[str, dict[str, float]] = {}
        self._ready = False

    def fit(self, train: pd.DataFrame, spec: ProblemSpec) -> None:
        del spec
        _auto_ets()
        self.spreads = residual_scale(train_values(train))
        self.by_gas = spreads_by_gas(train)
        self._ready = True

    def predict_quantiles(self, context: pd.DataFrame, spec: ProblemSpec) -> pd.DataFrame:
        from ml_core.forecasting.errors import ModelUnavailableError

        if not self._ready:
            raise ModelUnavailableError(self.name, "ETS no está ajustado con statsforecast")
        auto_ets = _auto_ets()
        steps = horizon_steps(spec)
        rows: list[dict] = []
        for uid, group in series_by_id(context).items():
            issued = pd.to_datetime(group["ds"].iloc[-1], utc=True)
            y = pd.to_numeric(group["y"], errors="coerce").dropna().to_numpy(dtype=float)
            by_step = self._forecast(auto_ets, y, max(steps))
            for horizon, step in zip(spec.horizons, steps):
                quantiles = (
                    by_step[step - 1]
                    if by_step is not None
                    else point_to_quantiles(
                        last_y(group), self.by_gas.get(gas_of(uid, group), self.spreads)
                    )
                )
                rows.append(
                    {"unique_id": uid, "issued_at": issued, "horizon_min": int(horizon), **quantiles}
                )
        return pd.DataFrame(rows)

    def _forecast(self, auto_ets, y: np.ndarray, h: int) -> list[dict[str, float]] | None:
        """Cuantiles por paso, o None si la serie no alcanza para ajustar."""
        if y.size < self.MIN_POINTS or float(np.ptp(y)) == 0.0:
            return None
        out = auto_ets(season_length=1).forecast(y=y, h=h, level=[80, 90])
        columns = [np.asarray(out[key], dtype=float) for key in ("lo-80", "mean", "hi-80", "hi-90")]
        if not all(np.isfinite(column).all() for column in columns):
            return None
        return [
            {
                "q10": float(min(lo, mid)),
                "q50": float(mid),
                "q90": float(max(hi, mid)),
                "q95": float(max(hi, mid, top)),
            }
            for lo, mid, hi, top in zip(*columns)
        ]

    def save(self, path: Path) -> None:
        dump_json(path, {"name": self.name, "backend": self.backend, "spreads": self.spreads, "by_gas": self.by_gas})

    @classmethod
    def load(cls, path: Path) -> "ETSForecaster":
        payload = load_json(path)
        obj = cls()
        obj.spreads = {k: float(v) for k, v in payload["spreads"].items()}
        obj.by_gas = payload.get("by_gas") or {}
        obj._ready = True
        return obj


def _auto_ets():
    """AutoETS o fallo explícito: no se usa otro suavizado con este nombre."""
    from ml_core.forecasting.errors import ModelUnavailableError

    try:
        from statsforecast.models import AutoETS
    except Exception as exc:  # noqa: BLE001
        raise ModelUnavailableError("ets", f"falta statsforecast ({type(exc).__name__})") from exc
    return AutoETS
