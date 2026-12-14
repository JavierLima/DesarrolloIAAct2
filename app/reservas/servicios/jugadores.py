"""Jugadores, claves de jugador, puntos y niveles.

Cada jugador se identifica por su email. Para que nadie use el email de otra persona, al darse de alta
recibe una **clave de jugador** (se muestra una sola vez); a partir de entonces, reservar, apuntarse,
consultar o cancelar con ese email exige la clave (o haberla escrito antes en el mismo navegador).
Solo se guarda el hash SHA-256 de la clave.

Puntos: PUNTOS_POR_HORA por cada hora jugada (reservas y partidos a los que se apuntó, ya terminados y no
cancelados) más los ajustes manuales del admin. El nivel sale de los puntos (tabla NIVELES).
"""
import hashlib
import hmac
import json
import re
import sqlite3
from datetime import datetime

from .comun import (
    MAX_AJUSTE_PUNTOS,
    NIVELES,
    PUNTOS_POR_HORA,
    IdentidadError,
    JugadorError,
    codigo_aleatorio,
    email_valido,
    nombre_valido,
    normalizar_email,
    patron_like,
    texto_busqueda,
    transaccion,
)

# --------------------------------------------------------------------------- niveles


def nivel_de(puntos: float) -> dict:
    """Nivel que corresponde a unos puntos, con el progreso hacia el siguiente."""
    actual = NIVELES[0]
    for nivel in NIVELES:
        if puntos >= nivel[2]:
            actual = nivel
    numero, nombre, minimo = actual
    siguiente = NIVELES[numero] if numero < len(NIVELES) else None
    progreso = 100
    if siguiente:
        progreso = round((puntos - minimo) * 100 / (siguiente[2] - minimo))
    return {
        "numero": numero, "nombre": nombre, "minimo": minimo,
        "siguiente": siguiente[1] if siguiente else None,
        "faltan": siguiente[2] - puntos if siguiente else 0,
        "progreso": max(0, min(progreso, 100)),
    }


def nivel_por_numero(numero: int | None) -> tuple | None:
    return next((n for n in NIVELES if n[0] == numero), None)


# --------------------------------------------------------------------------- claves de jugador


def generar_clave() -> str:
    """Clave de 8 caracteres legible: 'K7M2-9QXP' (31^8 ≈ 8,5·10^11 combinaciones)."""
    clave = codigo_aleatorio(8)
    return f"{clave[:4]}-{clave[4:]}"


def normalizar_clave(clave: str | None) -> str:
    """Acepta la clave con o sin guion, espacios y minúsculas."""
    return re.sub(r"[^A-Z0-9]", "", (clave or "").upper())


def hash_clave(clave: str) -> str:
    return hashlib.sha256(normalizar_clave(clave).encode()).hexdigest()


def registrar_jugador(db: sqlite3.Connection, email: str, nombre: str, momento: datetime) -> str | None:
    """Crea el jugador si no existe y devuelve su clave nueva (en claro, para mostrarla una sola vez).

    Si ya existe, actualiza su nombre al último usado y devuelve None. Quien llama debe haber comprobado
    antes la identidad con `comprobar_identidad`.
    """
    email = normalizar_email(email)
    if db.execute("SELECT 1 FROM jugadores WHERE email = ?", (email,)).fetchone():
        db.execute("UPDATE jugadores SET nombre = ?, busqueda = ? WHERE email = ?",
                   (nombre, texto_busqueda(nombre, email), email))
        return None
    clave = generar_clave()
    db.execute(
        "INSERT INTO jugadores (email, nombre, creado_en, clave_hash, busqueda) VALUES (?, ?, ?, ?, ?)",
        (email, nombre, momento.isoformat(timespec="seconds"), hash_clave(clave), texto_busqueda(nombre, email)),
    )
    return clave


def verificar_clave(db: sqlite3.Connection, email: str, clave: str | None) -> bool:
    fila = db.execute("SELECT clave_hash FROM jugadores WHERE email = ?", (normalizar_email(email),)).fetchone()
    if fila is None or not fila["clave_hash"] or not normalizar_clave(clave):
        return False
    return hmac.compare_digest(fila["clave_hash"], hash_clave(clave))


