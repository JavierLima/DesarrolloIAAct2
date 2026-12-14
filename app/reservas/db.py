"""Acceso a la base de datos SQLite y migraciones numeradas del esquema.

Cada versión del esquema tiene su función de migración en MIGRACIONES. Al arrancar se detecta la versión
de la base de datos (PRAGMA user_version) y se aplican, en orden y cada una en su transacción, las que
falten. Una base de datos nueva pasa por todas.
"""
import sqlite3

from flask import Flask, current_app, g

from .servicios.comun import normalizar_texto, transaccion

VERSION_ESQUEMA = 4


def conectar(ruta: str) -> sqlite3.Connection:
    """Conexión en modo autocommit: las transacciones se abren explícitamente con `transaccion()`.

    `timeout=10`: si otra petición está escribiendo, espera hasta 10 s antes de dar «database is locked».
    """
    conexion = sqlite3.connect(ruta, timeout=10, isolation_level=None)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    # lower() de SQLite solo entiende ASCII; esta función normaliza sin tildes ni mayúsculas (migración v4)
    conexion.create_function("normalizar", 1, normalizar_texto, deterministic=True)
    return conexion


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = conectar(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None) -> None:
    conexion = g.pop("db", None)
    if conexion is not None:
        conexion.close()


def _ejecutar(db: sqlite3.Connection, sentencias: list[str]) -> None:
    # No se usa executescript(): haría COMMIT y rompería la transacción de la migración.
    for sentencia in sentencias:
        db.execute(sentencia)


