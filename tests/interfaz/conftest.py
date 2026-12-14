"""Pruebas de interfaz: un navegador Chromium real (Playwright) contra la app servida con waitress.

Cada prueba arranca la app con una base de datos vacía y la hora fija (martes 15/12/2026, 10:00), y la sirve en un
puerto libre (fixture `servidor`). Los elementos se buscan como los encuentra una persona: por su texto, su
etiqueta o su papel (botón, enlace, encabezado), no por clases CSS.

Además, cada prueba vigila la consola del navegador: un error de JavaScript o algo bloqueado por la política de
seguridad (CSP) hace fallar la prueba aunque el recorrido haya ido bien.
"""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.ayudas import MANANA

TIEMPO_MAXIMO_MS = 5_000
# Los usuarios del club usan el navegador en español y en hora de Madrid (sin esto Chromium muestra 12/16/2026).
COMO_UN_USUARIO_DEL_CLUB = {"locale": "es-ES", "timezone_id": "Europe/Madrid"}
RE_CODIGO = re.compile(r"PR-[A-Z0-9]{6}")
RE_CLAVE = re.compile(r"[A-Z0-9]{4}-[A-Z0-9]{4}")


def _es_error_real(mensaje) -> bool:
    """Chromium anota en la consola cada respuesta 4xx («Failed to load resource»): la app las usa a propósito
    (422 en un dato incorrecto, 401 con una clave errónea), así que no cuentan. Sí cuentan los errores de JavaScript
    y lo que bloquee la CSP."""
    return mensaje.type == "error" and not mensaje.text.startswith("Failed to load resource")


def vigilar_consola(pagina: Page) -> list[str]:
    errores: list[str] = []
    pagina.on("console", lambda m: errores.append(f"consola: {m.text}") if _es_error_real(m) else None)
    pagina.on("pageerror", lambda e: errores.append(f"JavaScript: {e}"))
    pagina.set_default_timeout(TIEMPO_MAXIMO_MS)
    return errores


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    # El control de fecha nativo de Chromium sigue el idioma del programa, no el de la página.
    args = [*browser_type_launch_args.get("args", []), "--lang=es-ES"]
    return {**browser_type_launch_args, "args": args}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, **COMO_UN_USUARIO_DEL_CLUB}


@pytest.fixture
def errores_consola(page):
    return vigilar_consola(page)


@pytest.fixture(autouse=True)
def sin_errores_en_la_consola(errores_consola):
    yield
    assert errores_consola == [], "\n".join(errores_consola)


@pytest.fixture
def otra_pagina(browser):
    """Otro navegador (otro contexto: sin las cookies del primero), también vigilado."""
    contexto = browser.new_context(**COMO_UN_USUARIO_DEL_CLUB)
    pagina = contexto.new_page()
    errores = vigilar_consola(pagina)
    yield pagina
    contexto.close()
    assert errores == [], "\n".join(errores)


# --------------------------------------------------------------------------- acciones de usuario


def rellenar_datos(pagina: Page, nombre="Ana Pérez", email="ana@example.com", telefono="600 111 222", clave=None):
    pagina.get_by_label("Nombre y apellidos").fill(nombre)
    pagina.get_by_label("Email", exact=True).fill(email)
    pagina.get_by_label("Teléfono").fill(telefono)
    if clave:
        pagina.get_by_label("Clave de jugador").fill(clave)


def reservar(pagina: Page, servidor: str, pista="Pista 1 · Cristal", hora="10:00", duracion="60 min",
             partido=False, **datos) -> tuple[str, str | None]:
    """Reserva mañana desde la cuadrícula, como lo haría un usuario. Devuelve (código, clave mostrada o None)."""
    pagina.goto(f"{servidor}/?fecha={MANANA}")
    pagina.get_by_role("link", name=f"Reservar {pista} a las {hora}").click()
    pagina.get_by_text(duracion, exact=True).click()
    rellenar_datos(pagina, **datos)
    if partido:
        pagina.get_by_text("Partido abierto:").click()
    pagina.get_by_role("button", name="Confirmar reserva").click()
    expect(pagina.get_by_role("heading", name="¡Reserva confirmada!")).to_be_visible()
    codigo = RE_CODIGO.search(pagina.locator("main").inner_text()).group(0)
    caja = pagina.locator(".clave-nueva")
    clave = RE_CLAVE.search(caja.inner_text()).group(0) if caja.count() else None
    return codigo, clave


def entrar_como_admin(pagina: Page, servidor: str, password="admin-pruebas"):
    pagina.goto(servidor + "/")
    pagina.get_by_role("link", name="Administración").click()
    pagina.get_by_label("Contraseña").fill(password)
    pagina.get_by_role("button", name="Entrar").click()


def aviso(pagina: Page):
    """Los mensajes de la app (avisos de éxito o de error) que se muestran tras una acción."""
    return pagina.locator(".aviso")
