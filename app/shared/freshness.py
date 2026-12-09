"""Frescura de las lecturas: al día, con retraso o viejas (Plan 27.4)."""

from __future__ import annotations

from datetime import datetime, timezone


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


def data_freshness() -> dict[str, object]:
    from app.shared.copy import FRESHNESS

    try:
        latest = _latest()
    except Exception:
        latest = None
    if latest is None:
        return {"state": "stale", "minutes": None, "label": FRESHNESS["none"]}
    if latest.tzinfo is None:
        latest = latest.replace(tzinfo=timezone.utc)
    minutes = int((datetime.now(timezone.utc) - latest).total_seconds() // 60)
    if minutes < 0:
        minutes = 0
    if minutes < 5:
        label = FRESHNESS["fresh_one"] if minutes <= 1 else FRESHNESS["fresh"].format(n=minutes)
        return {"state": "fresh", "minutes": minutes, "label": label}
    if minutes <= 15:
        return {"state": "late", "minutes": minutes, "label": FRESHNESS["late"].format(n=minutes)}
    return {"state": "stale", "minutes": minutes, "label": FRESHNESS["stale"].format(n=minutes)}


def data_as_of_label() -> str:
    info = data_freshness()
    return str(info["label"])
