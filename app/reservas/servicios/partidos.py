"""Partidos abiertos: reservas que buscan jugadores para completar las PLAZAS_PARTIDO plazas."""
import json
import sqlite3
from datetime import date, datetime, timedelta

from .comun import (
    HORAS_MIN_CANCELACION,
    PLAZAS_PARTIDO,
    IdentidadError,
    PartidoError,
    contacto,
    fecha_max,
    franja_pasada,
    hhmm,
    momento_inicio,
    normalizar_email,
    transaccion,
)
from .jugadores import comprobar_identidad, nivel_de, puntos_de, registrar_jugador
from .reservas import obtener_reserva, reserva_solapada_del_email


def participantes_de(db: sqlite3.Connection, reserva_id: int) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM participantes WHERE reserva_id = ? ORDER BY unido_en", (reserva_id,)
    ).fetchall()


def _participantes_de_varias(db: sqlite3.Connection, ids: list[int]) -> dict[int, list[sqlite3.Row]]:
    """Participantes de varias reservas con una sola consulta (evita una consulta por partido)."""
    por_reserva: dict[int, list[sqlite3.Row]] = {i: [] for i in ids}
    filas = db.execute(
        "SELECT * FROM participantes WHERE reserva_id IN (SELECT value FROM json_each(?)) ORDER BY unido_en",
        (json.dumps(ids),),
    ).fetchall()
    for f in filas:
        por_reserva[f["reserva_id"]].append(f)
    return por_reserva


def _montar_partido(reserva: sqlite3.Row, participantes: list[sqlite3.Row], puntos: dict[str, int]) -> dict:
    jugadores = [{"nombre": reserva["nombre"], "email": reserva["email"], "titular": True}]
    jugadores += [{"nombre": p["nombre"], "email": p["email"], "titular": False} for p in participantes]
    for j in jugadores:
        j["puntos"] = puntos.get(j["email"], 0)
        j["nivel"] = nivel_de(j["puntos"])
    media = sum(j["puntos"] for j in jugadores) / len(jugadores)
    return {
        "r": reserva,
        "jugadores": jugadores,
        "plazas": PLAZAS_PARTIDO - len(jugadores),
        "puntos_medios": round(media),
        "nivel": nivel_de(media),
    }


def detalle_partido(db: sqlite3.Connection, reserva: sqlite3.Row, ahora: datetime) -> dict:
    """Reserva + jugadores (con su nivel) + plazas libres + nivel medio del partido."""
    participantes = participantes_de(db, reserva["id"])
    puntos = puntos_de(db, [reserva["email"], *(p["email"] for p in participantes)], ahora)
    return _montar_partido(reserva, participantes, puntos)


def partidos_abiertos(db: sqlite3.Connection, ahora: datetime, nivel: int | None = None) -> list[dict]:
    """Partidos abiertos que aún no han empezado y tienen plazas, filtrables por nivel medio.

    Usa tres consultas en total, sea cual sea el número de partidos: reservas, participantes y puntos
    (solo de los jugadores de esos partidos).
    """
    filas = db.execute(
        "SELECT * FROM reservas WHERE abierta = 1 AND estado = 'activa' AND fecha BETWEEN ? AND ? "
        "ORDER BY fecha, inicio, pista",
        (ahora.date().isoformat(), fecha_max(ahora).isoformat()),
    ).fetchall()
    filas = [f for f in filas if not franja_pasada(date.fromisoformat(f["fecha"]), f["inicio"], ahora)]
    participantes = _participantes_de_varias(db, [f["id"] for f in filas])
    emails = [f["email"] for f in filas] + [p["email"] for ps in participantes.values() for p in ps]
    puntos = puntos_de(db, emails, ahora)
    partidos = [_montar_partido(f, participantes[f["id"]], puntos) for f in filas]
    return [p for p in partidos
            if p["plazas"] > 0 and (nivel is None or p["nivel"]["numero"] == nivel)]


