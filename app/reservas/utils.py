"""Utilidades: hora actual configurable y filtros de plantilla en español."""
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, current_app

from . import servicios

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def ahora() -> datetime:
    """Hora actual en la zona horaria del club (ZONA_HORARIA), sin tzinfo para compararla con las reservas.

    Así no depende de la zona del servidor (p. ej. un servidor en UTC). En las pruebas se fija con AHORA.
    """
    fijada = current_app.config.get("AHORA")
    if fijada:
        return fijada
    return datetime.now(current_app.extensions["zona_horaria"]).replace(tzinfo=None, microsecond=0)


def fecha_larga(valor) -> str:
    if isinstance(valor, str):
        valor = date.fromisoformat(valor)
    return f"{DIAS[valor.weekday()]} {valor.day} de {MESES[valor.month - 1]} de {valor.year}"


def franja(inicio: int, duracion: int) -> str:
    return f"{servicios.hhmm(inicio)} – {servicios.hhmm(inicio + duracion)}"


DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def horas_es(valor: float) -> str:
    """2.5 -> '2,5 h'; 3.0 -> '3 h'."""
    return f"{valor:g}".replace(".", ",") + " h"


def dia_corto(valor: date) -> str:
    return DIAS_CORTOS[valor.weekday()]


def rango_semana(lunes: date, domingo: date) -> str:
    if lunes.month == domingo.month:
        return f"del lunes {lunes.day} al domingo {domingo.day} de {MESES[domingo.month - 1]}"
    return (f"del lunes {lunes.day} de {MESES[lunes.month - 1]} "
            f"al domingo {domingo.day} de {MESES[domingo.month - 1]}")


def ocultar_email(email: str) -> str:
    usuario, _, dominio = email.partition("@")
    return f"{usuario[:2]}{'•' * max(len(usuario) - 2, 1)}@{dominio}"


def _zona_horaria(app: Flask):
    nombre = app.config["ZONA_HORARIA"]
    try:
        return ZoneInfo(nombre)
    except (ZoneInfoNotFoundError, ValueError):
        app.logger.warning("Zona horaria %r desconocida (¿falta el paquete tzdata?): se usa la del servidor.",
                           nombre)
        return None


def init_app(app: Flask) -> None:
    app.extensions["zona_horaria"] = _zona_horaria(app)
    app.jinja_env.filters["fecha_larga"] = fecha_larga
    app.jinja_env.filters["franja"] = franja
    app.jinja_env.filters["hhmm"] = servicios.hhmm
    app.jinja_env.filters["dia_corto"] = dia_corto
    app.jinja_env.filters["horas_es"] = horas_es
    app.jinja_env.globals["rango_semana"] = rango_semana
    app.jinja_env.filters["ocultar_email"] = ocultar_email
    app.jinja_env.globals["PISTAS"] = servicios.PISTAS
    app.jinja_env.globals["PLAZAS_PARTIDO"] = servicios.PLAZAS_PARTIDO
    app.jinja_env.globals["APERTURA"] = servicios.APERTURA
    app.jinja_env.globals["CIERRE"] = servicios.CIERRE
    app.jinja_env.globals["DIAS_ANTELACION"] = servicios.DIAS_ANTELACION
    app.jinja_env.globals["HORAS_MIN_CANCELACION"] = servicios.HORAS_MIN_CANCELACION
