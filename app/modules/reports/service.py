"""Servicio de generación, persistencia y descarga de reportes."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.data_variant import mark_workbook
from app.core.config import settings
from app.modules.audit.service import record_audit
from app.modules.ml_training.repository import get_model
from app.modules.reports import generator as gen
from app.modules.reports.models import Report
from app.modules.stakeholders.models import StakeholderUser
from app.modules.stakeholders.service import alert_ids_visible_to_user
from app.modules.users.models import User
from app.shared import copy
from app.shared.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.shared.present import reliability_snapshot

REPORT_TYPES = {"alertas_periodo", "desempeno_modelo", "resumen_ejecutivo", "confiabilidad"}


def _ensure_dir() -> Path:
    root = Path(settings.reports_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def _date_to_dt(d: date, *, end: bool = False) -> datetime:
    t = time(23, 59, 59) if end else time(0, 0, 0)
    return datetime.combine(d, t, tzinfo=timezone.utc)


def _to_response(row: Report) -> dict[str, Any]:
    return {
        "id": row.id,
        "type": row.type,
        "period_start": row.period_start,
        "period_end": row.period_end,
        "file_path": row.file_path,
        "generated_by": row.generated_by,
        "created_at": row.created_at,
        "download_url": f"/api/reports/{row.id}/download",
    }


def _visible_for_user(db: Session, user: User) -> Optional[set[int]]:
    """None = sin restricción; set = solo esas alertas."""
    if "interesado" in user.role_names and "admin" not in user.role_names:
        return alert_ids_visible_to_user(db, user.id)
    return None


def _assert_interesado_owns_stakeholder(db: Session, user: User, stakeholder_id: int) -> None:
    if "admin" in user.role_names:
        return
    link = (
        db.query(StakeholderUser)
        .filter(
            StakeholderUser.user_id == user.id,
            StakeholderUser.stakeholder_id == stakeholder_id,
        )
        .first()
    )
    if link is None and "interesado" in user.role_names:
        raise PermissionDeniedError("No puedes generar reportes de ese stakeholder")


def _save_bytes(
    db: Session,
    *,
    report_type: str,
    content: bytes,
    ext: str,
    user: User,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None,
) -> Report:
    folder = _ensure_dir()
    fname = f"{report_type}_{uuid4().hex[:12]}.{ext}"
    path = folder / fname
    path.write_bytes(content)
    row = Report(
        type=report_type,
        period_start=period_start,
        period_end=period_end,
        file_path=str(path).replace("\\", "/"),
        generated_by=user.id,
    )
    db.add(row)
    db.flush()
    record_audit(
        db,
        action="report.generate",
        user_id=user.id,
        resource_type="report",
        resource_id=row.id,
        metadata={"type": report_type, "file_path": row.file_path},
    )
    db.commit()
    db.refresh(row)
    return row


PREVIEW_ROWS = 15


def build_report(
    db: Session,
    user: User,
    tipo: str,
    start: Optional[date],
    end: Optional[date],
    formato: str = "pdf",
    *,
    stakeholder_id: Optional[int] = None,
) -> bytes:
    """Arma el archivo sin guardarlo. Lo usan la descarga y la vista previa."""
    who = user.full_name or user.email
    if tipo == "confiabilidad":
        return gen.generate_confiabilidad(db, who=who)
    if tipo not in {"alertas", "ejecutivo"}:
        raise ValidationError("Tipo de informe no válido")
    if formato not in {"pdf", "xlsx"}:
        raise ValidationError("El formato tiene que ser pdf o xlsx")
    if start is None or end is None:
        raise ValidationError("Elige las fechas del informe")
    if end < start:
        raise ValidationError("end debe ser >= start")
    start_dt, end_dt = _date_to_dt(start), _date_to_dt(end, end=True)
    if tipo == "alertas":
        visible = _visible_for_user(db, user)
        if formato == "xlsx":
            return gen.generate_resumen_ejecutivo(
                db, start_dt, end_dt, visible_ids=visible, title=copy.PDF_AVISOS_TITLE
            )
        return gen.generate_alertas_periodo(db, start_dt, end_dt, visible_ids=visible, who=who)
    if stakeholder_id is not None:
        _assert_interesado_owns_stakeholder(db, user, stakeholder_id)
    restricted = user.id if "interesado" in user.role_names and "admin" not in user.role_names else None
    if formato == "xlsx":
        return gen.generate_resumen_ejecutivo(
            db, start_dt, end_dt, stakeholder_id=stakeholder_id, user_id=restricted
        )
    return gen.generate_resumen_pdf(
        db, start_dt, end_dt, stakeholder_id=stakeholder_id, user_id=restricted, who=who
    )


def create_alertas_report(
    db: Session, user: User, start: date, end: date, formato: str = "pdf"
) -> dict[str, Any]:
    content = build_report(db, user, "alertas", start, end, formato)
    row = _save_bytes(
        db,
        report_type="alertas_periodo",
        content=content,
        ext=formato,
        user=user,
        period_start=_date_to_dt(start),
        period_end=_date_to_dt(end, end=True),
    )
    return _to_response(row)


def create_modelo_report(db: Session, user: User, model_registry_id: int) -> dict[str, Any]:
    if get_model(db, model_registry_id) is None:
        raise NotFoundError("Modelo no encontrado")
    content = gen.generate_desempeno_modelo(db, model_registry_id)
    row = _save_bytes(
        db,
        report_type="desempeno_modelo",
        content=content,
        ext="pdf",
        user=user,
    )
    return _to_response(row)


def create_comparativa_report(db: Session, user: User) -> dict[str, Any]:
    content = gen.generate_comparativa_modelos(db)
    row = _save_bytes(
        db,
        report_type="comparativa_modelos",
        content=content,
        ext="xlsx",
        user=user,
    )
    return _to_response(row)


def create_ejecutivo_report(
    db: Session,
    user: User,
    start: date,
    end: date,
    stakeholder_id: Optional[int] = None,
    formato: str = "pdf",
) -> dict[str, Any]:
    content = build_report(
        db, user, "ejecutivo", start, end, formato, stakeholder_id=stakeholder_id
    )
    row = _save_bytes(
        db,
        report_type="resumen_ejecutivo",
        content=content,
        ext=formato,
        user=user,
        period_start=_date_to_dt(start),
        period_end=_date_to_dt(end, end=True),
    )
    return _to_response(row)


def create_confiabilidad_report(db: Session, user: User) -> dict[str, Any]:
    content = gen.generate_confiabilidad(db, who=user.full_name or user.email)
    today = datetime.now(timezone.utc)
    row = _save_bytes(
        db,
        report_type="confiabilidad",
        content=content,
        ext="pdf",
        user=user,
        period_start=today,
        period_end=today,
    )
    return _to_response(row)


def data_range(db: Session, user: User) -> tuple[Optional[date], Optional[date]]:
    """Primer y último día con lecturas, para proponer fechas que sí tengan datos."""
    from app.modules.dashboard.tablero_service import _sensor_ids
    from app.modules.sensors_ingestion.query import data_bounds

    start, end = data_bounds(db, _sensor_ids(db, user))
    return (start.date() if start else None, end.date() if end else None)


def preview_period(db: Session, user: User, tipo: str, desde: str, hasta: str) -> dict[str, Any]:
    """Cifras para la vista previa de informes (sin generar archivo)."""
    if tipo == "confiabilidad":
        snap = reliability_snapshot(db)
        total = int(snap.get("total") or 0)
        return {
            "empty": total <= 0,
            "kpis": [
                (copy.PDF_SAMPLE, str(total)),
                (copy.PDF_ON_TIME, str(snap.get("timely") or 0)),
                (copy.PDF_MISSED, str(snap.get("missed") or 0)),
            ],
            "message": "" if total else copy.REPORTS_UI["reliability_empty"],
        }

    def _nothing(message: str) -> dict[str, Any]:
        return {"empty": True, "kpis": [], "message": message}

    try:
        start = date.fromisoformat(desde)
        end = date.fromisoformat(hasta)
    except ValueError:
        return _nothing(copy.ERRORS["report_empty_text"])
    if end < start:
        return _nothing(copy.ERRORS["form_date_range"].format(desde=start.strftime("%d/%m/%Y")))
    start_dt, end_dt = _date_to_dt(start), _date_to_dt(end, end=True)
    visible = _visible_for_user(db, user)
    alerts = gen._query_alerts(db, start_dt, end_dt, visible_ids=visible)  # noqa: SLF001
    readings = sum(count for _gas, count in gen._gas_counts(db, start_dt, end_dt))  # noqa: SLF001
    if not alerts and not readings:
        first, last = data_range(db, user)
        if first is None or last is None:
            return _nothing(copy.ERRORS["report_empty_text"])
        return _nothing(
            copy.ERRORS["report_empty_range"].format(
                desde=first.strftime("%d/%m/%Y"), hasta=last.strftime("%d/%m/%Y")
            )
        )
    avg = gen._avg_resolution_hours(alerts)  # noqa: SLF001
    return {
        "empty": False,
        "kpis": [
            (copy.PDF_TOTAL, str(len(alerts))),
            (
                copy.PDF_CLOSE_TIME,
                copy.PDF_HOURS.format(n=copy.number_es(avg, 1)) if avg is not None else copy.PDF_NO_CLOSE,
            ),
            (copy.REPORTS_UI["kpi_readings"], str(readings)),
        ],
        # Sin avisos el informe sigue siendo válido: deja constancia del periodo.
        "message": "" if alerts else copy.REPORTS_UI["no_alerts_note"],
    }


def preview_excel(
    db: Session, user: User, tipo: str, start: Optional[date], end: Optional[date]
) -> dict[str, Any]:
    """Primeras filas de la hoja de datos del mismo Excel que se descargaría."""
    from io import BytesIO

    from openpyxl import load_workbook

    content = build_report(db, user, tipo, start, end, "xlsx")
    book = load_workbook(BytesIO(content), read_only=True, data_only=True)
    raw = list(book["Datos"].iter_rows(values_only=True))
    rows = [
        [
            cell.strftime("%d/%m/%Y %H:%M")
            if isinstance(cell, datetime)
            else ("" if cell is None else str(cell))
            for cell in row
        ]
        for row in raw[1:]
        if row and row[0] not in (None, "—")
    ]
    sheets = list(book.sheetnames)
    book.close()
    return {
        "columns": [str(cell or "") for cell in raw[0]] if raw else [],
        "rows": rows[:PREVIEW_ROWS],
        "total": len(rows),
        "sheets": sheets,
    }


def list_reports(
    db: Session,
    user: User,
    *,
    offset: int,
    limit: int,
) -> tuple[list[dict[str, Any]], int]:
    q = db.query(Report)
    # interesado solo ve los suyos
    if "interesado" in user.role_names and "admin" not in user.role_names:
        q = q.filter(Report.generated_by == user.id)
    total = q.count()
    rows = q.order_by(Report.created_at.desc()).offset(offset).limit(limit).all()
    return [_to_response(r) for r in rows], total


def get_report_for_download(db: Session, user: User, report_id: int) -> tuple[Report, Path]:
    row = db.query(Report).filter(Report.id == report_id).first()
    if row is None:
        raise NotFoundError("Reporte no encontrado")
    if (
        "interesado" in user.role_names
        and "admin" not in user.role_names
        and row.generated_by != user.id
    ):
        raise PermissionDeniedError("No puedes descargar este reporte")
    path = Path(row.file_path)
    if not path.is_file():
        raise NotFoundError("No está el informe en disco")
    record_audit(
        db,
        action="report.download",
        user_id=user.id,
        resource_type="report",
        resource_id=row.id,
        metadata={"type": row.type},
    )
    db.commit()
    return row, path


def create_assistant_report(
    db: Session,
    user: User,
    *,
    kind: str,
    start: datetime,
    end: datetime,
    gas: str | None,
    sensor_ids: list[int],
    formato: str,
    data_until: str | None,
    historic: bool,
) -> dict[str, Any]:
    """Informe pedido por el asistente. La escritura sigue en este módulo."""
    from app.modules.reports.assistant_pdf import build_pdf

    if end < start:
        raise ValidationError("La fecha final tiene que ser posterior a la inicial.")
    content, _meta = build_pdf(
        db,
        user,
        kind=kind,
        start=start,
        end=end,
        gas=gas,
        sensor_ids=sensor_ids,
        data_until=data_until,
        historic=historic,
    )
    ext = "xlsx" if formato == "xlsx" else "pdf"
    if formato == "xlsx":
        content = _assistant_xlsx(kind, data_until, historic, start, end)
    row = _save_bytes(
        db,
        report_type=kind,
        content=content,
        ext=ext,
        user=user,
        period_start=start,
        period_end=end,
    )
    record_audit(
        db,
        action="report.generate",
        user_id=user.id,
        resource_type="report",
        resource_id=row.id,
        metadata={"type": kind, "via": "asistente", "format": ext},
    )
    db.commit()
    titles = {
        "avisos_periodo": "Avisos del periodo",
        "resumen_gerencia": "Resumen para gerencia",
        "confiabilidad": "Confiabilidad",
        "comportamiento_gas": "Comportamiento del gas",
    }
    payload = _to_response(row)
    return {
        "report_id": row.id,
        "format": ext,
        "title": titles.get(kind, "Informe"),
        "download_url": payload["download_url"],
        "n": 1,
    }


def _assistant_xlsx(kind: str, data_until: str | None, historic: bool, start: datetime, end: datetime) -> bytes:
    from io import BytesIO

    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.title = "Informe"
    origin = "histórico" if historic else "en vivo"
    sheet.append(["tipo", kind])
    sheet.append(["periodo", f"{start.date().isoformat()} a {end.date().isoformat()}"])
    sheet.append(["datos_hasta", data_until or ""])
    sheet.append(["origen", origin])
    buffer = BytesIO()
    mark_workbook(book)
    book.save(buffer)
    return buffer.getvalue()
