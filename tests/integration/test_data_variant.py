"""Modo datos aumentados: aislamiento, permisos, banda y laboratorio real vs aumentado."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core import data_variant as dv
from app.modules.users.models import User

pytestmark = pytest.mark.plan17

MAIN_PAGES = (
    "/",
    "/zonas",
    "/equipos",
    "/avisos",
    "/historial",
    "/tablero",
    "/informes",
    "/turno",
    "/datos/calidad",
    "/ajustes/limites",
    "/laboratorio",
    "/laboratorio/comparar",
    "/laboratorio/resultados",
    "/laboratorio/aviso-anticipado",
    "/bitacora",
)
BAND = "DATOS AUMENTADOS"


def _login(client: TestClient, email: str, password: str) -> None:
    assert client.post("/auth/login", json={"email": email, "password": password}).status_code == 200


def _set_mode(client: TestClient, variant: str) -> int:
    res = client.post("/modo-datos", data={"variante": variant, "volver": "/"}, follow_redirects=False)
    return res.status_code


def test_public_gas_readings_keeps_no_synthetic_check(db: Session) -> None:
    names = (
        db.execute(text("SELECT conname FROM pg_constraint WHERE conrelid = 'public.gas_readings'::regclass"))
        .scalars()
        .all()
    )
    assert "ck_gas_readings_no_synthetic" in names
    assert db.execute(text("SELECT count(*) FROM public.gas_readings WHERE is_synthetic")).scalar() == 0
    aug = (
        db.execute(text("SELECT conname FROM pg_constraint WHERE conrelid = 'aumentado.gas_readings'::regclass"))
        .scalars()
        .all()
    )
    assert "ck_gas_readings_no_synthetic" not in aug


def test_variant_rule_requires_permission() -> None:
    assert dv.variant_from_request("aumentado", ["models.train"]) == dv.AUMENTADO
    assert dv.variant_from_request("aumentado", ["alerts.view"]) == dv.REAL
    assert dv.variant_from_request("aumentado", None) == dv.REAL
    assert dv.variant_from_request("real", ["models.train"]) == dv.REAL


def test_operator_cannot_enable_augmented(client: TestClient, operador_user: tuple[User, str]) -> None:
    user, password = operador_user
    _login(client, user.email, password)
    assert _set_mode(client, "aumentado") == 403
    # Aunque fuerce la cookie, el operador sigue en datos reales.
    client.cookies.set(dv.COOKIE, dv.AUMENTADO)
    page = client.get("/")
    assert page.status_code == 200
    assert BAND not in page.text
    assert client.get("/laboratorio/aviso-anticipado").status_code in (403, 302, 303)


def test_every_main_page_renders_in_both_modes(client: TestClient, admin_user: tuple[User, str]) -> None:
    user, password = admin_user
    _login(client, user.email, password)
    for path in MAIN_PAGES:
        res = client.get(path)
        assert res.status_code == 200, f"real {path}"
        assert BAND not in res.text, path
    assert _set_mode(client, "aumentado") == 303
    for path in MAIN_PAGES:
        res = client.get(path)
        assert res.status_code == 200, f"aumentado {path}"
        assert BAND in res.text, f"sin banda en {path}"
        assert 'role="status"' in res.text
    assert _set_mode(client, "real") == 303
    assert BAND not in client.get("/").text


def test_augmented_mode_reads_only_augmented_schema(
    client: TestClient, admin_user: tuple[User, str], db: Session
) -> None:
    user, password = admin_user
    db.execute(text("INSERT INTO public.sites (name) VALUES ('ZONA-SOLO-REAL')"))
    db.execute(text("INSERT INTO aumentado.sites (name) VALUES ('ZONA-SOLO-AUMENTADA')"))
    db.commit()
    _login(client, user.email, password)
    real = client.get("/zonas").text
    assert "ZONA-SOLO-REAL" in real and "ZONA-SOLO-AUMENTADA" not in real
    _set_mode(client, "aumentado")
    aug = client.get("/zonas").text
    assert "ZONA-SOLO-AUMENTADA" in aug and "ZONA-SOLO-REAL" not in aug


def test_augmented_writes_stay_out_of_real_tables(db: Session) -> None:
    from app.modules.alerts.models import Alert
    from app.modules.stakeholders.service import dispatch_alert_notifications

    before_alerts = db.execute(text("SELECT count(*) FROM public.alerts")).scalar()
    before_outbox = db.execute(text("SELECT count(*) FROM public.alert_notifications")).scalar()
    token = dv.current_variant.set(dv.AUMENTADO)
    try:
        dv.attach_variant(db)
        alert = Alert(
            sensor_id=999_999,  # el esquema aumentado no lleva claves foráneas
            kind="lectura",
            level="evacuar",
            message="prueba",
            recommendation="prueba",
            plain_message="prueba",
            plain_recommendation="prueba",
            status="abierta",
        )
        db.add(alert)
        db.flush()
        assert dispatch_alert_notifications(db, alert) == 0
        assert db.execute(text("SELECT count(*) FROM aumentado.alerts")).scalar() >= 1
    finally:
        dv.detach_variant(db)
        dv.current_variant.reset(token)
    assert db.execute(text("SELECT count(*) FROM public.alerts")).scalar() == before_alerts
    assert db.execute(text("SELECT count(*) FROM public.alert_notifications")).scalar() == before_outbox


def test_reports_are_stamped_in_augmented_mode() -> None:
    from openpyxl import Workbook

    from app.modules.reports import pdf_theme as theme

    real_pdf = theme.render([theme.paragraph("hola")], title="t", footer="f")
    assert b"DATOS AUMENTADOS" not in real_pdf
    token = dv.current_variant.set(dv.AUMENTADO)
    try:
        pdf = theme.render([theme.paragraph("hola")], title="t", footer="f")
        wb = Workbook()
        dv.mark_workbook(wb)
    finally:
        dv.current_variant.reset(token)
    assert b"DATOS AUMENTADOS" in pdf
    assert wb.worksheets[0]["A1"].value.startswith("DATOS AUMENTADOS")
    assert all("DATOS AUMENTADOS" in ws.oddHeader.center.text for ws in wb.worksheets[1:])


def test_lab_page_both_variants(client: TestClient, admin_user: tuple[User, str], db: Session) -> None:
    from app.modules.ml_training.models import LabModelRun

    for variant, f1 in (("real", 0.111), ("aumentado", 0.222)):
        db.add(
            LabModelRun(
                batch="b-test",
                dataset_variant=variant,
                model="xgboost",
                status="evaluado",
                threshold=0.5,
                metrics_test={
                    "precision_alert": 0.1,
                    "recall_event": 0.5,
                    "f1_event": f1,
                    "lead_mean_min": 7.0,
                    "alert_rate": 0.2,
                    "hits": 1,
                    "n_episodes": 2,
                },
                data_summary={"synthetic_total": 10, "synthetic_used_in_training": 4},
            )
        )
    db.commit()
    user, password = admin_user
    _login(client, user.email, password)
    real = client.get("/laboratorio/aviso-anticipado?variante=real")
    aug = client.get("/laboratorio/aviso-anticipado?variante=aumentado")
    assert real.status_code == aug.status_code == 200
    assert 'data-lab-variant="real"' in real.text and "0.111" in real.text
    assert 'data-lab-variant="aumentado"' in aug.text and "0.222" in aug.text
    assert 'aria-pressed="true"' in aug.text


def test_historical_alert_backfill_is_idempotent_and_silent(db: Session) -> None:
    """Avisos históricos desde episodios: uno por episodio, resueltos, sin outbox, sin tocar public."""
    from scripts.backfill_historical_alerts import MARKER, backfill, delete

    before_alerts = db.execute(text("SELECT count(*) FROM public.alerts")).scalar()
    before_outbox = db.execute(text("SELECT count(*) FROM public.alert_notifications")).scalar()
    token = dv.current_variant.set(dv.AUMENTADO)
    try:
        dv.attach_variant(db)
        site = db.execute(text("INSERT INTO sites (name) VALUES ('ZONA-BACKFILL') RETURNING id")).scalar()
        sensor = db.execute(
            text("INSERT INTO sensors (site_id, code, gas_type) VALUES (:s, 'BF-1', 'H2S') RETURNING id"),
            {"s": site},
        ).scalar()
        for hour in (1, 5):
            db.execute(
                text(
                    "INSERT INTO threshold_events (sensor_id, gas_code, level, started_at, ended_at, peak_value, "
                    "peak_at, detected_by) VALUES (:s, 'H2S', 'actuar', CAST(:t AS timestamptz), "
                    "CAST(:t AS timestamptz) + interval '10 min', 12.5, "
                    "CAST(:t AS timestamptz), 'etl')"
                ),
                {"s": sensor, "t": f"2025-06-01 0{hour}:00:00+00"},
            )
        first = backfill(db)
        second = backfill(db)
        assert first["created"] == 2
        assert second == {
            "created": 0,
            "already_present": first["created"] + first["already_present"],
            "refreshed": 0,
        }
        rows = db.execute(
            text("SELECT origin, status, human_handled FROM alerts WHERE sensor_id = :s AND closed_by = :m"),
            {"s": sensor, "m": MARKER},
        ).all()
        assert len(rows) == 2
        assert {tuple(r) for r in rows} == {("historico", "resuelta", False)}
        assert db.execute(text("SELECT count(*) FROM aumentado.alert_notifications")).scalar() == 0
        assert delete(db) >= 2
    finally:
        db.rollback()
        dv.detach_variant(db)
        dv.current_variant.reset(token)
    assert db.execute(text("SELECT count(*) FROM public.alerts")).scalar() == before_alerts
    assert db.execute(text("SELECT count(*) FROM public.alert_notifications")).scalar() == before_outbox
