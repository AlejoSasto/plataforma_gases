"""Vistas HTML en rutas de lenguaje natural (Plan 18)."""

from __future__ import annotations

from typing import Annotated, Optional
import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.modules.alerts import service as alerts_service
from app.modules.dashboard import service as dash_service
from app.modules.dashboard.nav import template_context
from app.modules.ml_training import service as ml_service
from app.modules.ml_training.repository import get_model
from app.modules.stakeholders import service as stake_service
from app.modules.users import service as users_service
from app.modules.users.models import User
from app.shared import copy
from app.shared import present
from app.shared.dependencies import CurrentUser, DbSession, require_permission
from app.shared.exceptions import NotFoundError, PermissionDeniedError
from app.shared.pagination import PageParams
from app.shared.params import OptionalHours, OptionalInt
from app.shared.templating import make_templates

router = APIRouter(tags=["ui"])
TEMPLATES = make_templates()

CanAlerts = Annotated[object, Depends(require_permission("alerts.view"))]
CanResolve = Annotated[object, Depends(require_permission("alerts.resolve"))]
CanSensors = Annotated[object, Depends(require_permission("sensors.manage"))]
CanUpload = Annotated[object, Depends(require_permission("data.upload"))]
CanQuality = Annotated[object, Depends(require_permission("data.quality.view"))]
CanThresholds = Annotated[object, Depends(require_permission("thresholds.manage"))]
CanTrain = Annotated[object, Depends(require_permission("models.train"))]
CanUsers = Annotated[object, Depends(require_permission("users.manage"))]
CanKiosk = Annotated[object, Depends(require_permission("kiosk.manage"))]
CanRoles = Annotated[object, Depends(require_permission("roles.manage"))]
CanStake = Annotated[object, Depends(require_permission("stakeholders.manage"))]
CanAudit = Annotated[object, Depends(require_permission("audit.view"))]
CanReports = Annotated[object, Depends(require_permission("reports.export"))]
CanPred = Annotated[object, Depends(require_permission("predictions.view"))]


def _gone(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=301)


def _render(request: Request, name: str, user: CurrentUser | None, **ctx) -> HTMLResponse:
    base = template_context(
        user,
        title=ctx.pop("title", ""),
        active_nav=ctx.pop("active_nav", ""),
    ) if user is not None else {"current_user": None, "permissions": set(), "roles": set(), "title": ctx.pop("title", ""), "active_nav": ""}
    base.update(ctx)
    base.setdefault("sala", False)
    return TEMPLATES.TemplateResponse(request, name, base)


def _hoy_context(
    db,
    user: CurrentUser,
    *,
    site_ids: list[int] | None = None,
    skip_scope: bool = False,
    focus_site_id: int | None = None,
) -> dict:
    from app.shared.access import scoped_site_ids, user_has_permission

    sites = dash_service.list_sites(db, user=None if skip_scope else user)
    if site_ids:
        sites = [s for s in sites if s["id"] in set(site_ids)]
    raw_cards = dash_service.semaforo(db, user=None if skip_scope else user)
    if site_ids:
        allowed = set(site_ids)
        raw_cards = [c for c in raw_cards if c.get("site_id") in allowed]
    cards = [present.present_card(c) for c in raw_cards]
    n_att = present.attention_count(raw_cards)
    banner_level = "normal"
    keys = [c["status_key"] for c in cards]
    if "evacuar" in keys:
        banner_level = "evacuar"
    elif "actuar" in keys:
        banner_level = "actuar"
    elif "vigilar" in keys:
        banner_level = "vigilar"
    focus = next((c for c in cards if c["status_key"] == banner_level), cards[0] if cards else None)
    from app.shared.freshness import data_freshness

    fresh = data_freshness()
    if fresh.get("state") == "stale":
        banner_level = "sin_datos"
    banner = copy.banner_sentence(
        level=banner_level,
        zone=(focus or {}).get("site_name"),
        gas=(focus or {}).get("gas_type"),
        n_attention=n_att,
    )
    scope = None if skip_scope else scoped_site_ids(db, user)
    if scope is not None and not scope:
        banner = "No tienes zonas asignadas. Pide a quien administra las personas que te asigne una."
        banner_level = "sin_datos"
    active = dash_service.alertas_activas(db, user_id=user.id, limit=5, site_ids=scope)
    alerts = [present.present_alert(a) for a in active]
    open_n = dash_service.pending_alert_count(db, user_id=user.id, site_ids=scope)
    spec = present.load_spec()
    horizon = int(spec.horizons[1]) if len(spec.horizons) > 1 else (spec.horizons[0] if spec.horizons else 12)
    if focus_site_id is None and focus:
        focus_site_id = int(focus.get("site_id") or 0) or None
    if focus_site_id is None and cards:
        focus_site_id = int(cards[0].get("site_id") or 0) or None
    zone_panel = None
    if focus_site_id:
        try:
            zone_panel = dash_service.zone_hoy_panel(db, focus_site_id, user=None if skip_scope else user, horizon=horizon)
        except Exception:  # noqa: BLE001
            zone_panel = None
    chart_payload = zone_panel.get("chart_payload") if zone_panel else None
    clock = datetime.now(ZoneInfo("America/Bogota")).strftime("%H:%M")
    turno = dash_service.hoy_turno_snapshot(db, user_id=user.id) if not skip_scope else None
    from app.shared.reading_dates import latest_reading_dates

    last_dates = latest_reading_dates(db, scope)
    return {
        "sites": sites,
        "cards": cards,
        "alerts": alerts,
        "open_alerts_count": open_n,
        "banner": banner,
        "banner_summary": copy.banner_summary(n_att),
        "banner_level": banner_level,
        "data_fresh": fresh,
        "clock": clock,
        "horizon": horizon,
        "zone_panel": zone_panel,
        "focus_site_id": focus_site_id,
        "grid_seconds": max(30, present.grid_step_minutes(db) * 60),
        "chart_payload": chart_payload,
        "turno": turno,
        "last_dates": last_dates,
        "can_manage_sensors": (not skip_scope) and user_has_permission(user, "data.upload"),
        "can_resolve": (not skip_scope) and user_has_permission(user, "alerts.resolve"),
        "setup_steps": dash_service.first_steps_status(db)
        if not raw_cards
        and not skip_scope
        and (user_has_permission(user, "sensors.manage") or user_has_permission(user, "users.manage"))
        else None,
        "can_view_mine3d": skip_scope or user_has_permission(user, "status.view"),
    }


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    view: Optional[str] = None,
) -> HTMLResponse:
    from app.shared.access import canonical_role, user_has_permission

    roles = {canonical_role(r) for r in user.role_names}
    if view is None and "gerencia" in roles and not roles.intersection({"admin", "operador", "supervisor_seguridad"}):
        return RedirectResponse(url="/resumen", status_code=302)
    if view is None and "auditor" in roles and not roles.intersection({"admin", "operador", "analista"}):
        return RedirectResponse(url="/bitacora", status_code=302)

    use_ingeniero = view == "ingeniero" or (
        view is None
        and "analista" in roles
        and "operador" not in roles
        and "admin" not in roles
    )
    if use_ingeniero and (user_has_permission(user, "data.upload") or user_has_permission(user, "models.train")):
        snap = dash_service.ingeniero_snapshot(db)
        return _render(
            request,
            "dashboard/ingeniero.html",
            user,
            title="Datos y laboratorio",
            active_nav="laboratorio",
            snapshot=snap,
        )

    ctx = _hoy_context(db, user)
    return _render(request, "dashboard/hoy.html", user, title="Hoy", active_nav="hoy", **ctx)


