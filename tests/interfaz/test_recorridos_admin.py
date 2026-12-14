"""Recorridos del administrador en el navegador (objetivo O4): login, panel, búsqueda, CSV y jugadores.

RF7, RF9–RF11 y RF16, vistos como los vería el encargado del club.
"""
import csv
import io
import re

from playwright.sync_api import expect

from tests.ayudas import MANANA
from tests.interfaz.conftest import RE_CLAVE, aviso, entrar_como_admin, reservar


def test_login_incorrecto_y_luego_correcto(page, servidor):
    entrar_como_admin(page, servidor, password="mala")
    expect(aviso(page)).to_contain_text("Contraseña incorrecta")
    expect(page.get_by_label("Contraseña")).to_be_empty()
    page.get_by_label("Contraseña").fill("admin-pruebas")
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("heading", name="Panel de administración")).to_be_visible()
    expect(page.get_by_role("link", name="Administración")).to_have_count(0)   # el menú cambia
    expect(page.get_by_role("link", name="Jugadores")).to_be_visible()


def test_una_ruta_del_panel_lleva_al_login_y_vuelve(page, servidor):
    page.goto(f"{servidor}/admin/jugadores")
    expect(page.get_by_role("heading", name="Acceso de administración")).to_be_visible()
    page.get_by_label("Contraseña").fill("admin-pruebas")
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("heading", name="Jugadores y niveles")).to_be_visible()


def test_salir_cierra_la_sesion(page, servidor):
    entrar_como_admin(page, servidor)
    page.get_by_role("button", name="Salir").click()
    expect(page.get_by_role("link", name="Administración")).to_be_visible()
    page.goto(f"{servidor}/admin/")
    expect(page.get_by_role("heading", name="Acceso de administración")).to_be_visible()


def test_el_panel_cambia_de_dia_con_el_calendario_y_las_flechas(page, servidor):
    reservar(page, servidor)
    entrar_como_admin(page, servidor)
    expect(page.get_by_text("No hay reservas")).to_be_visible()              # hoy no hay ninguna
    page.get_by_label("Fecha", exact=True).fill(MANANA.isoformat())          # se envía solo (app.js)
    expect(page.get_by_role("cell", name="Ana Pérez")).to_be_visible()
    page.get_by_role("link", name="Día anterior").click()
    expect(page.get_by_role("cell", name="Ana Pérez")).to_have_count(0)
    page.get_by_role("link", name="Día siguiente").click()
    expect(page.get_by_role("cell", name="Ana Pérez")).to_be_visible()
    page.get_by_role("link", name="Hoy").click()
    expect(page.get_by_label("Fecha", exact=True)).to_have_value("2026-12-15")


def test_cancelar_desde_el_panel_pide_confirmacion(page, servidor):
    codigo, _ = reservar(page, servidor)
    entrar_como_admin(page, servidor)
    page.goto(f"{servidor}/admin/?fecha={MANANA}")
    page.once("dialog", lambda dialogo: dialogo.dismiss())
    page.get_by_role("button", name="Cancelar").click()
    expect(page.get_by_role("button", name="Cancelar")).to_be_visible()      # no ha cambiado nada
    mensajes = []
    page.once("dialog", lambda dialogo: (mensajes.append(dialogo.message), dialogo.accept()))
    page.get_by_role("button", name="Cancelar").click()
    expect(aviso(page)).to_contain_text(f"Reserva {codigo} cancelada")
    assert codigo in mensajes[0]                                              # el diálogo dice qué reserva es


def test_buscar_una_reserva_por_nombre_sin_acentos(page, servidor):
    codigo, _ = reservar(page, servidor)
    entrar_como_admin(page, servidor)
    page.get_by_label("Buscar reservas").fill("perez")
    page.get_by_role("button", name="Buscar").click()
    expect(page.get_by_role("heading", name=re.compile("Resultados para «perez»"))).to_be_visible()
    expect(page.get_by_text(codigo)).to_be_visible()
    page.get_by_role("link", name="Quitar búsqueda").click()
    expect(page.get_by_role("heading", name=re.compile("Resultados"))).to_have_count(0)


def test_exportar_el_csv_del_dia(page, servidor):
    codigo, _ = reservar(page, servidor)
    entrar_como_admin(page, servidor)
    page.goto(f"{servidor}/admin/?fecha={MANANA}")
    with page.expect_download() as descarga:
        page.get_by_role("link", name="Exportar CSV").click()
    archivo = descarga.value
    assert archivo.suggested_filename.endswith(".csv")
    with open(archivo.path(), encoding="utf-8-sig") as f:
        filas = list(csv.reader(io.StringIO(f.read()), delimiter=";"))
    assert any(codigo in fila for fila in filas)


def test_la_grafica_semanal_lleva_al_dia_pulsado(page, servidor):
    entrar_como_admin(page, servidor)
    page.get_by_role("link", name=re.compile(r"^Viernes 18 de diciembre.*ocupación", re.IGNORECASE)).click()
    expect(page.get_by_label("Fecha", exact=True)).to_have_value("2026-12-18")


def test_dar_puntos_a_un_jugador_nuevo_y_subirle_de_nivel(page, servidor):
    entrar_como_admin(page, servidor)
    page.get_by_role("link", name="Jugadores").click()
    page.get_by_label("Email", exact=True).fill("nuevo@example.com")
    page.get_by_label("Nombre", exact=True).fill("Jugador Nuevo")
    page.get_by_label("Puntos", exact=True).fill("150")
    page.get_by_role("button", name="Guardar").click()
    expect(aviso(page).filter(has_text="tiene ahora 150 puntos")).to_be_visible()
    clave = aviso(page).filter(has_text="Clave de jugador de Jugador Nuevo")
    expect(clave).to_contain_text(RE_CLAVE)
    page.get_by_role("button", name=re.compile("Subir a")).click()
    expect(aviso(page).filter(has_text="Intermedio")).to_be_visible()


def test_un_ajuste_fuera_de_rango_lo_frena_el_navegador(page, servidor):
    """El campo tiene min y max: el navegador no deja enviarlo (validación en el cliente además del servidor)."""
    entrar_como_admin(page, servidor)
    page.goto(f"{servidor}/admin/jugadores")
    page.get_by_label("Email", exact=True).fill("nuevo@example.com")
    page.get_by_label("Puntos", exact=True).fill("5000")
    page.get_by_role("button", name="Guardar").click()
    expect(page.get_by_role("heading", name="Jugadores y niveles")).to_be_visible()
    expect(aviso(page)).to_have_count(0)                     # no se envió nada
    assert page.get_by_label("Puntos", exact=True).evaluate("campo => campo.validity.rangeOverflow")
