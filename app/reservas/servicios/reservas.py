"""Reservas: disponibilidad, creación, consulta y cancelación.

Las horas se guardan como minutos desde medianoche (p. ej. 18:30 -> 1110).
La cuadrícula se divide en medias horas; una reserva de 60 min ocupa 2 medias horas y una de 90, 3.
"""
import sqlite3
from datetime import date, datetime, timedelta

from .comun import (
    APERTURA,
    CIERRE,
    DIAS_ANTELACION,
    DURACIONES,
    HORAS_MIN_CANCELACION,
    MAX_RESERVAS_DIA_POR_EMAIL,
    PASO,
    PISTAS,
    DatosReserva,
    IdentidadError,
    ReservaError,
    contacto,
    entero,
    fecha_max,
    franja_pasada,
    generar_codigo,
    hhmm,
    inicios,
    medias_horas,
    momento_inicio,
    normalizar_email,
    parsear_fecha,
    patron_like,
    texto_busqueda,
    transaccion,
)
from .jugadores import comprobar_identidad, registrar_jugador

# --------------------------------------------------------------------------- consultas


def ocupacion_dia(db: sqlite3.Connection, fecha: date) -> dict[tuple[int, int], sqlite3.Row]:
    """Devuelve {(pista, media_hora): reserva} para todas las medias horas ocupadas del día."""
    filas = db.execute(
        "SELECT o.minuto, r.* FROM ocupaciones o JOIN reservas_con_apuntados r ON r.id = o.reserva_id "
        "WHERE o.fecha = ?",
        (fecha.isoformat(),),
    ).fetchall()
    return {(f["pista"], f["minuto"]): f for f in filas}


def cabe(ocupadas: dict, pista: int, inicio: int, duracion: int) -> bool:
    """¿Se puede colocar una reserva de esa duración empezando en `inicio`?"""
    if inicio + duracion > CIERRE:
        return False
    return all((pista, m) not in ocupadas for m in medias_horas(inicio, duracion))


def obtener_reserva(db: sqlite3.Connection, codigo: str) -> sqlite3.Row | None:
    return db.execute(
        "SELECT * FROM reservas WHERE codigo = ?", ((codigo or "").strip().upper(),)
    ).fetchone()


def reservas_futuras_por_email(db: sqlite3.Connection, email: str, ahora: datetime) -> list[sqlite3.Row]:
    filas = db.execute(
        "SELECT * FROM reservas WHERE email = ? AND estado = 'activa' AND fecha >= ? "
        "ORDER BY fecha, inicio",
        (normalizar_email(email), ahora.date().isoformat()),
    ).fetchall()
    return [f for f in filas if not franja_pasada(date.fromisoformat(f["fecha"]), f["inicio"], ahora)]


def reservas_dia(db: sqlite3.Connection, fecha: date) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM reservas_con_apuntados WHERE fecha = ? ORDER BY inicio, pista",
        (fecha.isoformat(),),
    ).fetchall()


def buscar_reservas(db: sqlite3.Connection, texto: str, limite: int = 100) -> list[sqlite3.Row]:
    """Busca por nombre o email en todas las fechas, sin distinguir mayúsculas ni tildes.

    Usa la columna `busqueda`, ya normalizada al guardar la reserva.
    """
    patron = patron_like(texto)
    if patron is None:
        return []
    return db.execute(
        "SELECT * FROM reservas_con_apuntados WHERE busqueda LIKE ? ESCAPE '\\' "
        "ORDER BY fecha DESC, inicio LIMIT ?",
        (patron, limite),
    ).fetchall()


# --------------------------------------------------------------------------- validación


