"""Utilidades compartidas por todas las pruebas: configuración aislada de la app y servidor real."""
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
def servidor_real(app: Flask, hilos: int = 8) -> Iterator[str]:
    """Sirve la app con waitress (el servidor de producción) en un puerto libre y devuelve su URL.

    Lo usan las pruebas de interfaz, de concurrencia y de estrés, que necesitan peticiones HTTP de verdad.
    """
    servidor = create_server(app, host="127.0.0.1", port=0, threads=hilos)
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    try:
        yield f"http://127.0.0.1:{servidor.effective_port}"
    finally:
        servidor.close()
        hilo.join(timeout=5)
