"""APIs JSON de soporte para el dashboard."""

from __future__ import annotations

from typing import Annotated, Optional

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, Response

from app.modules.dashboard import service as dash_service
from app.modules.reports.generator import (
    EXPORT_ROW_LIMIT,
    ExportTooLargeError,
    generate_tablero_xlsx,
)
from app.shared import copy
from app.shared.dependencies import CurrentUser, DbSession, require_permission

router = APIRouter(prefix="/dashboard/api", tags=["dashboard"])

CanViewPred = Annotated[object, Depends(require_permission("predictions.view"))]
CanViewAlerts = Annotated[object, Depends(require_permission("alerts.view"))]
CanViewSites = Annotated[
    object,
    Depends(require_permission("predictions.view")),
]


@router.get("/tablero/kpis")
def api_tablero_kpis(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> dict:
    from app.modules.dashboard import tablero_service

    return tablero_service.kpis(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )


@router.get("/tablero/serie")
def api_tablero_serie(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    gas: Optional[str] = None,
) -> dict:
    from app.modules.dashboard import tablero_service

    return tablero_service.serie(
        db,
        user,
        desde=desde,
        hasta=hasta,
        hours=hours,
        site_id=site_id,
        gas=gas,
    )


@router.get("/tablero/avisos-por-dia")
def api_tablero_avisos_por_dia(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> dict:
    from app.modules.dashboard import tablero_service

    return tablero_service.avisos_por_dia(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )


@router.get("/tablero/calor")
def api_tablero_calor(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> dict:
    from app.modules.dashboard import tablero_service

    return tablero_service.calor(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )


@router.get("/tablero/ranking")
def api_tablero_ranking(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
) -> dict:
    from app.modules.dashboard import tablero_service

    return tablero_service.ranking(
        db, user, desde=desde, hasta=hasta, hours=hours, site_id=site_id
    )


@router.get("/tablero/exportar.xlsx")
def api_tablero_exportar_xlsx(
    db: DbSession,
    user: CurrentUser,
    _: CanViewSites,
    site_id: Optional[int] = None,
    hours: Optional[int] = Query(None, ge=1, le=24 * 90),
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    gas: Optional[str] = None,
):
    try:
        payload = generate_tablero_xlsx(
            db,
            user,
            site_id=site_id,
            hours=hours,
            desde=desde,
            hasta=hasta,
            gas=gas,
        )
    except ExportTooLargeError:
        return JSONResponse(
            status_code=400,
            content={
                "detail": copy.TABLERO_EXPORT_TOO_MANY.format(
                    max=f"{EXPORT_ROW_LIMIT:,}".replace(",", ".")
                )
            },
        )
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={"detail": copy.ERRORS["report_empty_text"]},
        )
    from app.modules.dashboard import tablero_service

    ids = tablero_service._filter_ids(
        db, tablero_service._sensor_ids(db, user), site_id=site_id
    )
    d0, d1, _ = tablero_service.resolve_range(
        db, ids, desde=desde, hasta=hasta, hours=hours
    )
    suffix = "datos"
    if d0 and d1:
        suffix = f"{d0.date().isoformat()}_{d1.date().isoformat()}"
    filename = f"vigia_tablero_{suffix}.xlsx"
    return Response(
        content=payload,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/semaforo")
def api_semaforo(
    db: DbSession,
    user: CurrentUser,
    _: CanViewPred,
    site_id: Optional[int] = None,
) -> dict:
    items = dash_service.semaforo(db, site_id=site_id, user=user)
    return {
        "items": items,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/forecast-by-gas")
def api_forecast_by_gas(
    db: DbSession,
    _: CanViewPred,
    site_id: Optional[int] = None,
    hours: int = Query(6, ge=1, le=72),
    horizon_minutes: float = Query(7.5, ge=1.0, le=60.0),
) -> dict:
    return dash_service.forecast_by_gas(
        db,
        site_id=site_id,
        hours=hours,
        horizon_minutes=horizon_minutes,
    )


@router.get("/series/{sensor_id}")
def api_series(
    sensor_id: int,
    db: DbSession,
    _: CanViewPred,
    hours: int = Query(24, ge=1, le=24 * 90),
) -> dict:
    return dash_service.series_for_sensor(db, sensor_id, hours=hours)


@router.get("/alertas-activas")
def api_alertas_activas(
    db: DbSession,
    user: CurrentUser,
    _: CanViewAlerts,
    limit: int = Query(10, ge=1, le=50),
) -> dict:
    return {"items": dash_service.alertas_activas(db, user_id=user.id, limit=limit)}


@router.get("/sites")
def api_sites(db: DbSession, user: CurrentUser, _: CanViewSites) -> dict:
    return {"items": dash_service.list_sites(db, user=user)}


@router.get("/executive")
def api_executive(
    db: DbSession,
    user: CurrentUser,
    _: CanViewAlerts,
    days: int = Query(30, ge=1, le=365),
) -> dict:
    return dash_service.executive_kpis(db, days=days, user_id=user.id)


@router.get("/mina3d")
def api_mina3d(
    db: DbSession,
    user: CurrentUser,
    _: Annotated[object, Depends(require_permission("status.view"))],
) -> dict:
    return dash_service.mine3d_snapshot(db, user=user)


@router.get("/ingeniero")
def api_ingeniero(
    db: DbSession,
    _: Annotated[object, Depends(require_permission("sensors.manage"))],
) -> dict:
    return dash_service.ingeniero_snapshot(db)