@router.get("/fragmentos/hoy", response_class=HTMLResponse)
def hoy_fragment(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    zona: Optional[int] = Query(None, alias="zona"),
) -> HTMLResponse:
    ctx = _hoy_context(db, user, focus_site_id=zona)
    return _render(request, "dashboard/_hoy_inner.html", user, title="Hoy", active_nav="hoy", **ctx)


@router.get("/fragmentos/zona/{site_id}", response_class=HTMLResponse)
def hoy_zona_fragment(site_id: int, request: Request, db: DbSession, user: CurrentUser) -> HTMLResponse:
    from app.shared.access import site_allowed

    if not site_allowed(db, user, site_id):
        raise PermissionDeniedError("Zona fuera de tu alcance")
    spec = present.load_spec()
    horizon = int(spec.horizons[1]) if len(spec.horizons) > 1 else (spec.horizons[0] if spec.horizons else 12)
    panel = dash_service.zone_hoy_panel(db, site_id, user=user, horizon=horizon)
    return _render(
        request,
        "dashboard/_hoy_zone_detail.html",
        user,
        title="Hoy",
        active_nav="hoy",
        zone_panel=panel,
    )


@router.get("/fragmentos/sin-datos", response_class=HTMLResponse)
def fragment_sin_datos(request: Request, user: CurrentUser) -> HTMLResponse:
    return _render(request, "fragments/sin_datos.html", user, title="", active_nav="")


@router.get("/fragmentos/avisos/{alert_id}/rapido", response_class=HTMLResponse)
def fragment_aviso_rapido(
    alert_id: int, request: Request, db: DbSession, user: CurrentUser, _: CanAlerts
) -> HTMLResponse:
    from app.modules.dashboard import fragments_service as frag

    ctx = frag.alert_quick(db, user, alert_id)
    return _render(request, "fragments/aviso_rapido.html", user, title="", active_nav="", **ctx)


@router.get("/fragmentos/niveles/{nivel}", response_class=HTMLResponse)
def fragment_nivel(nivel: str, request: Request, db: DbSession, user: CurrentUser) -> HTMLResponse:
    from app.modules.dashboard import fragments_service as frag

    ctx = frag.level_explainer(db, nivel)
    return _render(request, "fragments/nivel.html", user, title="", active_nav="", **ctx)


@router.get("/fragmentos/equipos/{sensor_id}/ficha", response_class=HTMLResponse)
def fragment_equipo_ficha(
    sensor_id: int, request: Request, db: DbSession, user: CurrentUser
) -> HTMLResponse:
    from app.modules.dashboard import fragments_service as frag

    ctx = frag.sensor_ficha(db, user, sensor_id)
    return _render(request, "fragments/equipo_ficha.html", user, title="", active_nav="", **ctx)


@router.get("/fragmentos/metricas/{clave}", response_class=HTMLResponse)
def fragment_metrica_help(
    clave: str, request: Request, db: DbSession, user: CurrentUser
) -> HTMLResponse:
    from app.modules.dashboard import fragments_service as frag

    ctx = frag.metric_help_context(db, clave)
    return _render(request, "fragments/metrica_help.html", user, title="", active_nav="", **ctx)


@router.get("/fragmentos/gases/{codigo}", response_class=HTMLResponse)
def fragment_gas_info(codigo: str, request: Request, user: CurrentUser) -> HTMLResponse:
    from app.modules.dashboard import fragments_service as frag

    ctx = frag.gas_info_context(codigo)
    return _render(request, "fragments/gas_info.html", user, title="", active_nav="", **ctx)


@router.get("/fragmentos/confirmacion", response_class=HTMLResponse)
def fragment_confirmacion(
    request: Request,
    user: CurrentUser,
    title: str = Query(..., min_length=1),
    body: str = Query("", alias="texto"),
    action: str = Query(..., alias="accion", min_length=1),
    note: str = Query(""),
    resolve_id: OptionalInt = None,
    busy: str = Query(""),
    url: str = Query(""),
    method: str = Query("POST"),
) -> HTMLResponse:
    return _render(
        request,
        "fragments/confirmacion.html",
        user,
        title="",
        active_nav="",
        title_text=title,
        body=body,
        action_label=action,
        note_required=note,
        resolve_id=resolve_id,
        busy_key=busy or None,
        confirm_url=url or None,
        confirm_method=method.upper(),
    )


