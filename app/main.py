import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.csrf import CsrfMiddleware, SecurityHeadersMiddleware
from app.core.data_variant import BATCH_ENV
from app.core.logging import setup_logging
from app.core.variant_middleware import DataVariantMiddleware
from app.modules.alerts.router import router as alerts_router
from app.modules.assistant.router import router as assistant_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.router import router as auth_router
from app.modules.catalog.router import router as catalog_router
from app.modules.dashboard.api_router import router as dashboard_api_router
from app.modules.dashboard.ui_router import router as ui_router
from app.modules.forecasting.router import router as forecasting_router
from app.modules.ml_training.router import router as ml_router
from app.modules.reports.router import router as reports_router
from app.modules.roles_permissions.router import router as roles_router
from app.modules.sensors_ingestion.router import router as ingestion_router
from app.modules.sensors_ingestion.scheduler import (
    shutdown_inbox_scheduler,
    start_inbox_scheduler,
)
from app.modules.stakeholders.router import router as stakeholders_router
from app.modules.users.router import router as users_router
from app.shared.exceptions import AppError, NotFoundError, UnauthorizedError
from app.shared.templating import make_templates

setup_logging()

BASE_DIR = Path(__file__).resolve().parent

if os.environ.get(BATCH_ENV):
    # La variable es solo para scripts por lotes; en la web cambiaría la fuente de todos.
    raise RuntimeError(f"{BATCH_ENV} no se usa en la app web")

app = FastAPI(title="Vigía", version="0.1.0")
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CsrfMiddleware)
app.add_middleware(DataVariantMiddleware)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = make_templates()

app.include_router(auth_router)
app.include_router(ui_router)
app.include_router(dashboard_api_router)
app.include_router(users_router)
app.include_router(roles_router)
app.include_router(ingestion_router)
app.include_router(ml_router)
app.include_router(forecasting_router)
app.include_router(catalog_router)
app.include_router(alerts_router)
app.include_router(assistant_router)
app.include_router(stakeholders_router)
app.include_router(audit_router)
app.include_router(reports_router)


@app.on_event("startup")
def _startup() -> None:
    if settings.prediction_job_enabled:
        raise RuntimeError(
            "prediction_job_enabled no arranca el pronóstico dentro de la aplicación. La inferencia corre en el worker."
        )
    start_inbox_scheduler()
    try:
        from app.core.database import SessionLocal
        from app.modules.catalog.service import hydrate_gas_catalog

        db = SessionLocal()
        try:
            hydrate_gas_catalog(db)
        finally:
            db.close()
    except Exception:  # noqa: BLE001 — arranque no depende del catálogo en DB
        pass
    try:
        from app.modules.assistant.manual_index import rebuild

        rebuild()
    except Exception:  # noqa: BLE001
        pass


@app.on_event("shutdown")
def _shutdown() -> None:
    shutdown_inbox_scheduler()


def _wants_html(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return "text/html" in accept and "application/json" not in accept.split(",")[0]


def _error_context(request: Request, title: str) -> dict:
    """Con sesión, el error se muestra dentro del marco de la app (con menú)."""
    fallback = {"title": title, "current_user": None, "sala": False}
    try:
        from app.core.database import SessionLocal
        from app.modules.dashboard.nav import template_context
        from app.shared.dependencies import get_current_user

        db = SessionLocal()
        try:
            user = get_current_user(request, db)
            ctx = template_context(user, title=title, active_nav="")
        finally:
            db.close()
    except Exception:  # noqa: BLE001 — sin sesión válida se usa la página suelta
        return fallback
    ctx.setdefault("sala", False)
    return ctx


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse | RedirectResponse | HTMLResponse:
    from app.shared import copy

    if _wants_html(request):
        if isinstance(exc, UnauthorizedError):
            return RedirectResponse("/ingresar", status_code=302)
        if exc.status_code == 403:
            return templates.TemplateResponse(
                request,
                "errors/403.html",
                {**_error_context(request, copy.ERRORS["forbidden_title"]), "message": exc.message},
                status_code=403,
            )
        if exc.status_code == 404:
            return templates.TemplateResponse(
                request,
                "errors/404.html",
                _error_context(request, copy.ERRORS["not_found_title"]),
                status_code=404,
            )
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": exc.message},
    )


@app.exception_handler(Exception)
async def server_error_handler(request: Request, exc: Exception) -> JSONResponse | HTMLResponse:
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from app.shared import copy

    if _wants_html(request):
        hora = datetime.now(ZoneInfo("America/Bogota")).strftime("%H:%M")
        return templates.TemplateResponse(
            request,
            "errors/500.html",
            {**_error_context(request, copy.ERRORS["server_title"]), "hora": hora},
            status_code=500,
        )
    return JSONResponse(status_code=500, content={"error": "server_error", "message": copy.ERRORS["request"]})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/_demo/not-found")
def demo_not_found() -> None:
    """Endpoint de prueba del handler de excepciones (Plan 01)."""
    raise NotFoundError("Recurso de demostración no encontrado")


@app.get("/interesado/alertas")
def interesado_alertas_redirect() -> RedirectResponse:
    """Compatibilidad Plan 06 → resumen para gerencia."""
    return RedirectResponse("/resumen", status_code=302)
