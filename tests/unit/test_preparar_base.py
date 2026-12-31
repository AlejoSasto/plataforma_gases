"""El arranque con Docker solo crea lo que falta."""

from __future__ import annotations

import pytest

from scripts import preparar_base as pb


@pytest.fixture()
def steps(monkeypatch) -> list[str]:
    done: list[str] = []
    monkeypatch.setattr(pb, "run", lambda message, *args: done.append(" ".join(args)))
    monkeypatch.setenv("SUPERADMIN_EMAIL", "admin@vigia.local")
    monkeypatch.setenv("SUPERADMIN_PASSWORD", "x" * pb.MIN_PASSWORD)
    return done


def test_con_datos_solo_actualiza_las_tablas(monkeypatch, steps) -> None:
    monkeypatch.setattr(pb, "is_empty", lambda engine, table: False)
    pb.prepare_real(None)
    pb.prepare_augmented(None)
    assert steps == ["-m alembic upgrade head"]


def test_sin_contrasena_se_detiene_antes_de_empezar(monkeypatch, steps) -> None:
    monkeypatch.setattr(pb, "is_empty", lambda engine, table: True)
    monkeypatch.setenv("SUPERADMIN_PASSWORD", "")
    with pytest.raises(SystemExit, match="SUPERADMIN_PASSWORD"):
        pb.prepare_real(None)
    assert steps == []


def test_con_usuarios_no_pide_ni_cambia_la_contrasena(monkeypatch, steps) -> None:
    monkeypatch.setattr(pb, "is_empty", lambda engine, table: table == "public.roles")
    monkeypatch.setenv("SUPERADMIN_PASSWORD", "")
    pb.prepare_real(None)
    assert not any("create_superadmin" in step for step in steps)