@router.get("/fragmentos/informes/previa", response_class=HTMLResponse)
def informes_preview_fragment(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanReports,
    tipo: str = Query("alertas"),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> HTMLResponse:
    from datetime import date as date_cls

    from app.modules.reports import service as reports_service

    preview = reports_service.preview_period(db, user, tipo, desde or "", hasta or "")
    return _render(
        request,
        "reports/_previa.html",
        user,
        title="Informes",
        active_nav="informes",
        preview=preview,
        desde=desde or "",
        hasta=hasta or date_cls.today().isoformat(),
        tipo=tipo,
    )


@router.get("/fragmentos/informes/previa-excel", response_class=HTMLResponse)
def informes_preview_excel_fragment(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanReports,
    tipo: str = Query("alertas"),
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
) -> HTMLResponse:
    from app.modules.reports import service as reports_service

    return _render(
        request,
        "reports/_previa_excel.html",
        user,
        title="Informes",
        active_nav="informes",
        sheet=reports_service.preview_excel(db, user, tipo, desde, hasta),
    )


# ---- Equipos ----
def _instrument_cards(db, user: CurrentUser) -> list[dict]:
    from app.modules.sensors_ingestion.models import Instrument, Sensor
    from app.modules.users.models import UserInstrumentScope
    from app.shared.formatting import format_datetime_short

    query = db.query(Instrument)
    scopes = (
        db.query(UserInstrumentScope.instrument_id)
        .filter(UserInstrumentScope.user_id == user.id)
        .all()
    )
    roles = set(user.role_names)
    if scopes and "admin" not in roles:
        query = query.filter(Instrument.id.in_([row[0] for row in scopes]))
    cards = []
    for row in query.order_by(Instrument.serial.asc()).all():
        gases = sorted({s.gas_type for s in db.query(Sensor).filter(Sensor.instrument_id == row.id).all()})
        cards.append(
            {
                "id": row.id,
                "serial": row.serial,
                "gases": ", ".join(gases),
                "last_seen": format_datetime_short(row.last_seen) if row.last_seen else "",
            }
        )
    return cards


def _mine_level_key(name: str) -> str:
    n = (name or "").casefold()
    if "superf" in n:
        return "superficie"
    if "manto 2" in n or "manto2" in n:
        return "manto2"
    if "manto 1" in n or "manto1" in n:
        return "manto1"
    return dash_service.DEFAULT_MINE_LEVEL


def _status_key(raw: str | None) -> str:
    return copy.status_key(raw or "sin_datos")


@router.get("/zonas", response_class=HTMLResponse)
def zonas_list(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    atencion: int = Query(0, ge=0, le=1),
) -> HTMLResponse:
    sites = dash_service.list_sites(db, user=user)
    cards = dash_service.semaforo(db, user=user)
    order = {"evacuar": 4, "actuar": 3, "vigilar": 2, "normal": 1, "sin_datos": 0}
    worst: dict[int, str] = {}
    gases: dict[int, list[dict]] = {}
    last_at: dict[int, str] = {}
    for card in cards:
        sid = int(card["site_id"])
        level = _status_key(str(card.get("risk_level") or "sin_datos"))
        if order.get(level, 0) >= order.get(worst.get(sid, "sin_datos"), 0):
            worst[sid] = level
        gases.setdefault(sid, []).append(
            {
                "gas": card.get("gas_type"),
                "value": card.get("last_value") or "—",
                "unit": card.get("unit") or "",
                "at": card.get("last_at") or "",
                "status_key": level,
                "sensor_id": card.get("sensor_id"),
            }
        )
        if card.get("last_at") and (sid not in last_at or not last_at[sid]):
            last_at[sid] = str(card.get("last_at") or "")
    zones = []
    for site in sites:
        sid = int(site["id"])
        status = worst.get(sid, "sin_datos")
        if atencion and status in {"normal", "sin_datos"}:
            continue
        zones.append(
            {
                **site,
                "status_key": status,
                "status_word": copy.status_word(status),
                "mine_level": _mine_level_key(str(site.get("name") or "")),
                "gases": gases.get(sid, []),
                "last_at": last_at.get(sid, ""),
                "href": f"/zonas/{sid}",
            }
        )
    level_groups = []
    for key, name in copy.MINE_LEVELS.items():
        group = [z for z in zones if z["mine_level"] == key]
        if group:
            level_groups.append({"key": key, "name": name, "zones": group})
    orphan = [z for z in zones if z["mine_level"] not in copy.MINE_LEVELS]
    if orphan:
        level_groups.append(
            {"key": "otros", "name": copy.MINE_LEVELS.get("manto1", "Zonas"), "zones": orphan}
        )
    return _render(
        request,
        "sites/list.html",
        user,
        title=copy.NAV["zonas"],
        active_nav="zonas",
        zones=zones,
        level_groups=level_groups,
        attention_only=bool(atencion),
    )


@router.get("/equipos")
def equipos_gone() -> RedirectResponse:
    return _gone("/zonas")


@router.get("/equipos/{sensor_id}")
def equipo_detail_gone(sensor_id: int) -> RedirectResponse:
    return _gone(f"/sensores/{sensor_id}")


def _group_by_gas(cards: list[dict]) -> list[dict]:
    """Detectores de la zona agrupados por gas; en cada grupo, primero los más graves."""
    order = {"evacuar": 0, "actuar": 1, "vigilar": 2, "normal": 3, "sin_datos": 4}
    groups: dict[str, list[dict]] = {}
    for card in sorted(cards, key=lambda c: c.get("last_ts") or "", reverse=True):
        groups.setdefault(card.get("gas_type") or "Gas", []).append(card)
    out = []
    for gas in sorted(groups):
        rows = sorted(groups[gas], key=lambda c: order.get(c["status_key"], 4))
        text = copy.ZONAS_UI["group_title_one" if len(rows) == 1 else "group_title"]
        out.append({"title": text.format(gas=gas, n=len(rows)), "rows": rows})
    return out


@router.get("/zonas/{site_id}", response_class=HTMLResponse)
def zona_detail(
    site_id: int,
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    tab: str = Query("gases"),
) -> HTMLResponse:
    site = dash_service.get_site(db, site_id)
    from app.shared.access import site_allowed, scoped_site_ids

    if not site_allowed(db, user, site_id):
        raise PermissionDeniedError("Zona fuera de tu alcance")
    raw_cards = dash_service.semaforo(db, site_id=site_id, user=user)
    cards = [present.present_card(c) for c in raw_cards]
    order = {"evacuar": 4, "actuar": 3, "vigilar": 2, "normal": 1, "sin_datos": 0}
    status_key = "sin_datos"
    for card in cards:
        key = _status_key(str(card.get("status_key") or "sin_datos"))
        if order.get(key, 0) >= order.get(status_key, 0):
            status_key = key
    visible = stake_service.alert_ids_visible_to_user(db, user.id)
    scope = scoped_site_ids(db, user)
    alert_items, _alert_total = alerts_service.list_alerts(
        db,
        offset=0,
        limit=20,
        status="abierta",
        site_id=site_id,
        site_ids=scope,
        visible_ids=visible,
    )
    alerts = [present.present_alert(alerts_service.alert_to_dict(db, a)) for a in alert_items]
    tab_key = tab if tab in {"gases", "detectores", "avisos"} else "gases"
    return _render(
        request,
        "sites/detail.html",
        user,
        title=site.name,
        active_nav="zonas",
        site={"id": site.id, "name": site.name, "description": site.description},
        cards=cards,
        gas_groups=_group_by_gas(cards),
        has_negative=any(c.get("is_negative") for c in cards),
        alerts=alerts,
        status_key=status_key,
        tab=tab_key,
        can_resolve="alerts.resolve" in user.permission_codes,
    )


@router.get("/sensores/{sensor_id}", response_class=HTMLResponse)
def sensor_detail(
    sensor_id: int,
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    hours: int = Query(24, ge=1, le=24 * 90),
) -> HTMLResponse:
    from app.shared.access import site_allowed
    from app.shared.formatting import display_gas, display_sensor_code, display_site_name

    sensor = dash_service.get_sensor(db, sensor_id)
    if not site_allowed(db, user, sensor.site_id):
        raise PermissionDeniedError("Zona fuera de tu alcance")
    site = dash_service.get_site(db, sensor.site_id)
    series = dash_service.series_for_sensor(db, sensor_id, hours=hours)
    readings = dash_service.recent_readings(db, sensor_id)
    forecasts = dash_service.recent_forecasts_for_sensor(db, sensor_id)
    cards = dash_service.semaforo(db, site_id=sensor.site_id, user=user)
    this = next((c for c in cards if c["sensor_id"] == sensor_id), None)
    presented = present.present_card(this) if this else present.present_card({"sensor_id": sensor_id, "risk_level": "sin_datos"})
    chart_payload = present.chart_now_and_next(db, sensor_id, hours=float(hours))
    reading_rows = [
        [
            r.get("tiempo_inicio") or "—",
            (r.get("dates") or {}).get("loaded_txt") or "—",
            f"{r.get('leyendo') or '—'} {r.get('unidad') or ''}".strip(),
        ]
        for r in readings[:20]
    ]
    last_dates = (readings[0].get("dates") if readings else None) or {}
    last_fc = forecasts[0] if forecasts else None
    confidence = copy.confidence_phrase(last_fc.get("confidence") if last_fc else None)
    gas_label = display_gas(sensor.gas_type)
    zone_label = display_site_name(site.name)
    title = copy.SENSOR_UI["title"].format(gas=gas_label, zona=zone_label)
    return _render(
        request,
        "sites/sensor_detail.html",
        user,
        title=title,
        active_nav="zonas",
        series=series,
        readings=readings,
        forecasts=forecasts,
        hours=hours,
        status_key=presented["status_key"],
        chart_payload=chart_payload,
        reading_rows=reading_rows,
        confidence=confidence,
        has_forecast=bool(forecasts),
        page_title_text=title,
        sensor_code=display_sensor_code(sensor.code),
        site_name=zone_label,
        site_id=site.id,
        gas_label=gas_label,
        last_dates=last_dates,
    )


# ---- Avisos ----
@router.get("/avisos", response_class=HTMLResponse)
def avisos_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanAlerts,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = "abierta",
    level: Optional[str] = None,
    site_id: OptionalInt = None,
    origin: Optional[str] = None,
) -> HTMLResponse:
    from math import ceil

    from app.shared.access import scoped_site_ids

    params = PageParams(page=page, page_size=page_size)
    visible = stake_service.alert_ids_visible_to_user(db, user.id)
    scope = scoped_site_ids(db, user)
    status_key = status or "abierta"
    items, total = alerts_service.list_alerts(
        db,
        offset=params.offset,
        limit=params.page_size,
        status=status_key,
        level=level,
        site_id=site_id,
        site_ids=scope,
        visible_ids=visible,
        origin=origin,
        order="priority" if status_key in alerts_service.OPEN_STATUSES else "recent",
    )
    alerts = [present.present_alert(alerts_service.alert_to_dict(db, a)) for a in items]
    live_alerts = [a for a in alerts if a.get("origin") != "historico"]
    historic_alerts = [a for a in alerts if a.get("origin") == "historico"]
    counts: dict[str, int] = {}
    for key in ("abierta", "reconocida", "resuelta"):
        _items, n = alerts_service.list_alerts(
            db,
            offset=0,
            limit=1,
            status=key,
            level=level or None,
            site_id=site_id,
            origin=origin or None,
            site_ids=scope,
            visible_ids=visible,
        )
        counts[key] = n
    pages = max(1, ceil(total / page_size)) if total else 1
    qs = []
    if level:
        qs.append(f"level={level}")
    if site_id:
        qs.append(f"site_id={site_id}")
    if origin:
        qs.append(f"origin={origin}")
    qs.append(f"status={status_key}")
    filter_qs = "&".join(qs)
    has_filters = bool(level or site_id or origin)
    return _render(
        request,
        "alerts/list.html",
        user,
        title=copy.NAV["avisos"],
        active_nav="avisos",
        alerts=alerts,
        live_alerts=live_alerts,
        historic_alerts=historic_alerts,
        total=total,
        page=page,
        pages=pages,
        page_size=page_size,
        status=status_key,
        level=level or "",
        site_id=site_id or "",
        origin=origin or "",
        sites=dash_service.list_sites(db, user=user),
        can_resolve="alerts.resolve" in user.permission_codes,
        status_counts=counts,
        filter_qs=filter_qs,
        has_filters=has_filters,
        levels_selected=[level] if level else [],
    )


