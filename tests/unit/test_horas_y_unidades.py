"""Hora de mina, límites en la unidad del equipo, ejes y botones de formulario."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.modules.assistant.tools.params import _parse_day
from app.modules.dashboard.tablero_service import _closeness, _parse_bound
from app.modules.reports.generator import _local, _when
from app.modules.reports.pdf_theme import count_step
from app.modules.sensors_ingestion.query import _bucket
from app.shared.formatting import format_datetime_short, format_system_time
from app.shared.freshness import humanize_age
from app.shared.limits import canonical_factor
from app.shared.templating import make_templates

UTC_AFTERNOON = datetime(2026, 12, 29, 13, 5, tzinfo=timezone.utc)


def test_marca_del_sistema_en_hora_de_colombia() -> None:
    # Una acción de las 8:05 a. m. se guarda como 13:05 UTC.
    assert format_system_time(UTC_AFTERNOON) == "29/12/2026 08:05"
    assert format_system_time("2026-12-29T13:05:00+00:00") == "29/12/2026 08:05"


def test_lectura_conserva_la_hora_del_detector() -> None:
    assert format_datetime_short(UTC_AFTERNOON) == "29/12/2026 13:05"
    assert _bucket(UTC_AFTERNOON, "hora") == "2026-12-29 13:00"
    assert humanize_age(600_000, latest=UTC_AFTERNOON) == "desde el 29/12/2026 13:05"
    assert _parse_day("2024-12-11", end=False) == datetime(2024, 12, 11, tzinfo=timezone.utc)


def test_aviso_historico_no_se_corre_cinco_horas() -> None:
    assert _when(UTC_AFTERNOON, "historico") == "29/12/2026 13:05"
    assert _when(UTC_AFTERNOON, "en_vivo") == "29/12/2026 08:05"
    assert _local(UTC_AFTERNOON, "historico").tzinfo is None


def test_hasta_incluye_el_dia_completo() -> None:
    assert _parse_bound("2025-12-11").hour == 0
    end = _parse_bound("2025-12-11", end=True)
    assert (end.hour, end.minute) == (23, 59)
    assert _parse_bound("") is None
    assert _parse_bound("no-es-fecha") is None


def test_factor_de_unidad() -> None:
    assert canonical_factor("CO2", "%vol") == pytest.approx(10_000)
    assert canonical_factor("CH4", "%lel") == pytest.approx(0.05)
    assert canonical_factor("CO", "%vol") is None


def test_cercania_al_limite() -> None:
    above = [{"value": 25.0, "direction": "above"}]
    oxygen = [{"value": 19.5, "direction": "below"}, {"value": 23.5, "direction": "above"}]
    assert _closeness(above, 50.0, 0.0) == pytest.approx(2.0)
    assert _closeness(oxygen, 20.9, 20.9) < 1
    assert _closeness(oxygen, 20.9, 15.0) > 1
    assert _closeness([], 5.0, 1.0) is None


@pytest.mark.parametrize("peak", [0, 1, 6, 55, 151, 4698, 60_000])
def test_eje_de_conteos_con_pocas_marcas(peak: int) -> None:
    step = count_step(peak)
    assert step >= 1
    assert peak / step <= 6


@pytest.mark.parametrize("call", ['type="submit"', 'attrs={"type": "submit"}'])
def test_boton_de_envio_tiene_un_solo_type(call: str) -> None:
    env = make_templates().env
    html = env.from_string(
        '{% from "components/macros.html" import button %}{{ button("Enviar", "primary", ' + call + ") }}"
    ).render()
    assert html.count("type=") == 1
    assert 'type="submit"' in html
