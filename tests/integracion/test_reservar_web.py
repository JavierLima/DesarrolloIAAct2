"""Disponibilidad y reservas por HTTP (F1, F7): RF1–RF4, RF13, RF17 y las reglas de negocio de punta a punta.

Hora fija: martes 15/12/2026 a las 10:00. Mañana es miércoles 16/12/2026.
"""
import re

import pytest

from tests.ayudas import H10, H11, MANANA
from tests.integracion.conftest import avisos, texto

# --------------------------------------------------------------------------- disponibilidad (RF1, RF2)


def test_la_portada_muestra_la_cuadricula_de_hoy(nav):
    pagina = texto(nav.get("/"))
    assert "Reserva tu pista" in pagina
    assert "Martes 15 de diciembre de 2026" in pagina
    for pista in ("Pista 1 · Cristal", "Pista 2 · Cristal", "Pista 3 · Muro"):
        assert pista in pagina


def test_un_dia_vacio_tiene_todas_las_franjas_libres(nav):
    """3 pistas × 25 inicios en los que caben 60 min (de 9:00 a 21:00) = 75 franjas libres."""
    assert "75 franjas libres" in texto(nav.get(f"/?fecha={MANANA}"))


def test_hoy_no_se_ofrecen_las_franjas_que_ya_han_empezado(nav):
    """Son las 10:00: quedan de 10:30 a 21:00, 22 inicios × 3 pistas."""
    assert "66 franjas libres" in texto(nav.get("/"))


def test_una_reserva_ocupa_su_franja_en_la_cuadricula(nav):
    nav.reservar_ok()  # pista 1, 10:00–11:00
    pagina = texto(nav.get(f"/?fecha={MANANA}"))
    assert "10:00 – 11:00" in pagina
    assert "Reservada" in pagina
    # Se pierden 10:00 y 10:30, y también 9:30: ahí ya no caben 60 min (RN1).
    assert "72 franjas libres" in pagina


@pytest.mark.parametrize(("pedida", "mostrada"), [
    ("2026-12-01", "2026-12-15"),        # pasado → hoy
    ("2027-01-30", "2026-12-29"),        # más allá de 14 días → el último día permitido
    ("no-es-una-fecha", "2026-12-15"),
    ("2026-12-20", "2026-12-20"),
])
def test_la_navegacion_se_queda_dentro_de_la_ventana_de_reserva(nav, pedida, mostrada):
    """RF2: se navega entre días solo dentro de la ventana de reserva (el selector muestra el día elegido)."""
    pagina = texto(nav.get(f"/?fecha={pedida}"))
    assert f'name="fecha" value="{mostrada}"' in pagina
    assert 'min="2026-12-15" max="2026-12-29"' in pagina


def test_hoy_no_hay_enlace_al_dia_anterior_y_el_ultimo_dia_no_tiene_siguiente(nav):
    assert "fecha=2026-12-14" not in texto(nav.get("/"))
    assert "fecha=2026-12-16" in texto(nav.get("/"))
    ultimo = texto(nav.get("/?fecha=2026-12-29"))
    assert "fecha=2026-12-30" not in ultimo
    assert "fecha=2026-12-28" in ultimo


# --------------------------------------------------------------------------- formulario de reserva


def test_el_formulario_de_reserva_se_abre_desde_una_franja_libre(nav):
    respuesta = nav.get(f"/reservar?pista=1&fecha={MANANA}&inicio={H10}")
    assert respuesta.status_code == 200
    assert 'name="duracion"' in texto(respuesta)


@pytest.mark.parametrize("consulta", ["", "pista=9&fecha=2026-12-16&inicio=600", "pista=1&fecha=2026-12-16&inicio=605",
                                      "pista=1&fecha=ayer&inicio=600", "pista=uno&fecha=2026-12-16&inicio=600"])
def test_una_franja_no_valida_da_error_400(nav, consulta):
    assert nav.get(f"/reservar?{consulta}").status_code == 400


@pytest.mark.parametrize(("consulta", "destino"), [
    (f"pista=1&fecha={MANANA}&inicio={H10}", f"/?fecha={MANANA}"),     # ocupada (se reserva antes)
    ("pista=1&fecha=2026-12-15&inicio=570", "/"),                       # ya ha empezado (RN2)
    ("pista=1&fecha=2026-12-30&inicio=600", "/"),                       # a más de 14 días (RN3)
])
def test_el_formulario_de_una_franja_no_disponible_vuelve_a_la_cuadricula(nav, otro, consulta, destino):
    otro.reservar_ok(email="otra@example.com")
    respuesta = nav.get(f"/reservar?{consulta}")
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"] == destino
    assert any(c == "error" for c, _ in avisos(nav.get(destino)))


def test_en_una_franja_donde_solo_caben_60_minutos_no_se_ofrecen_90(nav, otro):
    """RN7 y RN1 en el formulario: a las 21:00 solo cabe 60 min; antes de una reserva, tampoco caben 90."""
    pagina = texto(nav.get(f"/reservar?pista=1&fecha={MANANA}&inicio={21 * 60}"))
    assert re.search(r'value="90"[^>]*disabled', pagina)
    otro.reservar_ok(email="otra@example.com", inicio=H11)
    pagina = texto(nav.get(f"/reservar?pista=1&fecha={MANANA}&inicio={H10}"))
    assert re.search(r'value="90"[^>]*disabled', pagina)
    assert not re.search(r'value="60"[^>]*disabled', pagina)


