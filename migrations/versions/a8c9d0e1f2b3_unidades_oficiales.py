"""Guardar cada gas en la unidad del Decreto 1886 de 2015.

Art. 39: CO2, CO, H2S y NO2 en ppm. Arts. 38 y 53: O2 y CH4 en porcentaje de volumen.
Quedaban CO2 en %vol y algunos equipos de CH4 en %LEL, y los límites no aplicaban.

La conversión se decide por la unidad de cada lectura, así que repetirla no la
aplica dos veces. Cubre los esquemas public y aumentado.

Revision ID: a8c9d0e1f2b3
Revises: a7b8c9d0e1f2
Create Date: 2026-12-29 21:10:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a8c9d0e1f2b3"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (gas, unidades de origen, factor, decimales, unidad oficial)
CONVERSIONS = (
    ("CO2", ("%vol", "%v/v", "%"), 10000, 2, "ppm"),
    ("CH4", ("%lel", "lel", "%lie"), 0.05, 6, "%vol"),
)
UNIT = "lower(regexp_replace(coalesce({col}, ''), '\\s+', '', 'g'))"


def _convert(schema: str) -> None:
    conn = op.get_bind()

    def scaled(col: str) -> str:
        return f"round((x.{col} * :factor)::numeric, :digits)"

    for gas, units, factor, digits, official in CONVERSIONS:
        params = {"gas": gas, "units": list(units), "factor": factor, "digits": digits, "official": official}
        # Tablas sin columna de unidad: se guían por las lecturas del mismo equipo,
        # por eso van antes de convertir las lecturas.
        origin = (
            f"SELECT r.sensor_id FROM {schema}.gas_readings r JOIN {schema}.sensors s ON s.id = r.sensor_id "
            f"WHERE s.gas_type = :gas GROUP BY r.sensor_id HAVING bool_and({UNIT.format(col='r.unidad')} = ANY(:units))"
        )
        for table, cols in (
            ("reading_grid", ("value", "twa_8h", "stel_15min")),
            ("threshold_events", ("peak_value",)),
            ("backtest_forecasts", ("q10", "q50", "q90", "q95", "y_true")),
        ):
            sets = ", ".join(f"{c} = {scaled(c)}" for c in cols)
            conn.execute(sa.text(f"UPDATE {schema}.{table} x SET {sets} WHERE x.sensor_id IN ({origin})"), params)
        sets = ", ".join(f"{c} = {scaled(c)}" for c in ("q10", "q50", "q90", "q95"))
        conn.execute(
            sa.text(
                f"UPDATE {schema}.forecast_quantiles x SET {sets} FROM {schema}.forecasts f "
                f"WHERE f.id = x.forecast_id AND f.sensor_id IN ({origin})"
            ),
            params,
        )
        sets = ", ".join(f"{c} = {scaled(c)}" for c in ("leyendo", "stel_max", "twa_max"))
        conn.execute(
            sa.text(
                f"UPDATE {schema}.gas_readings x SET {sets}, value_canonical = {scaled('leyendo')}, "
                f"unidad = :official, unit_canonical = :official FROM {schema}.sensors s "
                f"WHERE s.id = x.sensor_id AND s.gas_type = :gas AND {UNIT.format(col='x.unidad')} = ANY(:units)"
            ),
            params,
        )
        conn.execute(
            sa.text(
                f"UPDATE {schema}.sensors SET unit = :official "
                f"WHERE gas_type = :gas AND {UNIT.format(col='unit')} = ANY(:units)"
            ),
            params,
        )
    # La carga no llenaba estas columnas y varios procesos leen de ellas.
    conn.execute(
        sa.text(
            f"UPDATE {schema}.gas_readings SET value_canonical = coalesce(value_canonical, leyendo), "
            "unit_canonical = coalesce(unit_canonical, unidad) "
            "WHERE value_canonical IS NULL OR unit_canonical IS NULL"
        )
    )


def upgrade() -> None:
    _convert("public")
    if op.get_bind().execute(sa.text("SELECT to_regclass('aumentado.gas_readings')")).scalar():
        _convert("aumentado")


def downgrade() -> None:
    # No se revierte: los valores ya están en la unidad oficial y siguen siendo válidos.
    pass
