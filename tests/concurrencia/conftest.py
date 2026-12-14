"""Pruebas de concurrencia: muchas peticiones HTTP reales a la vez contra la app servida con waitress.

Cada `Persona` es un navegador distinto (su propia sesión y sus cookies) que lee el token CSRF de un formulario,
como haría un navegador real: el CSRF sigue ACTIVADO. `a_la_vez()` prepara todas las peticiones y las suelta
juntas con una barrera, para que lleguen al servidor al mismo tiempo y compitan por la base de datos.

Después de cada ronda se comprueba la base de datos con SQL propio (no con las funciones de la app): el oráculo
son los requisitos de `app/REQUISITOS.md`.
"""
import re
import threading
from collections import Counter
from collections.abc import Callable

import pytest
import requests

from reservas.db import conectar
from tests.ayudas import comprobar_invariantes, crear_app, formulario, servidor_real

HILOS_SERVIDOR = 16      # hilos de waitress: más que los 8 por defecto, para que haya más peticiones en paralelo
ESPERA_MAXIMA = 30       # segundos que puede tardar una petición (la base de datos espera hasta 10 s)

_RE_TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')
_RE_CLAVE_NUEVA = re.compile(r'class="clave-nueva".*?class="codigo">([A-Z0-9]{4}-[A-Z0-9]{4})<', re.S)


class Persona:
    """Un navegador: sesión propia con cookies y el token CSRF de su sesión."""

    def __init__(self, url: str):
        self.url = url
        self.sesion = requests.Session()
        self.token = _RE_TOKEN.search(self.get("/cancelar").text).group(1)

    def get(self, ruta: str) -> requests.Response:
        return self.sesion.get(self.url + ruta, timeout=ESPERA_MAXIMA)

    def post(self, ruta: str, datos: dict) -> requests.Response:
        # Sin seguir redirecciones: el 302 es la señal de éxito de la app.
        return self.sesion.post(self.url + ruta, data={**datos, "csrf_token": self.token},
                                allow_redirects=False, timeout=ESPERA_MAXIMA)

    def entrar_como_admin(self) -> "Persona":
        assert self.post("/admin/login", {"password": "admin-pruebas"}).status_code == 302
        # Al iniciar sesión la app vacía la sesión: el token CSRF cambia.
        self.token = _RE_TOKEN.search(self.get("/cancelar").text).group(1)
        return self

    def reservar(self, **cambios) -> requests.Response:
        return self.post("/reservar", formulario(**cambios))

    def reservar_ok(self, **cambios) -> tuple[str, str | None]:
        """Reserva (sin competir con nadie) y devuelve (código, clave nueva o None)."""
        respuesta = self.reservar(**cambios)
        assert respuesta.status_code == 302, respuesta.text
        codigo = respuesta.headers["Location"].rsplit("/", 1)[-1]
        clave = _RE_CLAVE_NUEVA.search(self.get(f"/reserva/{codigo}").text)
        return codigo, clave.group(1) if clave else None


def a_la_vez(peticiones: list[Callable[[], requests.Response]]) -> list[requests.Response]:
    """Lanza todas las peticiones a la vez (cada una en su hilo) y devuelve las respuestas en el mismo orden.

    Si una petición lanza una excepción (por ejemplo, un timeout), se vuelve a lanzar aquí: la prueba falla.
    """
    barrera = threading.Barrier(len(peticiones))
    resultados: list = [None] * len(peticiones)

    def ejecutar(i: int, peticion):
        barrera.wait()
        try:
            resultados[i] = peticion()
        except Exception as exc:  # noqa: BLE001 (se relanza en el hilo principal)
            resultados[i] = exc

    hilos = [threading.Thread(target=ejecutar, args=(i, p)) for i, p in enumerate(peticiones)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(ESPERA_MAXIMA * 2)
    for resultado in resultados:
        if resultado is None:
            raise AssertionError("Una petición no terminó a tiempo")
        if isinstance(resultado, Exception):
            raise resultado
    return resultados


def codigos(respuestas: list[requests.Response]) -> Counter:
    """Cuántas respuestas hay de cada código HTTP, p. ej. Counter({422: 19, 302: 1})."""
    return Counter(r.status_code for r in respuestas)


# --------------------------------------------------------------------------- fixtures


@pytest.fixture
def app(tmp_path):
    """La app con límites de altas y de claves por IP muy altos: todas las peticiones salen de 127.0.0.1 y, con los
    límites reales (20 altas por hora y 10 claves), las rondas acabarían en 429. Desde la corrección de FALLO-3
    (prompt 13), cada petición en curso ocupa un hueco del límite hasta que termina (D49). Los límites se prueban
    aparte, con su propia app (`test_limites_simultaneos.py`)."""
    return crear_app(tmp_path, LIMITE_ALTAS=(10_000, 3600), LIMITE_CLAVE=(10_000, 900))


@pytest.fixture
def servidor(app):
    with servidor_real(app, hilos=HILOS_SERVIDOR) as url:
        yield url


@pytest.fixture
def db(app):
    conexion = conectar(app.config["DATABASE"])
    yield conexion
    comprobar_invariantes(conexion)    # al final de cada prueba, la base de datos sigue siendo coherente
    conexion.close()
