"""Recorridos de un jugador en el navegador (objetivo O4): reservar, consultar, cancelar y partidos abiertos.

RF1–RF6, RF13–RF15 y RF17, vistos como los vería una persona.
"""
import re

from playwright.sync_api import expect

from tests.ayudas import MANANA
from tests.interfaz.conftest import RE_CLAVE, aviso, rellenar_datos, reservar

# --------------------------------------------------------------------------- disponibilidad y navegación (RF1, RF2)


def test_la_portada_muestra_hoy_y_las_tres_pistas(page, servidor):
    page.goto(servidor)
    expect(page.get_by_role("heading", name="Reserva tu pista")).to_be_visible()
    expect(page.get_by_role("heading", name=re.compile("Martes 15 de diciembre de 2026"))).to_be_visible()
    for pista in ("Pista 1 · Cristal", "Pista 2 · Cristal", "Pista 3 · Muro"):
        expect(page.get_by_role("columnheader", name=pista)).to_be_visible()
    # Son las 10:00: las 10:00 ya no se ofrecen y las 10:30 sí
    expect(page.get_by_role("link", name="Reservar Pista 1 · Cristal a las 10:00")).to_have_count(0)
    expect(page.get_by_role("link", name="Reservar Pista 1 · Cristal a las 10:30")).to_be_visible()


def test_navegar_al_dia_siguiente_y_volver(page, servidor):
    page.goto(servidor)
    expect(page.get_by_role("link", name="Día anterior")).to_have_count(0)     # hoy no hay día anterior
    page.get_by_role("link", name="Día siguiente").click()
    expect(page.get_by_role("heading", name=re.compile("Miércoles 16 de diciembre"))).to_be_visible()
    page.get_by_role("link", name="Día anterior").click()
    expect(page.get_by_role("heading", name=re.compile("Martes 15 de diciembre"))).to_be_visible()


def test_elegir_una_fecha_en_el_calendario_cambia_de_dia(page, servidor):
    """El selector de fecha envía el formulario solo al cambiar (static/app.js)."""
    page.goto(servidor)
    page.locator('input[name="fecha"]').fill("2026-12-20")
    expect(page).to_have_url(re.compile(r"fecha=2026-12-20"))
    expect(page.get_by_role("heading", name=re.compile("Domingo 20 de diciembre"))).to_be_visible()


# --------------------------------------------------------------------------- reservar (RF3, RF4, RF17)


def test_reservar_90_minutos_desde_la_cuadricula(page, servidor):
    codigo, clave = reservar(page, servidor, duracion="90 min")
    expect(page.get_by_text(codigo)).to_be_visible()
    assert RE_CLAVE.fullmatch(clave)                       # primera reserva de este email
    page.get_by_role("link", name="Hacer otra reserva").click()
    celda = page.locator("td.celda--ocupada").filter(has_text="10:00 – 11:30")
    expect(celda).to_have_attribute("rowspan", "3")        # ocupa 3 medias horas


def test_a_las_21_solo_se_puede_elegir_60_minutos(page, servidor):
    page.goto(f"{servidor}/?fecha={MANANA}")
    page.get_by_role("link", name="Reservar Pista 1 · Cristal a las 21:00").click()
    expect(page.get_by_role("radio", name=re.compile("60 min"))).to_be_enabled()
    expect(page.get_by_role("radio", name=re.compile("90 min"))).to_be_disabled()
    expect(page.get_by_text("no disponible")).to_be_visible()


def test_los_errores_se_muestran_y_lo_escrito_se_conserva(page, servidor):
    page.goto(f"{servidor}/?fecha={MANANA}")
    page.get_by_role("link", name="Reservar Pista 2 · Cristal a las 12:00").click()
    rellenar_datos(page, nombre="Luis Gil", email="luis@", telefono="12")
    page.get_by_role("button", name="Confirmar reserva").click()
    expect(aviso(page)).to_contain_text("email")
    expect(aviso(page)).to_contain_text("teléfono")
    expect(page.get_by_label("Nombre y apellidos")).to_have_value("Luis Gil")


def test_la_clave_solo_se_muestra_una_vez(page, servidor):
    codigo, clave = reservar(page, servidor)
    page.reload()
    expect(page.get_by_text(clave)).to_have_count(0)
    expect(page.get_by_role("heading", name="Reserva activa")).to_be_visible()


def test_dos_pistas_a_la_vez_muestra_el_error(page, servidor):
    """RN8, visto por el usuario."""
    reservar(page, servidor)
    page.goto(f"{servidor}/?fecha={MANANA}")
    page.get_by_role("link", name="Reservar Pista 2 · Cristal a las 10:30").click()
    rellenar_datos(page)
    page.get_by_role("button", name="Confirmar reserva").click()
    expect(aviso(page)).to_contain_text("No se pueden reservar dos pistas a la vez")


# --------------------------------------------------------------------------- mis reservas y cancelar (RF5, RF6, RN12)


def test_mis_reservas_en_el_mismo_navegador(page, servidor):
    codigo, _ = reservar(page, servidor)
    page.get_by_role("link", name="Mis reservas").click()
    page.get_by_label("Email", exact=True).fill("ana@example.com")
    page.get_by_role("button", name="Ver").click()
    expect(page.get_by_role("link", name=codigo)).to_be_visible()
    expect(page.get_by_text("Iniciación").first).to_be_visible()     # RF14: el nivel del jugador


