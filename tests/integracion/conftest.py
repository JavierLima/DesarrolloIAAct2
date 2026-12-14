"""Pruebas de integración: peticiones HTTP completas contra la app (rutas, plantillas, sesión, CSRF y base de datos).

Se usa el cliente de pruebas de Flask, sin servidor ni red, con la protección CSRF ACTIVADA: el `Navegador` lee el
token del formulario igual que lo enviaría un navegador real. Cada `Navegador` tiene su propia sesión (cookies),
como dos navegadores distintos.
"""
import html
import re

import pytest

from reservas.db import conectar
from tests.ayudas import formulario

_RE_TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')
_RE_AVISO = re.compile(r'class="aviso aviso--(\w+)" role="status">(.*?)</div>', re.S)
_RE_CLAVE_NUEVA = re.compile(r'class="clave-nueva".*?class="codigo">([A-Z0-9]{4}-[A-Z0-9]{4})<', re.S)
_RE_CLAVE_EN_AVISO = re.compile(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b")


class Navegador:
    """Cliente HTTP con su propia sesión que envía los formularios con el token CSRF de la página."""

    def __init__(self, app, ip: str = "127.0.0.1"):
        self.app = app
        self.cliente = app.test_client()
        self.cliente.environ_base["REMOTE_ADDR"] = ip
        self._token = None

    def get(self, url, **kwargs):
        return self.cliente.get(url, **kwargs)

    def token(self) -> str:
        """Token CSRF tal como aparece en un formulario de la app (se pide la página de cancelar)."""
        if self._token is None:
            pagina = self.get("/cancelar").get_data(as_text=True)
            self._token = _RE_TOKEN.search(pagina).group(1)
        return self._token

    def post(self, url, datos: dict | None = None, csrf: bool = True, **kwargs):
        datos = dict(datos or {})
        if csrf:
            datos.setdefault("csrf_token", self.token())
        return self.cliente.post(url, data=datos, **kwargs)

    # ------------------------------------------------------------------ acciones frecuentes

    def reservar(self, **cambios):
        """POST /reservar con el formulario por defecto de tests/ayudas.py (mañana 10:00, pista 1, Ana)."""
        return self.post("/reservar", formulario(**cambios))

    def reservar_ok(self, **cambios) -> tuple[str, str | None]:
        """Reserva, comprueba que ha ido bien y devuelve (código, clave nueva mostrada o None)."""
        respuesta = self.reservar(**cambios)
        assert respuesta.status_code == 302, texto(respuesta)
        codigo = respuesta.headers["Location"].rsplit("/", 1)[-1]
        confirmacion = texto(self.get(f"/reserva/{codigo}"))
        clave = _RE_CLAVE_NUEVA.search(confirmacion)
        return codigo, clave.group(1) if clave else None

    def login_admin(self, password: str = "admin-pruebas"):
        respuesta = self.post("/admin/login", {"password": password})
        # Al iniciar sesión la app vacía la sesión (y su token CSRF): la página siguiente trae uno nuevo.
        self._token = None
        return respuesta


def texto(respuesta) -> str:
    return respuesta.get_data(as_text=True)


def avisos(respuesta) -> list[tuple[str, str]]:
    """Mensajes flash de la página: [(categoría, texto)]."""
    return [(c, html.unescape(re.sub(r"\s+", " ", m)).strip()) for c, m in _RE_AVISO.findall(texto(respuesta))]


def clave_en_avisos(respuesta) -> str | None:
    for categoria, mensaje in avisos(respuesta):
        if categoria == "clave":
            return _RE_CLAVE_EN_AVISO.search(mensaje).group(1)
    return None


@pytest.fixture
def nav(app):
    return Navegador(app)


@pytest.fixture
def otro(app):
    """Otro navegador (otra sesión): no comparte la identificación del primero."""
    return Navegador(app)


@pytest.fixture
def admin(app):
    navegador = Navegador(app, ip="10.0.0.1")
    assert navegador.login_admin().status_code == 302
    return navegador


@pytest.fixture
def db(app):
    """Conexión a la base de datos de la app, para comprobar lo que han guardado las peticiones."""
    conexion = conectar(app.config["DATABASE"])
    yield conexion
    conexion.close()
