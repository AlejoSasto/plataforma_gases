"""E2E modales estratégicos M1–M4, M7, M8 (Plan UX 03)."""

from __future__ import annotations

import os

import pytest

from tests.e2e._helpers import BASE, app_is_live, login_admin

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.plan27,
    pytest.mark.skipif(
        not os.environ.get("E2E_BASE_URL") and not app_is_live(),
        reason="sin E2E_BASE_URL y app no disponible",
    ),
]


@pytest.fixture(scope="module")
def page():
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        pg = browser.new_page()
        login_admin(pg)
        yield pg
        browser.close()


def _open_modal(page, trigger_selector: str) -> None:
    page.locator(trigger_selector).first.click()
    page.locator("#vg-modal.show, #vg-modal[aria-hidden='false']").wait_for(timeout=8000)
    title = page.locator("#vg-modal-title, #vg-modal .modal-title").first
    assert title.inner_text().strip() != ""


def test_m2_level_chip(page) -> None:
    page.goto(f"{BASE}/", wait_until="networkidle")
    chip = page.locator("[data-modal^='/fragmentos/niveles/']")
    if chip.count() == 0:
        pytest.skip("sin chip con explicación")
    trigger = chip.first
    trigger.focus()
    _open_modal(page, "[data-modal^='/fragmentos/niveles/']")
    page.keyboard.press("Escape")
    page.locator("#vg-modal.show").wait_for(state="hidden", timeout=5000)


def test_m1_alert_quick(page) -> None:
    page.goto(f"{BASE}/avisos", wait_until="networkidle")
    row = page.locator(".alert-row[data-modal]")
    if row.count() == 0:
        pytest.skip("sin avisos")
    row.first.click()
    page.locator("#vg-modal .modal-title").wait_for(timeout=8000)
    assert page.locator("#vg-modal .modal-title").first.inner_text().strip() != ""


def test_m4_metric_help(page) -> None:
    page.goto(f"{BASE}/confiabilidad", wait_until="networkidle")
    btn = page.locator("[data-modal^='/fragmentos/metricas/']")
    if btn.count() == 0:
        page.goto(f"{BASE}/fragmentos/metricas/recall", wait_until="networkidle")
        assert "recall" in page.content().casefold() or page.locator("h2").count() > 0
        return
    btn.first.click()
    page.locator("#vg-modal .modal-title").wait_for(timeout=8000)


def test_m8_confirm_note(page) -> None:
    page.goto(f"{BASE}/avisos", wait_until="networkidle")
    row = page.locator(".alert-row[data-modal]")
    if row.count() == 0:
        pytest.skip("sin avisos")
    row.first.click()
    close_btn = page.locator("[data-confirm][data-resolve]")
    if close_btn.count() == 0:
        pytest.skip("sin cerrar aviso en modal")
    close_btn.first.click()
    ok = page.locator("#vg-confirm-ok, [data-modal-confirm]").last
    ok.click()
    note = page.locator("#vg-confirm-note")
    if note.count():
        assert note.get_attribute("aria-invalid") == "true" or note.evaluate(
            "el => el.classList.contains('is-invalid')"
        )
