"""Pruebas unitarias: la lógica de negocio (reservas/servicios) llamada directamente, sin Flask ni HTTP.

Las funciones de servicio reciben una conexión SQLite. Cada prueba usa una base de datos temporal nueva, con el
esquema creado por la propia app, y la hora fija de tests/ayudas.py.
"""
import pytest

from reservas.db import conectar


@pytest.fixture
def db(app):
    conexion = conectar(app.config["DATABASE"])
    yield conexion
    conexion.close()
