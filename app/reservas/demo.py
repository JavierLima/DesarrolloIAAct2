"""Datos de demostración: reservas ficticias alrededor de la fecha actual.

Se cargan solos la primera vez que arranca la app con la base de datos vacía
(se desactiva con DATOS_DEMO=0) y se pueden regenerar con:  flask --app main demo --reiniciar
"""
import random
from datetime import datetime, timedelta

import click
from flask import Flask, current_app
from flask.cli import with_appcontext

from . import servicios as sv
from .db import get_db

# Personas inventadas (no corresponden a nadie real); el dominio example.com está reservado para ejemplos.
PERSONAS = [
    ("Lucía Martín", "lucia.martin"), ("Hugo Sánchez", "hugo.sanchez"), ("Martina Gómez", "martina.gomez"),
    ("Pablo Ruiz", "pablo.ruiz"), ("Sofía Díaz", "sofia.diaz"), ("Daniel Moreno", "daniel.moreno"),
    ("Valeria Muñoz", "valeria.munoz"), ("Álvaro Romero", "alvaro.romero"), ("Julia Navarro", "julia.navarro"),
    ("Mario Torres", "mario.torres"), ("Carla Gil", "carla.gil"), ("Adrián Vázquez", "adrian.vazquez"),
    ("Paula Serrano", "paula.serrano"), ("Diego Molina", "diego.molina"), ("Elena Castro", "elena.castro"),
    ("Javier Ortiz", "javier.ortiz"), ("Irene Rubio", "irene.rubio"), ("Sergio Marín", "sergio.marin"),
]
EMAIL_DEMO = "demo@example.com"
# Clave de jugador fija del usuario de demostración (es pública: solo vale para los datos de ejemplo).
CLAVE_DEMO = "DEMO-2026"
# Puntos que el club asignó a mano a algunos jugadores (p. ej. tras una prueba de nivel)
AJUSTES_DEMO = [
    ("martina.gomez", 450, "Jugadora federada: nivel asignado al darse de alta"),
    ("pablo.ruiz", 300, "Prueba de nivel con el monitor"),
    ("diego.molina", 160, "Prueba de nivel con el monitor"),
    ("elena.castro", 80, "Viene de otro club"),
]
PROB_ABIERTA = 0.3
DIAS_PASADOS = 10
DIAS_FUTUROS = 10


def _telefono(usuario: str) -> str:
    """Teléfono inventado pero estable para cada persona."""
    return "6" + str(int.from_bytes(usuario.encode(), "big") % 90_000_000 + 10_000_000)


def _probabilidad(fecha, minuto: int) -> float:
    """Más demanda por la tarde y en fin de semana."""
    base = 0.55 if minuto >= 17 * 60 else 0.25
    if fecha.weekday() >= 5:
        base += 0.2
    return base


PATRON_DEMO = "%@example.com"


def cargar_demo(db, ahora: datetime, semilla: int = 2026) -> int:
    """Inserta reservas ficticias que cumplen las reglas de negocio. Devuelve cuántas ha creado.

    Respeta las reservas que ya existan (no las pisa). Todo va en una sola transacción.
    """
    with sv.transaccion(db):
        creadas = _cargar(db, ahora, semilla)
        asegurar_clave_demo(db)
    return creadas


def asegurar_clave_demo(db) -> None:
    """Pone la clave conocida al usuario de demostración (también si venía de una versión sin claves)."""
    db.execute("UPDATE jugadores SET clave_hash = ? WHERE email = ? AND clave_hash IS NOT ?",
               (sv.hash_clave(CLAVE_DEMO), EMAIL_DEMO, sv.hash_clave(CLAVE_DEMO)))


def _cargar(db, ahora: datetime, semilla: int) -> int:
    rng = random.Random(semilla)
    hoy = ahora.date()
    creadas = 0

    # Reservas fijas del usuario de demostración, para probar «Mis reservas» y la cancelación.
    manana = hoy + timedelta(days=1)
    ocupadas_manana = sv.ocupacion_dia(db, manana)
    for pista, inicio, duracion, abierta in ((1, 19 * 60, 90, True), (3, 11 * 60, 60, False)):
        if sv.cabe(ocupadas_manana, pista, inicio, duracion):
            sv.insertar_reserva(db, sv.DatosReserva(pista, manana, inicio, duracion, "Usuario Demo",
                                                    EMAIL_DEMO, "600 000 000", abierta), ahora - timedelta(days=1))
            creadas += 1

    for desfase in range(-DIAS_PASADOS, DIAS_FUTUROS + 1):
        fecha = hoy + timedelta(days=desfase)
        ocupadas = sv.ocupacion_dia(db, fecha)
        # Intervalos [inicio, fin) en los que cada email ya juega ese día (reservas y partidos a los que
        # se apuntó): una persona no puede estar en dos pistas a la vez. `propias` cuenta sus reservas
        # para no superar el máximo diario.
        agenda: dict[str, list[tuple[int, int]]] = {}
        propias: dict[str, int] = {}
        for pista in sv.PISTAS:
            minuto = sv.APERTURA
            while minuto < sv.CIERRE:
                duracion = rng.choice(sv.DURACIONES)
                if rng.random() > _probabilidad(fecha, minuto) or not sv.cabe(ocupadas, pista, minuto, duracion):
                    minuto += sv.PASO
                    continue
                nombre, usuario = rng.choice(PERSONAS)
                email = f"{usuario}@example.com"
                fin = minuto + duracion
                suyas = agenda.setdefault(email, [])
                if propias.get(email, 0) >= sv.MAX_RESERVAS_DIA_POR_EMAIL or _coincide(suyas, minuto, fin):
                    minuto += sv.PASO
                    continue
                cancelada = rng.random() < 0.08
                abierta = rng.random() < PROB_ABIERTA
                datos = sv.DatosReserva(pista, fecha, minuto, duracion, nombre, email, _telefono(usuario), abierta)
                creada_en = min(sv.momento_inicio(fecha, minuto) - timedelta(days=rng.randint(1, 6),
                                                                            hours=rng.randint(0, 12)), ahora)
                codigo, _ = sv.insertar_reserva(db, datos, creada_en,
                                                estado="cancelada" if cancelada else "activa")
                creadas += 1
                if not cancelada:
                    suyas.append((minuto, fin))
                    propias[email] = propias.get(email, 0) + 1
                    if abierta:
                        # Los partidos pasados se llenaron; los futuros aún tienen plazas libres.
                        pasado = sv.franja_pasada(fecha, minuto, ahora)
                        _apuntar_demo(db, rng, codigo, agenda, minuto, fin, creada_en,
                                      sv.PLAZAS_PARTIDO - 1 if pasado else rng.randint(0, 2))
                    for m in sv.medias_horas(minuto, duracion):
                        ocupadas[(pista, m)] = True
                    minuto = fin
                else:
                    minuto += sv.PASO
    _ajustes_demo(db, ahora)
    return creadas


