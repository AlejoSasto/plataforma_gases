"""Fecha de medición y fecha de carga de una lectura.

Si hoy se carga un archivo con lecturas de ayer, el operador debe reconocer que
la medición corresponde al día anterior. Por eso se muestran las dos fechas y
una frase que las relaciona.

- ``tiempo_inicio`` (medición): el ETL guarda la hora de pared del detector con
  etiqueta UTC, así que se muestra tal cual, sin convertir.
- ``created_at`` (carga): la pone PostgreSQL con ``now()`` en UTC real, así que
  se pasa a la hora de Colombia.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.shared import copy

BOGOTA = ZoneInfo("America/Bogota")


def _wall_time(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=None)


def _local_time(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(BOGOTA).replace(tzinfo=None)


def day_relation(measured: date, loaded: date) -> str:
    """Frase que ubica el día de la medición respecto al día de la carga."""
    diff = (loaded - measured).days
    if diff <= 0:
        return copy.READING_DATES["same_day"]
    if diff == 1:
        return copy.READING_DATES["previous_day"]
    return copy.READING_DATES["days_before"].format(n=diff)


def reading_dates(measured: datetime | None, loaded: datetime | None) -> dict[str, Any]:
    """Textos listos para la plantilla. Vacío si falta la medición."""
    m = _wall_time(measured)
    if m is None:
        return {}
    l_ = _local_time(loaded)
    out: dict[str, Any] = {
        "measured_txt": m.strftime("%d/%m/%Y %H:%M"),
        "loaded_txt": l_.strftime("%d/%m/%Y %H:%M") if l_ else None,
        "relation_txt": day_relation(m.date(), l_.date()) if l_ else "",
        "is_previous_day": bool(l_ and (l_.date() - m.date()).days >= 1),
    }
    return out


def latest_reading_dates(db: Any, site_ids: set[int] | None = None) -> dict[str, Any]:
    """Fechas de la lectura más reciente en el alcance del usuario."""
    from app.modules.sensors_ingestion.models import GasReading, Sensor

    q = db.query(GasReading.tiempo_inicio, GasReading.created_at)
    if site_ids is not None:
        if not site_ids:
            return {}
        q = q.join(Sensor, Sensor.id == GasReading.sensor_id).filter(Sensor.site_id.in_(site_ids))
    row = q.order_by(GasReading.tiempo_inicio.desc()).first()
    if row is None:
        return {}
    return reading_dates(row[0], row[1])
