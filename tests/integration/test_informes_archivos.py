"""Informes PDF/Excel: bytes válidos y sin 'nan' visible."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.modules.reports import generator as gen
from app.shared import copy


def _pdf_literal_text(pdf: bytes) -> str:
    """Texto de literales PDF (...); ignora streams comprimidos (falsos 'nan')."""
    parts = re.findall(rb"\((?:\\.|[^\\)])*\)", pdf)
    return b" ".join(parts).decode("latin-1", "replace")


def test_pdf_avisos_valido(db: Session) -> None:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=90)
    pdf = gen.generate_alertas_periodo(db, start, end)
    assert pdf.startswith(b"%PDF")
    visible = _pdf_literal_text(pdf).lower()
    assert "nan" not in visible
    assert copy.GLANCE.encode("utf-8") in pdf


def test_pdf_resumen_gerencia_valido(db: Session) -> None:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=60)
    pdf = gen.generate_resumen_pdf(db, start, end)
    assert pdf.startswith(b"%PDF")
    visible = _pdf_literal_text(pdf).lower()
    assert "nan" not in visible
    assert copy.GLANCE.encode("utf-8") in pdf


def test_xlsx_resumen_tiene_tabla_datos(db: Session) -> None:
    from openpyxl import load_workbook

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=30)
    raw = gen.generate_resumen_ejecutivo(db, start, end)
    wb = load_workbook(filename=__import__("io").BytesIO(raw))
    assert "Datos" in wb.sheetnames
    assert "Cómo leer" in wb.sheetnames
    ws = wb["Datos"]
    assert ws.freeze_panes == "A2"
    assert ws.tables
    resumen = wb["Resumen"]
    assert len(resumen._charts) >= 1
    assert resumen.sheet_view.showGridLines is False
    assert wb.properties.creator == "Vigía"
    for sheet in wb.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None and "nan" in str(cell.value).lower():
                    raise AssertionError(f"Celda con 'nan': {sheet.title}!{cell.coordinate}")
