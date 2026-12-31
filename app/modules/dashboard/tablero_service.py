"""Servicio del Tablero: KPIs y series respecto a la última lectura."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.modules.alerts.models import Alert
from app.modules.sensors_ingestion.models import GasReading, Sensor, Site
from app.modules.sensors_ingestion.query import data_bounds
from app.shared import copy
from app.shared.formatting import (
    display_sensor_code,
    display_site_name,
    format_datetime_short,
    format_system_time,
)
from app.shared.gas_catalog import display_gas
from app.shared.limits import limits_in_unit

MAX_POINTS = 1500
EXPORT_ROW_LIMIT = 200_000


def parse_gas_filter(gas: str | None) -> list[str] | None:
    if not gas or not str(gas).strip():
        return None
    codes: list[str] = []
    for part in str(gas).split(","):
        code = part.strip().upper()
        if code and code not in codes:
            codes.append(code)
    return codes or None


def _sensor_ids(db: Session, user) -> list[int]:
    from app.modules.assistant.scope import visible_sensor_ids

    ids = visible_sensor_ids(db, user)
    if ids is None:
        return [r[0] for r in db.query(Sensor.id).all()]
    return list(ids)


def _filter_ids(db: Session, ids: list[int], *, site_id: int | None) -> list[int]:
    if site_id is None:
        return ids
    return [
        r[0]
        for r in db.query(Sensor.id)
        .filter(Sensor.id.in_(ids or [-1]), Sensor.site_id == site_id)
        .all()
    ]


def _parse_bound(raw: str | None, *, end: bool = False) -> datetime | None:
    """Fecha del filtro. Un «hasta» sin hora incluye el día completo."""
    if not raw or not str(raw).strip():
        return None
    text = str(raw).strip()
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    if end and len(text) <= 10:
        value = value.replace(hour=23, minute=59, second=59, microsecond=999999)
    return value.replace(tzinfo=timezone.utc)


def resolve_range(
    db: Session,
    sensor_ids: list[int],
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
) -> tuple[datetime | None, datetime | None, str]:
    start_bound, end_bound = data_bounds(db, sensor_ids)
    if end_bound is None:
        return None, None, "empty"
    if end_bound.tzinfo is None:
        end_bound = end_bound.replace(tzinfo=timezone.utc)
    if start_bound and start_bound.tzinfo is None:
        start_bound = start_bound.replace(tzinfo=timezone.utc)

    d0 = _parse_bound(desde)
    d1 = _parse_bound(hasta, end=True)
    if d0 or d1:
        # Con una sola fecha, el otro extremo es el primer o el último dato.
        d0 = d0 or start_bound or end_bound
        d1 = d1 or end_bound
        if d0 > d1:
            d0, d1 = _parse_bound(hasta) or d1, _parse_bound(desde, end=True) or d0
        return d0, d1, "custom"
    span = hours if hours else 24
    return end_bound - timedelta(hours=span), end_bound, "ultimos"


def _pick_trunc(d0: datetime, d1: datetime, *, fine: bool = False) -> tuple[str, str]:
    span_h = max((d1 - d0).total_seconds() / 3600.0, 1.0)
    if fine and span_h <= 25:
        return "minute", "minuto"
    if span_h <= MAX_POINTS:
        return "hour", "hora"
    if span_h / 24 <= MAX_POINTS:
        return "day", "dia"
    return "week", "semana"


def _downsample(points: list[list[Any]], limit: int = MAX_POINTS) -> list[list[Any]]:
    if len(points) <= limit:
        return points
    step = max(len(points) // limit, 1)
    return [points[i] for i in range(0, len(points), step)][:limit]


def _empty_chart(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    base: dict[str, Any] = {"empty": True}
    if extra:
        base.update(extra)
    return base


def kpis(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
) -> dict[str, Any]:
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    start_bound, end_bound = data_bounds(db, ids)
    data_min = start_bound.date().isoformat() if start_bound else ""
    data_max = end_bound.date().isoformat() if end_bound else ""
    d0, d1, mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return {
            "data_min": data_min,
            "data_max": data_max,
            "empty": True,
            "mode": mode,
            "lecturas": 0,
            "avisos": 0,
            "avisos_por_nivel": {},
            "pct_normal": None,
            "pico": None,
            "desde": None,
            "hasta": None,
            "hasta_label": None,
        }

    lecturas = (
        db.query(func.count(GasReading.id))
        .filter(
            GasReading.sensor_id.in_(ids),
            GasReading.tiempo_inicio >= d0,
            GasReading.tiempo_inicio <= d1,
        )
        .scalar()
        or 0
    )
    alert_q = db.query(Alert).filter(Alert.sensor_id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
    avisos = alert_q.count()
    by_level: dict[str, int] = {}
    for level, n in (
        db.query(Alert.level, func.count(Alert.id))
        .filter(Alert.sensor_id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
        .group_by(Alert.level)
        .all()
    ):
        by_level[str(level)] = int(n)

    pico_row = (
        db.query(GasReading.leyendo, GasReading.tiempo_inicio, Sensor.gas_type, Sensor.unit, Site.name)
        .join(Sensor, Sensor.id == GasReading.sensor_id)
        .join(Site, Site.id == Sensor.site_id)
        .filter(
            GasReading.sensor_id.in_(ids),
            GasReading.tiempo_inicio >= d0,
            GasReading.tiempo_inicio <= d1,
        )
        .order_by(GasReading.leyendo.desc())
        .first()
    )
    pico = None
    if pico_row:
        pico = {
            "valor": float(pico_row[0]) if pico_row[0] is not None else None,
            "hora": pico_row[1].isoformat() if pico_row[1] else None,
            "gas": pico_row[2],
            "unidad": pico_row[3] or "",
            "zona": display_site_name(pico_row[4]),
        }

    return {
        "data_min": data_min,
        "data_max": data_max,
        "empty": lecturas == 0,
        "mode": mode,
        "lecturas": int(lecturas),
        "avisos": int(avisos),
        "avisos_por_nivel": by_level,
        "pct_normal": None,
        "pico": pico,
        "desde": d0.isoformat(),
        "hasta": d1.isoformat(),
        "desde_label": format_datetime_short(max(d0, start_bound) if start_bound else d0),
        "hasta_label": format_datetime_short(min(d1, end_bound) if end_bound else d1),
    }


def serie(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
    gas: str | None = None,
    peaks: bool = False,
) -> dict[str, Any]:
    """Serie por gas y unidad.

    Se leen las mediciones tal como llegaron: la rejilla regular de lecturas está casi
    vacía en los históricos y dejaba los gráficos sin puntos.

    ``peaks``: en vez del promedio, el valor más desfavorable de cada tramo (el más
    alto; en oxígeno, el más bajo), para que agrupar no esconda un pico.
    """
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return _empty_chart({"gases": [], "agrupado": "hora"})

    trunc, agrupado = _pick_trunc(d0, d1, fine=peaks)
    bucket = func.date_trunc(trunc, GasReading.tiempo_inicio)
    q = (
        db.query(
            Sensor.gas_type,
            Sensor.unit,
            bucket.label("bucket"),
            func.avg(GasReading.leyendo),
            func.min(GasReading.leyendo),
            func.max(GasReading.leyendo),
            func.count(GasReading.id),
        )
        .join(GasReading, GasReading.sensor_id == Sensor.id)
        .filter(
            GasReading.sensor_id.in_(ids),
            GasReading.tiempo_inicio >= d0,
            GasReading.tiempo_inicio <= d1,
        )
        .group_by(Sensor.gas_type, Sensor.unit, bucket)
        .order_by(Sensor.gas_type, bucket)
    )
    gas_codes = parse_gas_filter(gas)
    if gas_codes:
        q = q.filter(Sensor.gas_type.in_(gas_codes))

    # Un mismo gas puede medirse en dos unidades (CH₄ en %vol y %LEL): no se mezclan.
    by_gas: dict[tuple[str, str], dict[str, Any]] = {}
    for gas_type, unit, ts_bucket, avg_val, min_val, max_val, count in q.all():
        if gas_type is None or ts_bucket is None or avg_val is None:
            continue
        code = str(gas_type)
        slot = by_gas.setdefault(
            (code, unit or ""), {"puntos": [], "lecturas": 0, "min": None, "max": None}
        )
        value = avg_val
        if peaks:
            value = min_val if code == "O2" else max_val
        slot["puntos"].append([_iso_utc(ts_bucket), round(float(value), 4)])
        slot["lecturas"] += int(count)
        slot["min"] = float(min_val) if slot["min"] is None else min(slot["min"], float(min_val))
        slot["max"] = float(max_val) if slot["max"] is None else max(slot["max"], float(max_val))

    marks = _alert_marks(db, ids, d0, d1, trunc, by_gas)
    gases = [
        {
            "raw": code,
            "codigo": display_gas(code),
            "unidad": unit,
            "limites": limits_in_unit(db, code, unit),
            "puntos": _downsample(payload["puntos"]),
            "avisos": marks.get((code, unit), []),
            "lecturas": payload["lecturas"],
            "min": payload["min"],
            "max": payload["max"],
        }
        for (code, unit), payload in sorted(by_gas.items(), key=lambda item: item[0])
    ]
    return {"empty": not gases, "gases": gases, "agrupado": agrupado}


def _alert_marks(
    db: Session,
    ids: list[int],
    d0: datetime,
    d1: datetime,
    trunc: str,
    by_gas: dict[tuple[str, str], dict[str, Any]],
) -> dict[tuple[str, str], list[list[Any]]]:
    """Avisos del periodo sobre la línea de su gas: [momento, valor, nivel, cuántos]."""
    bucket = func.date_trunc(trunc, Alert.created_at)
    rows = (
        db.query(Sensor.gas_type, Sensor.unit, bucket, Alert.level, func.count(Alert.id))
        .join(Alert, Alert.sensor_id == Sensor.id)
        .filter(Sensor.id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
        .group_by(Sensor.gas_type, Sensor.unit, bucket, Alert.level)
        .order_by(bucket)
        .all()
    )
    values = {key: dict(payload["puntos"]) for key, payload in by_gas.items()}
    out: dict[tuple[str, str], list[list[Any]]] = {}
    for gas_type, unit, ts, level, count in rows:
        key = (str(gas_type), unit or "")
        moment = _iso_utc(ts)
        value = values.get(key, {}).get(moment)
        if value is not None:
            out.setdefault(key, []).append([moment, value, copy.status_key(level), int(count)])
    return out


ALERT_LIST_LIMIT = 200


def avisos_lista(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
    gas: str | None = None,
) -> dict[str, Any]:
    """Avisos ocurridos en el periodo, abiertos o cerrados: primero los más graves."""
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return {"items": [], "total": 0}
    q = (
        db.query(Alert, Sensor)
        .join(Sensor, Sensor.id == Alert.sensor_id)
        .filter(Sensor.id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
    )
    codes = parse_gas_filter(gas)
    if codes:
        q = q.filter(Sensor.gas_type.in_(codes))
    rank = case((Alert.level == "evacuar", 0), (Alert.level == "actuar", 1), else_=2)
    items = []
    for alert, sensor in q.order_by(rank, Alert.created_at.desc()).limit(ALERT_LIST_LIMIT):
        duration = "—"
        if alert.resolved_at and alert.resolved_at > alert.created_at:
            minutes = max(1, round((alert.resolved_at - alert.created_at).total_seconds() / 60))
            duration = copy.CONFIABILIDAD_UI["unit_min"].format(n=copy.number_es(minutes))
        elif alert.resolved_at:
            duration = copy.TABLERO_UI["one_reading"]
        wall = alert.origin in copy.WALL_CLOCK_ORIGINS
        items.append(
            {
                "id": alert.id,
                "status_key": copy.status_key(alert.level),
                "gas": display_gas(sensor.gas_type),
                "sensor_code": display_sensor_code(sensor.code),
                "when": format_datetime_short(alert.created_at) if wall else format_system_time(alert.created_at),
                "duration": duration,
                "state": copy.ALERT_STATE.get(alert.status, alert.status),
            }
        )
    return {"items": items, "total": q.count()}


def _iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


HISTORY_MAX_WINDOWS = 400


def historial(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
) -> dict[str, Any]:
    """Un gráfico por gas con sus límites y los avisos del periodo marcados."""
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    start_bound, end_bound = data_bounds(db, ids)
    d0, d1, mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    out: dict[str, Any] = {
        "empty": True,
        "mode": mode,
        "gases": [],
        "data_min": start_bound.date().isoformat() if start_bound else "",
        "data_max": end_bound.date().isoformat() if end_bound else "",
    }
    if d0 is None or d1 is None or not ids:
        return out
    data = serie(
        db, user, desde=d0.isoformat(), hasta=d1.isoformat(), site_id=site_id, peaks=True
    )
    windows: dict[tuple[str, str], list[dict[str, str]]] = {}
    counts: dict[tuple[str, str], int] = {}
    rows = (
        db.query(Sensor.gas_type, Sensor.unit, Alert.created_at, Alert.resolved_at)
        .join(Alert, Alert.sensor_id == Sensor.id)
        .filter(Sensor.id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
        .order_by(Alert.created_at.desc())
        .all()
    )
    for gas_type, unit, created, resolved in rows:
        key = (str(gas_type), unit or "")
        counts[key] = counts.get(key, 0) + 1
        bucket = windows.setdefault(key, [])
        if len(bucket) < HISTORY_MAX_WINDOWS:
            end = min(resolved, d1) if resolved and resolved > created else created
            bucket.append({"start": _iso_utc(created), "end": _iso_utc(end)})
    out.update(
        {
            "empty": data["empty"],
            "agrupado": data["agrupado"],
            "desde": d0.date().isoformat(),
            "hasta": d1.date().isoformat(),
            "desde_label": format_datetime_short(d0),
            "hasta_label": format_datetime_short(d1),
            "gases": [
                {
                    "nombre": item["codigo"],
                    "unidad": item["unidad"],
                    "lecturas": item["lecturas"],
                    "min": item["min"],
                    "max": item["max"],
                    "avisos": counts.get((item["raw"], item["unidad"]), 0),
                    "chart": {
                        "measured": item["puntos"],
                        "unit": item["unidad"],
                        "thresholds": item["limites"],
                        "alert_windows": windows.get((item["raw"], item["unidad"]), []),
                    },
                }
                for item in data["gases"]
            ],
        }
    )
    return out


def avisos_por_dia(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
) -> dict[str, Any]:
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return _empty_chart(
            {"dias": [], "series": {"vigilar": [], "actuar": [], "evacuar": []}}
        )

    day = func.date_trunc("day", Alert.created_at)
    rows = (
        db.query(day.label("dia"), Alert.level, func.count(Alert.id))
        .filter(Alert.sensor_id.in_(ids), Alert.created_at >= d0, Alert.created_at <= d1)
        .group_by(day, Alert.level)
        .order_by(day)
        .all()
    )

    days_set: dict[str, dict[str, int]] = {}
    for dia, level, count in rows:
        if dia is None:
            continue
        key = dia.date().isoformat()
        bucket = days_set.setdefault(key, {"vigilar": 0, "actuar": 0, "evacuar": 0})
        sk = copy.status_key(str(level))
        if sk in bucket:
            bucket[sk] += int(count)

    dias = sorted(days_set.keys())
    series = {
        level: [days_set[d][level] for d in dias]
        for level in ("vigilar", "actuar", "evacuar")
    }
    return {"empty": not dias, "dias": dias, "series": series}


def _closeness(limits: list[dict[str, Any]], peak: float, low: float) -> float | None:
    """Qué tan cerca estuvo del primer límite: 1 es justo en el límite."""
    ratios: list[float] = []
    for item in limits:
        value = item["value"]
        if value <= 0:
            continue
        if item["direction"] == "below":
            ratios.append(value / low if low > 0 else 2.0)
        else:
            ratios.append(max(peak, 0.0) / value)
    return max(ratios) if ratios else None


def calor(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
) -> dict[str, Any]:
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return _empty_chart({"zonas": [], "horas": [], "valores": []})

    hour = func.extract("hour", GasReading.tiempo_inicio).label("hora")
    rows = (
        db.query(
            Site.id,
            Site.name,
            Sensor.gas_type,
            Sensor.unit,
            hour,
            func.max(GasReading.leyendo),
            func.min(GasReading.leyendo),
        )
        .join(Sensor, Sensor.id == GasReading.sensor_id)
        .join(Site, Site.id == Sensor.site_id)
        .filter(
            GasReading.sensor_id.in_(ids),
            GasReading.tiempo_inicio >= d0,
            GasReading.tiempo_inicio <= d1,
        )
        .group_by(Site.id, Site.name, Sensor.gas_type, Sensor.unit, hour)
        .all()
    )

    zonas_idx: dict[int, str] = {}
    horas = list(range(24))
    grid: dict[tuple[int, int], float] = {}
    limits: dict[tuple[str, str], list[dict[str, Any]]] = {}

    for site_id_row, site_name, gas_type, unit, h, peak, low in rows:
        if site_id_row is None or h is None or peak is None or gas_type is None:
            continue
        gas_key = (str(gas_type), unit or "")
        if gas_key not in limits:
            limits[gas_key] = limits_in_unit(db, *gas_key)
        ratio = _closeness(limits[gas_key], float(peak), float(low))
        if ratio is None:
            continue
        zonas_idx[int(site_id_row)] = display_site_name(site_name)
        key = (int(site_id_row), int(h))
        grid[key] = max(grid.get(key, 0.0), ratio)

    zonas = [zonas_idx[i] for i in sorted(zonas_idx)]
    valores: list[list[Any]] = []
    for index, sid in enumerate(sorted(zonas_idx)):
        for h in horas:
            # Sin lecturas a esa hora queda vacío: no es lo mismo que «cero gas».
            value = grid.get((sid, h))
            valores.append([index, h, None if value is None else round(value, 3)])

    return {
        "empty": not zonas_idx,
        "zonas": zonas,
        "horas": horas,
        "valores": valores,
    }


def ranking(
    db: Session,
    user,
    *,
    desde: str | None = None,
    hasta: str | None = None,
    hours: int | None = None,
    site_id: int | None = None,
) -> dict[str, Any]:
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return _empty_chart({"items": []})

    alert_rows = (
        db.query(Sensor.id, Sensor.code, func.count(Alert.id).label("n"))
        .join(Alert, Alert.sensor_id == Sensor.id)
        .filter(
            Sensor.id.in_(ids),
            Alert.created_at >= d0,
            Alert.created_at <= d1,
        )
        .group_by(Sensor.id, Sensor.code)
        .order_by(func.count(Alert.id).desc())
        .limit(10)
        .all()
    )
    if alert_rows:
        items = [
            {"sensor_id": int(sid), "nombre": display_sensor_code(code), "valor": int(n)}
            for sid, code, n in alert_rows
            if n
        ]
        return {"empty": not items, "items": items, "cuenta": "avisos"}

    read_rows = (
        db.query(Sensor.id, Sensor.code, func.count(GasReading.id))
        .join(GasReading, GasReading.sensor_id == Sensor.id)
        .filter(
            Sensor.id.in_(ids),
            GasReading.tiempo_inicio >= d0,
            GasReading.tiempo_inicio <= d1,
        )
        .group_by(Sensor.id, Sensor.code)
        .order_by(func.count(GasReading.id).desc())
        .limit(10)
        .all()
    )
    items = [
        {"sensor_id": int(sid), "nombre": display_sensor_code(code), "valor": int(n)}
        for sid, code, n in read_rows
        if n
    ]
    return {"empty": not items, "items": items, "cuenta": "lecturas"}