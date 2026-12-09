"""Servicio del Tablero: KPIs y series respecto a la última lectura."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.alerts.models import Alert
from app.modules.catalog import repository as catalog_repo
from app.modules.sensors_ingestion.models import GasReading, ReadingGrid, Sensor, Site
from app.modules.sensors_ingestion.query import data_bounds
from app.shared import copy
from app.shared.formatting import display_sensor_code, display_site_name, format_datetime_short
from app.shared.gas_catalog import display_gas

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

    if desde and hasta:
        try:
            d0 = datetime.fromisoformat(desde).replace(tzinfo=timezone.utc)
            d1 = datetime.fromisoformat(hasta).replace(tzinfo=timezone.utc)
            return d0, d1, "custom"
        except ValueError:
            pass
    span = hours if hours else 24
    return end_bound - timedelta(hours=span), end_bound, "ultimos"


def _limits_for_gas(db: Session, gas_code: str, at: datetime) -> dict[str, float | None]:
    lim: dict[str, float | None] = {"vigilar": None, "actuar": None, "evacuar": None}
    for row in catalog_repo.thresholds_for_gas(db, gas_code, at=at):
        if row.level in lim:
            lim[row.level] = float(row.value)
    return lim


def _pick_trunc(d0: datetime, d1: datetime) -> tuple[str, str]:
    span_h = max((d1 - d0).total_seconds() / 3600.0, 1.0)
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
    d0, d1, mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return {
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
        "empty": lecturas == 0,
        "mode": mode,
        "lecturas": int(lecturas),
        "avisos": int(avisos),
        "avisos_por_nivel": by_level,
        "pct_normal": None,
        "pico": pico,
        "desde": d0.isoformat(),
        "hasta": d1.isoformat(),
        "hasta_label": format_datetime_short(d1),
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
) -> dict[str, Any]:
    ids = _filter_ids(db, _sensor_ids(db, user), site_id=site_id)
    d0, d1, _mode = resolve_range(db, ids, desde=desde, hasta=hasta, hours=hours)
    if d0 is None or d1 is None or not ids:
        return _empty_chart({"gases": [], "agrupado": "hora"})

    trunc, agrupado = _pick_trunc(d0, d1)
    bucket = func.date_trunc(trunc, ReadingGrid.ts)

    q = (
        db.query(
            Sensor.gas_type,
            Sensor.unit,
            bucket.label("bucket"),
            func.avg(ReadingGrid.value),
        )
        .join(ReadingGrid, ReadingGrid.sensor_id == Sensor.id)
        .filter(
            ReadingGrid.sensor_id.in_(ids),
            ReadingGrid.ts >= d0,
            ReadingGrid.ts <= d1,
            ReadingGrid.is_missing.is_(False),
            ReadingGrid.value.isnot(None),
        )
        .group_by(Sensor.gas_type, Sensor.unit, bucket)
        .order_by(Sensor.gas_type, bucket)
    )
    gas_codes = parse_gas_filter(gas)
    if gas_codes:
        q = q.filter(Sensor.gas_type.in_(gas_codes))

    rows = q.all()
    if not rows:
        bucket_gr = func.date_trunc(trunc, GasReading.tiempo_inicio)
        q2 = (
            db.query(
                Sensor.gas_type,
                Sensor.unit,
                bucket_gr.label("bucket"),
                func.avg(GasReading.leyendo),
            )
            .join(GasReading, GasReading.sensor_id == Sensor.id)
            .filter(
                GasReading.sensor_id.in_(ids),
                GasReading.tiempo_inicio >= d0,
                GasReading.tiempo_inicio <= d1,
                GasReading.leyendo.isnot(None),
            )
            .group_by(Sensor.gas_type, Sensor.unit, bucket_gr)
            .order_by(Sensor.gas_type, bucket_gr)
        )
        if gas_codes:
            q2 = q2.filter(Sensor.gas_type.in_(gas_codes))
        rows = q2.all()

    by_gas: dict[str, dict[str, Any]] = {}
    for gas_type, unit, ts_bucket, avg_val in rows:
        if gas_type is None or ts_bucket is None or avg_val is None:
            continue
        code = str(gas_type)
        slot = by_gas.setdefault(
            code,
            {"codigo": display_gas(code), "unidad": unit or "", "puntos": [], "raw": code},
        )
        t = ts_bucket
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        slot["puntos"].append([t.isoformat(), round(float(avg_val), 4)])

    gases: list[dict[str, Any]] = []
    for code, payload in sorted(by_gas.items(), key=lambda item: item[0]):
        puntos = _downsample(payload["puntos"])
        limits = _limits_for_gas(db, payload["raw"], d1)
        gases.append(
            {
                "codigo": payload["codigo"],
                "unidad": payload["unidad"],
                "limite": limits,
                "puntos": puntos,
            }
        )

    return {"empty": not gases, "gases": gases, "agrupado": agrupado}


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

    hour = func.extract("hour", ReadingGrid.ts).label("hora")
    rows = (
        db.query(
            Site.id,
            Site.name,
            Sensor.gas_type,
            hour,
            func.max(ReadingGrid.value),
        )
        .join(Sensor, Sensor.id == ReadingGrid.sensor_id)
        .join(Site, Site.id == Sensor.site_id)
        .filter(
            ReadingGrid.sensor_id.in_(ids),
            ReadingGrid.ts >= d0,
            ReadingGrid.ts <= d1,
            ReadingGrid.is_missing.is_(False),
            ReadingGrid.value.isnot(None),
        )
        .group_by(Site.id, Site.name, Sensor.gas_type, hour)
        .all()
    )
    if not rows:
        hour_gr = func.extract("hour", GasReading.tiempo_inicio).label("hora")
        rows = (
            db.query(
                Site.id,
                Site.name,
                Sensor.gas_type,
                hour_gr,
                func.max(GasReading.leyendo),
            )
            .join(Sensor, Sensor.id == GasReading.sensor_id)
            .join(Site, Site.id == Sensor.site_id)
            .filter(
                GasReading.sensor_id.in_(ids),
                GasReading.tiempo_inicio >= d0,
                GasReading.tiempo_inicio <= d1,
                GasReading.leyendo.isnot(None),
            )
            .group_by(Site.id, Site.name, Sensor.gas_type, hour_gr)
            .all()
        )

    zonas_idx: dict[int, str] = {}
    horas = list(range(24))
    grid: dict[tuple[int, int], float] = {}

    for site_id_row, site_name, gas_type, h, peak in rows:
        if site_id_row is None or h is None or peak is None or gas_type is None:
            continue
        zonas_idx[int(site_id_row)] = display_site_name(site_name)
        lim = _limits_for_gas(db, str(gas_type), d1).get("vigilar")
        ratio = float(peak) / lim if lim and lim > 0 else 0.0
        key = (int(site_id_row), int(h))
        grid[key] = max(grid.get(key, 0.0), ratio)

    zonas = [zonas_idx[i] for i in sorted(zonas_idx)]
    zona_pos = {sid: index for index, sid in enumerate(sorted(zonas_idx))}
    valores: list[list[float]] = []
    for sid, index in zona_pos.items():
        for h in horas:
            valores.append([index, h, round(grid.get((sid, h), 0.0), 3)])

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
        return {"empty": not items, "items": items}

    read_rows = (
        db.query(Sensor.id, Sensor.code, func.count(ReadingGrid.ts))
        .join(ReadingGrid, ReadingGrid.sensor_id == Sensor.id)
        .filter(
            Sensor.id.in_(ids),
            ReadingGrid.ts >= d0,
            ReadingGrid.ts <= d1,
            ReadingGrid.is_missing.is_(False),
        )
        .group_by(Sensor.id, Sensor.code)
        .order_by(func.count(ReadingGrid.ts).desc())
        .limit(10)
        .all()
    )
    if not read_rows:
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
    return {"empty": not items, "items": items}