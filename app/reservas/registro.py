"""Registro (logs) de la aplicación y de auditoría.

- Los errores 500 los registra Flask con su traza completa en el logger de la app.
- `auditar()` deja constancia de las acciones importantes (reservas, cancelaciones, acciones del admin,
  intentos fallidos) con la IP. Nunca se registran contraseñas ni claves.

Los mensajes van a la consola y, si LOG_ARCHIVO está definido, a un archivo rotativo (1 MB × 5).
"""
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask, has_request_context, request

LOGGER_AUDITORIA = "reservas.auditoria"
_FORMATO = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


def auditar(evento: str, **datos) -> None:
    if has_request_context():
        datos.setdefault("ip", request.remote_addr)
    detalle = " ".join(f"{k}={v}" for k, v in datos.items() if v is not None)
    logging.getLogger(LOGGER_AUDITORIA).info("%s %s", evento, detalle)


def init_app(app: Flask) -> None:
    raiz = logging.getLogger("reservas")
    raiz.setLevel(logging.INFO)
    ruta = app.config.get("LOG_ARCHIVO")
    if ruta and not any(isinstance(h, RotatingFileHandler) for h in raiz.handlers):
        manejador = RotatingFileHandler(ruta, maxBytes=1_000_000, backupCount=5, encoding="utf-8")
        manejador.setFormatter(logging.Formatter(_FORMATO))
        raiz.addHandler(manejador)