# --------------------------------------------------------------------------- crear una reserva (RF3, RF4)


def test_reservar_redirige_a_la_confirmacion_con_el_codigo(nav):
    respuesta = nav.reservar()
    assert respuesta.status_code == 302
    assert re.fullmatch(r"/reserva/PR-[A-Z0-9]{6}", respuesta.headers["Location"])
    confirmacion = texto(nav.get(respuesta.headers["Location"]))
    assert "Ana Pérez" in confirmacion
    assert respuesta.headers["Location"].rsplit("/", 1)[-1] in confirmacion


def test_la_primera_reserva_muestra_la_clave_de_jugador_una_sola_vez(nav):
    """RF17: la clave se muestra una sola vez."""
    codigo, clave = nav.reservar_ok()
    assert re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", clave)
    assert clave not in texto(nav.get(f"/reserva/{codigo}"))


def test_la_confirmacion_de_otro_navegador_no_muestra_la_clave(nav, otro):
    codigo = nav.reservar().headers["Location"].rsplit("/", 1)[-1]
    pagina = texto(otro.get(f"/reserva/{codigo}"))
    assert "clave-nueva" not in pagina


def test_una_reserva_inexistente_da_404(nav):
    assert nav.get("/reserva/PR-ZZZZZZ").status_code == 404


def test_datos_no_validos_devuelven_422_y_conservan_lo_escrito(nav):
    respuesta = nav.reservar(email="no-es-un-email", nombre="Nombre Escrito")
    assert respuesta.status_code == 422
    assert any("email" in m for _, m in avisos(respuesta))
    assert 'value="Nombre Escrito"' in texto(respuesta)


@pytest.mark.parametrize(("cambios", "palabra"), [
    ({"fecha": "2026-12-30"}, "antelación"),                           # RN3
    ({"fecha": "2026-12-15", "inicio": 9 * 60 + 30}, "pasada"),         # RN2
    ({"inicio": 21 * 60, "duracion": 90}, "cierre"),                   # RN7
    ({"telefono": "12"}, "teléfono"),                                  # RN6
    ({"duracion": 120}, "duración"),                                   # RF3
])
def test_las_reglas_de_negocio_se_aplican_por_http(nav, cambios, palabra):
    respuesta = nav.reservar(**cambios)
    assert respuesta.status_code == 422
    assert any(palabra in m for c, m in avisos(respuesta) if c == "error")


def test_una_franja_ocupada_no_se_puede_reservar(nav, otro):
    """RN1."""
    nav.reservar_ok()
    respuesta = otro.reservar(email="otra@example.com", inicio=H10 + 30)
    assert respuesta.status_code == 422


def test_dos_pistas_a_la_vez_no(nav):
    """RN8."""
    nav.reservar_ok(pista=1)
    respuesta = nav.reservar(pista=2)
    assert respuesta.status_code == 422
    assert any("a la vez" in m for _, m in avisos(respuesta))


def test_tercera_reserva_del_dia_no(nav):
    """RN4."""
    nav.reservar_ok(inicio=H10)
    nav.reservar_ok(inicio=H11 + 60)
    respuesta = nav.reservar(inicio=H11 + 180)
    assert respuesta.status_code == 422
    assert any("máximo" in m for _, m in avisos(respuesta))


# --------------------------------------------------------------------------- clave de jugador (RF17, RN12)


def test_el_mismo_navegador_no_necesita_la_clave_para_volver_a_reservar(nav):
    """RF17: el navegador recuerda la clave tras usarla."""
    nav.reservar_ok()
    codigo, clave = nav.reservar_ok(inicio=H11 + 60)
    assert clave is None


def test_otro_navegador_necesita_la_clave_del_email(nav, otro):
    """RN12: con un email que ya es de un jugador hace falta su clave."""
    nav.reservar_ok()
    respuesta = otro.reservar(inicio=H11 + 60)
    assert respuesta.status_code == 422
    assert any("clave" in m for _, m in avisos(respuesta))


def test_otro_navegador_reserva_con_la_clave_correcta(nav, otro):
    _, clave = nav.reservar_ok()
    codigo, nueva = otro.reservar_ok(inicio=H11 + 60, clave=clave)
    assert codigo.startswith("PR-")
    assert nueva is None


def test_con_una_clave_incorrecta_no_se_reserva(nav, otro):
    nav.reservar_ok()
    assert otro.reservar(inicio=H11 + 60, clave="AAAA-BBBB").status_code == 422


# --------------------------------------------------------------------------- partido abierto (RF13)


def test_una_reserva_marcada_como_partido_aparece_buscando_jugadores(nav):
    nav.reservar_ok(abierta=1)
    assert "Busca 3 jugadores" in texto(nav.get(f"/?fecha={MANANA}"))


def test_la_confirmacion_de_un_partido_muestra_las_plazas(nav):
    codigo, _ = nav.reservar_ok(abierta=1)
    assert "3 plazas libres" in texto(nav.get(f"/reserva/{codigo}"))
