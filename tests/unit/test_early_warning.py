"""Aviso anticipado: etiqueta desplazada, rasgos sin fuga y métricas por evento."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ml_core.early_warning.features import CURRENT_FEATURES, PAST_FEATURES, build_features
from ml_core.early_warning.labels import future_event_label, prepare_series
from ml_core.early_warning.metrics import build_event_index, event_metrics

pytestmark = pytest.mark.plan17


def _frame(values: list[float], *, gas: str = "CO", step_min: float = 1.0) -> pd.DataFrame:
    t0 = pd.Timestamp("2025-01-01 08:00", tz="UTC")
    return pd.DataFrame(
        {
            "sensor_code": "S1",
            "gas": gas,
            "ts": [t0 + pd.Timedelta(minutes=step_min * i) for i in range(len(values))],
            "value": values,
        }
    )


def test_label_is_shifted_into_5_to_10_minutes() -> None:
    t = np.arange(20, dtype=float)  # una lectura por minuto
    ev = np.zeros(20, dtype=bool)
    ev[12] = True
    y, obs = future_event_label(t, ev, lead_min=5, lead_max=10)
    # Solo t=2..7 tienen el evento (t=12) entre 5 y 10 min después.
    assert list(np.where(y == 1)[0]) == [2, 3, 4, 5, 6, 7]
    assert y[12] == 0  # el instante del evento no se etiqueta a sí mismo
    assert y[8] == 0  # 4 min antes: menos de la anticipación mínima
    assert obs[:10].all() and not obs[-1]


def test_label_respects_irregular_timestamps() -> None:
    t = np.array([0.0, 6.0, 12.0, 18.0])
    ev = np.array([False, False, True, False])
    y, obs = future_event_label(t, ev, lead_min=5, lead_max=10)
    assert list(y) == [0, 1, 0, 0]  # 0→12 son 12 min: fuera de la ventana
    assert list(obs) == [True, True, True, False]


def test_past_features_do_not_see_reading_at_t() -> None:
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    base = build_features(prepare_series(_frame(values)))
    k = 6
    changed = list(values)
    changed[k] = 30.0  # evento en t=k (CO ≥ 25 ppm)
    alt = build_features(prepare_series(_frame(changed)))
    for col in PAST_FEATURES:
        np.testing.assert_allclose(base.loc[k, col], alt.loc[k, col], err_msg=col)
        # y nada anterior a t cambia
        np.testing.assert_allclose(base.loc[: k - 1, col], alt.loc[: k - 1, col], err_msg=col)
    assert base.loc[k, "prox_now"] != alt.loc[k, "prox_now"]
    assert set(CURRENT_FEATURES) == {"prox_now", "delta_now", "dt_prev"}


def test_rolling_mean_uses_only_previous_readings() -> None:
    feats = build_features(prepare_series(_frame([0.0, 5.0, 10.0, 15.0])))
    # mean_3 en t=3 es la media de las lecturas 0,1,2 (cercanía = valor / 25 ppm).
    assert feats.loc[3, "mean_3"] == pytest.approx((0 + 5 + 10) / 3 / 25.0)
    assert feats.loc[3, "max_3"] == pytest.approx(10 / 25.0)
    assert np.isnan(feats.loc[0, "lag1"])


def test_event_metrics_hand_case() -> None:
    # CO, una lectura por minuto. Episodio 1 en t=10–11, episodio 2 en t=25.
    values = [0.0] * 30
    values[10] = values[11] = 30.0
    values[25] = 30.0
    series = prepare_series(_frame(values))
    idx = build_event_index(series)
    assert idx.onset_rows.tolist() == [10, 25]
    alert = np.zeros(30, dtype=bool)
    alert[3:6] = True  # avisos en t=3,4,5: el de t=5 queda 5 min antes de t=10
    alert[22] = True  # 3 min antes del episodio 2: correcto pero no anticipa ≥5 min
    m = event_metrics(idx, alert)
    assert m["n_episodes"] == 2
    assert m["hits"] == 1
    assert m["recall_event"] == pytest.approx(0.5)
    # Precisión: evento en ≤10 min tras el aviso → t=3? 10-3=7 sí; 4, 5 sí; 22 sí.
    assert m["n_alerts"] == 4 and m["alerts_ok"] == 4
    assert m["precision_alert"] == pytest.approx(1.0)
    # Anticipación desde el primer aviso de la racha (t=3) hasta el inicio (t=10).
    assert m["lead_mean_min"] == pytest.approx(7.0)
    assert m["f1_event"] == pytest.approx(2 * 1.0 * 0.5 / 1.5)


def test_event_metrics_false_alert_and_in_event_rows_ignored() -> None:
    values = [0.0] * 20
    values[15] = 30.0
    series = prepare_series(_frame(values))
    idx = build_event_index(series)
    alert = np.zeros(20, dtype=bool)
    alert[0] = True  # nada en los 10 min siguientes → aviso innecesario
    alert[15] = True  # fila ya en evento: no cuenta como aviso
    m = event_metrics(idx, alert)
    assert m["n_alerts"] == 1 and m["alerts_ok"] == 0
    assert m["recall_event"] == 0.0
    assert m["lead_mean_min"] is None


def test_augmented_training_excludes_eval_months_and_their_copies() -> None:
    from ml_core.early_warning.augmented import mark_synthetic, training_rows

    def row(ts: str, value: float, sensor: str = "Sensor SN: A") -> dict:
        return {"Sensor": sensor, "Descripción": "CO", "Gas": "Monóxido de carbono", "Tiempo de Inicio": ts, "Leyendo": value}

    real = pd.DataFrame([row("2024-11-05 10:00", 1.0), row("2025-11-05 10:00", 2.0)])
    aug = pd.DataFrame(
        [
            *real.to_dict("records"),
            row("2024-02-05 10:00", 1.0),  # copia de 2024-11 → se usa
            row("2024-03-05 10:00", 2.0),  # copia de 2025-11 (validación) → fuera
            row("2025-12-20 10:00", 1.0),  # destino en prueba → fuera
        ]
    )
    manifest = pd.DataFrame(
        [
            {"target_month": "2024-02", "sensor": "Sensor SN: A", "gas": "Monóxido de carbono", "source_month": "2024-11"},
            {"target_month": "2024-03", "sensor": "Sensor SN: A", "gas": "Monóxido de carbono", "source_month": "2025-11"},
            {"target_month": "2025-12", "sensor": "Sensor SN: A", "gas": "Monóxido de carbono", "source_month": "2024-11"},
        ]
    )
    marked = mark_synthetic(aug, real, manifest)
    assert marked["is_synthetic"].tolist() == [False, False, True, True, True]
    kept, summary = training_rows(marked)
    assert kept["Tiempo de Inicio"].tolist() == ["2024-02-05 10:00"]
    assert summary == {
        "synthetic_total": 3,
        "excluded_target_in_eval": 1,
        "excluded_source_in_eval": 1,
        "excluded_no_manifest_block": 0,
        "synthetic_kept": 1,
    }
    # Ninguna fila usada viene de, ni cae en, los meses de validación/prueba.
    assert (kept["source_month"] < "2025-10").all() and (kept["target_month"] < "2025-10").all()
