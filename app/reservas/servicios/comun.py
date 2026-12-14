"""Configuración del club, errores, utilidades de tiempo, validación y transacciones.

Este módulo no depende de Flask ni de los demás módulos de servicios.
"""
import os
import re
import secrets
import sqlite3
import tomllib
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

# --------------------------------------------------------------------------- configuración del club

PASO = 30                 # tamaño de la franja mínima de la cuadrícula (min)
DURACIONES = (60, 90)     # fijadas también en el esquema (CHECK de la tabla reservas)

RUTA_CONFIG = Path(os.environ.get("CLUB_CONFIG") or Path(__file__).resolve().parent.parent / "club.toml")


class ConfiguracionError(Exception):
    """El archivo de configuración del club no es válido."""


def _minutos(texto: str) -> int:
    horas, minutos = str(texto).split(":")
    return int(horas) * 60 + int(minutos)


def cargar_configuracion(ruta: Path) -> dict:
    """Lee y valida club.toml. Lanza ConfiguracionError con un mensaje claro si algo no cuadra."""
    try:
        with open(ruta, "rb") as f:
            datos = tomllib.load(f)
        conf = {
            "PISTAS": {int(p["numero"]): str(p["nombre"]) for p in datos["pistas"]},
            "APERTURA": _minutos(datos["horario"]["apertura"]),
            "CIERRE": _minutos(datos["horario"]["cierre"]),
            "DIAS_ANTELACION": int(datos["reglas"]["dias_antelacion"]),
            "MAX_RESERVAS_DIA_POR_EMAIL": int(datos["reglas"]["max_reservas_dia_por_email"]),
            "HORAS_MIN_CANCELACION": int(datos["reglas"]["horas_min_cancelacion"]),
            "PLAZAS_PARTIDO": int(datos["partidos"]["plazas"]),
            "PUNTOS_POR_HORA": int(datos["partidos"]["puntos_por_hora"]),
            "MAX_AJUSTE_PUNTOS": int(datos["partidos"]["max_ajuste_puntos"]),
            "NIVELES": [(i, str(n["nombre"]), int(n["minimo"])) for i, n in enumerate(datos["niveles"], 1)],
        }
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ConfiguracionError(f"No se puede leer la configuración del club ({ruta}): {exc!r}") from exc

    problemas = []
    if not conf["PISTAS"]:
        problemas.append("debe haber al menos una pista")
    if conf["APERTURA"] % PASO or conf["CIERRE"] % PASO:
        problemas.append(f"apertura y cierre deben caer en una franja de {PASO} min")
    if not 0 <= conf["APERTURA"] < conf["CIERRE"] <= 24 * 60:
        problemas.append("la apertura debe ser anterior al cierre")
    minimos = [n[2] for n in conf["NIVELES"]]
    if not minimos or minimos[0] != 0 or minimos != sorted(set(minimos)):
        problemas.append("los niveles deben empezar en 0 puntos y ir en orden creciente")
    if conf["PLAZAS_PARTIDO"] < 2:
        problemas.append("un partido necesita al menos 2 plazas")
    if problemas:
        raise ConfiguracionError(f"Configuración del club no válida ({ruta}): " + "; ".join(problemas))
    return conf


_CONF = cargar_configuracion(RUTA_CONFIG)
PISTAS: dict[int, str] = _CONF["PISTAS"]
APERTURA: int = _CONF["APERTURA"]
CIERRE: int = _CONF["CIERRE"]
DIAS_ANTELACION: int = _CONF["DIAS_ANTELACION"]
MAX_RESERVAS_DIA_POR_EMAIL: int = _CONF["MAX_RESERVAS_DIA_POR_EMAIL"]
HORAS_MIN_CANCELACION: int = _CONF["HORAS_MIN_CANCELACION"]
PLAZAS_PARTIDO: int = _CONF["PLAZAS_PARTIDO"]
PUNTOS_POR_HORA: int = _CONF["PUNTOS_POR_HORA"]
MAX_AJUSTE_PUNTOS: int = _CONF["MAX_AJUSTE_PUNTOS"]
NIVELES: list[tuple[int, str, int]] = _CONF["NIVELES"]   # (número, nombre, puntos mínimos)

# --------------------------------------------------------------------------- errores


class ErrorNegocio(Exception):
    """Error de validación o de una regla de negocio, con un mensaje apto para el usuario."""


class ReservaError(ErrorNegocio):
    """Reservas y cancelaciones."""


