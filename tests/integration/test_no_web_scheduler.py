"""El proceso web no arranca el ciclo de pronóstico (Plan 36 F0)."""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.main import _startup


def test_flag_viejo_impide_arranque(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "prediction_job_enabled", True)
    with pytest.raises(RuntimeError, match="worker"):
        _startup()


def test_arranque_no_llama_al_scheduler(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "prediction_job_enabled", False)
    calls: list[str] = []
    monkeypatch.setattr(
        "app.main.start_forecast_scheduler",
        lambda: calls.append("scheduler"),
        raising=False,
    )
    _startup()
    assert calls == []
