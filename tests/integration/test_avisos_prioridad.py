"""Inicio del operador: avisos pendientes primero, por prioridad, con tipo y datos."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.alerts import service as alerts_service
from app.modules.dashboard import service as dash_service
from app.modules.users.models import User
from tests import factories as f

pytestmark = pytest.mark.plan27


def _seed(db: Session) -> dict[str, int]:
    s = f.sensor(db, code="P31#CH4", gas_type="CH4", unit="%vol", site_row=f.site(db, name="Frente prioridad"))
    now = f.utcnow()
    vigilar = f.alert_row(db, sensor_row=s, level="PRECAUCION")
    vigilar.created_at = now
    evacuar = f.alert_row(db, sensor_row=s, level="CRITICO")
    evacuar.created_at = now - timedelta(hours=2)
    anticipado = f.alert_row(db, sensor_row=s, level="CRITICO")
    anticipado.kind = "anticipado"
    anticipado.created_at = now - timedelta(hours=1)
    cerrado = f.alert_row(db, sensor_row=s, level="CRITICO")
    cerrado.status = "resuelta"
    cerrado.created_at = now + timedelta(minutes=5)
    db.commit()
    return {"vigilar": vigilar.id, "evacuar": evacuar.id, "anticipado": anticipado.id, "cerrado": cerrado.id}


def test_priority_order_and_only_pending(db: Session, admin_user: tuple[User, str]) -> None:
    ids = _seed(db)
    user, _ = admin_user
    items = dash_service.alertas_activas(db, user_id=user.id, limit=50)
    got = [a["id"] for a in items if a["id"] in ids.values()]
    assert ids["cerrado"] not in got
    # Evacuar confirmado > Evacuar anticipado > Vigilar (aunque Vigilar sea el más reciente).
    assert got == [ids["evacuar"], ids["anticipado"], ids["vigilar"]]
    assert dash_service.pending_alert_count(db, user_id=user.id) >= 3


def test_alert_dict_has_unit_and_dates(db: Session) -> None:
    s = f.sensor(db, code="P32#CO", gas_type="CO", unit="ppm")
    a = f.alert_row(db, sensor_row=s)
    db.commit()
    data = alerts_service.alert_to_dict(db, a)
    assert data["unit"] == "ppm"
    assert data["measured_at"] is not None
    assert data["loaded_at"] is not None


def test_avisos_page_shows_kind_labels(
    client: TestClient, db: Session, admin_user: tuple[User, str]
) -> None:
    _seed(db)
    user, password = admin_user
    assert client.post("/auth/login", json={"email": user.email, "password": password}).status_code == 200
    page = client.get("/avisos")
    assert page.status_code == 200
    assert "Cruce confirmado por lectura" in page.text
    assert "Aviso anticipado" in page.text
    assert "Hora de medición" in page.text
    assert "Acción según el procedimiento de la mina" in page.text
