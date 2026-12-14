"""Uso en móvil, con teclado y sin JavaScript (RNF de usabilidad), y capturas de las pantallas principales.

Las capturas se guardan en `test-results/capturas/` para revisarlas a ojo; no se comparan píxel a píxel (sería
frágil ante cambios de tipografía del sistema).
"""
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.ayudas import MANANA
from tests.interfaz.conftest import COMO_UN_USUARIO_DEL_CLUB, reservar, vigilar_consola

CAPTURAS = Path("test-results/capturas")
MOVIL = {**COMO_UN_USUARIO_DEL_CLUB, "viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}


@pytest.fixture
def movil(browser):
    contexto = browser.new_context(**MOVIL)
    pagina = contexto.new_page()
    errores = vigilar_consola(pagina)
    yield pagina
    contexto.close()
    assert errores == [], "\n".join(errores)


@pytest.mark.parametrize("ruta", ["/", f"/reservar?pista=1&fecha={MANANA}&inicio=600", "/partidos", "/mis-reservas"])
def test_en_movil_la_pagina_no_se_sale_de_la_pantalla(movil, servidor, ruta):
    """La página no tiene desplazamiento horizontal; la cuadrícula se desplaza dentro de su propio marco."""
    movil.goto(servidor + ruta)
    ancho_pagina = movil.evaluate("document.documentElement.scrollWidth")
    assert ancho_pagina <= 390


def test_en_movil_se_puede_reservar(movil, servidor):
    codigo, clave = reservar(movil, servidor)
    expect(movil.get_by_text(clave)).to_be_visible()
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    movil.screenshot(path=CAPTURAS / "movil_confirmacion.png", full_page=True)


def test_reservar_solo_con_el_teclado(page, servidor):
    """Todos los pasos se pueden hacer con Tab, espacio y Enter."""
    page.goto(f"{servidor}/reservar?pista=1&fecha={MANANA}&inicio=600")
    page.get_by_role("radio", name="60 min").focus()
    page.keyboard.press("Space")
    for texto in ("Ana Pérez", "ana@example.com", "600111222"):
        page.keyboard.press("Tab")
        page.keyboard.type(texto)
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", name="¡Reserva confirmada!")).to_be_visible()


@pytest.mark.parametrize("ruta", [
    pytest.param("/", marks=pytest.mark.xfail(strict=True, reason="FALLO-2 (docs/04): el selector de fecha de la "
                                                                   "portada no tiene etiqueta ni aria-label")),
    f"/reservar?pista=1&fecha={MANANA}&inicio=600", "/mis-reservas", "/cancelar", "/partidos", "/admin/login",
])
def test_los_campos_tienen_etiqueta(page, servidor, ruta):
    """Cada campo visible tiene un nombre accesible (lo que lee un lector de pantalla)."""
    page.goto(servidor + ruta)
    sin_etiqueta = page.evaluate("""() => [...document.querySelectorAll('input:not([type=hidden]), select')]
        .filter(c => !(c.labels && c.labels.length) && !c.getAttribute('aria-label'))
        .map(c => c.name)""")
    assert sin_etiqueta == []


def test_los_campos_del_panel_tienen_etiqueta(page, servidor):
    from tests.interfaz.conftest import entrar_como_admin

    entrar_como_admin(page, servidor)
    for ruta in ["/admin/", "/admin/jugadores"]:
        page.goto(servidor + ruta)
        sin_etiqueta = page.evaluate("""() => [...document.querySelectorAll('input:not([type=hidden]), select')]
            .filter(c => !(c.labels && c.labels.length) && !c.getAttribute('aria-label'))
            .map(c => c.name)""")
        assert sin_etiqueta == [], f"{ruta}: {sin_etiqueta}"


def test_la_pagina_declara_el_idioma_y_tiene_un_solo_h1(page, servidor):
    page.goto(servidor)
    expect(page.locator("html")).to_have_attribute("lang", "es")
    expect(page.locator("h1")).to_have_count(1)


def test_sin_javascript_se_puede_reservar(browser, servidor):
    """La app no depende de JavaScript para lo esencial (solo para confirmar y autoenviar)."""
    contexto = browser.new_context(java_script_enabled=False, **COMO_UN_USUARIO_DEL_CLUB)
    pagina = contexto.new_page()
    try:
        codigo, _ = reservar(pagina, servidor)
        assert codigo.startswith("PR-")
    finally:
        contexto.close()


def test_capturas_de_las_pantallas_principales(page, servidor):
    """No comprueba nada por sí misma salvo que las páginas cargan: deja capturas para revisarlas."""
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": 1280, "height": 800})
    reservar(page, servidor, partido=True)
    page.screenshot(path=CAPTURAS / "confirmacion.png", full_page=True)
    for nombre, ruta in [("portada", f"/?fecha={MANANA}"), ("partidos", "/partidos")]:
        page.goto(servidor + ruta)
        page.screenshot(path=CAPTURAS / f"{nombre}.png", full_page=True)
    assert len(list(CAPTURAS.glob("*.png"))) >= 3
