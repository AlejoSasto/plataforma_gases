"""Fuente de datos: real o aumentada. Único punto que decide de dónde leen las pantallas.

Los datos aumentados (dataset `_24m`: 92 % de filas clonadas de meses reales)
viven en el esquema PostgreSQL `aumentado`, con copias de las tablas de datos
(lecturas, sensores, eventos, avisos, pronósticos, informes, bitácora…). Las
tablas de cuentas, roles y ajustes quedan solo en `public` y se comparten.

Cómo se elige la fuente:
- Web: `DataVariantMiddleware` (app/main.py) lee la cookie `vigia_datos`. Solo
  activa el modo aumentado si el token de acceso trae el permiso `models.train`
  (analista y admin). El operador siempre ve datos reales.
- Lotes: la variable de entorno `VIGIA_BATCH_VARIANT=aumentado` hace que los
  scripts escriban en el esquema aumentado. La app web se niega a arrancar con
  esa variable (app/main.py).
- Cada sesión SQLAlchemy recibe `SET LOCAL search_path TO aumentado, public` al
  iniciar cada transacción (attach_variant). Las tablas del esquema aumentado
  tapan a las reales; las de cuentas caen en `public`.

`public.gas_readings` sigue con su restricción `ck_gas_readings_no_synthetic`;
la copia `aumentado.gas_readings` no la lleva porque guarda las filas clonadas
marcadas con is_synthetic = true.
"""

from __future__ import annotations

import os
from contextvars import ContextVar
from typing import Any

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

REAL = "real"
AUMENTADO = "aumentado"
VARIANTS: tuple[str, ...] = (REAL, AUMENTADO)
AUG_SCHEMA = "aumentado"
COOKIE = "vigia_datos"
REQUIRED_PERMISSION = "models.train"
BATCH_ENV = "VIGIA_BATCH_VARIANT"

# Tablas de datos que se duplican en el esquema aumentado (orden de creación).
AUG_TABLES: tuple[str, ...] = (
    "sites",
    "instruments",
    "sensors",
    "normative_thresholds",
    "gas_readings",
    "reading_grid",
    "threshold_events",
    "etl_runs",
    "etl_run_steps",
    "data_quality_issues",
    "forecasts",
    "forecast_quantiles",
    "forecast_explanations",
    "benchmark_runs",
    "backtest_forecasts",
    "model_evaluations",
    "alerts",
    "alert_notifications",
    "alert_outcomes",
    "reports",
    "audit_log",
)
# Catálogo que se copia tal cual desde public al reconstruir el esquema.
AUG_REFERENCE_TABLES: tuple[str, ...] = ("sites", "instruments", "sensors", "normative_thresholds")
AUG_VIEWS: tuple[str, ...] = ("missed_events_v",)

current_variant: ContextVar[str] = ContextVar("vigia_data_variant", default=REAL)


def batch_variant() -> str:
    value = (os.environ.get(BATCH_ENV) or "").strip().lower()
    return AUMENTADO if value == AUMENTADO else REAL


def active_variant() -> str:
    """Variante vigente: la del lote si hay variable de entorno, si no la de la petición."""
    if batch_variant() == AUMENTADO:
        return AUMENTADO
    return current_variant.get()


def is_augmented() -> bool:
    return active_variant() == AUMENTADO


def variant_from_request(cookie_value: str | None, permissions: list[str] | set[str] | None) -> str:
    """Decide la variante de una petición. Sin permiso, siempre real."""
    if (cookie_value or "").strip().lower() != AUMENTADO:
        return REAL
    if not permissions or REQUIRED_PERMISSION not in set(permissions):
        return REAL
    return AUMENTADO


def _set_search_path(session: Session, transaction: Any, connection: Connection) -> None:
    del session, transaction
    connection.exec_driver_sql(f"SET LOCAL search_path TO {AUG_SCHEMA}, public")