@router.get("/avisos/{alert_id}", response_class=HTMLResponse)
def aviso_detalle(
    alert_id: int, request: Request, db: DbSession, user: CurrentUser, _: CanAlerts
) -> HTMLResponse:
    alert = alerts_service.get_alert(db, alert_id)
    if alert is None:
        raise NotFoundError("Aviso no encontrado")
    visible = stake_service.alert_ids_visible_to_user(db, user.id)
    if visible is not None and alert_id not in visible:
        raise PermissionDeniedError("Aviso fuera de tus suscripciones")
    data = present.present_alert(alerts_service.alert_to_dict(db, alert))
    chart_payload = present.chart_around_alert(db, alert)
    return _render(
        request,
        "alerts/detail.html",
        user,
        title="Aviso",
        active_nav="avisos",
        alert=data,
        chart_payload=chart_payload,
        can_resolve="alerts.resolve" in user.permission_codes,
    )


@router.get("/historial", response_class=HTMLResponse)
def historial_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    site_id: OptionalInt = None,
    hours: OptionalHours = None,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> HTMLResponse:
    from app.modules.dashboard import tablero_service

    hours = hours or 24
    data = tablero_service.historial(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )
    custom = data["mode"] == "custom"
    available = ""
    if data["data_min"]:
        available = copy.HISTORIAL_UI["available"].format(
            desde=_day_es(data["data_min"]), hasta=_day_es(data["data_max"])
        )
    return _render(
        request,
        "historial.html",
        user,
        title=copy.NAV["historial"],
        active_nav="historial",
        sites=dash_service.list_sites(db, user=user),
        site_id=site_id or "",
        hours=hours,
        desde=data.get("desde", "") if custom else "",
        hasta=data.get("hasta", "") if custom else "",
        data=data,
        available=available,
    )


