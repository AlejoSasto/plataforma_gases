"""Plan UX v3 08: sin desborde horizontal en anchos clave."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("playwright")

from tests.e2e._helpers import BASE, app_is_live, login_admin

pytestmark = [pytest.mark.e2e, pytest.mark.plan27]

ANCHOS = (390, 768, 1440)
RUTAS = ("/", "/avisos", "/zonas", "/informes", "/preguntar", "/resumen", "/tablero")

OVERFLOW_JS = """() => {
  const out = [];
  const W = document.documentElement;
  if (W.scrollWidth > W.clientWidth + 1) {
    out.push({ tipo: "pagina", sw: W.scrollWidth, cw: W.clientWidth });
  }
  document.querySelectorAll(".card, .modal-body, .kpi, .toast, .ask-msg__body").forEach((c) => {
    if (!c.offsetParent) return;
    const p = c.getBoundingClientRect();
    c.querySelectorAll("*").forEach((e) => {
      if (!e.offsetParent || e.closest(".table-responsive, .table-wrap")) return;
      const r = e.getBoundingClientRect();
      if (r.right > p.right + 2) {
        out.push({ tipo: "tarjeta", hijo: e.tagName, texto: (e.textContent || "").trim().slice(0, 40) });
      }
    });
  });
  return out.slice(0, 15);
}"""


@pytest.fixture(scope="module")
def browser_page(playwright):
    if not app_is_live():
        pytest.skip(f"App no disponible en {BASE}")
    browser = playwright.chromium.launch()
    page = browser.new_page()
    login_admin(page)
    yield page
    browser.close()


@pytest.mark.parametrize("ancho", ANCHOS)
@pytest.mark.parametrize("ruta", RUTAS)
def test_sin_desborde(browser_page, ancho: int, ruta: str) -> None:
    page = browser_page
    page.set_viewport_size({"width": ancho, "height": 900})
    page.goto(f"{BASE}{ruta}", wait_until="networkidle")
    issues = page.evaluate(OVERFLOW_JS)
    assert issues == [], f"{ruta} @ {ancho}px: {issues}"