def attach_variant(session: Session, variant: str | None = None) -> Session:
    """Ata la sesión a la variante: en aumentado, cada transacción usa el esquema aumentado."""
    chosen = variant or active_variant()
    session.info["data_variant"] = chosen
    if chosen == AUMENTADO and not event.contains(session, "after_begin", _set_search_path):
        event.listen(session, "after_begin", _set_search_path)
        if session.in_transaction():
            session.connection().exec_driver_sql(f"SET LOCAL search_path TO {AUG_SCHEMA}, public")
    return session


def detach_variant(session: Session) -> None:
    """Deshace attach_variant (útil cuando la sesión sigue viva, como en las pruebas)."""
    if session.info.get("data_variant") != AUMENTADO:
        return
    if event.contains(session, "after_begin", _set_search_path):
        event.remove(session, "after_begin", _set_search_path)
    if session.in_transaction():
        session.connection().exec_driver_sql("SET LOCAL search_path TO DEFAULT")
    session.info["data_variant"] = REAL


def build_aug_schema(conn: Connection, *, copy_reference: bool = True) -> None:
    """(Re)crea el esquema aumentado vacío a partir de las tablas reales actuales.

    Borra el esquema aumentado completo: solo contiene datos derivados que se
    regeneran con scripts/build_augmented_mode.py. Nunca toca `public`.
    """
    conn.execute(text(f"DROP SCHEMA IF EXISTS {AUG_SCHEMA} CASCADE"))
    conn.execute(text(f"CREATE SCHEMA {AUG_SCHEMA}"))
    for table in AUG_TABLES:
        conn.execute(
            text(
                f"CREATE TABLE {AUG_SCHEMA}.{table} (LIKE public.{table} "
                "INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES INCLUDING IDENTITY)"
            )
        )
    conn.execute(text(f"ALTER TABLE {AUG_SCHEMA}.gas_readings DROP CONSTRAINT IF EXISTS ck_gas_readings_no_synthetic"))
    if copy_reference:
        for table in AUG_REFERENCE_TABLES:
            conn.execute(text(f"INSERT INTO {AUG_SCHEMA}.{table} SELECT * FROM public.{table}"))
    # Secuencias propias: los ids del esquema aumentado no consumen las reales.
    serials = conn.execute(
        text(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = :s AND column_default LIKE 'nextval(%'"
        ),
        {"s": AUG_SCHEMA},
    ).fetchall()
    for table, column in serials:
        seq = f"{AUG_SCHEMA}.{table}_{column}_seq"
        conn.execute(text(f"CREATE SEQUENCE {seq} OWNED BY {AUG_SCHEMA}.{table}.{column}"))
        conn.execute(text(f"ALTER TABLE {AUG_SCHEMA}.{table} ALTER COLUMN {column} SET DEFAULT nextval('{seq}')"))
        conn.execute(
            text(f"SELECT setval('{seq}', GREATEST(COALESCE((SELECT max({column}) FROM {AUG_SCHEMA}.{table}), 0), 1))")
        )
    for view in AUG_VIEWS:
        row = conn.execute(
            text("SELECT pg_get_viewdef(CAST(:name AS regclass), true)"), {"name": f"public.{view}"}
        ).scalar()
        if not row:
            continue
        # pg_get_viewdef califica con public. solo si hace falta; se resuelve con
        # el search_path del esquema aumentado.
        body = str(row).replace("public.", "")
        conn.execute(text(f"SET LOCAL search_path TO {AUG_SCHEMA}, public"))
        conn.execute(text(f"CREATE VIEW {AUG_SCHEMA}.{view} AS {body}"))
        conn.execute(text("SET LOCAL search_path TO DEFAULT"))


def mark_workbook(wb: Any) -> None:
    """Rótulo en cada hoja y página impresa de un Excel generado en modo aumentado."""
    if not is_augmented():
        return
    from app.shared import copy

    label = copy.AUG_MODE["report_stamp"]
    for ws in wb.worksheets:
        ws.oddHeader.center.text = label
        ws.evenHeader.center.text = label
        ws.oddFooter.center.text = label
        ws.sheet_properties.tabColor = "7A4A00"
    info = wb.create_sheet("DATOS AUMENTADOS", 0)
    info["A1"] = label
    info["A2"] = copy.AUG_MODE["report_note"]
