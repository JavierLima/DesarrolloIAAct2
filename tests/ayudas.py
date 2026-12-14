"""Utilidades compartidas por todas las pruebas: configuración aislada de la app y servidor real."""
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from flask import Flask
from waitress.server import create_server

from reservas import create_app
from reservas import servicios as sv

# Hora fija de las pruebas: martes 15/12/2026 a las 10:00. Con ella, los resultados no dependen del día en que se
# ejecutan (la app compara las reservas con la hora actual: franjas pasadas, antelación, plazo de cancelación).
AHORA = datetime(2026, 12, 15, 10, 0)
HOY = AHORA.date()
MANANA = date(2026, 12, 16)

# Horas en minutos desde medianoche, como las guarda la app
H09, H10, H11, H21 = 9 * 60, 10 * 60, 11 * 60, 21 * 60


def formulario(**cambios) -> dict:
    """Datos de un formulario de reserva válido (como los envía el navegador: todo texto).

    Por defecto: pista 1, mañana de 10:00 a 11:00, a nombre de Ana Pérez.
    """
    datos = {"pista": 1, "fecha": MANANA.isoformat(), "inicio": H10, "duracion": 60,
             "nombre": "Ana Pérez", "email": "ana@example.com", "telefono": "600111222"}
    datos.update(cambios)
    return {campo: str(valor) for campo, valor in datos.items() if valor is not None}


def jugador(numero: int, **cambios) -> dict:
    """Formulario para apuntarse a un partido: Jugador N, jN@example.com."""
    datos = {"nombre": f"Jugador {numero}", "email": f"j{numero}@example.com", "telefono": "600000000"}
    datos.update(cambios)
    return datos


def reservar(db, ahora: datetime = AHORA, clave: str | None = None, identificado: bool = True, **cambios):
    """Crea una reserva con la lógica de negocio real y devuelve (código, clave nueva o None).

    `identificado=True` por defecto (como un navegador que ya usó la clave), para que las pruebas que no tratan
    de la clave de jugador puedan hacer varias reservas con el mismo email.
    """
    return sv.crear_reserva(db, sv.validar_datos(formulario(**cambios)), ahora, clave, identificado)


def config_prueba(directorio: Path, **cambios) -> dict:
    """Configuración aislada: base de datos temporal, sin datos de demo, sin log en disco y hora fija."""
    config = {
        "TESTING": True,
        "DATABASE": str(directorio / "reservas.sqlite3"),
        "DATOS_DEMO": False,
        "LOG_ARCHIVO": None,
        "SECRET_KEY": "clave-de-pruebas",
        "ADMIN_PASSWORD": "admin-pruebas",
        "AHORA": AHORA,
    }
    config.update(cambios)
    return config


def crear_app(directorio: Path, **cambios) -> Flask:
    return create_app(config_prueba(directorio, **cambios))


@contextmanager
def servidor_real(app: Flask, hilos: int = 8, **opciones) -> Iterator[str]:
    """Sirve la app con waitress (el servidor de producción) en un puerto libre y devuelve su URL.

    Lo usan las pruebas de interfaz, de concurrencia y de estrés, que necesitan peticiones HTTP de verdad.
    `opciones` pasa otros ajustes a waitress (p. ej. `connection_limit`, en el estrés).
    """
    servidor = create_server(app, host="127.0.0.1", port=0, threads=hilos, **opciones)
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    try:
        yield f"http://127.0.0.1:{servidor.effective_port}"
    finally:
        servidor.close()
        hilo.join(timeout=5)


# --------------------------------------------------------------------------- invariantes en SQL


def se_solapan(a_inicio: int, a_duracion: int, b_inicio: int, b_duracion: int) -> bool:
    return a_inicio < b_inicio + b_duracion and b_inicio < a_inicio + a_duracion


def comprobar_invariantes(db: sqlite3.Connection) -> None:
    """Lo que debe cumplirse siempre, pase lo que pase con las peticiones simultáneas o la carga (RN1, RN4, RN8,
    RN9 y franjas ocupadas). SQL propio, independiente del código de la app."""
    activas = db.execute("SELECT * FROM reservas WHERE estado = 'activa'").fetchall()
    for i, a in enumerate(activas):
        for b in activas[i + 1:]:
            if a["pista"] == b["pista"] and a["fecha"] == b["fecha"]:
                assert not se_solapan(a["inicio"], a["duracion"], b["inicio"], b["duracion"]), ("RN1", dict(a), dict(b))

    maximo = db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM reservas WHERE estado = 'activa' "
                        "GROUP BY email, fecha)").fetchone()[0]
    assert (maximo or 0) <= 2, "RN4"

    # RN8: las reservas y los partidos de cada email no coinciden en el tiempo
    compromisos = db.execute(
        "SELECT email, fecha, inicio, duracion FROM reservas WHERE estado = 'activa' "
        "UNION ALL SELECT p.email, r.fecha, r.inicio, r.duracion FROM participantes p "
        "JOIN reservas r ON r.id = p.reserva_id WHERE r.estado = 'activa'").fetchall()
    for i, a in enumerate(compromisos):
        for b in compromisos[i + 1:]:
            if a["email"] == b["email"] and a["fecha"] == b["fecha"]:
                assert not se_solapan(a["inicio"], a["duracion"], b["inicio"], b["duracion"]), ("RN8", dict(a), dict(b))

    maximo = db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM participantes GROUP BY reserva_id)").fetchone()[0]
    assert (maximo or 0) <= 3, "RN9: el titular más 3 apuntados"

    esperadas = {(r["pista"], r["fecha"], m)
                 for r in activas for m in range(r["inicio"], r["inicio"] + r["duracion"], 30)}
    reales = {tuple(f) for f in db.execute("SELECT pista, fecha, minuto FROM ocupaciones")}
    assert reales == esperadas, "las franjas ocupadas no son las de las reservas activas"