def _coincide(intervalos: list[tuple[int, int]], inicio: int, fin: int) -> bool:
    return any(i < fin and inicio < f for i, f in intervalos)


def _apuntar_demo(db, rng: random.Random, codigo: str, agenda: dict, inicio: int, fin: int,
                  creada_en: datetime, cuantos: int) -> None:
    """Apunta a `cuantos` personas libres a esa hora al partido abierto `codigo`."""
    reserva = sv.obtener_reserva(db, codigo)
    candidatos = [p for p in PERSONAS if f"{p[1]}@example.com" != reserva["email"]]
    rng.shuffle(candidatos)
    for nombre, usuario in candidatos:
        if cuantos == 0:
            break
        email = f"{usuario}@example.com"
        if _coincide(agenda.setdefault(email, []), inicio, fin):
            continue
        unido_en = creada_en + timedelta(hours=rng.randint(1, 20))
        db.execute(
            "INSERT INTO participantes (reserva_id, email, nombre, telefono, unido_en) VALUES (?, ?, ?, ?, ?)",
            (reserva["id"], email, nombre, _telefono(usuario), unido_en.isoformat(timespec="seconds")),
        )
        sv.registrar_jugador(db, email, nombre, unido_en)
        agenda[email].append((inicio, fin))
        cuantos -= 1


def _ajustes_demo(db, ahora: datetime) -> None:
    for usuario, puntos, motivo in AJUSTES_DEMO:
        email = f"{usuario}@example.com"
        nombre = next(n for n, u in PERSONAS if u == usuario)
        sv.registrar_jugador(db, email, nombre, ahora - timedelta(days=30))
        db.execute("INSERT INTO ajustes_puntos (email, puntos, motivo, creado_en) VALUES (?, ?, ?, ?)",
                   (email, puntos, motivo, (ahora - timedelta(days=30)).isoformat(timespec="seconds")))


def cargar_si_vacia(ahora: datetime) -> None:
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == 0:
        n = cargar_demo(db, ahora)
        current_app.logger.info("Cargadas %d reservas de demostración.", n)
    else:
        with sv.transaccion(db):
            asegurar_clave_demo(db)


@click.command("demo")
@with_appcontext
@click.option("--reiniciar", is_flag=True,
              help="Borra las reservas de demostración (@example.com) antes de cargarlas de nuevo. "
                   "Las reservas reales se conservan.")
def comando_demo(reiniciar: bool) -> None:
    """Carga reservas de demostración."""
    from .utils import ahora

    db = get_db()
    if reiniciar:
        with sv.transaccion(db):
            db.execute("DELETE FROM ocupaciones WHERE reserva_id IN (SELECT id FROM reservas WHERE email LIKE ?)",
                       (PATRON_DEMO,))
            db.execute("DELETE FROM participantes WHERE email LIKE ? OR reserva_id IN "
                       "(SELECT id FROM reservas WHERE email LIKE ?)", (PATRON_DEMO, PATRON_DEMO))
            borradas = db.execute("DELETE FROM reservas WHERE email LIKE ?", (PATRON_DEMO,)).rowcount
            db.execute("DELETE FROM ajustes_puntos WHERE email LIKE ?", (PATRON_DEMO,))
            db.execute("DELETE FROM jugadores WHERE email LIKE ?", (PATRON_DEMO,))
        click.echo(f"Borradas {borradas} reservas de demostración (las demás se conservan).")
    elif db.execute("SELECT COUNT(*) FROM reservas WHERE email LIKE ?", (PATRON_DEMO,)).fetchone()[0]:
        raise click.ClickException("Ya hay datos de demostración. Usa --reiniciar para regenerarlos.")
    click.echo(f"Cargadas {cargar_demo(db, ahora())} reservas de demostración.")


def init_app(app: Flask) -> None:
    app.cli.add_command(comando_demo)
