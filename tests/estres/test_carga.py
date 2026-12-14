"""Prueba de estrés con condiciones de aceptación: una carga moderada que la app debe soportar sin errores.

Los requisitos no fijan tiempos de respuesta, así que los umbrales son una decisión propia (D52): con 30 usuarios a la
vez (unas 15 peticiones por segundo, más de lo que tendrá un club de 3 pistas), ningún error y el percentil 95 por
debajo de 1 s. Después de la carga, la base de datos debe cumplir las reglas (RN1, RN4, RN8, RN9).

Para ver dónde se degrada la app con más usuarios: `herramientas/estres.py` (carga escalonada, objetivo O6).
"""
import pytest

from reservas.db import conectar
from tests.ayudas import comprobar_invariantes, servidor_real
from tests.estres.lanzador import CONEXIONES_PRODUCCION, HILOS_PRODUCCION, app_de_estres, ejecutar_locust

USUARIOS, SEGUNDOS = 30, 30
P95_MAXIMO_MS = 1000


@pytest.fixture
def resultado(tmp_path):
    app = app_de_estres(tmp_path)
    with servidor_real(app, hilos=HILOS_PRODUCCION, connection_limit=CONEXIONES_PRODUCCION) as url:
        resultado = ejecutar_locust(url, USUARIOS, SEGUNDOS, tmp_path / "locust" / "carga")
    conexion = conectar(app.config["DATABASE"])
    reservas = conexion.execute("SELECT COUNT(*) FROM reservas WHERE email LIKE 'estres-%'").fetchone()[0]
    try:
        comprobar_invariantes(conexion)
    finally:
        conexion.close()
    print(f"\n{resultado}\nReservas creadas durante la carga: {reservas}")
    return resultado, reservas


@pytest.mark.timeout(SEGUNDOS + 180)
def test_con_30_usuarios_no_hay_errores_y_el_p95_esta_por_debajo_de_1_segundo(resultado):
    resultado, reservas = resultado
    assert resultado.peticiones > USUARIOS * 5, "la carga apenas ha llegado a la app"
    assert reservas > 0, "los jugadores simulados no han llegado a reservar: la prueba no ejercita las escrituras"
    assert resultado.errores == 0, resultado.errores_por_tipo
    assert resultado.p95_ms < P95_MAXIMO_MS
