"""Límite de intentos (F4, RN13): la clase Limitador, con un reloj simulado.

RN13: 5 contraseñas de admin fallidas y 10 claves de jugador fallidas cada 15 min, y 20 reservas o altas por hora.
Aquí se prueba el mecanismo (ventana deslizante); los valores de la configuración, en la integración.
"""
from types import SimpleNamespace

import pytest

from reservas import seguridad
from reservas.seguridad import Limitador

QUINCE_MINUTOS = 15 * 60


@pytest.fixture
def reloj(monkeypatch):
    """Sustituye el reloj del módulo de seguridad por uno que la prueba adelanta a mano."""
    estado = SimpleNamespace(segundos=1000.0)
    monkeypatch.setattr(seguridad, "time", SimpleNamespace(monotonic=lambda: estado.segundos))
    return estado


def test_no_bloquea_por_debajo_del_maximo(reloj):
    limitador = Limitador()
    for _ in range(4):
        limitador.registrar("login:1.2.3.4", QUINCE_MINUTOS)
    assert not limitador.bloqueado("login:1.2.3.4", 5, QUINCE_MINUTOS)


def test_bloquea_al_llegar_al_maximo(reloj):
    limitador = Limitador()
    for _ in range(5):
        limitador.registrar("login:1.2.3.4", QUINCE_MINUTOS)
    assert limitador.bloqueado("login:1.2.3.4", 5, QUINCE_MINUTOS)


def test_se_desbloquea_cuando_pasa_la_ventana(reloj):
    limitador = Limitador()
    for _ in range(5):
        limitador.registrar("login:1.2.3.4", QUINCE_MINUTOS)
    reloj.segundos += QUINCE_MINUTOS - 1
    assert limitador.bloqueado("login:1.2.3.4", 5, QUINCE_MINUTOS)
    reloj.segundos += 1
    assert not limitador.bloqueado("login:1.2.3.4", 5, QUINCE_MINUTOS)


def test_la_ventana_es_deslizante(reloj):
    """Solo cuentan los intentos de los últimos 15 min, no los de un bloque fijo."""
    limitador = Limitador()
    for _ in range(3):
        limitador.registrar("clave:ip", QUINCE_MINUTOS)
    reloj.segundos += 10 * 60
    for _ in range(2):
        limitador.registrar("clave:ip", QUINCE_MINUTOS)
    assert limitador.bloqueado("clave:ip", 5, QUINCE_MINUTOS)
    reloj.segundos += 5 * 60            # caducan los 3 primeros
    assert not limitador.bloqueado("clave:ip", 5, QUINCE_MINUTOS)
    assert limitador.bloqueado("clave:ip", 2, QUINCE_MINUTOS)


def test_cada_ip_y_cada_tipo_cuentan_por_separado(reloj):
    limitador = Limitador()
    for _ in range(5):
        limitador.registrar("login:1.1.1.1", QUINCE_MINUTOS)
    assert not limitador.bloqueado("login:2.2.2.2", 5, QUINCE_MINUTOS)
    assert not limitador.bloqueado("clave:1.1.1.1", 5, QUINCE_MINUTOS)


def test_olvidar_reinicia_la_cuenta(reloj):
    limitador = Limitador()
    for _ in range(5):
        limitador.registrar("login:ip", QUINCE_MINUTOS)
    limitador.olvidar("login:ip")
    assert not limitador.bloqueado("login:ip", 5, QUINCE_MINUTOS)
