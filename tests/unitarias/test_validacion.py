"""Validación de los datos de una reserva (F1): RF3 y RN6.

RF3: franja de 60 o 90 min, con nombre, email y teléfono.
RN6: el email y el teléfono deben tener un formato válido; el nombre es obligatorio.
"""
import pytest

from reservas import servicios as sv
from tests.ayudas import MANANA, formulario


def test_formulario_valido_se_convierte_en_datos_de_reserva():
    datos = sv.validar_datos(formulario())
    assert (datos.pista, datos.fecha, datos.inicio, datos.duracion) == (1, MANANA, 600, 60)
    assert (datos.nombre, datos.email, datos.telefono) == ("Ana Pérez", "ana@example.com", "600111222")
    assert datos.abierta is False


@pytest.mark.parametrize("duracion", [60, 90])
def test_duraciones_permitidas(duracion):
    assert sv.validar_datos(formulario(duracion=duracion)).duracion == duracion


@pytest.mark.parametrize("duracion", [0, 30, 45, 120, -60, "sesenta", ""])
def test_duraciones_no_permitidas(duracion):
    with pytest.raises(sv.ReservaError, match="duración"):
        sv.validar_datos(formulario(duracion=duracion))


@pytest.mark.parametrize("pista", [0, 4, -1, "uno", ""])
def test_pista_inexistente(pista):
    with pytest.raises(sv.ReservaError, match="pista"):
        sv.validar_datos(formulario(pista=pista))


@pytest.mark.parametrize("fecha", ["", "16/12/2026", "2026-02-30", "mañana"])
def test_fecha_no_valida(fecha):
    with pytest.raises(sv.ReservaError, match="fecha"):
        sv.validar_datos(formulario(fecha=fecha))


@pytest.mark.parametrize("inicio", [9 * 60, 9 * 60 + 30, 21 * 60 + 30])
def test_inicios_dentro_del_horario(inicio):
    """RF1: la cuadrícula va de 9:00 a 22:00 en medias horas; la última media hora empieza a las 21:30."""
    assert sv.validar_datos(formulario(inicio=inicio)).inicio == inicio


@pytest.mark.parametrize("inicio", [8 * 60 + 30, 22 * 60, 9 * 60 + 15, -30, "diez"])
def test_inicios_fuera_del_horario_o_de_las_medias_horas(inicio):
    with pytest.raises(sv.ReservaError, match="hora de inicio"):
        sv.validar_datos(formulario(inicio=inicio))


@pytest.mark.parametrize("nombre", ["", "   "])
def test_el_nombre_es_obligatorio(nombre):
    with pytest.raises(sv.ReservaError, match="nombre"):
        sv.validar_datos(formulario(nombre=nombre))


def test_el_nombre_se_guarda_sin_espacios_alrededor():
    assert sv.validar_datos(formulario(nombre="  Ana Pérez  ")).nombre == "Ana Pérez"


@pytest.mark.parametrize("email", ["ana@example.com", "ana.perez+padel@correo.es", "a@b.co"])
def test_emails_validos(email):
    assert sv.validar_datos(formulario(email=email)).email == email


@pytest.mark.parametrize("email", ["", "ana", "ana@", "@example.com", "ana@example", "ana @example.com",
                                   "ana@@example.com", "ana@exa mple.com"])
def test_emails_no_validos(email):
    with pytest.raises(sv.ReservaError, match="email"):
        sv.validar_datos(formulario(email=email))


def test_el_email_se_normaliza_a_minusculas():
    """Un mismo email escrito con mayúsculas es el mismo jugador (RN4, RN8, RN12 dependen de ello)."""
    assert sv.validar_datos(formulario(email="  Ana@Example.COM ")).email == "ana@example.com"


@pytest.mark.parametrize("telefono", ["600111222", "600 111 222", "+34 600 111 222", "+34600111222"])
def test_telefonos_validos(telefono):
    assert sv.validar_datos(formulario(telefono=telefono)).telefono == telefono


@pytest.mark.parametrize("telefono", ["", "12345", "600-111-222", "teléfono", "600111222a",
                                      "6001112223334445"])
def test_telefonos_no_validos(telefono):
    with pytest.raises(sv.ReservaError, match="teléfono"):
        sv.validar_datos(formulario(telefono=telefono))


def test_se_informan_todos_los_errores_a_la_vez():
    """Si hay varios campos mal, el mensaje los incluye todos (el usuario no tiene que corregirlos uno a uno)."""
    with pytest.raises(sv.ReservaError) as error:
        sv.validar_datos(formulario(nombre="", email="mal", telefono="1"))
    mensaje = str(error.value)
    assert "nombre" in mensaje
    assert "email" in mensaje
    assert "teléfono" in mensaje


@pytest.mark.parametrize(("valor", "esperado"), [("1", True), ("on", True), ("true", True),
                                                 ("0", False), ("", False), (None, False)])
def test_marca_de_partido_abierto(valor, esperado):
    """RF13: al reservar se puede marcar que se buscan jugadores (casilla del formulario)."""
    assert sv.validar_datos(formulario(abierta=valor)).abierta is esperado
