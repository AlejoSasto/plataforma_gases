"""Rejilla de 6 min: cada lectura cae en su paso (floor), no en el instante exacto."""

from __future__ import annotations

import pandas as pd
import pytest

from app.modules.ingestion.pipeline.e6_grid import e6_grid


def _grid(times: list[str], values: list[float]) -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "sensor_code": ["S"] * len(times),
            "gas": ["CH4"] * len(times),
            "value_canonical": values,
            "Tiempo de Inicio": [pd.Timestamp(t) for t in times],
        }
    )
    out = e6_grid(df, step_minutes=6, max_impute_steps=3).dataframe
    out["ts"] = pd.to_datetime(out["ts"], utc=True)
    return out


def test_lecturas_caen_en_su_paso() -> None:
    out = _grid(
        ["2025-06-01T10:03:00Z", "2025-06-01T10:59:00Z"],
        [1.5, 2.5],
    )
    at_00 = out.loc[out["ts"] == pd.Timestamp("2025-06-01T10:00:00Z")].iloc[0]
    at_54 = out.loc[out["ts"] == pd.Timestamp("2025-06-01T10:54:00Z")].iloc[0]
    assert at_00["value"] == pytest.approx(1.5)
    assert bool(at_00["is_imputed"]) is False
    assert bool(at_00["is_missing"]) is False
    assert at_54["value"] == pytest.approx(2.5)
    assert bool(at_54["is_missing"]) is False
    # Tres pasos se rellenan; del cuarto en adelante el hueco queda vacío.
    missing = set(out.loc[out["is_missing"], "ts"])
    assert pd.Timestamp("2025-06-01T10:24:00Z") in missing
    assert pd.Timestamp("2025-06-01T10:06:00Z") not in missing


def test_mismo_paso_se_queda_con_el_ultimo() -> None:
    out = _grid(
        ["2025-06-01T10:01:00Z", "2025-06-01T10:04:00Z"],
        [1.0, 9.0],
    )
    row = out.iloc[0]
    assert row["ts"] == pd.Timestamp("2025-06-01T10:00:00Z")
    assert row["value"] == pytest.approx(9.0)
    assert len(out) == 1
