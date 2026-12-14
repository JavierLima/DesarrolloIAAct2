"""Club Pádel Ribera: aplicación Flask de reservas de pistas."""
import os
import secrets
import sqlite3
from pathlib import Path

from flask import Flask, render_template

from . import db, demo, registro, routes, seguridad, utils

PASSWORD_POR_DEFECTO = "admin123"  # noqa: S105 (solo para avisar de que no se ha cambiado)


def _clave_secreta(app: Flask) -> str:
    """SECRET_KEY del entorno o, si no hay, una aleatoria guardada en ARCHIVO_SECRET_KEY (instance/secret_key).

    Guardarla hace que todos los procesos del servidor y todos los reinicios usen la misma clave
    (si no, las sesiones y el CSRF fallarían al cambiar de proceso).
    """
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    ruta = Path(app.config["ARCHIVO_SECRET_KEY"])
    if not ruta.exists():
        ruta.write_text(secrets.token_hex(32), encoding="utf-8")
    return ruta.read_text(encoding="utf-8").strip()


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    app.config.from_mapping(
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", PASSWORD_POR_DEFECTO),
        ADMIN_SESION_MINUTOS=int(os.environ.get("ADMIN_SESION_MINUTOS", 60)),  # caduca tras 1 h sin uso
        DATABASE=str(Path(app.instance_path) / "reservas.sqlite3"),
        CSRF_ENABLED=True,
        # Carga reservas ficticias si la base de datos está vacía (DATOS_DEMO=0 para desactivarlo).
        DATOS_DEMO=os.environ.get("DATOS_DEMO", "1") != "0",
        # Permite fijar "ahora" en las pruebas (datetime) para que sean reproducibles.
        AHORA=None,
        ZONA_HORARIA=os.environ.get("ZONA_HORARIA", "Europe/Madrid"),
        LOG_ARCHIVO=str(Path(app.instance_path) / "app.log"),
        ARCHIVO_SECRET_KEY=str(Path(app.instance_path) / "secret_key"),
        # Límites por IP: (máximo, segundos)
        LIMITE_LOGIN=(5, 15 * 60),      # contraseñas de admin fallidas
        LIMITE_CLAVE=(10, 15 * 60),     # claves de jugador fallidas
        LIMITE_ALTAS=(20, 60 * 60),     # reservas creadas y altas en partidos
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SEGURA") == "1",  # actívalo si se sirve con HTTPS
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _clave_secreta(app)
    app.config["PASSWORD_POR_DEFECTO"] = app.config["ADMIN_PASSWORD"] == PASSWORD_POR_DEFECTO

    registro.init_app(app)
    db.init_app(app)
    demo.init_app(app)
    seguridad.init_app(app)
    utils.init_app(app)
    app.register_blueprint(routes.bp)
    app.register_blueprint(routes.admin_bp)

    _registrar_errores(app)

    if app.config["PASSWORD_POR_DEFECTO"] and not app.testing:
        app.logger.warning("Se está usando la contraseña de administración por defecto. "
                           "Define ADMIN_PASSWORD antes de publicar la aplicación.")

    with app.app_context():
        db.init_db()
        if app.config["DATOS_DEMO"]:
            demo.cargar_si_vacia(utils.ahora())

    return app


def _registrar_errores(app: Flask) -> None:
    textos = {
        400: ("Petición no válida", "Los datos enviados no son correctos."),
        404: ("No encontrado", "La página o la reserva que buscas no existe."),
        405: ("Método no permitido", "Esa acción no está permitida en esta página."),
        429: ("Demasiados intentos", "Has hecho demasiados intentos seguidos. Espera unos minutos y vuelve a probar."),
        500: ("Error interno", "Algo ha ido mal. Inténtalo de nuevo más tarde."),
        503: ("Servicio ocupado", "Hay mucha actividad ahora mismo. Inténtalo de nuevo en unos segundos."),
    }

    def pagina(codigo: int, mensaje: str | None = None):
        titulo, por_defecto = textos.get(codigo, textos[500])
        return render_template("error.html", codigo=codigo, titulo=titulo, mensaje=mensaje or por_defecto), codigo

    def manejador(error):
        codigo = getattr(error, "code", 500) or 500
        descripcion = getattr(error, "description", None)
        return pagina(codigo, descripcion if codigo == 400 and descripcion else None)

    def base_de_datos(error: sqlite3.OperationalError):
        # Flask no registra solo las excepciones que tienen manejador propio: se registra aquí.
        if "locked" in str(error) or "busy" in str(error):
            app.logger.warning("Base de datos ocupada: %s", error)
            return pagina(503)
        app.logger.exception("Error de base de datos")
        return pagina(500)

    for codigo in textos:
        app.register_error_handler(codigo, manejador)
    app.register_error_handler(sqlite3.OperationalError, base_de_datos)