def comprobar_identidad(db: sqlite3.Connection, email: str, clave: str | None, identificado: bool) -> None:
    """Si el email ya es de un jugador, exige su clave (salvo que el navegador ya se identificó con él).

    Un email nuevo no necesita clave: se le dará una al registrarlo.
    """
    fila = db.execute("SELECT clave_hash FROM jugadores WHERE email = ?", (normalizar_email(email),)).fetchone()
    if fila is None or identificado:
        return
    if not fila["clave_hash"]:
        raise IdentidadError("Ese email está registrado pero aún no tiene clave de jugador. Pídela en el club.")
    if not normalizar_clave(clave):
        raise IdentidadError("Ese email ya está registrado: escribe tu clave de jugador "
                             "(la viste al hacer tu primera reserva). Si la has perdido, pídela en el club.")
    if not verificar_clave(db, email, clave):
        raise IdentidadError("La clave de jugador no es correcta para ese email.")


def nueva_clave(db: sqlite3.Connection, email: str) -> str:
    """El admin genera una clave nueva (si el jugador la perdió). La anterior deja de valer."""
    email = normalizar_email(email)
    clave = generar_clave()
    with transaccion(db):
        cur = db.execute("UPDATE jugadores SET clave_hash = ? WHERE email = ?", (hash_clave(clave), email))
    if cur.rowcount == 0:
        raise JugadorError("Ese jugador no existe.")
    return clave


# --------------------------------------------------------------------------- puntos

# Puntos de cada jugador: horas jugadas (como titular o apuntado, partidos terminados y no cancelados)
# más los ajustes manuales del admin. Consulta fija: los filtros opcionales se activan con parámetros
# (NULL = sin filtro). `:emails` es una lista JSON que limita el cálculo a esos jugadores.
_SQL_PUNTOS = """
WITH elegidos AS (SELECT value AS email FROM json_each(COALESCE(:emails, '[]'))),
jugados AS (
    SELECT r.email AS email, r.duracion FROM reservas r
     WHERE r.estado = 'activa' AND (r.fecha < :hoy OR (r.fecha = :hoy AND r.inicio + r.duracion <= :minuto))
       AND (:emails IS NULL OR r.email IN (SELECT email FROM elegidos))
    UNION ALL
    SELECT p.email, r.duracion FROM participantes p JOIN reservas r ON r.id = p.reserva_id
     WHERE r.estado = 'activa' AND (r.fecha < :hoy OR (r.fecha = :hoy AND r.inicio + r.duracion <= :minuto))
       AND (:emails IS NULL OR p.email IN (SELECT email FROM elegidos))
),
juego AS (
    SELECT email, COUNT(*) AS partidos, SUM(duracion) * :pph / 60 AS puntos FROM jugados GROUP BY email
),
ajustes AS (
    SELECT email, SUM(puntos) AS puntos FROM ajustes_puntos
     WHERE :emails IS NULL OR email IN (SELECT email FROM elegidos) GROUP BY email
)
SELECT j.email, j.nombre,
       COALESCE(juego.partidos, 0) AS partidos,
       COALESCE(juego.puntos, 0) AS puntos_juego,
       COALESCE(ajustes.puntos, 0) AS puntos_ajuste,
       COALESCE(juego.puntos, 0) + COALESCE(ajustes.puntos, 0) AS puntos
  FROM jugadores j
  LEFT JOIN juego ON juego.email = j.email
  LEFT JOIN ajustes ON ajustes.email = j.email
 WHERE (:emails IS NULL OR j.email IN (SELECT email FROM elegidos))
   AND (:patron IS NULL OR j.busqueda LIKE :patron ESCAPE '\\')
 ORDER BY puntos DESC, j.nombre
 LIMIT :limite
"""


def _consultar_puntos(db: sqlite3.Connection, ahora: datetime, emails: list[str] | None = None,
                      texto: str | None = None, limite: int = -1) -> list[dict]:
    params = {
        "hoy": ahora.date().isoformat(), "minuto": ahora.hour * 60 + ahora.minute, "pph": PUNTOS_POR_HORA,
        "emails": None if emails is None else json.dumps([normalizar_email(e) for e in emails]),
        "patron": patron_like(texto), "limite": limite,
    }
    return [_con_nivel(f) for f in db.execute(_SQL_PUNTOS, params).fetchall()]


