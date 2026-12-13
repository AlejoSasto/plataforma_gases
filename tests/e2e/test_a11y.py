"""Accesibilidad con axe-core (Plan UX v3 08). Solo E2E con app en vivo."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from tests.e2e._helpers import BASE, app_is_live, login_admin

pytestmark = [pytest.mark.e2e, pytest.mark.plan27]

AXE_PATH = Path(__file__).resolve().parents[2] / "tests" / "vendor" / "axe.min.js"
RUTAS = ("/", "/avisos", "/zonas", "/preguntar", "/informes")
ANCHOS = (1440, 390)

RUN_AXE = """async (tags) => {
  return await window.axe.run(document, { runOnly: { type: "tag", values: tags } });
}"""


@pytest.fixture(scope="module")
def axe_page():
    if not app_is_live():
        pytest.skip(f"App no disponible en {BASE}")
    if not AXE_PATH.is_file():
        pytest.skip("tests/vendor/axe.min.js no instalado")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        login_admin(page)
        page.add_script_tag(path=str(AXE_PATH))
        yield page
        browser.close()


@pytest.mark.parametrize("ancho", ANCHOS)
@pytest.mark.parametrize("ruta", RUTAS)
def test_axe_sin_violaciones_graves(axe_page, ancho: int, ruta: str) -> None:
    page = axe_page
    page.set_viewport_size({"width": ancho, "height": 900})
    page.goto(f"{BASE}{ruta}", wait_until="networkidle")
    result = page.evaluate(RUN_AXE, ["wcag2a", "wcag2aa", "best-practice"])
    bad = [v for v in result.get("violations", []) if v.get("impact") in ("serious", "critical")]
    assert not bad, f"{ruta} @ {ancho}px: {[v['id'] for v in bad]}"
