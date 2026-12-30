"""E2E estados de carga (Plan UX 03)."""

from __future__ import annotations

import os
import time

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


# Mientras la página cambia no se puede consultar desde la prueba: el navegador anota lo que mostró.
WATCH = """() => {
    sessionStorage.removeItem('visto');
    const mark = (what) => sessionStorage.setItem('visto', (sessionStorage.getItem('visto') || '') + what + ' ');
    const bar = document.getElementById('page-progress');
    const main = document.querySelector('main');
    new MutationObserver(() => {
        if (bar && !bar.hidden) mark('barra');
        if (main && main.getAttribute('aria-busy') === 'true') mark('ocupado');
    }).observe(document.documentElement, { attributes: true, subtree: true });
}"""


def _slow(route) -> None:
    """Respuesta lenta: el aviso de espera aparece a los 600 ms."""
    time.sleep(1.5)
    route.continue_()


def _seen(page) -> str:
    return page.evaluate("() => sessionStorage.getItem('visto') || ''")


def test_page_progress_on_nav(page) -> None:
    page.goto(f"{BASE}/", wait_until="networkidle")
    page.evaluate(WATCH)
    page.click('a[href="/avisos"]')
    page.wait_for_url("**/avisos*", timeout=10000)
    assert "barra" in _seen(page)


def test_filter_region_busy(page) -> None:
    page.goto(f"{BASE}/tablero", wait_until="networkidle")
    page.evaluate(WATCH)
    page.route("**/tablero?*", _slow)
    page.click('#filtros button[type="submit"]')
    page.wait_for_url("**/tablero?*", timeout=10000)
    page.unroute("**/tablero?*")
    seen = _seen(page)
    assert "barra" in seen and "ocupado" in seen
    # Al terminar de cargar ya no queda en espera.
    assert page.locator("main[aria-busy='true']").count() == 0