def _con_nivel(fila: sqlite3.Row) -> dict:
    jugador = dict(fila)
    jugador["nivel"] = nivel_de(jugador["puntos"])
    return jugador


def listar_jugadores(db: sqlite3.Connection, ahora: datetime, texto: str | None = None,
                     limite: int = 200) -> list[dict]:
    """Jugadores ordenados por puntos, con su nivel. `texto` filtra por nombre o email (sin tildes)."""
    return _consultar_puntos(db, ahora, texto=texto, limite=limite)


def obtener_jugador(db: sqlite3.Connection, email: str, ahora: datetime) -> dict | None:
    filas = _consultar_puntos(db, ahora, emails=[email])
    return filas[0] if filas else None


def puntos_de(db: sqlite3.Connection, emails, ahora: datetime) -> dict[str, int]:
    """Puntos solo de los emails indicados (no de todos los jugadores)."""
    emails = list(dict.fromkeys(emails))
    if not emails:
        return {}
    return {j["email"]: j["puntos"] for j in _consultar_puntos(db, ahora, emails=emails)}


def ultimos_ajustes(db: sqlite3.Connection, limite: int = 10) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT a.*, j.nombre FROM ajustes_puntos a JOIN jugadores j ON j.email = a.email "
        "ORDER BY a.id DESC LIMIT ?", (limite,),
    ).fetchall()


def ajustar_puntos(db: sqlite3.Connection, email: str, nombre: str | None, puntos, motivo: str | None,
                   ahora: datetime) -> dict:
    """Suma (o resta) puntos a mano. Si el email no es aún jugador, lo da de alta (requiere nombre).

    Si se da de alta, el resultado incluye `clave_nueva` para que el admin se la entregue al jugador.
    """
    email = normalizar_email(email)
    nombre = (nombre or "").strip()
    motivo = (motivo or "").strip() or "Ajuste manual del administrador"
    try:
        puntos = int(puntos)
    except (TypeError, ValueError):
        raise JugadorError("Los puntos deben ser un número entero.") from None

    if not email_valido(email):
        raise JugadorError("El email no tiene un formato válido.")
    if puntos == 0 or abs(puntos) > MAX_AJUSTE_PUNTOS:
        raise JugadorError(f"Indica entre 1 y {MAX_AJUSTE_PUNTOS} puntos (en negativo para restar).")
    if len(motivo) > 120:
        raise JugadorError("El motivo no puede superar los 120 caracteres.")

    clave = None
    with transaccion(db):
        actual = obtener_jugador(db, email, ahora)
        if actual is None and not nombre_valido(nombre):
            raise JugadorError("Es un jugador nuevo: indica su nombre (entre 2 y 80 caracteres).")
        if (actual["puntos"] if actual else 0) + puntos < 0:
            raise JugadorError("El jugador no puede quedarse con puntos negativos.")
        if actual is None:
            clave = registrar_jugador(db, email, nombre, ahora)
        db.execute(
            "INSERT INTO ajustes_puntos (email, puntos, motivo, creado_en) VALUES (?, ?, ?, ?)",
            (email, puntos, motivo, ahora.isoformat(timespec="seconds")),
        )
    jugador = obtener_jugador(db, email, ahora)
    jugador["clave_nueva"] = clave
    return jugador


def subir_nivel(db: sqlite3.Connection, email: str, ahora: datetime) -> dict:
    """Suma justo los puntos que le faltan al jugador para llegar al siguiente nivel."""
    jugador = obtener_jugador(db, email, ahora)
    if jugador is None:
        raise JugadorError("Ese jugador no existe.")
    nivel = jugador["nivel"]
    if nivel["siguiente"] is None:
        raise JugadorError(f"{jugador['nombre']} ya está en el nivel máximo ({nivel['nombre']}).")
    return ajustar_puntos(db, email, None, nivel["faltan"], f"Subida manual a nivel {nivel['siguiente']}", ahora)
