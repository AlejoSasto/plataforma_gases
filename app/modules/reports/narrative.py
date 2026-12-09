"""Frases de resumen para la primera página de informes (Plan 27.7)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.shared import copy


def period_summary(
    start: datetime,
    end: datetime,
    *,
    total: int,
    prev_total: int | None,
    top_site: str | None,
    top_share: float | None,
) -> str:
    if total <= 0:
        return f"Entre {start.strftime('%d/%m/%Y')} y {end.strftime('%d/%m/%Y')} no hubo avisos."
    delta = ""
    if prev_total is not None and prev_total > 0:
        diff = prev_total - total
        if diff > 0:
            delta = f", {diff} menos que el periodo anterior"
        elif diff < 0:
            delta = f", {abs(diff)} más que el periodo anterior"
    site_bit = ""
    if top_site and top_share and top_share >= 0.25:
        pct = int(top_share * 100)
        site_bit = f" {top_site} concentró alrededor del {pct} %."
    return f"En el periodo hubo {total} avisos{delta}.{site_bit}"


def observations(rows: list[dict[str, Any]]) -> list[str]:
    """Hasta 3 observaciones simples a partir de conteos agregados."""
    notes: list[str] = []
    evac = sum(1 for row in rows if copy.status_key(str(row.get("level"))) == "evacuar")
    if evac:
        notes.append(f"Hubo {evac} avisos de Evacuar. Conviene revisar protocolos de salida.")
    stalled = [row for row in rows if row.get("hours") and float(row["hours"]) > 4]
    if len(stalled) >= 3:
        notes.append("Varios avisos tardaron más de 4 h en cerrarse.")
    if len(rows) >= 50:
        notes.append("El volumen de avisos fue alto. Revisa ventilación y mantenimiento preventivo.")
    return notes[:3]