def _day_es(iso: str) -> str:
    """AAAA-MM-DD → DD/MM/AAAA."""
    parts = str(iso)[:10].split("-")
    return "/".join(reversed(parts)) if len(parts) == 3 else str(iso)


@router.get("/tablero", response_class=HTMLResponse)
def tablero_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    site_id: OptionalInt = None,
    hours: int = Query(24, ge=1, le=24 * 90),
    vista: str = Query("tablero"),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    gas: Optional[str] = None,
) -> HTMLResponse:
    from app.modules.dashboard import tablero_service
    from app.shared.gas_catalog import GAS_CATALOG, display_gas

    kpis = tablero_service.kpis(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )
    gas_selected = set(tablero_service.parse_gas_filter(gas) or [])
    gas_chips = [
        (code, display_gas(code))
        for code in sorted(GAS_CATALOG)
        if code != "UNKNOWN"
    ]
    desde_date = desde[:10] if desde and len(desde) >= 10 else (desde or "")
    hasta_date = hasta[:10] if hasta and len(hasta) >= 10 else (hasta or "")
    return _render(
        request,
        "dashboard/tablero.html",
        user,
        title=copy.NAV["tablero"],
        active_nav="tablero",
        sites=dash_service.list_sites(db, user=user),
        site_id=site_id or "",
        hours=hours,
        vista=vista,
        mode=kpis.get("mode") or "ultimos",
        kpis=kpis,
        avisos=tablero_service.avisos_lista(
            db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id, gas=gas
        ),
        gas=gas or "",
        gas_selected=gas_selected,
        gas_chips=gas_chips,
        desde=desde_date,
        hasta=hasta_date,
    )


@router.get("/informes", response_class=HTMLResponse)
def informes_page(request: Request, db: DbSession, user: CurrentUser, _: CanReports) -> HTMLResponse:
    from app.modules.reports import service as reports_service

    from app.shared.formatting import format_datetime_short, format_system_time

    items, _ = reports_service.list_reports(db, user, offset=0, limit=50)
    first_day, last_day = reports_service.data_range(db, user)
    models = []
    if "models.train" in user.permission_codes:
        models = ml_service.list_models(db)
    type_label = {
        "alertas_periodo": "Avisos del periodo",
        "alertas": "Avisos del periodo",
        "resumen_ejecutivo": "Resumen para gerencia",
        "ejecutivo": "Resumen para gerencia",
        "desempeno_modelo": "Informe técnico",
        "modelo": "Informe técnico",
        "confiabilidad": "Confiabilidad",
        "avisos_periodo": "Avisos del periodo",
        "resumen_gerencia": "Resumen para gerencia",
        "comportamiento_gas": "Comportamiento del gas",
    }

    def _day(value: object) -> str:
        if value is None or value == "":
            return "—"
        if hasattr(value, "strftime"):
            return value.strftime("%d/%m/%Y")
        shown = format_datetime_short(str(value))
        return (shown or "—").split(" ")[0]

    generated = [
        {
            "type_label": type_label.get(r.get("type"), r.get("type") or "—"),
            "period": f"{_day(r.get('period_start'))} → {_day(r.get('period_end'))}",
            "created": format_system_time(r.get("created_at")) or "—",
            "download_url": r.get("download_url") or "",
        }
        for r in items
    ]
    return _render(
        request,
        "reports/index.html",
        user,
        title="Informes",
        active_nav="informes",
        reports=items,
        models=models,
        generated=generated,
        data_min=first_day.isoformat() if first_day else "",
        data_max=last_day.isoformat() if last_day else "",
        period_help=(
            copy.REPORTS_UI["period_help"].format(
                desde=first_day.strftime("%d/%m/%Y"), hasta=last_day.strftime("%d/%m/%Y")
            )
            if first_day and last_day
            else ""
        ),
    )


@router.get("/confiabilidad", response_class=HTMLResponse)
def confiabilidad_page(request: Request, db: DbSession, user: CurrentUser) -> HTMLResponse:
    if not (
        "reports.export" in user.permission_codes
        or "audit.view" in user.permission_codes
        or "admin" in user.role_names
    ):
        raise PermissionDeniedError("Sin acceso a confiabilidad")
    snap = present.reliability_snapshot(db)
    return _render(
        request,
        "dashboard/confiabilidad.html",
        user,
        title="Confiabilidad",
        active_nav="confiabilidad",
        snap=snap,
        g0=present.g0_context(),
    )


@router.get("/resumen", response_class=HTMLResponse)
def resumen_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanAlerts,
    days: int = Query(30, ge=1, le=365),
) -> HTMLResponse:
    from app.shared.access import scoped_site_ids
    from app.shared.reading_dates import latest_reading_dates

    kpis = dash_service.executive_kpis(db, days=days, user_id=user.id)
    last_dates = latest_reading_dates(db, scoped_site_ids(db, user))
    return _render(
        request,
        "dashboard/ejecutivo.html",
        user,
        title="Resumen para gerencia",
        active_nav="resumen",
        kpis=kpis,
        days=days,
        can_reports="reports.export" in user.permission_codes,
        last_dates=last_dates,
    )


@router.get("/datos/cargar", response_class=HTMLResponse)
def cargar_datos(request: Request, db: DbSession, user: CurrentUser, _: CanUpload) -> HTMLResponse:
    from app.modules.sensors_ingestion import repository as ingest_repo
    from app.modules.sensors_ingestion import service as ingestion_svc
    from app.shared.formatting import format_system_time

    items, _total = ingest_repo.list_etl_runs(db, offset=0, limit=30)
    runs = []
    for r in items:
        d = ingestion_svc.etl_run_to_dict(r)
        d["started_at"] = format_system_time(d.get("started_at"))
        d["finished_at"] = format_system_time(d.get("finished_at"))
        runs.append(d)
    stages = {f"E{i}": copy.stage_label(f"E{i}") for i in range(1, 7)}
    return _render(
        request,
        "ingestion/panel.html",
        user,
        title="Cargar datos",
        active_nav="cargar",
        runs=runs,
        stages=stages,
    )