class PartidoError(ErrorNegocio):
    """Partidos abiertos."""


class JugadorError(ErrorNegocio):
    """Jugadores, puntos y niveles."""


class IdentidadError(JugadorError):
    """El email está registrado y no se ha demostrado que pertenece a quien lo usa (falta la clave)."""


# --------------------------------------------------------------------------- datos


@dataclass
class DatosReserva:
    pista: int
    fecha: date
    inicio: int
    duracion: int
    nombre: str
    email: str
    telefono: str
    abierta: bool = False


# --------------------------------------------------------------------------- tiempo


def inicios() -> range:
    """Medias horas de la cuadrícula: 09:00, 09:30, ..., 21:30."""
    return range(APERTURA, CIERRE, PASO)


def medias_horas(inicio: int, duracion: int) -> range:
    return range(inicio, inicio + duracion, PASO)


def hhmm(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def momento_inicio(fecha: date, inicio: int) -> datetime:
    return datetime.combine(fecha, datetime.min.time()) + timedelta(minutes=inicio)


def franja_pasada(fecha: date, inicio: int, ahora: datetime) -> bool:
    return momento_inicio(fecha, inicio) <= ahora


def fecha_max(ahora: datetime) -> date:
    return ahora.date() + timedelta(days=DIAS_ANTELACION)


def parsear_fecha(texto: str | None) -> date | None:
    try:
        return date.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def lunes_de(fecha: date) -> date:
    return fecha - timedelta(days=fecha.weekday())


# --------------------------------------------------------------------------- textos y códigos

_ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin 0/O, 1/I/L
_RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RE_TELEFONO = re.compile(r"^\+?[0-9 ]{9,15}$")


def codigo_aleatorio(longitud: int) -> str:
    return "".join(secrets.choice(_ALFABETO_CODIGO) for _ in range(longitud))


def generar_codigo() -> str:
    return "PR-" + codigo_aleatorio(6)


def normalizar_email(email: str | None) -> str:
    return (email or "").strip().lower()


def normalizar_texto(texto: str | None) -> str:
    """Minúsculas y sin tildes: 'ÁLVARO Peña' -> 'alvaro pena'. Se usa en las búsquedas."""
    descompuesto = unicodedata.normalize("NFD", (texto or "").casefold())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def texto_busqueda(nombre: str, email: str) -> str:
    """Valor de la columna `busqueda`: nombre y email normalizados, separados por un carácter que nadie escribe."""
    return normalizar_texto(nombre) + "\x1f" + normalizar_texto(email)


def patron_like(texto: str | None) -> str | None:
    """Patrón para `busqueda LIKE ? ESCAPE '\\'` (sin tildes ni mayúsculas), o None si está vacío."""
    texto = normalizar_texto(texto).strip()
    if not texto:
        return None
    return "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


# --------------------------------------------------------------------------- validación


def entero(form, campo: str) -> int | None:
    try:
        return int(form.get(campo, ""))
    except (TypeError, ValueError):
        return None


def nombre_valido(nombre: str) -> bool:
    return 2 <= len(nombre) <= 80


def email_valido(email: str) -> bool:
    return bool(_RE_EMAIL.match(email)) and len(email) <= 120


def contacto(form, errores: list[str]) -> tuple[str, str, str]:
    """Valida nombre, email y teléfono; añade a `errores` los fallos."""
    nombre = (form.get("nombre") or "").strip()
    if not nombre_valido(nombre):
        errores.append("Indica tu nombre (entre 2 y 80 caracteres).")

    email = normalizar_email(form.get("email"))
    if not email_valido(email):
        errores.append("El email no tiene un formato válido.")

    telefono = (form.get("telefono") or "").strip()
    if not _RE_TELEFONO.match(telefono):
        errores.append("El teléfono debe tener entre 9 y 15 dígitos.")
    return nombre, email, telefono


# --------------------------------------------------------------------------- transacciones


@contextmanager
def transaccion(db: sqlite3.Connection):
    """Transacción `BEGIN IMMEDIATE`: reserva el permiso de escritura desde el principio.

    Así las comprobaciones (plazas, solapes, máximos) y la escritura van juntas: si dos peticiones llegan
    a la vez, la segunda espera a que termine la primera y ve sus cambios. La conexión debe estar en modo
    autocommit (`isolation_level=None`). Si ya hay una transacción abierta, se suma a ella.
    """
    if db.in_transaction:
        yield db
        return
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")
