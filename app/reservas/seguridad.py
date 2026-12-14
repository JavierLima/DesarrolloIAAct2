"""Seguridad: CSRF, acceso al panel, límite de peticiones, cabeceras e identificación de jugadores."""
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from contextlib import contextmanager
from functools import wraps

from flask import Flask, abort, current_app, flash, redirect, request, session, url_for

from .registro import auditar

# --------------------------------------------------------------------------- CSRF


def csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def _comprobar_csrf():
    if not current_app.config["CSRF_ENABLED"] or request.method != "POST":
        return
    enviado = request.form.get("csrf_token", "")
    esperado = session.get("csrf_token", "")
    if not esperado or not hmac.compare_digest(enviado, esperado):
        abort(400, description="El formulario ha caducado. Recarga la página e inténtalo de nuevo.")


# --------------------------------------------------------------------------- límite de peticiones


class Limitador:
    """Cuenta eventos por clave (p. ej. la IP) en una ventana deslizante de tiempo.

    Se guarda en memoria del proceso: vale para un único proceso con varios hilos (waitress), no para
    varios procesos o servidores (haría falta Redis o similar).
    """

    def __init__(self):
        self._eventos: dict[str, deque] = defaultdict(deque)
        self._cerrojo = threading.Lock()

    def _limpiar(self, clave: str, ventana: float, ahora: float) -> deque:
        eventos = self._eventos[clave]
        while eventos and eventos[0] <= ahora - ventana:
            eventos.popleft()
        return eventos

    def bloqueado(self, clave: str, maximo: int, ventana: float) -> bool:
        with self._cerrojo:
            return len(self._limpiar(clave, ventana, time.monotonic())) >= maximo

    def registrar(self, clave: str, ventana: float) -> None:
        with self._cerrojo:
            ahora = time.monotonic()
            self._limpiar(clave, ventana, ahora).append(ahora)

    def olvidar(self, clave: str) -> None:
        with self._cerrojo:
            self._eventos.pop(clave, None)

    def apartar(self, clave: str, maximo: int, ventana: float) -> float | None:
        """Comprueba el límite y apunta el evento en un solo paso (con el cerrojo).

        Devuelve la marca del evento apuntado, o None si el límite ya está agotado. Así, las peticiones
        simultáneas no pueden pasar todas la comprobación antes de que se cuente ninguna.
        """
        with self._cerrojo:
            ahora = time.monotonic()
            eventos = self._limpiar(clave, ventana, ahora)
            if len(eventos) >= maximo:
                return None
            eventos.append(ahora)
            return ahora

    def devolver(self, clave: str, marca: float) -> None:
        """Quita un evento apartado con `apartar` que al final no debe contar."""
        with self._cerrojo:
            try:
                self._eventos[clave].remove(marca)
            except ValueError:
                pass  # ya había salido de la ventana


def _limitador() -> Limitador:
    return current_app.extensions["limitador"]


def _clave_limite(tipo: str) -> str:
    return f"{tipo}:{request.remote_addr}"


def limite_superado(tipo: str) -> bool:
    """¿Ha agotado esta IP los intentos de `tipo`? (LIMITE_<TIPO> = (máximo, segundos) en la config)."""
    maximo, ventana = current_app.config[f"LIMITE_{tipo.upper()}"]
    return _limitador().bloqueado(_clave_limite(tipo), maximo, ventana)


def contar(tipo: str) -> None:
    _, ventana = current_app.config[f"LIMITE_{tipo.upper()}"]
    _limitador().registrar(_clave_limite(tipo), ventana)
    if limite_superado(tipo):
        auditar("limite_alcanzado", tipo=tipo)


def exigir_limite(tipo: str) -> None:
    if limite_superado(tipo):
        abort(429)


class Intento:
    """Un intento apartado en el límite de esta IP. Al terminar se devuelve, salvo que se haya llamado a `contar()`."""

    def __init__(self):
        self.cuenta = False

    def contar(self) -> None:
        self.cuenta = True


@contextmanager
def intento(tipo: str) -> Iterator[Intento]:
    """Aparta un intento en el límite `tipo` antes de la operación (429 si no queda ninguno) y lo devuelve al
    terminar, salvo que la operación diga que cuenta (`intento.contar()`): una reserva creada, una clave incorrecta...

    Sustituye a «comprobar al empezar y contar al terminar», que las peticiones simultáneas se saltaban (FALLO-3).
    """
    maximo, ventana = current_app.config[f"LIMITE_{tipo.upper()}"]
    clave = _clave_limite(tipo)
    marca = _limitador().apartar(clave, maximo, ventana)
    if marca is None:
        abort(429)
    resultado = Intento()
    try:
        yield resultado
    finally:
        if not resultado.cuenta:
            _limitador().devolver(clave, marca)
        elif limite_superado(tipo):
            auditar("limite_alcanzado", tipo=tipo)


# --------------------------------------------------------------------------- administración


def password_correcta(password: str) -> bool:
    return hmac.compare_digest(password.encode(), current_app.config["ADMIN_PASSWORD"].encode())


def iniciar_sesion_admin() -> None:
    # Se vacía la sesión anterior para no heredar nada de antes del login.
    session.clear()
    session["es_admin"] = True
    session["admin_hasta"] = time.time() + current_app.config["ADMIN_SESION_MINUTOS"] * 60


def admin_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if session.get("es_admin") and session.get("admin_hasta", 0) < time.time():
            session.pop("es_admin", None)
            flash("La sesión de administrador ha caducado. Vuelve a iniciarla.", "aviso")
            return redirect(url_for("admin.login", siguiente=request.full_path))
        if not session.get("es_admin"):
            flash("Inicia sesión como administrador para acceder.", "aviso")
            return redirect(url_for("admin.login", siguiente=request.full_path))
        # Caducidad por inactividad: cada visita la renueva.
        session["admin_hasta"] = time.time() + current_app.config["ADMIN_SESION_MINUTOS"] * 60
        return vista(*args, **kwargs)
    return envoltura


# --------------------------------------------------------------------------- identificación de jugadores

_MAX_IDENTIFICADOS = 5


def identificado(email: str) -> bool:
    """¿Este navegador ya demostró (con la clave) que es el dueño de ese email?"""
    return email in session.get("jugadores", [])


def recordar_jugador(email: str) -> None:
    emails = [e for e in session.get("jugadores", []) if e != email]
    session["jugadores"] = (emails + [email])[-_MAX_IDENTIFICADOS:]


def olvidar_jugadores() -> None:
    session.pop("jugadores", None)


# --------------------------------------------------------------------------- cabeceras

_CSP = ("default-src 'self'; script-src 'self'; "
        # Los anchos de las barras del gráfico se dan con style="…": se permiten estilos en línea, no scripts.
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'none'")


def _cabeceras_seguridad(respuesta):
    respuesta.headers.setdefault("Content-Security-Policy", _CSP)
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("Referrer-Policy", "same-origin")
    return respuesta


def init_app(app: Flask) -> None:
    app.extensions["limitador"] = Limitador()
    app.before_request(_comprobar_csrf)
    app.after_request(_cabeceras_seguridad)
    app.jinja_env.globals["csrf_token"] = csrf_token
