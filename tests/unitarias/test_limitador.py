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


# --------------------------------------------------------------------------- apartar y devolver (prompt 17)
# Corrección de FALLO-3 (prompt 13): comprobar y apuntar en un solo paso, y devolver el hueco si no debe contar.


def test_apartar_da_hueco_hasta_el_maximo_y_despues_none(reloj):
    limitador = Limitador()
    marcas = [limitador.apartar("altas:ip", 3, 3600) for _ in range(4)]
    assert all(m is not None for m in marcas[:3])
    assert marcas[3] is None
    assert limitador.bloqueado("altas:ip", 3, 3600)


def test_apartar_cuenta_igual_que_registrar(reloj):
    """Lo apartado ocupa el límite como un intento registrado."""
    limitador = Limitador()
    limitador.registrar("clave:ip", QUINCE_MINUTOS)
    limitador.apartar("clave:ip", 5, QUINCE_MINUTOS)
    assert limitador.bloqueado("clave:ip", 2, QUINCE_MINUTOS)
    assert not limitador.bloqueado("clave:ip", 3, QUINCE_MINUTOS)


def test_devolver_libera_el_hueco(reloj):
    limitador = Limitador()
    marcas = [limitador.apartar("altas:ip", 3, 3600) for _ in range(3)]
    limitador.devolver("altas:ip", marcas[1])
    assert not limitador.bloqueado("altas:ip", 3, 3600)
    assert limitador.apartar("altas:ip", 3, 3600) is not None
    assert limitador.apartar("altas:ip", 3, 3600) is None


def test_devolver_una_marca_que_ya_salio_de_la_ventana_no_falla_ni_quita_otra(reloj):
    limitador = Limitador()
    antigua = limitador.apartar("clave:ip", 5, QUINCE_MINUTOS)
    reloj.segundos += QUINCE_MINUTOS        # la antigua caduca...
    nueva = limitador.apartar("clave:ip", 5, QUINCE_MINUTOS)   # ...y al apartar otra se limpia
    limitador.devolver("clave:ip", antigua)  # no debe lanzar ValueError
    assert nueva is not None
    assert limitador.bloqueado("clave:ip", 1, QUINCE_MINUTOS), "devolver la antigua no debe quitar la nueva"


def test_la_ventana_tambien_libera_lo_apartado(reloj):
    limitador = Limitador()
    for _ in range(2):
        limitador.apartar("login:ip", 2, QUINCE_MINUTOS)
    assert limitador.apartar("login:ip", 2, QUINCE_MINUTOS) is None
    reloj.segundos += QUINCE_MINUTOS
    assert limitador.apartar("login:ip", 2, QUINCE_MINUTOS) is not None


def test_apartar_desde_muchos_hilos_a_la_vez_no_supera_el_maximo():
    """Con el reloj real y 50 hilos soltados a la vez: exactamente 10 consiguen hueco.

    El GIL hace que una carrera aquí sea rara: esta prueba vigila el mecanismo, pero la que demostró FALLO-3 es la de
    concurrencia con peticiones HTTP (tests/concurrencia/test_limites_simultaneos.py).
    """
    import threading

    limitador = Limitador()
    barrera = threading.Barrier(50)
    resultados = []

    def intentar():
        barrera.wait()
        resultados.append(limitador.apartar("altas:ip", 10, 3600))

    hilos = [threading.Thread(target=intentar) for _ in range(50)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert sum(m is not None for m in resultados) == 10


# --------------------------------------------------------------------------- intento(): el contexto de las rutas


@pytest.fixture
def peticion(app):
    """Contexto de una petición desde una IP fija, con límites pequeños."""
    app.config.update(LIMITE_ALTAS=(2, 3600), LIMITE_CLAVE=(2, 900))
    with app.test_request_context("/", environ_base={"REMOTE_ADDR": "203.0.113.7"}):
        yield app


def _ocupados(tipo: str) -> int:
    return len(seguridad._limitador()._eventos[f"{tipo}:203.0.113.7"])


def test_un_intento_que_no_cuenta_se_devuelve(peticion):
    for _ in range(5):
        with seguridad.intento("altas"):
            pass
    assert _ocupados("altas") == 0


def test_un_intento_que_cuenta_ocupa_el_limite_y_el_siguiente_da_429(peticion):
    from werkzeug.exceptions import TooManyRequests

    for _ in range(2):
        with seguridad.intento("altas") as alta:
            alta.contar()
    assert _ocupados("altas") == 2
    with pytest.raises(TooManyRequests), seguridad.intento("altas"):
        pytest.fail("no debería llegar a ejecutar la operación")


def test_si_la_operacion_lanza_un_error_el_intento_se_devuelve(peticion):
    """Un error inesperado (p. ej. la base de datos ocupada, 503) no debe gastar el límite de nadie."""
    with pytest.raises(RuntimeError), seguridad.intento("clave"):
        raise RuntimeError("base de datos ocupada")
    assert _ocupados("clave") == 0


def test_cada_tipo_tiene_su_propio_limite(peticion):
    for _ in range(2):
        with seguridad.intento("clave") as fallo:
            fallo.contar()
    with seguridad.intento("altas") as alta:   # el límite de claves agotado no afecta a las altas
        alta.contar()
    assert (_ocupados("clave"), _ocupados("altas")) == (2, 1)


def test_al_agotar_el_limite_se_audita(peticion, caplog):
    import logging

    with caplog.at_level(logging.INFO, logger="reservas.auditoria"):
        for _ in range(2):
            with seguridad.intento("clave") as fallo:
                fallo.contar()
    assert sum("limite_alcanzado" in r.getMessage() for r in caplog.records) == 1
