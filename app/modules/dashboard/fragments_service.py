"""Contexto HTML para fragmentos de modales (Plan UX 03)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.modules.alerts import service as alerts_service
from app.modules.assistant.scope import visible_sensor_ids
from app.modules.catalog import repository as catalog_repo
from app.modules.sensors_ingestion.models import GasReading, Instrument, Sensor, Site
from app.modules.stakeholders import service as stake_service
from app.shared import copy
from app.shared import present
from app.shared.exceptions import NotFoundError, PermissionDeniedError
from app.shared.formatting import display_gas, display_sensor_code, display_site_name, format_reading_value
from app.shared.freshness import humanize_age
from app.shared.gas_catalog import canonicalize_gas_type, thesis_priority_gases


def _sensor_visible(db: Session, user, sensor_id: int) -> Sensor:
    allowed = set(visible_sensor_ids(db, user))
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if sensor is None:
        raise NotFoundError("Equipo no encontrado")
    if sensor_id not in allowed:
        raise PermissionDeniedError("Equipo fuera de tu alcance")
    return sensor


def alert_quick(db: Session, user, alert_id: int) -> dict[str, Any]:
    alert = alerts_service.get_alert(db, alert_id)
    if alert is None:
        raise NotFoundError("Aviso no encontrado")
    visible = stake_service.alert_ids_visible_to_user(db, user.id)
    if visible is not None and alert_id not in visible:
        raise PermissionDeniedError("Aviso fuera de tus suscripciones")
    if alert.sensor_id is not None and alert.sensor_id not in set(visible_sensor_ids(db, user)):
        raise PermissionDeniedError("Aviso fuera de tu alcance")
    data = present.present_alert(alerts_service.alert_to_dict(db, alert))
    chart_payload = present.chart_now_and_next(db, alert.sensor_id, hours=1.0)
    return {
        "alert": data,
        "chart_payload": chart_payload,
        "can_resolve": "alerts.resolve" in user.permission_codes,
    }


def level_explainer(db: Session, nivel: str) -> dict[str, Any]:
    key = copy.status_key(nivel)
    if key not in copy.LEGEND:
        raise NotFoundError("Nivel desconocido")
    rows: list[dict[str, Any]] = []
    level_db = {"normal": None, "sin_datos": None, "vigilar": "vigilar", "actuar": "actuar", "evacuar": "evacuar"}.get(key)
    if level_db:
        for gas_code in thesis_priority_gases():
            for row in catalog_repo.thresholds_for_gas(db, gas_code):
                if copy.status_key(row.level) != level_db:
                    continue
                unit = row.gas_type.canonical_unit if row.gas_type else "%"
                rows.append(
                    {
                        "gas": display_gas(gas_code),
                        "value": copy.number_es(float(row.value)),
                        "unit": unit,
                        "metric": row.metric,
                        "article": row.article or row.source_reference or "",
                    }
                )
                break
    info = copy.LEVEL_MODAL.get(key, {})
    return {
        "level_key": key,
        "level_word": copy.status_word(key),
        "meaning": copy.LEGEND.get(key, ""),
        "action": info.get("action", ""),
        "who": info.get("who", ""),
        "thresholds": rows,
    }


def sensor_ficha(db: Session, user, sensor_id: int) -> dict[str, Any]:
    from app.shared.reading_dates import reading_dates

    sensor = _sensor_visible(db, user, sensor_id)
    site = db.query(Site).filter(Site.id == sensor.site_id).first()
    instrument = None
    if sensor.instrument_id:
        instrument = db.query(Instrument).filter(Instrument.id == sensor.instrument_id).first()
    siblings: list[Sensor] = []
    if sensor.instrument_id:
        siblings = (
            db.query(Sensor)
            .filter(Sensor.instrument_id == sensor.instrument_id)
            .order_by(Sensor.gas_type.asc())
            .all()
        )
    else:
        siblings = [sensor]
    cards = dash_semaforo_subset(db, user, [s.id for s in siblings])
    chart_sensor_id = sensor.id
    rank = {"normal": 0, "vigilar": 1, "actuar": 2, "evacuar": 3, "sin_datos": -1}
    worst_rank = -1
    for row in cards:
        rk = rank.get(row.get("status_key", "normal"), 0)
        if rk > worst_rank:
            worst_rank = rk
            chart_sensor_id = int(row["sensor_id"])
    chart_payload = present.chart_now_and_next(db, chart_sensor_id, hours=24.0)
    reading = (
        db.query(GasReading)
        .filter(GasReading.sensor_id == sensor.id)
        .order_by(GasReading.tiempo_inicio.desc())
        .first()
    )
    age_txt = ""
    if reading is not None:
        ref = reading.tiempo_inicio
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)
        minutes = int((datetime.now(timezone.utc) - ref).total_seconds() // 60)
        age_txt = humanize_age(minutes, latest=ref)
    return {
        "sensor": sensor,
        "sensor_code": display_sensor_code(sensor.code),
        "serial": instrument.serial if instrument else "—",
        "site_name": display_site_name(site.name) if site else "—",
        "gases": cards,
        "last_value": format_reading_value(reading.leyendo) if reading and reading.leyendo is not None else "—",
        "last_unit": sensor.unit or "%",
        "last_age": age_txt,
        "last_dates": reading_dates(reading.tiempo_inicio, reading.created_at) if reading else {},
        "chart_payload": chart_payload,
        "focus_sensor_id": chart_sensor_id,
    }


def dash_semaforo_subset(db: Session, user, sensor_ids: list[int]) -> list[dict[str, Any]]:
    from app.modules.dashboard import service as dash_service

    cards = dash_service.semaforo(db, user=user)
    picked = {row["sensor_id"]: row for row in cards if row["sensor_id"] in sensor_ids}
    out: list[dict[str, Any]] = []
    for sid in sensor_ids:
        raw = picked.get(sid)
        if not raw:
            continue
        presented = present.present_card(raw)
        out.append(presented)
    return out


def metric_help_context(db: Session, clave: str) -> dict[str, Any]:
    key = clave.strip().casefold()
    if key not in copy.METRIC_HELP:
        raise NotFoundError("Cifra desconocida")
    snap = present.reliability_snapshot(db)
    meets: str | None = None
    if snap.get("has_data"):
        if key == "recall":
            meets = snap.get("pictogram_ok", 0) >= 9
        elif key == "lead":
            avg = snap.get("lead_avg")
            meets = avg is not None and 5 <= avg <= 10
        elif key == "close_time":
            meets = None
        else:
            meets = None
    return {
        "help_key": key,
        "help": copy.METRIC_HELP[key],
        "goal": copy.METRIC_GOALS.get(key, ""),
        "meets": meets,
    }


def gas_info_context(codigo: str) -> dict[str, Any]:
    code = canonicalize_gas_type(codigo.upper())
    info = copy.GAS_INFO.get(code)
    if info is None:
        raise NotFoundError("Gas desconocido")
    return {"code": code, "info": info}