def validar_datos(form) -> DatosReserva:
    """Convierte y valida los datos de un formulario. Lanza ReservaError con todos los fallos."""
    errores = []

    pista = entero(form, "pista")
    if pista not in PISTAS:
        errores.append("La pista seleccionada no existe.")

    fecha = parsear_fecha(form.get("fecha"))
    if fecha is None:
        errores.append("La fecha no es válida.")

    inicio = entero(form, "inicio")
    if inicio not in inicios():
        errores.append(f"La hora de inicio debe estar entre las {hhmm(APERTURA)} y las {hhmm(CIERRE - PASO)}.")

    duracion = entero(form, "duracion")
    if duracion not in DURACIONES:
        errores.append("Elige una duración de 60 o 90 minutos.")

    nombre, email, telefono = contacto(form, errores)
    abierta = form.get("abierta") in ("1", "on", "true")

    if errores:
        raise ReservaError(" ".join(errores))
    return DatosReserva(pista, fecha, inicio, duracion, nombre, email, telefono, abierta)


# --------------------------------------------------------------------------- operaciones


def insertar_reserva(db: sqlite3.Connection, datos: DatosReserva, creada_en: datetime,
                     estado: str = "activa") -> tuple[str, str | None]:
    """Guarda la reserva y sus medias horas en una transacción. Devuelve (código, clave nueva o None).

    Dentro de la transacción comprueba que el código no existe y que la franja sigue libre, así que un
    `IntegrityError` aquí sería un fallo inesperado (se deja subir para que quede en el log).
    """
    with transaccion(db):
        codigo = generar_codigo()
        while db.execute("SELECT 1 FROM reservas WHERE codigo = ?", (codigo,)).fetchone():
            codigo = generar_codigo()
        if estado == "activa":
            minutos = list(medias_horas(datos.inicio, datos.duracion))
            ocupada = db.execute(
                "SELECT 1 FROM ocupaciones WHERE pista = ? AND fecha = ? "
                "AND minuto IN (SELECT value FROM json_each(?))",
                (datos.pista, datos.fecha.isoformat(), str(minutos)),
            ).fetchone()
            if ocupada:
                raise ReservaError("Esa franja (o parte de ella) acaba de ser reservada. Elige otra.")
        cur = db.execute(
            "INSERT INTO reservas (codigo, pista, fecha, inicio, duracion, nombre, email, "
            "telefono, estado, creada_en, abierta, busqueda) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (codigo, datos.pista, datos.fecha.isoformat(), datos.inicio, datos.duracion,
             datos.nombre, datos.email, datos.telefono, estado,
             creada_en.isoformat(timespec="seconds"), int(datos.abierta),
             texto_busqueda(datos.nombre, datos.email)),
        )
        clave = registrar_jugador(db, datos.email, datos.nombre, creada_en)
        if estado == "activa":
            db.executemany(
                "INSERT INTO ocupaciones (pista, fecha, minuto, reserva_id) VALUES (?, ?, ?, ?)",
                [(datos.pista, datos.fecha.isoformat(), m, cur.lastrowid) for m in minutos],
            )
    return codigo, clave


def reserva_solapada_del_email(db: sqlite3.Connection, email: str, fecha: date, inicio: int,
                               duracion: int) -> sqlite3.Row | None:
    """Reserva activa que coincide en el tiempo, en cualquier pista, en la que ya está ese email
    (porque la hizo o porque se apuntó al partido). None si no hay ninguna.

    Dos intervalos [a, b) y [c, d) se solapan si a < d y c < b; reservas seguidas (19:30 tras 18:00–19:30) no.
    """
    email = normalizar_email(email)
    return db.execute(
        "SELECT * FROM reservas WHERE fecha = ? AND estado = 'activa' "
        "AND inicio < ? AND ? < inicio + duracion "
        "AND (email = ? OR id IN (SELECT reserva_id FROM participantes WHERE email = ?)) "
        "ORDER BY inicio LIMIT 1",
        (fecha.isoformat(), inicio + duracion, inicio, email, email),
    ).fetchone()