def _tablas(db: sqlite3.Connection) -> set[str]:
    return {f[0] for f in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def _columnas(db: sqlite3.Connection, tabla: str) -> set[str]:
    return {fila[1] for fila in db.execute(f"PRAGMA table_info({tabla})")}  # noqa: S608 (nombre fijo)


# --------------------------------------------------------------------------- migraciones


def _v2_reservas_por_minutos(db: sqlite3.Connection) -> None:
    """v1: reservas de 1 h con columna `hora`. v2: `inicio` en minutos, `duracion` y tabla de ocupaciones.

    En una base de datos nueva simplemente crea las tablas de la v2.
    """
    hay_v1 = "reservas" in _tablas(db)
    if hay_v1:
        db.execute("ALTER TABLE reservas RENAME TO reservas_v1")
    _ejecutar(db, [
        """CREATE TABLE reservas (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo       TEXT    NOT NULL UNIQUE,
            pista        INTEGER NOT NULL,
            fecha        TEXT    NOT NULL,              -- AAAA-MM-DD
            inicio       INTEGER NOT NULL,              -- minutos desde medianoche (18:30 -> 1110)
            duracion     INTEGER NOT NULL CHECK (duracion IN (60, 90)),
            nombre       TEXT    NOT NULL,
            email        TEXT    NOT NULL,
            telefono     TEXT    NOT NULL,
            estado       TEXT    NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa', 'cancelada')),
            creada_en    TEXT    NOT NULL,
            cancelada_en TEXT
        )""",
        # Una fila por cada media hora ocupada por una reserva activa. La clave primaria
        # garantiza que dos reservas no se solapen en la misma pista.
        """CREATE TABLE ocupaciones (
            pista      INTEGER NOT NULL,
            fecha      TEXT    NOT NULL,
            minuto     INTEGER NOT NULL,
            reserva_id INTEGER NOT NULL REFERENCES reservas (id) ON DELETE CASCADE,
            PRIMARY KEY (pista, fecha, minuto)
        )""",
    ])
    if hay_v1:
        db.execute(
            "INSERT INTO reservas (id, codigo, pista, fecha, inicio, duracion, nombre, email, telefono, "
            "estado, creada_en, cancelada_en) "
            "SELECT id, codigo, pista, fecha, hora * 60, 60, nombre, email, telefono, estado, creada_en, "
            "cancelada_en FROM reservas_v1"
        )
        for desfase in (0, 30):
            db.execute(
                "INSERT INTO ocupaciones (pista, fecha, minuto, reserva_id) "
                "SELECT pista, fecha, inicio + ?, id FROM reservas WHERE estado = 'activa'", (desfase,)
            )
        # Los índices antiguos se fueron con la tabla renombrada: se crean después de borrarla.
        db.execute("DROP TABLE reservas_v1")
    _ejecutar(db, [
        "CREATE INDEX IF NOT EXISTS ix_reservas_email ON reservas (email)",
        "CREATE INDEX IF NOT EXISTS ix_reservas_fecha ON reservas (fecha)",
        "CREATE INDEX IF NOT EXISTS ix_ocupaciones_reserva ON ocupaciones (reserva_id)",
    ])


def _v3_partidos_y_jugadores(db: sqlite3.Connection) -> None:
    """Partidos abiertos, jugadores y ajustes de puntos."""
    _ejecutar(db, [
        "ALTER TABLE reservas ADD COLUMN abierta INTEGER NOT NULL DEFAULT 0",  # 1: partido abierto
        # Jugadores identificados por su email (no hay cuentas de usuario).
        """CREATE TABLE IF NOT EXISTS jugadores (
            email     TEXT PRIMARY KEY,
            nombre    TEXT NOT NULL,
            creado_en TEXT NOT NULL
        )""",
        # Personas que se apuntan a un partido abierto (además de quien reservó la pista).
        """CREATE TABLE IF NOT EXISTS participantes (
            reserva_id INTEGER NOT NULL REFERENCES reservas (id) ON DELETE CASCADE,
            email      TEXT    NOT NULL,
            nombre     TEXT    NOT NULL,
            telefono   TEXT    NOT NULL,
            unido_en   TEXT    NOT NULL,
            PRIMARY KEY (reserva_id, email)
        )""",
        # Puntos sumados (o restados) a mano por un administrador, con el motivo.
        """CREATE TABLE IF NOT EXISTS ajustes_puntos (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            email     TEXT    NOT NULL REFERENCES jugadores (email),
            puntos    INTEGER NOT NULL,
            motivo    TEXT    NOT NULL,
            creado_en TEXT    NOT NULL
        )""",
        "CREATE INDEX IF NOT EXISTS ix_participantes_email ON participantes (email)",
        "CREATE INDEX IF NOT EXISTS ix_ajustes_email ON ajustes_puntos (email)",
        # Da de alta como jugador a cada email que ya tuviera reservas.
        "INSERT OR IGNORE INTO jugadores (email, nombre, creado_en) "
        "SELECT email, nombre, MIN(creada_en) FROM reservas GROUP BY email",
    ])


def _v4_claves_y_busqueda(db: sqlite3.Connection) -> None:
    """Clave de jugador (solo su hash), columnas de búsqueda ya normalizadas y vista con los apuntados.

    Los jugadores que ya existían se quedan sin clave: el admin se la genera desde el panel.
    """
    _ejecutar(db, [
        "ALTER TABLE jugadores ADD COLUMN clave_hash TEXT",
        "ALTER TABLE jugadores ADD COLUMN busqueda TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE reservas ADD COLUMN busqueda TEXT NOT NULL DEFAULT ''",
        "UPDATE jugadores SET busqueda = normalizar(nombre) || char(31) || normalizar(email)",
        "UPDATE reservas SET busqueda = normalizar(nombre) || char(31) || normalizar(email)",
        # Reserva + cuántas personas se han apuntado (sin contar a quien reservó).
        """CREATE VIEW IF NOT EXISTS reservas_con_apuntados AS
           SELECT r.*, (SELECT COUNT(*) FROM participantes p WHERE p.reserva_id = r.id) AS apuntados
             FROM reservas r""",
    ])


MIGRACIONES = {
    2: _v2_reservas_por_minutos,
    3: _v3_partidos_y_jugadores,
    4: _v4_claves_y_busqueda,
}


def version_actual(db: sqlite3.Connection) -> int:
    """Versión del esquema. Las bases de datos antiguas no guardaban user_version: se deduce de las columnas."""
    if "reservas" not in _tablas(db):
        return 0
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version:
        return version
    columnas = _columnas(db, "reservas")
    if "hora" in columnas:
        return 1
    return 2 if "abierta" not in columnas else 3


def init_db() -> None:
    db = get_db()
    # WAL: los lectores no bloquean al que escribe (menos errores «database is locked»).
    db.execute("PRAGMA journal_mode = WAL")
    version = version_actual(db)
    for destino in range(max(version, 1) + 1, VERSION_ESQUEMA + 1):
        with transaccion(db):
            MIGRACIONES[destino](db)
            db.execute(f"PRAGMA user_version = {int(destino)}")
            current_app.logger.info("Base de datos migrada a la versión %d del esquema.", destino)


def init_app(app: Flask) -> None:
    app.teardown_appcontext(close_db)
