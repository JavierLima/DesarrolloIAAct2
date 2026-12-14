"""Cancelar reservas (F3): RF6, RN5 y RN12.

RF6: se cancela con el email, el código y la clave de jugador.
RN5: hasta 2 horas antes del inicio; el administrador no tiene esa limitación.
La reserva de cada prueba es la de por defecto: mañana (16/12) de 10:00 a 11:00 en la pista 1.
"""
from datetime import datetime

import pytest

from reservas import servicios as sv
from tests.ayudas import AHORA, MANANA, reservar


@pytest.fixture
def reserva(db):
    """(código, clave) de una reserva de Ana, que es su primera reserva (recibe clave de jugador)."""
    return reservar(db, identificado=False)


def test_se_cancela_con_email_codigo_y_clave(db, reserva):
    codigo, clave = reserva
    sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave=clave)
    assert sv.obtener_reserva(db, codigo)["estado"] == "cancelada"


def test_cancelar_libera_la_franja(db, reserva):
    codigo, clave = reserva
    sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave=clave)
    assert sv.ocupacion_dia(db, MANANA) == {}
    otra, _ = reservar(db, email="otra@example.com")
    assert sv.obtener_reserva(db, otra)["estado"] == "activa"


def test_el_email_se_acepta_con_mayusculas(db, reserva):
    codigo, clave = reserva
    sv.cancelar_reserva(db, codigo, "ANA@Example.com", AHORA, clave=clave)
    assert sv.obtener_reserva(db, codigo)["estado"] == "cancelada"


def test_con_otro_email_no_se_cancela(db, reserva):
    codigo, clave = reserva
    # La clase del error no es un requisito (prompt 13: cambió al corregir FALLO-1); el rechazo y el mensaje, sí.
    with pytest.raises(sv.ErrorNegocio, match="No existe ninguna reserva con ese código, email y clave"):
        sv.cancelar_reserva(db, codigo, "otra@example.com", AHORA, clave=clave)
    assert sv.obtener_reserva(db, codigo)["estado"] == "activa"


def test_sin_clave_no_se_cancela(db, reserva):
    codigo, _ = reserva
    with pytest.raises(sv.IdentidadError):
        sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA)
    assert sv.obtener_reserva(db, codigo)["estado"] == "activa"


def test_con_una_clave_incorrecta_no_se_cancela(db, reserva):
    codigo, _ = reserva
    with pytest.raises(sv.IdentidadError):
        sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave="AAAA-BBBB")
    assert sv.obtener_reserva(db, codigo)["estado"] == "activa"


def test_un_navegador_identificado_cancela_sin_escribir_la_clave(db, reserva):
    codigo, _ = reserva
    sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, identificado=True)
    assert sv.obtener_reserva(db, codigo)["estado"] == "cancelada"


def test_el_error_de_clave_no_revela_que_el_codigo_y_el_email_existen(db, reserva):
    """Seguridad (S1 de la actividad 1): quien prueba códigos ajenos no debe saber si ha acertado."""
    codigo, _ = reserva
    # El tipo de error es distinto (IdentidadError frente a ReservaError); lo que ve el usuario es el mensaje.
    with pytest.raises(sv.ErrorNegocio) as clave_mal:
        sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave="AAAA-BBBB")
    with pytest.raises(sv.ErrorNegocio) as no_existe:
        sv.cancelar_reserva(db, "PR-ZZZZZZ", "ana@example.com", AHORA, clave="AAAA-BBBB")
    assert str(clave_mal.value) == str(no_existe.value)


def test_un_codigo_inexistente_da_error(db):
    with pytest.raises(sv.ErrorNegocio, match="No existe ninguna reserva con ese código, email y clave"):
        sv.cancelar_reserva(db, "PR-ZZZZZZ", "ana@example.com", AHORA)


def test_no_se_puede_cancelar_dos_veces(db, reserva):
    codigo, clave = reserva
    sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave=clave)
    with pytest.raises(sv.ReservaError, match="ya estaba cancelada"):
        sv.cancelar_reserva(db, codigo, "ana@example.com", AHORA, clave=clave)


# --------------------------------------------------------------------------- RN5: plazo de 2 horas


def test_se_puede_cancelar_justo_2_horas_antes(db, reserva):
    codigo, clave = reserva
    sv.cancelar_reserva(db, codigo, "ana@example.com", datetime(2026, 12, 16, 8, 0), clave=clave)
    assert sv.obtener_reserva(db, codigo)["estado"] == "cancelada"


@pytest.mark.parametrize("momento", [datetime(2026, 12, 16, 8, 1), datetime(2026, 12, 16, 9, 59)])
def test_no_se_puede_cancelar_con_menos_de_2_horas(db, reserva, momento):
    codigo, clave = reserva
    with pytest.raises(sv.ReservaError, match="2 horas"):
        sv.cancelar_reserva(db, codigo, "ana@example.com", momento, clave=clave)
    assert sv.obtener_reserva(db, codigo)["estado"] == "activa"


@pytest.mark.parametrize("momento", [datetime(2026, 12, 16, 10, 0), datetime(2026, 12, 17, 9, 0)])
def test_no_se_puede_cancelar_una_reserva_empezada_o_pasada(db, reserva, momento):
    codigo, clave = reserva
    with pytest.raises(sv.ReservaError):
        sv.cancelar_reserva(db, codigo, "ana@example.com", momento, clave=clave)


@pytest.mark.parametrize("momento", [datetime(2026, 12, 16, 9, 30), datetime(2026, 12, 16, 10, 30)])
def test_el_administrador_cancela_sin_plazo_ni_email_ni_clave(db, reserva, momento):
    codigo, _ = reserva
    sv.cancelar_reserva(db, codigo, None, momento, admin=True)
    assert sv.obtener_reserva(db, codigo)["estado"] == "cancelada"


def test_el_administrador_tampoco_cancela_dos_veces(db, reserva):
    codigo, _ = reserva
    sv.cancelar_reserva(db, codigo, None, AHORA, admin=True)
    with pytest.raises(sv.ReservaError):
        sv.cancelar_reserva(db, codigo, None, AHORA, admin=True)
