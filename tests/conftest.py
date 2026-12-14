"""Fixtures comunes a todos los tipos de prueba."""
import pytest

from tests.ayudas import crear_app, servidor_real

# Cada carpeta de tests/ corresponde a un tipo de prueba: sus pruebas reciben el marcador automáticamente,
# para poder ejecutar un solo tipo con `pytest -m unitaria` (o integracion, interfaz...).
MARCADOR_DE_CARPETA = {
    "unitarias": "unitaria",
    "integracion": "integracion",
    "interfaz": "interfaz",
    "propiedades": "propiedades",
    "concurrencia": "concurrencia",
    "estres": "estres",
}


def pytest_collection_modifyitems(items):
    for item in items:
        marcador = MARCADOR_DE_CARPETA.get(item.path.parent.name)
        if marcador:
            item.add_marker(marcador)


@pytest.fixture
def app(tmp_path):
    """La app con una base de datos temporal y vacía, nueva en cada prueba."""
    return crear_app(tmp_path)


@pytest.fixture
def cliente(app):
    """Cliente HTTP de pruebas de Flask (sin servidor ni red)."""
    return app.test_client()


@pytest.fixture
def servidor(app):
    """URL de la app servida con waitress en un puerto libre, para el navegador y las pruebas de carga."""
    with servidor_real(app) as url:
        yield url
