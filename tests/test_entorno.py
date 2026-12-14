"""Comprobaciones del entorno de pruebas (no prueban la app, sino que las herramientas funcionan).

Se ejecutan con:  pytest -m entorno
"""
import importlib.metadata
import subprocess
import sys
import urllib.request

import pytest
from flask import current_app
from hypothesis import given, settings
from hypothesis import strategies as st

from reservas.utils import ahora
from tests.ayudas import AHORA

pytestmark = pytest.mark.entorno


def test_version_de_python():
    assert sys.version_info >= (3, 12)


@pytest.mark.parametrize("paquete", ["flask", "waitress", "tzdata", "pytest", "pytest-cov", "pytest-html",
                                     "pytest-timeout", "pytest-playwright", "hypothesis", "locust", "ruff"])
def test_dependencia_instalada(paquete):
    assert importlib.metadata.version(paquete)


def test_la_app_arranca_con_una_base_de_datos_temporal(app, tmp_path, cliente):
    assert app.config["DATABASE"].startswith(str(tmp_path))
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "Reserva tu pista" in respuesta.get_data(as_text=True)


def test_la_base_de_datos_temporal_empieza_vacia(app):
    from reservas.db import get_db

    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == 0


def test_la_hora_actual_esta_fijada(app):
    with app.app_context():
        assert current_app.config["AHORA"] == AHORA
        assert ahora() == AHORA


def test_servidor_real_responde(servidor):
    with urllib.request.urlopen(servidor + "/", timeout=10) as respuesta:
        assert respuesta.status == 200


def test_navegador_playwright(page, servidor):
    page.goto(servidor + "/")
    assert "Club Pádel Ribera" in page.title()
    assert page.get_by_role("heading", name="Reserva tu pista").is_visible()


@settings(max_examples=50)
@given(st.text())
def test_hypothesis_genera_casos(texto):
    assert isinstance(texto, str)


def test_plugin_de_cobertura_cargado(pytestconfig):
    assert pytestconfig.pluginmanager.hasplugin("pytest_cov")


def test_locust_ejecutable():
    # En otro proceso: importar locust aquí aplicaría los parches de gevent al proceso de pytest.
    salida = subprocess.run([sys.executable, "-m", "locust", "--version"], capture_output=True, text=True,
                            timeout=60)
    assert salida.returncode == 0, salida.stderr
    assert "locust" in salida.stdout.lower()