def crear_reserva(db: sqlite3.Connection, datos: DatosReserva, ahora: datetime, clave: str | None = None,
                  identificado: bool = False) -> tuple[str, str | None]:
    """Aplica las reglas de negocio, guarda la reserva y devuelve (código, clave nueva o None).

    Todo ocurre en una sola transacción `BEGIN IMMEDIATE`: dos peticiones simultáneas no pueden saltarse
    el máximo diario (RN4) ni la regla de una pista a la vez (RN8).
    """
    if franja_pasada(datos.fecha, datos.inicio, ahora):
        raise ReservaError("No se puede reservar una franja que ya ha empezado o es pasada.")
    if datos.fecha > fecha_max(ahora):
        raise ReservaError(f"Solo se puede reservar con {DIAS_ANTELACION} días de antelación como máximo.")
    if datos.inicio + datos.duracion > CIERRE:
        raise ReservaError(
            f"Una reserva de {datos.duracion} min a las {hhmm(datos.inicio)} terminaría después "
            f"del cierre ({hhmm(CIERRE)})."
        )

    with transaccion(db):
        comprobar_identidad(db, datos.email, clave, identificado)

        coincidente = reserva_solapada_del_email(db, datos.email, datos.fecha, datos.inicio, datos.duracion)
        if coincidente is not None:
            raise ReservaError(
                f"Ya tienes una reserva de {hhmm(coincidente['inicio'])} a "
                f"{hhmm(coincidente['inicio'] + coincidente['duracion'])} en {PISTAS[coincidente['pista']]} "
                "que coincide con este horario. No se pueden reservar dos pistas a la vez."
            )

        del_dia = db.execute(
            "SELECT COUNT(*) FROM reservas WHERE email = ? AND fecha = ? AND estado = 'activa'",
            (datos.email, datos.fecha.isoformat()),
        ).fetchone()[0]
        if del_dia >= MAX_RESERVAS_DIA_POR_EMAIL:
            raise ReservaError(
                f"Ya tienes {MAX_RESERVAS_DIA_POR_EMAIL} reservas ese día, que es el máximo permitido."
            )

        return insertar_reserva(db, datos, ahora)


def cancelar_reserva(db: sqlite3.Connection, codigo: str, email: str | None, ahora: datetime,
                     admin: bool = False, clave: str | None = None, identificado: bool = False) -> sqlite3.Row:
    """Cancela una reserva y libera sus franjas.

    Si no es admin, exige el email de la reserva **y** la clave de jugador (o un navegador ya identificado
    con ese email), y respeta el plazo de cancelación.
    """
    no_existe = "No existe ninguna reserva con ese código, email y clave."
    with transaccion(db):
        reserva = obtener_reserva(db, codigo)
        if reserva is None or (not admin and reserva["email"] != normalizar_email(email)):
            # Para un jugador es un intento fallido igual que una clave incorrecta (mismo mensaje y mismo tipo):
            # cuenta igual para el límite de intentos y el 429 no revela qué reservas existen (FALLO-1).
            raise (ReservaError if admin else IdentidadError)(no_existe)
        if not admin:
            try:
                comprobar_identidad(db, reserva["email"], clave, identificado)
            except IdentidadError:
                # Mismo mensaje que si no existiera: no revela que el código y el email coinciden.
                raise IdentidadError(no_existe) from None
        if reserva["estado"] == "cancelada":
            raise ReservaError("Esa reserva ya estaba cancelada.")

        inicio = momento_inicio(date.fromisoformat(reserva["fecha"]), reserva["inicio"])
        if not admin:
            if inicio <= ahora:
                raise ReservaError("No se puede cancelar una reserva que ya ha empezado o es pasada.")
            if inicio - ahora < timedelta(hours=HORAS_MIN_CANCELACION):
                raise ReservaError(
                    f"Las reservas solo se pueden cancelar hasta {HORAS_MIN_CANCELACION} horas antes. "
                    "Contacta con el club."
                )

        db.execute(
            "UPDATE reservas SET estado = 'cancelada', cancelada_en = ? WHERE id = ?",
            (ahora.isoformat(timespec="seconds"), reserva["id"]),
        )
        db.execute("DELETE FROM ocupaciones WHERE reserva_id = ?", (reserva["id"],))
    return reserva