def test_mis_reservas_desde_otro_navegador_pide_la_clave(page, otra_pagina, servidor):
    codigo, clave = reservar(page, servidor)
    otra_pagina.goto(servidor + "/mis-reservas")
    otra_pagina.get_by_label("Email", exact=True).fill("ana@example.com")
    otra_pagina.get_by_role("button", name="Ver").click()
    expect(aviso(otra_pagina)).to_contain_text("no son correctos")
    otra_pagina.get_by_label("Clave de jugador").fill(clave.lower())          # se admite en minúsculas
    otra_pagina.get_by_role("button", name="Ver").click()
    expect(otra_pagina.get_by_role("link", name=codigo)).to_be_visible()


def test_cancelar_desde_mis_reservas_pide_confirmacion(page, servidor):
    codigo, _ = reservar(page, servidor)
    page.goto(servidor + "/mis-reservas")
    page.get_by_label("Email", exact=True).fill("ana@example.com")
    page.get_by_role("button", name="Ver").click()

    page.once("dialog", lambda dialogo: dialogo.dismiss())         # el usuario dice «No»
    page.get_by_role("button", name="Cancelar", exact=True).click()
    expect(page.get_by_role("link", name=codigo)).to_be_visible()

    page.once("dialog", lambda dialogo: dialogo.accept())          # ahora dice «Sí»
    page.get_by_role("button", name="Cancelar", exact=True).click()
    expect(aviso(page)).to_contain_text(f"Reserva {codigo} cancelada")
    expect(page.get_by_role("link", name="Reservar Pista 1 · Cristal a las 10:00")).to_be_visible()


def test_cancelar_desde_la_confirmacion_con_el_formulario(page, servidor):
    codigo, _ = reservar(page, servidor)
    page.get_by_role("link", name="Cancelar esta reserva").click()
    expect(page.get_by_label("Código de reserva")).to_have_value(codigo)
    page.get_by_label("Email", exact=True).fill("ana@example.com")
    page.get_by_role("button", name="Cancelar reserva").click()
    expect(aviso(page)).to_contain_text("cancelada")


def test_olvidar_en_este_navegador(page, servidor):
    reservar(page, servidor)
    page.goto(servidor + "/mis-reservas")
    page.get_by_label("Email", exact=True).fill("ana@example.com")
    page.get_by_role("button", name="Ver").click()
    page.get_by_role("button", name="Olvidar en este navegador").click()
    expect(aviso(page)).to_contain_text("ya no recuerda")
    page.get_by_label("Email", exact=True).fill("ana@example.com")
    page.get_by_role("button", name="Ver").click()
    expect(aviso(page)).to_contain_text("no son correctos")


# --------------------------------------------------------------------------- partidos abiertos (RF13, RF15)


def test_apuntarse_a_un_partido_desde_la_cuadricula(page, otra_pagina, servidor):
    reservar(page, servidor, partido=True)
    otra_pagina.goto(f"{servidor}/?fecha={MANANA}")
    otra_pagina.get_by_role("link", name=re.compile("Partido abierto en Pista 1 · Cristal: 3 plazas libres")).click()
    expect(otra_pagina.get_by_role("heading", name="Jugadores (1/4)")).to_be_visible()
    rellenar_datos(otra_pagina, nombre="Luis Gil", email="luis@example.com")
    otra_pagina.get_by_role("button", name="Apuntarme al partido").click()
    expect(aviso(otra_pagina).filter(has_text="Tu clave de jugador es")).to_be_visible()
    expect(otra_pagina.get_by_role("heading", name="Jugadores (2/4)")).to_be_visible()
    expect(otra_pagina.get_by_text("Luis Gil")).to_be_visible()


def test_lista_de_partidos_y_filtro_por_nivel(page, servidor):
    reservar(page, servidor, partido=True)
    page.get_by_role("link", name="Partidos abiertos").click()
    expect(page.get_by_role("link", name="Apuntarme")).to_have_count(1)
    page.get_by_role("link", name="2 · Intermedio").click()
    expect(page.get_by_role("link", name="Apuntarme")).to_have_count(0)
    page.get_by_role("link", name="1 · Iniciación").click()
    expect(page.get_by_role("link", name="Apuntarme")).to_have_count(1)


def test_salir_de_un_partido_desde_mis_reservas(page, otra_pagina, servidor):
    codigo, _ = reservar(page, servidor, partido=True)
    otra_pagina.goto(f"{servidor}/partidos/{codigo}")
    rellenar_datos(otra_pagina, nombre="Luis Gil", email="luis@example.com")
    otra_pagina.get_by_role("button", name="Apuntarme al partido").click()
    otra_pagina.get_by_role("link", name="Mis reservas").click()
    otra_pagina.get_by_label("Email", exact=True).fill("luis@example.com")
    otra_pagina.get_by_role("button", name="Ver").click()
    otra_pagina.once("dialog", lambda dialogo: dialogo.accept())
    otra_pagina.get_by_role("button", name="Salir del partido").click()
    expect(aviso(otra_pagina)).to_contain_text("Has salido del partido")
