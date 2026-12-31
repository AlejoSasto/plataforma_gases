"""Deja lista la base al encender Docker (servicios `preparar` y `preparar-aumentado`).

Cada paso se ejecuta solo si falta lo que crea, así que encender de nuevo no toca nada
de lo que ya existe: ni lecturas, ni usuarios, ni contraseñas.

  python scripts/preparar_base.py               # tablas, roles, gases, usuario, datos reales
  python scripts/preparar_base.py --aumentado   # datos aumentados y sus avisos
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

ROOT = Path(__file__).resolve().parents[1]
WAIT_SECONDS = 60
MIN_PASSWORD = 8
BACKFILL_INSTRUMENTS = """
from app.core.database import SessionLocal
from app.modules.sensors_ingestion.instruments import backfill_instruments
with SessionLocal() as db:
    backfill_instruments(db)
    db.commit()
"""


def log(message: str) -> None:
    print(f"[preparar] {message}", flush=True)


def connect():  # type: ignore[no-untyped-def]
    """Espera a que PostgreSQL acepte conexiones; distingue la contraseña equivocada."""
    engine = create_engine(os.environ["DATABASE_URL"])
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            with engine.connect():
                return engine
        except OperationalError as exc:
            if "password authentication failed" in str(exc):
                raise SystemExit(
                    "[preparar] ERROR: la contraseña de la base no coincide con DB_PASSWORD del archivo .env.\n"
                    "La base guarda la contraseña con la que se creó. Vuelve a poner esa, o borra la base y "
                    "empieza de cero con: docker compose down -v (se pierden sus datos)."
                ) from None
            if time.monotonic() > deadline:
                raise SystemExit("[preparar] ERROR: la base de datos no respondió a tiempo.") from None
            time.sleep(1)


def is_empty(engine, table: str) -> bool:  # type: ignore[no-untyped-def]
    with engine.connect() as conn:
        if conn.execute(text("SELECT to_regclass(:t)"), {"t": table}).scalar() is None:
            return True
        return not conn.execute(text(f"SELECT EXISTS (SELECT 1 FROM {table})")).scalar()


def run(message: str, *args: str) -> None:
    log(message)
    if subprocess.call([sys.executable, *args], cwd=ROOT) != 0:
        raise SystemExit(f"[preparar] ERROR en el paso: {message}")


def check_admin_settings(needs_user: bool) -> None:
    """Se revisa antes de empezar: mejor avisar ya que después de cargar todo."""
    if not needs_user:
        return
    if (
        not os.environ.get("SUPERADMIN_EMAIL", "").strip()
        or len(os.environ.get("SUPERADMIN_PASSWORD", "")) < MIN_PASSWORD
    ):
        raise SystemExit(
            "[preparar] ERROR: falta el usuario inicial. En el archivo .env escribe SUPERADMIN_EMAIL y "
            f"SUPERADMIN_PASSWORD (mínimo {MIN_PASSWORD} caracteres) y repite: docker compose up -d --build"
        )


def prepare_real(engine) -> None:  # type: ignore[no-untyped-def]
    check_admin_settings(is_empty(engine, "public.users"))
    run("Creando o actualizando las tablas", "-m", "alembic", "upgrade", "head")
    if is_empty(engine, "public.roles"):
        run("Creando roles y permisos", "scripts/seed_roles_permissions.py")
    if is_empty(engine, "public.normative_thresholds"):
        run("Cargando gases y límites", "scripts/seed_catalog.py")
    if is_empty(engine, "public.users"):
        run("Creando el usuario inicial", "scripts/create_superadmin.py")
    if is_empty(engine, "public.gas_readings"):
        run("Cargando las lecturas reales", "scripts/load_processed_dataset.py", "--consolidado")
        if is_empty(engine, "public.gas_readings"):
            raise SystemExit("[preparar] ERROR: la carga terminó sin lecturas.")
        run("Registrando desde cuándo mide cada equipo", "-c", BACKFILL_INSTRUMENTS)
    if is_empty(engine, "public.threshold_events") and is_empty(engine, "public.alerts"):
        run("Buscando situaciones de peligro", "scripts/rebuild_events.py", "--from-db", "--persist")
        run("Creando los avisos históricos", "scripts/backfill_historical_alerts.py", "--variant", "real", "--confirm")
    log("Listo. Ya puedes ingresar a Vigía.")


def prepare_augmented(engine) -> None:  # type: ignore[no-untyped-def]
    if is_empty(engine, "aumentado.gas_readings") or is_empty(engine, "aumentado.threshold_events"):
        run("Cargando los datos aumentados (tarda varios minutos)", "scripts/build_augmented_mode.py", "--confirm")
    if is_empty(engine, "aumentado.alerts"):
        run("Creando sus avisos", "scripts/backfill_historical_alerts.py", "--variant", "aumentado", "--confirm")
        run("Creando avisos abiertos y anticipados", "scripts/build_augmented_alerts.py", "--confirm")
    log("Datos aumentados listos.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--aumentado", action="store_true")
    args = parser.parse_args()
    engine = connect()
    try:
        (prepare_augmented if args.aumentado else prepare_real)(engine)
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