@router.get("/datos/calidad", response_class=HTMLResponse)
def calidad_datos(request: Request, db: DbSession, user: CurrentUser, _: CanQuality) -> HTMLResponse:
    quality = present.data_quality(db)
    coverage_rows = [[c["sensor"], c["readings_24h"]] for c in quality["coverage"]]
    issue_rows = [[i["code"], i["severity"], i["when"] or ""] for i in quality["issues"]]
    ok_sensors = sum(1 for _name, n in coverage_rows if int(n or 0) > 0)
    gap_sensors = sum(1 for _name, n in coverage_rows if int(n or 0) <= 0)
    g1 = {}
    g1_path = Path(__file__).resolve().parents[3] / "reports" / "diagnostico" / "diagnostico_g1.json"
    if g1_path.exists():
        g1 = json.loads(g1_path.read_text(encoding="utf-8"))
    return _render(
        request,
        "datos/calidad.html",
        user,
        title=copy.NAV["calidad"],
        active_nav="calidad",
        quality=quality,
        coverage_rows=coverage_rows,
        issue_rows=issue_rows,
        ok_sensors=ok_sensors,
        gap_sensors=gap_sensors,
        g1=g1,
    )


@router.get("/ajustes/limites", response_class=HTMLResponse)
def ajustes_limites(request: Request, db: DbSession, user: CurrentUser, _: CanThresholds) -> HTMLResponse:
    from ml_core.domain.thresholds import undefined_levels

    from app.modules.catalog.models import NormativeThreshold
    from app.shared.gas_catalog import display_gas

    defined = {
        (row.gas_code, row.level)
        for row in db.query(NormativeThreshold).filter(NormativeThreshold.kind == "normativo").all()
    }
    missing = [
        {"gas": display_gas(row["gas_code"]), "level": copy.status_word(row["level"]), "note": row["note"]}
        for row in undefined_levels(defined)
    ]
    return _render(
        request,
        "ajustes/limites.html",
        user,
        title="Límites de seguridad",
        active_nav="ajustes",
        limits=present.list_limits(db),
        undefined=missing,
    )


@router.get("/laboratorio", response_class=HTMLResponse)
def laboratorio_zoo(request: Request, db: DbSession, user: CurrentUser, _: CanTrain) -> HTMLResponse:
    models = ml_service.list_models(db)
    compare = ml_service.compare_models(db)
    return _render(
        request,
        "laboratorio/zoo.html",
        user,
        title="Laboratorio",
        active_nav="laboratorio",
        models=models,
        compare=compare,
        can_promote="models.promote" in user.permission_codes,
    )


@router.get("/laboratorio/modelos/{model_id}", response_class=HTMLResponse)
def laboratorio_detalle(
    model_id: int, request: Request, db: DbSession, user: CurrentUser, _: CanTrain
) -> HTMLResponse:
    model = get_model(db, model_id)
    if model is None:
        raise NotFoundError("Modelo no encontrado")
    data = ml_service._model_to_dict(model)  # noqa: SLF001
    return _render(
        request,
        "laboratorio/detalle.html",
        user,
        title=f"{data['name']} v{data['version']}",
        active_nav="laboratorio",
        model=data,
        can_promote="models.promote" in user.permission_codes,
    )


@router.get("/laboratorio/entrenar", response_class=HTMLResponse)
def laboratorio_entrenar(request: Request, user: CurrentUser, _: CanTrain) -> HTMLResponse:
    return _render(
        request,
        "laboratorio/entrenar.html",
        user,
        title="Entrenar",
        active_nav="laboratorio",
        algorithms=ml_service.algorithm_availability(),
    )


@router.get("/laboratorio/comparar", response_class=HTMLResponse)
def laboratorio_comparar(request: Request, db: DbSession, user: CurrentUser, _: CanTrain) -> HTMLResponse:
    compare = ml_service.compare_models(db)
    return _render(
        request, "laboratorio/comparar.html", user, title="Comparativa", active_nav="laboratorio", compare=compare
    )


@router.get("/contactos", response_class=HTMLResponse)
def contactos_page(request: Request, db: DbSession, user: CurrentUser, _: CanStake) -> HTMLResponse:
    rows = stake_service.list_stakeholders(db)
    items = [stake_service.stakeholder_to_dict(s) for s in rows]
    return _render(
        request,
        "stakeholders/list.html",
        user,
        title="Contactos de aviso",
        active_nav="contactos",
        stakeholders=items,
        sites=dash_service.list_sites(db, user=user),
    )


@router.get("/equipo", response_class=HTMLResponse)
def equipo_page(request: Request, db: DbSession, user: CurrentUser, _: CanUsers) -> HTMLResponse:
    from app.modules.roles_permissions import service as roles_service
    from app.shared.access import ROLE_LABELS, role_label
    from app.shared.formatting import format_system_time

    page = users_service.list_users(db, PageParams(page=1, page_size=100))
    roles = roles_service.list_roles(db)
    for r in roles:
        r["label"] = ROLE_LABELS.get(r["name"], r["name"])
    sites = dash_service.list_sites(db)
    site_names = {s["id"]: s["name"] for s in sites}
    people = []
    for u in page.items:
        item = dict(u)
        item["role_labels"] = ", ".join(role_label(n) for n in (u.get("roles") or []))
        sids = u.get("site_ids") or []
        item["site_label"] = ", ".join(site_names.get(i, str(i)) for i in sids) or "—"
        item["last_login_label"] = format_system_time(u.get("last_login_at")) or "Nunca"
        people.append(item)
    return _render(
        request,
        "users/list.html",
        user,
        title="Equipo",
        active_nav="equipo",
        users=people,
        roles=roles,
        sites=sites,
    )


@router.get("/roles", response_class=HTMLResponse)
def roles_page(request: Request, db: DbSession, user: CurrentUser, _: CanRoles) -> HTMLResponse:
    from app.modules.roles_permissions import service as roles_service

    roles = roles_service.list_roles(db)
    perms = roles_service.list_permissions(db)
    return _render(
        request,
        "roles/list.html",
        user,
        title="Roles y permisos",
        active_nav="equipo",
        roles=roles,
        perm_catalog=perms,
    )


