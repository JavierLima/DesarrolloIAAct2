"""Pruebas basadas en propiedades (Hypothesis): en vez de casos concretos, reglas que deben cumplirse con cualquier
dato que Hypothesis genere. Si encuentra un contraejemplo, lo reduce al caso más simple y lo muestra.

Perfiles (variable de entorno HYPOTHESIS_PROFILE):
- `defecto`: 100 ejemplos por propiedad y semilla fija (`derandomize`), para que la batería sea reproducible (O7).
- `exploracion`: 2000 ejemplos y semilla aleatoria, para buscar fallos a fondo de vez en cuando.
"""
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from hypothesis import settings

from reservas.db import conectar
from tests.ayudas import crear_app

settings.register_profile("defecto", max_examples=100, deadline=None, derandomize=True, print_blob=True)
settings.register_profile("exploracion", max_examples=2000, deadline=None, print_blob=True)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "defecto"))


@contextmanager
def base_de_datos_nueva() -> Iterator:
    """Una base de datos vacía por ejemplo. No se usan fixtures de pytest por prueba porque Hypothesis repite la
    función muchas veces dentro de la misma prueba y los ejemplos no deben compartir datos."""
    with tempfile.TemporaryDirectory() as directorio:
        app = crear_app(Path(directorio))
        db = conectar(app.config["DATABASE"])
        try:
            yield db
        finally:
            db.close()
