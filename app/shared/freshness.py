"""Frescura de las lecturas: al día, con retraso, viejas o históricas."""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BOGOTA = ZoneInfo("America/Bogota")


def _latest():
    from sqlalchemy import func

    from app.core.database import SessionLocal
    from app.modules.sensors_ingestion.models import GasReading

    db = SessionLocal()
    try:
        return db.query(func.max(GasReading.tiempo_inicio)).scalar()
    finally:
        db.close()


def open_alert_badge() -> dict[str, object]:
    """Contador del menú: avisos abiertos y el nivel más grave."""
    empty = {"count": 0, "level": "normal"}
    try:
        from app.core.database import SessionLocal
        from app.modules.alerts.models import Alert
        from app.shared import copy
    except Exception:
        return empty
    rank = {"evacuar": 4, "actuar": 3, "vigilar": 2, "normal": 1, "sin_datos": 0}
    db = SessionLocal()
    try:
        rows = db.query(Alert.level).filter(Alert.status == "abierta").all()
    except Exception:
        return empty
    finally:
        db.close()
    if not rows:
        return empty
    worst = "vigilar"
    best = -1
    for (level,) in rows:
        key = copy.status_key(level)
        score = rank.get(key, 2)
        if score > best:
            best = score
            worst = key
    return {"count": len(rows), "level": worst}


def humanize_age(minutes: int | None, *, latest: datetime | None = None) -> str:
    """Edad legible: minutos, horas, días o fecha absoluta."""
    if minutes is None:
        return ""
    if minutes < 0:
        minutes = 0
    if minutes < 60:
        return f"hace {minutes} min"
    if minutes < 1440:
        hours = max(1, minutes // 60)
        return f"hace {hours} h"
    if minutes < 30 * 1440:
        days = max(1, minutes // 1440)
        return f"hace {days} días"
    if latest is not None:
        return f"desde el {latest.strftime('%d/%m/%Y %H:%M')}"
    return f"hace {minutes // 1440} días"


def data_freshness() -> dict[str, object]:
    from app.shared.copy import FRESHNESS

    try:
        latest = _latest()
    except Exception:
        latest = None
    if latest is None:
        return {"state": "stale", "minutes": None, "label": FRESHNESS["none"], "short": FRESHNESS["none"]}
    # La medición guarda la hora de pared del detector (ver reading_dates): se muestra
    # tal cual y, para calcular la edad, se interpreta como hora de Colombia.
    latest = latest.replace(tzinfo=BOGOTA)
    minutes = int((datetime.now(timezone.utc) - latest).total_seconds() // 60)
    if minutes < 0:
        minutes = 0
    age = humanize_age(minutes, latest=latest)
    if minutes < 5:
        label = FRESHNESS["fresh_one"] if minutes <= 1 else FRESHNESS["fresh"].format(n=minutes)
        return {"state": "fresh", "minutes": minutes, "label": label, "short": label}
    if minutes <= 15:
        label = FRESHNESS["late"].format(n=minutes)
        return {"state": "late", "minutes": minutes, "label": label, "short": label}
    # Más de 7 días → modo histórico (tesis con datos antiguos)
    if minutes > 7 * 1440:
        stamp = latest.strftime("%d/%m/%Y %H:%M")
        short = FRESHNESS["historical_short"].format(fecha=stamp)
        label = FRESHNESS["historical"].format(fecha=stamp)
        return {
            "state": "historical",
            "minutes": minutes,
            "label": label,
            "short": short,
            "as_of": stamp,
        }
    label = FRESHNESS["stale"].format(edad=age)
    short = FRESHNESS["stale_short"].format(edad=age)
    return {"state": "stale", "minutes": minutes, "label": label, "short": short}


def data_as_of_label() -> str:
    info = data_freshness()
    return str(info.get("short") or info["label"])