@router.get("/bitacora", response_class=HTMLResponse)
def bitacora_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanAudit,
    page: int = Query(1, ge=1),
    action: Optional[str] = None,
) -> HTMLResponse:
    from app.modules.audit import service as audit_service

    items, total = audit_service.list_audit(db, offset=(page - 1) * 50, limit=50, action=action)
    names: dict[int, str] = {}
    for e in items:
        uid = e.get("user_id")
        if uid and uid not in names:
            u = db.query(User).filter(User.id == uid).first()
            names[uid] = u.full_name if u else "Alguien"
        who = names.get(e.get("user_id") or 0, "Alguien")
        e["phrase"] = copy.audit_phrase(
            who, e.get("action") or "", e.get("created_at") or "", e.get("details")
        )
    return _render(
        request,
        "audit/list.html",
        user,
        title="Bitácora",
        active_nav="bitacora",
        entries=items,
        total=total,
        page=page,
        action=action or "",
    )


def _cuenta_ctx(user: CurrentUser) -> dict:
    from app.shared.access import TOTP_REQUIRED_ROLES, canonical_role, role_label

    roles = {canonical_role(r) for r in user.role_names}
    return {
        "role_labels": [role_label(canonical_role(r)) for r in user.role_names],
        "totp_on": bool(user.totp_enabled),
        "totp_required": bool(roles & TOTP_REQUIRED_ROLES and not user.totp_enabled),
    }


@router.get("/mi-cuenta", response_class=HTMLResponse)
def mi_cuenta(request: Request, user: CurrentUser) -> HTMLResponse:
    return _render(
        request, "profile/index.html", user, title="Mi cuenta", active_nav="cuenta",
        flash=None, error=None, **_cuenta_ctx(user),
    )


@router.post("/mi-cuenta/contrasena", response_class=HTMLResponse)
def mi_cuenta_password(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    current_password: str = Form(...),
    new_password: str = Form(...),
) -> HTMLResponse:
    if not verify_password(current_password, user.password_hash):
        return _render(
            request, "profile/index.html", user, title="Mi cuenta", active_nav="cuenta",
            flash=None, error="La contraseña actual no es correcta", **_cuenta_ctx(user),
        )
    from app.modules.auth import service as auth_svc
    from app.shared.exceptions import ValidationError as VErr

    try:
        auth_svc.change_password(db, user=user, current=current_password, new=new_password)
    except VErr as exc:
        return _render(
            request, "profile/index.html", user, title="Mi cuenta", active_nav="cuenta",
            flash=None, error=exc.message, **_cuenta_ctx(user),
        )
    return _render(
        request, "profile/index.html", user, title="Mi cuenta", active_nav="cuenta",
        flash=copy.PROFILE["saved"], error=None, **_cuenta_ctx(user),
    )


@router.get("/pantallas", response_class=HTMLResponse)
def pantallas_page(request: Request, db: DbSession, user: CurrentUser, _: CanKiosk) -> HTMLResponse:
    from datetime import datetime, timedelta, timezone

    from app.modules.auth import kiosk as kiosk_svc
    from app.shared.formatting import format_system_time

    now = datetime.now(timezone.utc)
    devices = []
    for d in kiosk_svc.list_devices(db):
        last = d.last_seen_at
        if last is not None and last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        stale = last is not None and (now - last) > timedelta(minutes=5) and d.revoked_at is None
        devices.append(
            {
                "id": d.id,
                "name": d.name,
                "revoked": d.revoked_at is not None,
                "last_seen_label": format_system_time(d.last_seen_at) or "Aún no se abre",
                "stale": stale,
            }
        )
    return _render(
        request,
        "kiosk/list.html",
        user,
        title="Pantallas de sala",
        active_nav="pantallas",
        devices=devices,
        sites=dash_service.list_sites(db),
    )


@router.get("/sala", response_class=HTMLResponse)
def sala_page(request: Request, db: DbSession) -> HTMLResponse:
    from app.modules.auth import kiosk as kiosk_svc
    from app.shared.dependencies import get_current_user

    raw = request.query_params.get("kiosk") or request.cookies.get(kiosk_svc.KIOSK_COOKIE)
    device = kiosk_svc.get_active(db, raw)
    user = None
    site_ids = None
    if device is None:
        user = get_current_user(request, db)
    else:
        site_ids = list(device.site_ids or [])
    if user is None and device is None:
        raise PermissionDeniedError("Esta pantalla no está emparejada")
    if user is not None:
        ctx = _hoy_context(db, user)
    else:
        class _KioskUser:
            id = 0
            permission_codes = ["status.view", "alerts.view"]
            role_names = ["operador"]
            full_name = device.name if device else "Sala"
            email = ""

        ctx = _hoy_context(
            db, _KioskUser(), site_ids=site_ids or None, skip_scope=True  # type: ignore[arg-type]
        )
        ctx["current_user"] = None
    ctx["sala"] = True
    response = _render(request, "sala.html", user, title="Sala de control", active_nav="", **ctx)
    if raw and device is not None:
        response.set_cookie(kiosk_svc.KIOSK_COOKIE, raw, httponly=True, samesite="lax", path="/sala")
    return response


@router.get("/_componentes", response_class=HTMLResponse)
def componentes_page(
    request: Request,
    db: DbSession,
    user: CurrentUser,
) -> HTMLResponse:
    if settings.environment != "local":
        raise NotFoundError("No encontrado")
    # Solo datos reales del último periodo (o vacío). Sin cifras inventadas del kit.
    sample_alert = None
    active = dash_service.alertas_activas(db, user_id=user.id, limit=1)
    if active:
        sample_alert = present.present_alert(active[0])
    sample_chart = None
    cards = dash_service.semaforo(db, user=user)
    if cards:
        try:
            sample_chart = present.chart_now_and_next(db, int(cards[0]["sensor_id"]))
        except Exception:  # noqa: BLE001
            sample_chart = None
    return _render(
        request,
        "_componentes.html",
        user,
        title="Componentes",
        active_nav="",
        sample_alert=sample_alert,
        sample_chart=sample_chart,
    )


def _lab_resultados_context(db, user, *, tab: str = "overview") -> dict:
    from app.modules.forecasting.models import BenchmarkRun
    from app.modules.ml_training.models import ModelRegistry

    runs = db.query(BenchmarkRun).order_by(BenchmarkRun.id.desc()).limit(20).all()
    active = (
        db.query(ModelRegistry)
        .filter(ModelRegistry.status == "production")
        .order_by(ModelRegistry.trained_at.desc())
        .first()
    )
    beats = True
    if active is not None and active.algorithm == "persistencia":
        beats = False
    report = runs[0].selection_report if runs else ""
    return {
        "tab": tab,
        "runs": runs,
        "report": report or copy.EMPTY["tabla"],
        "active_model": active.algorithm if active else copy.NO_MODEL,
        "beats_persistence": beats,
        "can_promote": "models.promote" in user.permission_codes,
    }


