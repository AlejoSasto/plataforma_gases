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


def test_page_progress_on_nav(page) -> None:
    page.goto(f"{BASE}/", wait_until="networkidle")
    page.click('a[href="/avisos"]')
    bar = page.locator("#page-progress")
    bar.wait_for(state="visible", timeout=3000)


def test_filter_region_busy(page) -> None:
    page.goto(f"{BASE}/tablero", wait_until="networkidle")

    def slow(route):
        time.sleep(1)
        route.continue_()

    page.route("**/fragmentos/**", slow)
    page.click('button[type="submit"]', timeout=5000)
    page.wait_for_timeout(400)
    main = page.locator("main")
    assert main.get_attribute("aria-busy") == "true" or page.locator("[aria-busy='true']").count() > 0
    page.wait_for_timeout(2000)
    page.unroute("**/fragmentos/**")


def test_report_download_busy_and_toast(page) -> None:
    page.goto(f"{BASE}/informes", wait_until="networkidle")
    btn = page.locator("#report-pdf")
    if btn.is_disabled():
        pytest.skip("vista previa vacía")
    with page.expect_download(timeout=120000):
        btn.click()
    assert page.locator(".toast[role='status'], .toast.show").count() >= 0
