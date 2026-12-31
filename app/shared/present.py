"""Presentación operativa: sensores, avisos y cifras en lenguaje natural."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.modules.catalog import repository as catalog_repo
from app.modules.forecasting import repository as forecast_repo
from app.shared import copy
from app.shared.formatting import display_gas, format_datetime_short, format_system_time
from app.shared.limits import limits_in_unit
from app.shared.reading_dates import BOGOTA
from ml_core.forecasting.problem import ProblemSpec

ROOT = Path(__file__).resolve().parents[2]
G0_PATH = ROOT / "reports" / "diagnostico" / "g0_decision.json"

ATTENTION_KEYS = {"vigilar", "actuar", "evacuar"}


def grid_step_minutes(db: Session | None = None) -> int:
    if db is not None:
        try:
            raw = catalog_repo.get_setting(db, "grid_step_minutes")
        except Exception:  # noqa: BLE001 — catálogo ausente en DB no migrada
            raw = None
        if raw is not None:
            try:
                return int(raw)
            except (TypeError, ValueError):
                pass
    spec = load_spec()
    return int(spec.grid_step_minutes)


def load_spec() -> ProblemSpec:
    if G0_PATH.exists():
        return ProblemSpec.from_g0_file(G0_PATH, lookback=60)
    return ProblemSpec(lookback=60, horizons=(6, 12, 18), grid_step_minutes=6)


def g0_context() -> dict[str, Any]:
    spec = load_spec()
    payload: dict[str, Any] = {}
    if G0_PATH.exists():
        payload = json.loads(G0_PATH.read_text(encoding="utf-8"))
    return {
        "horizons": list(spec.horizons),
        "grid_step": spec.grid_step_minutes,
        "note": copy.g0_note(list(spec.horizons)),
        "raw": payload,
    }


def present_card(card: dict[str, Any]) -> dict[str, Any]:
    level = copy.status_key(card.get("risk_level"))
    last = card.get("last_value")
    unit = card.get("unit") or "%"
    now_txt = f"{str(last).replace('.', ',')} {unit}" if last not in (None, "") else "—"
    expected = card.get("predicted_concentration")
    expected_txt = copy.expected_around(expected, unit) if expected is not None else copy.NO_MODEL
    return {
        **card,
        "status_key": level,
        "status_word": copy.status_word(level),
        "status_icon": copy.status_icon(level),
        "now_txt": now_txt,
        "next_txt": expected_txt,
        "href": f"/sensores/{card.get('sensor_id')}",
        "zone_href": f"/zonas/{card.get('site_id')}",
    }


def attention_count(cards: list[dict[str, Any]]) -> int:
    zones: set[Any] = set()
    for card in cards:
        presented = present_card(card)
        if presented["status_key"] in ATTENTION_KEYS:
            zones.add(card.get("site_id") or card.get("sensor_id"))
    return len(zones)


def present_alert(alert: dict[str, Any]) -> dict[str, Any]:
    level = copy.status_key(alert.get("level"))
    why = alert.get("plain_message") or alert.get("message") or "Los sensores muestran un cambio en esta zona."
    action = (
        alert.get("plain_recommendation")
        or alert.get("recommendation")
        or "revisar la ventilación y preparar la salida del personal"
    )
    raw_now = alert.get("now_value")
    raw_expected = alert.get("expected_value")
    raw_limit = alert.get("limit_value")
    now_value = raw_now if raw_now is not None else None
    expected = raw_expected if raw_expected is not None else None
    limit = raw_limit if raw_limit is not None else None
    minutes = alert.get("minutes")
    expected_at = alert.get("expected_at")
    if minutes is None and expected_at:
        minutes = _minutes_from(expected_at)
    kind = alert.get("kind") or "confirmado"
    texts = copy.alert_card(
        level=level,
        gas=alert.get("gas_type") or "Gas",
        zone=alert.get("site_name") or alert.get("sensor_code") or "Zona",
        minutes=minutes,
        now_value="" if now_value is None else str(now_value),
        expected="" if expected is None else str(expected),
        limit="" if limit is None else str(limit),
        why=str(why).rstrip("."),
        action=str(action).rstrip("."),
        kind=kind if kind in {"anticipado", "confirmado"} else "confirmado",
        below=alert.get("limit_direction") == "below",
    )
    status_ui = copy.ALERT_STATE.get(alert.get("status") or "", alert.get("status") or "")
    kind_key = kind if kind in {"anticipado", "confirmado"} else "confirmado"
    kind_info = copy.ALERT_KIND[kind_key]
    unit = (alert.get("unit") or "").strip()

    def _with_unit(value: Any) -> str | None:
        if value is None:
            return None
        return f"{copy.number_es(value)} {unit}".strip()

    horizon = alert.get("horizon_min")
    if horizon is None and kind_key == "anticipado" and minutes is not None:
        horizon = minutes
    from app.shared.reading_dates import reading_dates

    dates = reading_dates(alert.get("measured_at"), alert.get("loaded_at"))
    presented = {
        **alert,
        **texts,
        "kind_key": kind_key,
        "kind_label": kind_info["label"],
        "kind_icon": kind_info["icon"],
        "kind_help": kind_info["help"],
        "now_unit_txt": _with_unit(now_value),
        "expected_unit_txt": _with_unit(expected) if kind_key == "anticipado" else None,
        "limit_unit_txt": _with_unit(limit),
        "horizon_txt": copy.ALERT_FACTS["horizonte_valor"].format(n=horizon)
        if (kind_key == "anticipado" and horizon is not None)
        else None,
        "dates": dates,
        "status_key": level,
        "status_word": copy.status_word(level),
        "status_icon": copy.status_icon(level),
        "status_ui": status_ui,
        "href": f"/avisos/{alert.get('id')}",
        "minutes": minutes,
        "now_txt": None if now_value is None else str(now_value),
        "expected_txt": None if expected is None else str(expected),
        "limit_txt": None if limit is None else str(limit),
        "show_metrics": any(v is not None for v in (now_value, expected, limit)),
        "show_expected": expected is not None,
        "why_text": str(why).rstrip("."),
        "action_text": str(action).rstrip("."),
    }
    for key in ("created_at", "acknowledged_at", "resolved_at", "expected_at"):
        val = presented.get(key)
        if isinstance(val, datetime):
            # Marcas del sistema (UTC real) → hora de Colombia, como la fecha de carga.
            # Los avisos históricos nacen de una medición: su inicio y su cierre ya
            # vienen con la hora de pared del detector.
            from_reading = alert.get("origin") in copy.WALL_CLOCK_ORIGINS and key != "acknowledged_at"
            if val.tzinfo is not None and not from_reading:
                val = val.astimezone(BOGOTA)
            presented[key] = format_datetime_short(val)
    return presented


def chart_now_and_next(
    db: Session,
    sensor_id: int,
    *,
    hours: float = 1.0,
) -> dict[str, Any]:
    from app.modules.dashboard import service as dash_service
    from app.modules.forecasting.service import reference_time
    from app.modules.sensors_ingestion.models import Sensor

    window_h = max(1, int(hours))
    series = dash_service.series_for_sensor(db, sensor_id, hours=window_h)
    points = series.get("points") or []
    ref = reference_time(db, sensor_id)
    # Para la vista "ahora": última hora relativa al último dato, no al reloj.
    cutoff = ref - timedelta(minutes=60) if window_h <= 1 else ref - timedelta(hours=window_h)
    measured: list[dict[str, Any]] = []
    for p in points:
        ts = _parse_ts(p.get("t"))
        if ts is None:
            continue
        if ts < cutoff:
            continue
        measured.append({"t": ts.isoformat(), "v": p.get("leyendo")})
    fc = forecast_repo.latest_for_sensor(db, sensor_id)
    expected: list[dict[str, Any]] = []
    band: list[dict[str, Any]] = []
    if fc is not None:
        qs = sorted(fc.quantiles or [], key=lambda q: q.horizon_min)
        base = fc.issued_at
        if measured:
            last_t = _parse_ts(measured[-1]["t"]) or base
            last_v = measured[-1]["v"]
            expected.append({"t": last_t.isoformat(), "v": last_v})
            band.append({"t": last_t.isoformat(), "lo": last_v, "hi": last_v})
        for q in qs:
            if q.q50 is None:
                continue
            # No pintar relleno artificial en 0 cuando todo el tramo es cero plano
            ts = base + timedelta(minutes=int(q.horizon_min))
            expected.append({"t": ts.isoformat(), "v": q.q50})
            band.append({"t": ts.isoformat(), "lo": q.q10, "hi": q.q90})
        # Si el pronóstico es solo ceros, no lo usamos (B12)
        if expected and all(
            (p.get("v") is None or float(p["v"]) == 0.0) for p in expected[1:] or expected
        ):
            vals = [float(p["v"]) for p in expected if p.get("v") is not None]
            if vals and all(v == 0.0 for v in vals) and not measured:
                expected = []
                band = []
            elif vals and all(v == 0.0 for v in vals) and measured:
                expected = []
                band = []
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    gas_code = sensor.gas_type if sensor else None
    thresholds = []
    if gas_code:
        thresholds = limits_in_unit(db, gas_code, sensor.unit)
    if not expected:
        # Últimas ~60 lecturas reales cuando no hay pronóstico usable (B12)
        measured = []
        for p in (points or [])[-60:]:
            ts = _parse_ts(p.get("t"))
            if ts is None:
                continue
            measured.append({"t": ts.isoformat(), "v": p.get("leyendo")})
    data_until = series.get("data_until") or ref.isoformat()
    until_label = format_datetime_short(_parse_ts(data_until) or ref)
    texts = {
        "gas": series.get("gas_type") or "Gas",
        "codigo": series.get("sensor_code") or "",
        "zona": series.get("site_name") or "—",
        "fecha": until_label,
    }
    return {
        "title": copy.CHART_NOW["title"].format(**texts).strip(),
        "sub": copy.CHART_NOW["sub" if thresholds else "sub_no_limit"].format(**texts),
        "measured": measured,
        "expected": expected,
        "band": band,
        "thresholds": thresholds,
        "now": ref.isoformat(),
        # «Ahora» solo si de verdad es ahora: con datos viejos es la última lectura.
        "now_label": None
        if datetime.now(UTC) - ref < timedelta(hours=6)
        else copy.CHART_NOW["last_mark"],
        "reference_time": ref.isoformat(),
        "data_until": data_until,
        "data_until_label": format_datetime_short(_parse_ts(data_until) or ref),
        "empty_message": copy.CHART_EMPTY if not measured else None,
        "no_forecast_message": (
            None if expected else copy.EMPTY.get("pronostico") or copy.NO_MODEL
        ),
        "unit": series.get("unit") or "%",
        "gas": series.get("gas_type"),
        "has_forecast": bool(expected),
    }


def chart_around_alert(db: Session, alert: Any) -> dict[str, Any]:
    """Lecturas del detector desde una hora antes del aviso hasta media hora después."""
    from app.modules.sensors_ingestion.models import GasReading, Sensor, Site
    from app.shared.formatting import display_gas, display_sensor_code, display_site_name

    if alert.origin not in copy.WALL_CLOCK_ORIGINS:
        return chart_now_and_next(db, alert.sensor_id)
    at = alert.created_at
    sensor, site = (
        db.query(Sensor, Site).outerjoin(Site, Site.id == Sensor.site_id).filter(Sensor.id == alert.sensor_id).one()
    )
    rows = (
        db.query(GasReading.tiempo_inicio, GasReading.leyendo)
        .filter(
            GasReading.sensor_id == sensor.id,
            GasReading.tiempo_inicio >= at - timedelta(minutes=60),
            GasReading.tiempo_inicio <= at + timedelta(minutes=30),
        )
        .order_by(GasReading.tiempo_inicio)
        .all()
    )
    return {
        "title": copy.CHART_NOW["title"].format(
            gas=display_gas(sensor.gas_type), codigo=display_sensor_code(sensor.code)
        ),
        "sub": copy.CHART_NOW["sub_alert"].format(
            zona=display_site_name(site.name) if site else "—", fecha=format_datetime_short(at)
        ),
        "measured": [{"t": t.isoformat(), "v": v} for t, v in rows],
        "expected": [],
        "band": [],
        "thresholds": limits_in_unit(db, sensor.gas_type, sensor.unit),
        "now": at.isoformat(),
        "now_label": copy.CHART_NOW["alert_mark"],
        "unit": sensor.unit,
        "empty_message": None if rows else copy.CHART_EMPTY,
        "has_forecast": False,
    }


def reliability_snapshot(db: Session) -> dict[str, Any]:
    from app.modules.alerts.models import Alert, AlertOutcome

    rows = (
        db.query(AlertOutcome.outcome, AlertOutcome.lead_minutes, Alert.created_at)
        .join(Alert, Alert.id == AlertOutcome.alert_id)
        .all()
    )
    leads: list[float] = []
    dates: list[datetime] = []
    timely = missed = unnecessary = 0
    for outcome, lead, created in rows:
        key = (outcome or "").lower()
        if key in {"acierto", "timely", "a_tiempo", "acertado"}:
            timely += 1
            if lead is not None:
                leads.append(float(lead))
        elif key in {"omitido", "fn", "no_avisado"}:
            missed += 1
        elif key in {"falsa", "falsa_alarma", "fa", "innecesario"}:
            unnecessary += 1
        else:
            continue
        dates.append(created)
    # «De cada 10 situaciones peligrosas»: los avisos innecesarios no son situaciones.
    total = timely + missed
    if not total:
        return {
            "has_data": False,
            "recall_phrase": "Aún no hay suficientes situaciones para hablar de anticipación.",
            "fa_phrase": "Todavía no contamos avisos innecesarios.",
            "lead_phrase": "Cuando haya avisos evaluados, aquí veremos los minutos de anticipación.",
            "missed": 0,
            "timely": 0,
            "unnecessary": unnecessary,
            "total": 0,
            "lead_avg": None,
            "pictogram_ok": 0,
            "period_label": "",
        }
    per_10 = round(10 * timely / total)
    lead_avg = round(sum(leads) / len(leads)) if leads else None
    return {
        "has_data": True,
        "recall_phrase": copy.reliability_recall(per_10),
        "lead_phrase": copy.reliability_lead(lead_avg) if lead_avg is not None else "",
        "fa_phrase": copy.reliability_fa(unnecessary),
        "missed": missed,
        "timely": timely,
        "unnecessary": unnecessary,
        "total": total,
        "lead_avg": lead_avg,
        "pictogram_ok": per_10,
        "period_label": f"{min(dates):%d/%m/%Y} – {max(dates):%d/%m/%Y}",
    }


def data_quality(db: Session) -> dict[str, Any]:
    from sqlalchemy import func

    from app.modules.sensors_ingestion.models import DataQualityIssue, GasReading, Sensor

    since = datetime.now(UTC) - timedelta(hours=24)
    coverage = (
        db.query(Sensor.id, Sensor.code, func.count(GasReading.id))
        .outerjoin(
            GasReading,
            (GasReading.sensor_id == Sensor.id) & (GasReading.tiempo_inicio >= since),
        )
        .group_by(Sensor.id, Sensor.code)
        .all()
    )
    issues = (
        db.query(DataQualityIssue)
        .order_by(DataQualityIssue.detected_at.desc())
        .limit(50)
        .all()
    )
    return {
        "coverage": [
            {"sensor": code, "readings_24h": int(n or 0)} for _sid, code, n in coverage
        ],
        "issues": [
            {
                "code": i.code,
                "severity": i.severity,
                "when": format_system_time(i.detected_at),
            }
            for i in issues
        ],
        "g0": g0_context(),
    }


def list_limits(db: Session) -> list[dict[str, Any]]:
    from app.modules.catalog.models import NormativeThreshold

    rows = (
        db.query(NormativeThreshold)
        .order_by(NormativeThreshold.gas_code.asc(), NormativeThreshold.level.asc())
        .all()
    )
    out: list[dict[str, Any]] = []
    for row in rows:
        out.append(
            {
                "gas": display_gas(row.gas_code),
                "level": copy.status_word(row.level),
                "status_key": copy.status_key(row.level),
                "value": copy.number_es(float(row.value)),
                "source": row.article or row.source_reference,
                "metric": row.metric,
                "metric_plain": {
                    "instantaneo": "lectura del momento",
                    "twa_8h": "promedio de 8 horas",
                    "stel_15min": "promedio de 15 minutos",
                }.get(row.metric, row.metric),
                "verified": bool(row.verified),
                "verified_label": "Verificado" if row.verified else "Por verificar",
            }
        )
    return out


def _parse_ts(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        ts = value
    else:
        try:
            ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return ts


def _minutes_from(value: Any) -> int | None:
    ts = _parse_ts(value)
    if ts is None:
        return None
    delta = (ts - datetime.now(UTC)).total_seconds() / 60.0
    if delta <= 0:
        return None
    return int(round(delta))