@router.get("/laboratorio/resultados", response_class=HTMLResponse)
def laboratorio_resultados(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanTrain,
    tab: str = Query("overview"),
) -> HTMLResponse:
    if tab not in copy.LAB_TABS:
        tab = "overview"
    ctx = _lab_resultados_context(db, user, tab=tab)
    return _render(
        request,
        "laboratorio/resultados.html",
        user,
        title=copy.LAB_TABS.get(tab, copy.LAB_TABS["overview"]),
        active_nav="laboratorio",
        **ctx,
    )


@router.get("/laboratorio/por-que-gano")
def laboratorio_porque() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=por-que-gano")


@router.get("/laboratorio/contra-realidad")
def laboratorio_realidad() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=contra-realidad")


@router.get("/laboratorio/curva")
def laboratorio_curva() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=curva")


@router.get("/laboratorio/calibracion")
def laboratorio_calibracion() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=calibracion")


@router.get("/laboratorio/que-mira")
def laboratorio_que_mira() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=que-mira")


@router.get("/laboratorio/ficha")
def laboratorio_ficha() -> RedirectResponse:
    return _gone("/laboratorio/resultados?tab=ficha")


@router.get("/turno", response_class=HTMLResponse)
def revisar_turno(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanPred,
    day: Optional[str] = None,
    shift: str = Query("manana", pattern="^(manana|tarde|noche)$"),
) -> HTMLResponse:
    from datetime import date as date_cls

    from app.modules.sensors_ingestion.models import GasReading
    from sqlalchemy import func

    latest = db.query(func.max(GasReading.tiempo_inicio)).scalar()
    default_day = latest.date() if latest else date_cls.today()
    try:
        picked = date_cls.fromisoformat(day) if day else default_day
    except ValueError:
        picked = default_day
    review = dash_service.shift_review(db, day=picked, shift=shift, user=user)
    has_data = latest is not None and picked <= latest.date()
    return _render(
        request,
        "operacion/turno.html",
        user,
        title=copy.TURNO["title"],
        active_nav="",
        day_value=picked.isoformat(),
        shift_value=shift,
        review=review,
        has_readings=bool(has_data),
        can_resolve="alerts.resolve" in user.permission_codes,
    )


@router.get("/403", response_class=HTMLResponse)
def forbidden_page(request: Request, user: CurrentUser) -> HTMLResponse:
    return _render(request, "errors/403.html", user, title="Acceso denegado", active_nav="")


# ---- Compatibilidad 301 ----
@router.get("/sites")
def old_sites() -> RedirectResponse:
    return _gone("/zonas")


@router.get("/sites/{site_id}")
def old_site(site_id: int) -> RedirectResponse:
    return _gone(f"/zonas/{site_id}")


@router.get("/sensors/{sensor_id}")
def old_sensor(sensor_id: int) -> RedirectResponse:
    return _gone(f"/sensores/{sensor_id}")


@router.get("/alerts")
def old_alerts() -> RedirectResponse:
    return _gone("/avisos")


@router.get("/alerts/{alert_id}")
def old_alert(alert_id: int) -> RedirectResponse:
    return _gone(f"/avisos/{alert_id}")


@router.get("/ingestion")
def old_ingestion() -> RedirectResponse:
    return _gone("/datos/cargar")


@router.get("/ml/models")
def old_ml() -> RedirectResponse:
    return _gone("/laboratorio")


@router.get("/ml/models/{model_id}")
def old_ml_detail(model_id: int) -> RedirectResponse:
    return _gone(f"/laboratorio/modelos/{model_id}")


@router.get("/ml/train")
def old_ml_train() -> RedirectResponse:
    return _gone("/laboratorio/entrenar")


@router.get("/ml/compare")
def old_ml_compare() -> RedirectResponse:
    return _gone("/laboratorio/comparar")


@router.get("/executive")
def old_executive() -> RedirectResponse:
    return _gone("/resumen")


@router.get("/reports")
def old_reports() -> RedirectResponse:
    return _gone("/informes")


@router.get("/stakeholders")
def old_stakeholders() -> RedirectResponse:
    return _gone("/contactos")


@router.get("/users")
def old_users() -> RedirectResponse:
    return _gone("/equipo")


@router.get("/audit")
def old_audit() -> RedirectResponse:
    return _gone("/bitacora")


@router.get("/profile")
def old_profile() -> RedirectResponse:
    return _gone("/mi-cuenta")


@router.post("/profile/password", response_class=HTMLResponse)
def old_profile_password(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    current_password: str = Form(...),
    new_password: str = Form(...),
) -> HTMLResponse:
    return mi_cuenta_password(request, db, user, current_password, new_password)


@router.post("/modo-datos")
def cambiar_modo_datos(
    request: Request,
    user: CurrentUser,
    variante: str = Form("real"),
    volver: str = Form("/"),
) -> RedirectResponse:
    """Cambia la fuente de datos de esta sesión. Solo analista/admin pueden pasar a aumentado."""
    from app.core import data_variant as dv
    from app.core.security import cookie_secure
    from app.shared.access import user_has_permission

    target = volver if volver.startswith("/") and not volver.startswith("//") else "/"
    response = RedirectResponse(target, status_code=303)
    if variante == dv.AUMENTADO:
        if not user_has_permission(user, dv.REQUIRED_PERMISSION):
            raise PermissionDeniedError(f"Se requiere el permiso '{dv.REQUIRED_PERMISSION}'")
        response.set_cookie(
            dv.COOKIE, dv.AUMENTADO, httponly=True, secure=cookie_secure(), samesite="lax", path="/"
        )
    else:
        response.delete_cookie(dv.COOKIE, path="/")
    return response


@router.get("/laboratorio/aviso-anticipado", response_class=HTMLResponse)
def laboratorio_aviso(
    request: Request,
    db: DbSession,
    user: CurrentUser,
    _: CanTrain,
    variante: str = Query(""),
) -> HTMLResponse:
    from app.core.data_variant import current_variant
    from app.modules.ml_training.lab_service import lab_context

    ctx = lab_context(db, variante or current_variant.get())
    return _render(
        request,
        "laboratorio/aviso.html",
        user,
        title=copy.LAB_AVISO["title"],
        active_nav="laboratorio",
        **ctx,
    )
