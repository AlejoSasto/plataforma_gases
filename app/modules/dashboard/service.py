"""Servicios de datos para el dashboard (semáforo, series, KPIs)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.modules.alerts import service as alerts_service
from app.modules.alerts.models import Alert
from app.modules.forecasting import repository as forecast_repo
from app.modules.forecasting.models import Forecast
from app.modules.ml_training.models import ModelRegistry, TrainingJob
from app.modules.sensors_ingestion.models import EtlRun, GasReading, Sensor, Site
from app.modules.stakeholders.models import AlertNotification
from app.modules.stakeholders.service import alert_ids_visible_to_user
from app.shared.exceptions import NotFoundError
from app.shared.formatting import (
    display_gas,
    display_sensor_code,
    display_site_name,
    format_datetime_short,
    format_reading_value,
    format_system_time,
)
from app.shared.gas_catalog import canonicalize_gas_type, thesis_priority_gases

LEVEL_RANK = {"NORMAL": 0, "PRECAUCION": 1, "ALERTA": 2, "CRITICO": 3}


def list_sites(db: Session, user=None) -> list[dict[str, Any]]:
    from app.shared.access import scoped_site_ids

    sites = db.query(Site).order_by(Site.name.asc()).all()
    scope = scoped_site_ids(db, user) if user is not None else None
    return [
        {
            "id": s.id,
            "name": display_site_name(s.name),
            "description": s.description,
            "sensors_count": len(s.sensors or []),
        }
        for s in sites
        if scope is None or s.id in scope
    ]


def get_site(db: Session, site_id: int) -> Site:
    site = db.query(Site).filter(Site.id == site_id).first()
    if site is None:
        raise NotFoundError("Sitio no encontrado")
    return site


def get_sensor(db: Session, sensor_id: int) -> Sensor:
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if sensor is None:
        raise NotFoundError("Sensor no encontrado")
    return sensor


def semaforo(db: Session, *, site_id: int | None = None, user=None) -> list[dict[str, Any]]:
    from app.shared.access import scoped_site_ids

    q = db.query(Sensor, Site).join(Site, Sensor.site_id == Site.id)
    if site_id is not None:
        q = q.filter(Sensor.site_id == site_id)
    scope = scoped_site_ids(db, user) if user is not None else None
    if scope is not None:
        q = q.filter(Sensor.site_id.in_(scope or {-1}))
    rows = q.order_by(Site.name.asc(), Sensor.code.asc()).all()
    result: list[dict[str, Any]] = []
    for sensor, site in rows:
        last_reading = (
            db.query(GasReading)
            .filter(GasReading.sensor_id == sensor.id)
            .order_by(GasReading.tiempo_inicio.desc())
            .first()
        )
        last_fc = forecast_repo.latest_for_sensor(db, sensor.id)
        open_alert = (
            db.query(Alert)
            .filter(
                Alert.sensor_id == sensor.id,
                Alert.status.in_(["abierta", "reconocida"]),
            )
            .order_by(Alert.created_at.desc())
            .first()
        )
        risk = "NORMAL"
        if open_alert is not None:
            risk = open_alert.level
        elif last_fc is not None and last_fc.status_level:
            risk = last_fc.status_level.upper() if last_fc.status_level in {"vigilar", "actuar", "evacuar", "normal"} else last_fc.status_level
        result.append(
            {
                "sensor_id": sensor.id,
                "sensor_code": display_sensor_code(sensor.code),
                "gas_type": display_gas(sensor.gas_type),
                "gas_code": canonicalize_gas_type(sensor.gas_type),
                "unit": sensor.unit,
                "site_id": site.id,
                "site_name": display_site_name(site.name),
                "risk_level": risk,
                "last_value": format_reading_value(last_reading.leyendo)
                if last_reading
                else None,
                "last_at": format_datetime_short(last_reading.tiempo_inicio)
                if last_reading
                else None,
                "last_ts": last_reading.tiempo_inicio.isoformat() if last_reading else None,
                "is_negative": bool(last_reading and last_reading.leyendo is not None and last_reading.leyendo < 0),
                "probability": None,
                "predicted_concentration": forecast_repo.q50_for(last_fc) if last_fc else None,
                "horizon_minutes": None,
                "open_alert_id": open_alert.id if open_alert else None,
            }
        )
    return result


def series_for_sensor(
    db: Session,
    sensor_id: int,
    *,
    hours: int = 24,
) -> dict[str, Any]:
    from app.modules.forecasting.service import reference_time

    sensor = get_sensor(db, sensor_id)
    site = db.query(Site).filter(Site.id == sensor.site_id).first()
    ref = reference_time(db, sensor_id)
    since = ref - timedelta(hours=hours)
    readings = (
        db.query(GasReading)
        .filter(
            GasReading.sensor_id == sensor_id,
            GasReading.tiempo_inicio >= since,
            GasReading.tiempo_inicio <= ref,
        )
        .order_by(GasReading.tiempo_inicio.asc())
        .limit(2000)
        .all()
    )
    points = [
        {
            "t": r.tiempo_inicio.isoformat(),
            "leyendo": r.leyendo,
            "stel_max": r.stel_max,
            "twa_max": r.twa_max,
        }
        for r in readings
    ]
    last = readings[-1] if readings else None
    return {
        "sensor_id": sensor.id,
        "sensor_code": display_sensor_code(sensor.code),
        "gas_type": display_gas(sensor.gas_type),
        "unit": sensor.unit,
        "site_id": sensor.site_id,
        "site_name": display_site_name(site.name) if site else None,
        "hours": hours,
        "points": points,
        "stel_max": last.stel_max if last else None,
        "twa_max": last.twa_max if last else None,
        "reference_time": ref.isoformat(),
        "data_until": ref.isoformat(),
    }


def forecast_by_gas(
    db: Session,
    *,
    site_id: int | None = None,
    hours: int = 6,
    horizon_minutes: float = 7.5,
) -> dict[str, Any]:
    """Series históricas + proyección de concentración agrupadas por gas canónico."""
    from app.modules.forecasting.service import reference_time

    ref = reference_time(db, None)
    since = ref - timedelta(hours=hours)
    priority = thesis_priority_gases()
    forecast_available = db.query(Forecast.id).first() is not None

    q = (
        db.query(GasReading, Sensor)
        .join(Sensor, Sensor.id == GasReading.sensor_id)
        .filter(
            GasReading.tiempo_inicio >= since,
            GasReading.tiempo_inicio <= ref,
            GasReading.is_synthetic.is_(False),
        )
    )
    if site_id is not None:
        q = q.filter(Sensor.site_id == site_id)
    rows = q.order_by(GasReading.tiempo_inicio.asc()).limit(8000).all()

    # bucket: gas_code -> minute_iso -> list values
    hist_buckets: dict[str, dict[str, list[float]]] = {g: {} for g in priority}
    last_by_sensor: dict[int, GasReading] = {}
    sensors_by_gas: dict[str, set[int]] = {g: set() for g in priority}

    for reading, sensor in rows:
        code = canonicalize_gas_type(sensor.gas_type)
        if code not in hist_buckets:
            hist_buckets[code] = {}
            sensors_by_gas.setdefault(code, set())
        sensors_by_gas[code].add(sensor.id)
        minute_key = reading.tiempo_inicio.replace(second=0, microsecond=0).isoformat()
        hist_buckets[code].setdefault(minute_key, []).append(float(reading.leyendo))
        prev = last_by_sensor.get(sensor.id)
        if prev is None or reading.tiempo_inicio >= prev.tiempo_inicio:
            last_by_sensor[sensor.id] = reading

    # Fallback: gases thesis sin datos en la ventana → últimas lecturas
    for code in priority:
        if hist_buckets.get(code):
            continue
        sq = (
            db.query(GasReading, Sensor)
            .join(Sensor, Sensor.id == GasReading.sensor_id)
            .filter(
                GasReading.is_synthetic.is_(False),
                Sensor.gas_type == code,
            )
        )
        if site_id is not None:
            sq = sq.filter(Sensor.site_id == site_id)
        fallback = sq.order_by(GasReading.tiempo_inicio.desc()).limit(200).all()
        for reading, sensor in reversed(fallback):
            sensors_by_gas.setdefault(code, set()).add(sensor.id)
            minute_key = reading.tiempo_inicio.replace(second=0, microsecond=0).isoformat()
            hist_buckets.setdefault(code, {})
            hist_buckets[code].setdefault(minute_key, []).append(float(reading.leyendo))
            prev = last_by_sensor.get(sensor.id)
            if prev is None or reading.tiempo_inicio >= prev.tiempo_inicio:
                last_by_sensor[sensor.id] = reading

    gases_payload: list[dict[str, Any]] = []

    gas_codes = list(priority)
    for code in hist_buckets:
        if code not in gas_codes:
            gas_codes.append(code)

    for code in gas_codes:
        buckets = hist_buckets.get(code) or {}
        historical = []
        for t_key in sorted(buckets.keys()):
            vals = buckets[t_key]
            if not vals:
                continue
            historical.append(
                {
                    "t": t_key,
                    "t_label": format_datetime_short(t_key),
                    "value": round(sum(vals) / len(vals), 4),
                }
            )

        forecast_points: list[dict[str, Any]] = []
        if forecast_available:
            sensor_ids = sensors_by_gas.get(code) or set()
            concs: list[float] = []
            base_ts = None
            h = horizon_minutes
            for sid in sensor_ids:
                fc = forecast_repo.latest_for_sensor(db, sid)
                if fc is None:
                    continue
                conc = forecast_repo.q50_for(fc)
                if conc is not None:
                    concs.append(float(conc))
                    if base_ts is None or fc.issued_at > base_ts:
                        base_ts = fc.issued_at
            if concs and base_ts is not None:
                avg_conc = sum(concs) / len(concs)
                last_real = historical[-1]["value"] if historical else avg_conc
                last_t = (
                    datetime.fromisoformat(historical[-1]["t"].replace("Z", "+00:00"))
                    if historical
                    else base_ts
                )
                if last_t.tzinfo is None:
                    last_t = last_t.replace(tzinfo=UTC)
                future_t = last_t + timedelta(minutes=float(h))
                forecast_points = [
                    {
                        "t": last_t.isoformat(),
                        "t_label": format_datetime_short(last_t),
                        "value": round(float(last_real), 4),
                    },
                    {
                        "t": future_t.isoformat(),
                        "t_label": format_datetime_short(future_t),
                        "value": round(float(avg_conc), 4),
                    },
                ]

        gases_payload.append(
            {
                "gas_code": code,
                "gas_label": display_gas(code),
                "unit": None,
                "sensors_count": len(sensors_by_gas.get(code) or []),
                "historical": historical,
                "forecast": forecast_points,
            }
        )

    # Solo gases con datos o prioritarios
    gases_payload = [
        g
        for g in gases_payload
        if g["historical"] or g["forecast"] or g["gas_code"] in priority
    ]

    return {
        "hours": hours,
        "horizon_minutes": horizon_minutes,
        "site_id": site_id,
        "forecast_available": forecast_available,
        "reference_time": ref.isoformat(),
        "data_until": ref.isoformat(),
        "updated_at": ref.isoformat(),
        "gases": gases_payload,
    }


def pending_alert_count(db: Session, *, user_id: int, site_ids: set[int] | None = None) -> int:
    visible = alert_ids_visible_to_user(db, user_id)
    _items, total = alerts_service.list_alerts(
        db,
        offset=0,
        limit=1,
        statuses=alerts_service.OPEN_STATUSES,
        visible_ids=visible,
        site_ids=site_ids,
    )
    return total


def alertas_activas(
    db: Session,
    *,
    user_id: int,
    limit: int = 10,
    site_ids: set[int] | None = None,
) -> list[dict[str, Any]]:
    visible = alert_ids_visible_to_user(db, user_id)
    # Solo pendientes (abiertos o vistos sin cerrar), en orden de prioridad.
    # Antes se pedían los últimos N de cualquier estado y luego se filtraba,
    # así que un aviso abierto podía quedar fuera si había N cerrados más nuevos.
    items, _ = alerts_service.list_alerts(
        db,
        offset=0,
        limit=limit,
        statuses=alerts_service.OPEN_STATUSES,
        visible_ids=visible,
        site_ids=site_ids,
        order="priority",
    )
    return [alerts_service.alert_to_dict(db, a) for a in items]


def period_end(db: Session) -> tuple[datetime, bool]:
    """Fin del periodo: ahora o, si los datos son viejos, la última lectura."""
    now = datetime.now(UTC)
    latest = db.query(func.max(GasReading.tiempo_inicio)).scalar()
    if latest is None:
        return now, False
    if latest.tzinfo is None:
        latest = latest.replace(tzinfo=UTC)
    if latest >= now - timedelta(days=1):
        return now, False
    return latest, True


def executive_kpis(db: Session, *, days: int = 30, user_id: int | None = None) -> dict[str, Any]:
    from app.shared import copy

    end, anchored = period_end(db)
    since = end - timedelta(days=days)
    visible = alert_ids_visible_to_user(db, user_id) if user_id else None
    q = (
        db.query(Alert, Site.name)
        .join(Sensor, Sensor.id == Alert.sensor_id)
        .outerjoin(Site, Site.id == Sensor.site_id)
        .filter(Alert.created_at >= since)
    )
    if visible is not None:
        q = q.filter(Alert.id.in_(visible or {-1}))
    rows = q.all()
    by_level: dict[str, int] = {}
    site_counts: dict[str, int] = {}
    day_counts: dict[str, dict[str, int]] = {}
    closed_by_people: list[float] = []
    durations: list[float] = []
    for alert, raw_site in rows:
        level = copy.status_key(alert.level)
        by_level[level] = by_level.get(level, 0) + 1
        name = display_site_name(raw_site) or "—"
        site_counts[name] = site_counts.get(name, 0) + 1
        day = day_counts.setdefault(alert.created_at.date().isoformat(), {})
        day[level] = day.get(level, 0) + 1
        if alert.resolved_at is not None:
            seconds = (alert.resolved_at - alert.created_at).total_seconds()
            (closed_by_people if alert.human_handled else durations).append(seconds)

    def mean(values: list[float], unit: float) -> float | None:
        return round(sum(values) / len(values) / unit, 2) if values else None

    ranking = [
        {"name": name, "count": count}
        for name, count in sorted(site_counts.items(), key=lambda x: (-x[1], x[0]))[:10]
    ]
    return {
        "days": days,
        "period_label": f"{since:%d/%m/%Y} – {end:%d/%m/%Y}",
        "anchored": anchored,
        "by_level": by_level,
        "total": len(rows),
        "avg_resolution_hours": mean(closed_by_people, 3600.0),
        "avg_duration_minutes": mean(durations, 60.0),
        "top_site": ranking[0] if ranking else None,
        "ranking": ranking,
        "trend": [
            {"date": d, "count": sum(day_counts[d].values()), **{k: day_counts[d].get(k, 0) for k in ("vigilar", "actuar", "evacuar")}}
            for d in sorted(day_counts)
        ],
    }


def ingeniero_snapshot(db: Session) -> dict[str, Any]:
    runs = (
        db.query(EtlRun)
        .order_by(EtlRun.started_at.desc())
        .limit(10)
        .all()
    )
    models = (
        db.query(ModelRegistry)
        .order_by(ModelRegistry.trained_at.desc())
        .limit(10)
        .all()
    )
    jobs = (
        db.query(TrainingJob)
        .order_by(TrainingJob.started_at.desc())
        .limit(5)
        .all()
    )
    gas_dist = (
        db.query(Sensor.gas_type, func.count(Sensor.id))
        .group_by(Sensor.gas_type)
        .all()
    )
    return {
        "etl_runs": [
            {
                "id": r.id,
                "status": r.status,
                "started_at": format_system_time(r.started_at),
                "finished_at": format_system_time(r.finished_at),
                "rows_ingested": r.rows_ingested,
                "rows_rejected": r.rows_rejected,
            }
            for r in runs
        ],
        "models": [
            {
                "id": m.id,
                "name": m.name,
                "version": m.version,
                "algorithm": m.algorithm,
                "status": m.status,
                "family": (m.params or {}).get("family"),
                "task": (m.params or {}).get("task"),
                "metrics": m.metrics or {},
                "trained_at": format_system_time(m.trained_at),
            }
            for m in models
        ],
        "jobs": [
            {
                "id": j.id,
                "status": j.status,
                "started_at": format_system_time(j.started_at),
                "finished_at": format_system_time(j.finished_at),
            }
            for j in jobs
        ],
        "gas_distribution": [
            {"gas_type": display_gas(g), "count": c} for g, c in gas_dist
        ],
    }


def recent_readings(db: Session, sensor_id: int, *, limit: int = 50) -> list[dict[str, Any]]:
    from app.shared.reading_dates import reading_dates

    rows = (
        db.query(GasReading)
        .filter(GasReading.sensor_id == sensor_id)
        .order_by(GasReading.tiempo_inicio.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "leyendo": format_reading_value(r.leyendo),
            "unidad": r.unidad,
            "stel_max": r.stel_max,
            "twa_max": r.twa_max,
            "alarma": r.alarma,
            "tiempo_inicio": format_datetime_short(r.tiempo_inicio),
            "dates": reading_dates(r.tiempo_inicio, r.created_at),
        }
        for r in rows
    ]


def recent_forecasts_for_sensor(
    db: Session, sensor_id: int, *, limit: int = 20
) -> list[dict[str, Any]]:
    from app.modules.forecasting.service import recent_for_sensor as _recent

    return _recent(db, sensor_id, limit=limit)


def notifications_for_alert(db: Session, alert_id: int) -> list[dict[str, Any]]:
    rows = (
        db.query(AlertNotification)
        .filter(AlertNotification.alert_id == alert_id)
        .order_by(AlertNotification.sent_at.desc().nullslast())
        .all()
    )
    return [
        {
            "id": n.id,
            "stakeholder_id": n.stakeholder_id,
            "channel": n.channel,
            "status": n.status,
            "error": n.error,
            "sent_at": n.sent_at.isoformat() if n.sent_at else None,
        }
        for n in rows
    ]


def first_steps_status(db: Session) -> list[dict[str, Any]]:
    """Lista de primeros pasos de administración, marcada con datos reales (Plan 27.6)."""
    from app.modules.audit.models import AuditLog
    from app.modules.stakeholders.models import Stakeholder
    from app.modules.users.models import KioskDevice, User

    has_readings = db.query(GasReading.id).first() is not None
    limits_changed = db.query(AuditLog.id).filter(AuditLog.action == "threshold.changed").first() is not None
    more_people = db.query(func.count(User.id)).scalar() > 1
    has_contacts = db.query(Stakeholder.id).first() is not None
    has_screens = db.query(KioskDevice.id).first() is not None
    return [
        {"key": "cargar", "href": "/datos/cargar", "done": has_readings},
        {"key": "limites", "href": "/ajustes/limites", "done": limits_changed},
        {"key": "equipo", "href": "/equipo", "done": more_people},
        {"key": "contactos", "href": "/contactos", "done": has_contacts},
        {"key": "pantallas", "href": "/pantallas", "done": has_screens},
    ]


_STATUS_ORDER = ("sin_datos", "normal", "vigilar", "actuar", "evacuar")
DEFAULT_MINE_LEVEL = "manto1"


def mine3d_snapshot(db: Session, user=None) -> dict[str, Any]:
    """Zonas con su peor estado para el corte 3D (Plan 27.5).

    El catálogo aún no guarda nivel ni posición por zona: todas van en el nivel
    por defecto, repartidas en orden alfabético.
    """
    from app.shared import copy
    from app.shared.formatting import display_site_name

    by_site: dict[int, dict[str, Any]] = {}
    by_gas: dict[int, dict[str, dict[str, Any]]] = {}
    cards = sorted(semaforo(db, user=user), key=lambda c: c.get("last_ts") or "", reverse=True)
    for card in cards:
        key = copy.status_key(card.get("risk_level")) if card.get("last_value") is not None else "sin_datos"
        site_id = card["site_id"]
        current = by_site.get(site_id)
        rank = _STATUS_ORDER.index(key) if key in _STATUS_ORDER else 0
        # Por gas: el detector más grave y, a igualdad, el que midió más tarde.
        gas = by_gas.setdefault(site_id, {}).get(card["gas_code"])
        if gas is None or rank > gas["rank"]:
            by_gas[site_id][card["gas_code"]] = {
                "code": card["gas_code"],
                "name": card.get("gas_type"),
                "rank": rank,
                "status": key,
                "reading": copy.zone_reading(None, card.get("last_value"), card.get("unit")),
                "sensor_id": card["sensor_id"],
                "href": f"/sensores/{card['sensor_id']}",
            }
        if current is None or rank > current["rank"]:
            by_site[site_id] = {
                "id": site_id,
                "name": display_site_name(card.get("site_name")),
                "rank": rank,
                "status": key,
                "reading": copy.zone_reading(card.get("gas_type"), card.get("last_value"), card.get("unit")),
            }
    ordered = sorted(by_site.values(), key=lambda z: (z["name"] or "").lower())
    count = len(ordered)
    zones = []
    for i, zone in enumerate(ordered):
        zones.append(
            {
                "id": zone["id"],
                "name": zone["name"],
                "level": DEFAULT_MINE_LEVEL,
                "x": round(i / (count - 1), 3) if count > 1 else 0.5,
                "status": zone["status"],
                "reading": zone["reading"],
                "href": f"/zonas/{zone['id']}",
                "gases": [by_gas[zone["id"]][code] for code in sorted(by_gas[zone["id"]])],
            }
        )
    galleries = [{"from": zones[i]["id"], "to": zones[i + 1]["id"]} for i in range(count - 1)]
    worst = max((z["status"] for z in zones), key=_STATUS_ORDER.index, default="sin_datos")
    return {
        "levels": [
            {"key": key, "name": name, "depth": depth}
            for depth, (key, name) in enumerate(copy.MINE_LEVELS.items())
        ],
        "zones": zones,
        "galleries": galleries,
        "worst": worst,
        "updated_at": datetime.now(UTC).isoformat(),
    }


def hoy_turno_snapshot(db: Session, *, user_id: int) -> dict[str, Any]:  # noqa: ARG001
    """Resumen del turno de hoy: avisos abiertos, atendidos y espera del más antiguo."""
    from sqlalchemy import or_

    from app.shared import copy

    now = datetime.now(UTC)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    open_count = (
        db.query(Alert)
        .filter(Alert.status.in_(["abierta", "reconocida"]))
        .count()
    )
    seen_count = (
        db.query(Alert)
        .filter(
            or_(Alert.acknowledged_at >= start, Alert.resolved_at >= start),
        )
        .count()
    )
    oldest = (
        db.query(Alert)
        .filter(Alert.status == "abierta")
        .order_by(Alert.created_at.asc())
        .first()
    )
    wait_min = 0
    if oldest and oldest.created_at:
        created = oldest.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        wait_min = max(0, int((now - created).total_seconds() // 60))
    return {
        "open_count": open_count,
        "seen_count": seen_count,
        "wait_minutes": wait_min,
        "summary": copy.hoy_turno_summary(open_count, seen_count),
        "wait_phrase": copy.hoy_ack_wait(wait_min),
    }


HOY_ROWS = 8


def zone_hoy_panel(
    db: Session,
    site_id: int,
    *,
    user=None,
    horizon: int = 12,
) -> dict[str, Any]:
    """Detalle de zona en Hoy: gases y gráfico del sensor más crítico."""
    from app.shared import copy, present

    site = get_site(db, site_id)
    raw = semaforo(db, site_id=site_id, user=user)
    cards = [present.present_card(c) for c in raw]
    order = {"evacuar": 4, "actuar": 3, "vigilar": 2, "normal": 1, "sin_datos": 0}
    # El gráfico muestra el detector más grave y, a igualdad, el que midió más tarde.
    focus = (
        max(cards, key=lambda c: (order.get(c["status_key"], 0), c.get("last_ts") or "")) if cards else None
    )
    chart_payload = None
    if focus and focus.get("sensor_id"):
        try:
            chart_payload = present.chart_now_and_next(db, int(focus["sensor_id"]))
        except Exception:  # noqa: BLE001
            chart_payload = None
    ordered = sorted(cards, key=lambda c: c.get("last_ts") or "", reverse=True)
    ordered.sort(key=lambda c: -order.get(c["status_key"], 0))
    return {
        "site_name": display_site_name(site.name),
        "site_id": site_id,
        "horizon": horizon,
        "title": (
            copy.zone_ahead_title(display_site_name(site.name), horizon)
            if (chart_payload or {}).get("has_forecast")
            else copy.zone_measured_title(display_site_name(site.name))
        ),
        "rows": ordered[:HOY_ROWS],
        "rows_total": len(ordered),
        "gas_columns": list(copy.HOY_GAS_COLS),
        "chart_payload": chart_payload,
        "focus": focus,
    }


def shift_review(
    db: Session,
    *,
    day: date,
    shift: str,
    user=None,
) -> dict[str, Any]:
    """Avisos en un turno (mañana, tarde, noche) para revisión mínima."""
    from zoneinfo import ZoneInfo

    from app.shared import copy, present
    from app.shared.access import scoped_site_ids

    bogota = ZoneInfo("America/Bogota")
    bounds = {
        "manana": (time(6, 0), time(14, 0)),
        "tarde": (time(14, 0), time(22, 0)),
        "noche": (time(22, 0), time(6, 0)),
    }
    start_t, end_t = bounds.get(shift, bounds["manana"])
    start_local = datetime.combine(day, start_t, tzinfo=bogota)
    if shift == "noche":
        end_local = datetime.combine(day + timedelta(days=1), end_t, tzinfo=bogota)
    else:
        end_local = datetime.combine(day, end_t, tzinfo=bogota)
    start_utc = start_local.astimezone(UTC)
    end_utc = end_local.astimezone(UTC)

    scope = scoped_site_ids(db, user) if user is not None else None
    # Los avisos históricos guardan la hora de pared de la medición; los demás, UTC real.
    start_wall = start_local.replace(tzinfo=UTC)
    end_wall = end_local.replace(tzinfo=UTC)
    q = db.query(Alert).filter(
        or_(
            and_(
                Alert.origin.in_(copy.WALL_CLOCK_ORIGINS),
                Alert.created_at >= start_wall,
                Alert.created_at < end_wall,
            ),
            and_(
                Alert.origin.not_in(copy.WALL_CLOCK_ORIGINS),
                Alert.created_at >= start_utc,
                Alert.created_at < end_utc,
            ),
        )
    )
    if scope is not None:
        if not scope:
            alerts: list[Alert] = []
        else:
            sensor_ids = [row[0] for row in db.query(Sensor.id).filter(Sensor.site_id.in_(scope)).all()]
            alerts = q.filter(Alert.sensor_id.in_(sensor_ids or [-1])).order_by(Alert.created_at.desc()).all()
    else:
        alerts = q.order_by(Alert.created_at.desc()).all()

    latest = db.query(func.max(GasReading.tiempo_inicio)).scalar()
    latest_label = format_datetime_short(latest).split(" ")[0] if latest else "—"

    rows = [present.present_alert(alerts_service.alert_to_dict(db, a)) for a in alerts]
    return {
        "alerts": rows,
        "has_alerts": bool(rows),
        "latest_label": latest_label,
        "day": day.isoformat(),
        "shift": shift,
    }