def unirse_partido(db: sqlite3.Connection, codigo: str, form, ahora: datetime,
                   identificado: bool = False) -> tuple[sqlite3.Row, str | None]:
    """Apunta a una persona a un partido abierto. Devuelve (reserva, clave nueva o None).

    Lanza PartidoError (o IdentidadError si el email es de otro jugador y falta su clave).
    """
    errores: list[str] = []
    nombre, email, telefono = contacto(form, errores)
    if errores:
        raise PartidoError(" ".join(errores))

    with transaccion(db):
        reserva = obtener_reserva(db, codigo)
        if reserva is None or not reserva["abierta"]:
            raise PartidoError("Ese partido no existe o no busca jugadores.")
        if reserva["estado"] != "activa":
            raise PartidoError("Ese partido se ha cancelado.")
        fecha = date.fromisoformat(reserva["fecha"])
        if franja_pasada(fecha, reserva["inicio"], ahora):
            raise PartidoError("Ese partido ya ha empezado.")
        comprobar_identidad(db, email, form.get("clave"), identificado)
        if email == reserva["email"]:
            raise PartidoError("Ya juegas en este partido: lo reservaste tú.")
        if db.execute("SELECT 1 FROM participantes WHERE reserva_id = ? AND email = ?",
                      (reserva["id"], email)).fetchone():
            raise PartidoError("Ya estás apuntado a este partido.")

        coincidente = reserva_solapada_del_email(db, email, fecha, reserva["inicio"], reserva["duracion"])
        if coincidente is not None:
            raise PartidoError(
                f"Ya tienes una reserva o un partido de {hhmm(coincidente['inicio'])} a "
                f"{hhmm(coincidente['inicio'] + coincidente['duracion'])} que coincide con este horario."
            )

        apuntados = db.execute("SELECT COUNT(*) FROM participantes WHERE reserva_id = ?",
                               (reserva["id"],)).fetchone()[0]
        if apuntados >= PLAZAS_PARTIDO - 1:
            raise PartidoError("El partido ya está completo.")
        db.execute(
            "INSERT INTO participantes (reserva_id, email, nombre, telefono, unido_en) VALUES (?, ?, ?, ?, ?)",
            (reserva["id"], email, nombre, telefono, ahora.isoformat(timespec="seconds")),
        )
        clave = registrar_jugador(db, email, nombre, ahora)
    return reserva, clave


def salir_partido(db: sqlite3.Connection, codigo: str, email: str, ahora: datetime, clave: str | None = None,
                  identificado: bool = False) -> sqlite3.Row:
    """Quita a una persona de un partido al que se apuntó (con el mismo plazo que una cancelación).

    Exige la clave de jugador de ese email (o un navegador ya identificado con él).
    """
    email = normalizar_email(email)
    no_apuntado = "No estás apuntado a ese partido."
    with transaccion(db):
        reserva = obtener_reserva(db, codigo)
        if reserva is None or not db.execute(
                "SELECT 1 FROM participantes WHERE reserva_id = ? AND email = ?", (reserva["id"], email)).fetchone():
            # Mismo tipo que una clave incorrecta: cuenta igual para el límite y no revela quién está apuntado (FALLO-1).
            raise IdentidadError(no_apuntado)
        try:
            comprobar_identidad(db, email, clave, identificado)
        except IdentidadError:
            raise IdentidadError(no_apuntado) from None
        inicio = momento_inicio(date.fromisoformat(reserva["fecha"]), reserva["inicio"])
        if inicio - ahora < timedelta(hours=HORAS_MIN_CANCELACION):
            raise PartidoError(
                f"Solo puedes salir de un partido hasta {HORAS_MIN_CANCELACION} horas antes de que empiece."
            )
        db.execute("DELETE FROM participantes WHERE reserva_id = ? AND email = ?", (reserva["id"], email))
    return reserva


def participaciones_futuras_por_email(db: sqlite3.Connection, email: str, ahora: datetime) -> list[sqlite3.Row]:
    filas = db.execute(
        "SELECT r.* FROM participantes p JOIN reservas r ON r.id = p.reserva_id "
        "WHERE p.email = ? AND r.estado = 'activa' AND r.fecha >= ? ORDER BY r.fecha, r.inicio",
        (normalizar_email(email), ahora.date().isoformat()),
    ).fetchall()
    return [f for f in filas if not franja_pasada(date.fromisoformat(f["fecha"]), f["inicio"], ahora)]
