"""Límites de un gas expresados en la misma unidad en que mide el equipo.

Lecturas y límites se guardan en la unidad del Decreto 1886 (CO₂ en ppm, CH₄ en
%vol). La conversión cubre bases que aún no han pasado la migración a8c9d0e1f2b3,
con equipos en otra unidad (CO₂ en %vol, CH₄ en %LEL).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.modules.catalog.models import NormativeThreshold
from app.shared import copy
from app.shared.gas_catalog import canonicalize_gas_type
from ml_core.domain.units import CanonicalUnitError, to_canonical


def canonical_factor(gas_code: str, unit: str | None) -> float | None:
    """Cuánto vale una unidad del equipo en la unidad del límite. None si no se puede."""
    try:
        value, _unit = to_canonical(1.0, gas_code=gas_code, unit=unit)
    except CanonicalUnitError:
        return None
    return value


def limits_in_unit(
    db: Session, gas: str | None, unit: str | None, *, at: datetime | None = None
) -> list[dict[str, Any]]:
    """Límites vigentes del gas, convertidos a la unidad del equipo.

    Si la unidad no se puede convertir se devuelve la lista vacía: es preferible no
    dibujar un límite a dibujarlo en la escala equivocada.
    """
    code = canonicalize_gas_type(gas) if gas else None
    if not code:
        return []
    factor = canonical_factor(code, unit)
    if not factor:
        return []
    when = at or datetime.now(timezone.utc)
    rows = (
        db.query(NormativeThreshold)
        .filter(NormativeThreshold.gas_code == code, NormativeThreshold.valid_from <= when)
        .order_by(NormativeThreshold.valid_from.desc())
        .all()
    )
    seen: set[tuple[str, str, str]] = set()
    out: list[dict[str, Any]] = []
    for row in rows:
        key = (row.level, row.metric, row.direction)
        if key in seen:
            continue
        seen.add(key)
        value = float(row.value) / factor
        out.append(
            {
                "level": copy.status_key(row.level),
                "direction": row.direction,
                "metric": row.metric,
                "value": round(value, 6),
                "label": copy.limit_label(row.level, row.metric, value, unit or ""),
            }
        )
    return sorted(out, key=lambda item: item["value"])


def limit_for_reading(
    db: Session, gas: str | None, unit: str | None, level: str | None, value: float | None
) -> dict[str, Any] | None:
    """El límite que explica un aviso: el de su nivel que la lectura cruzó.

    El oxígeno tiene límite por arriba y por abajo: con 19,4 %vol el que cuenta es
    19,5, no 23,5. Si la lectura no cruzó ninguno se toma el más cercano.
    """
    limits = limits_in_unit(db, gas, unit)
    options = [item for item in limits if item["level"] == copy.status_key(level)] or limits
    if not options:
        return None
    if value is None:
        return options[0]
    crossed = [
        item
        for item in options
        if (value <= item["value"] if item["direction"] == "below" else value >= item["value"])
    ]
    return min(crossed or options, key=lambda item: abs(item["value"] - value))
