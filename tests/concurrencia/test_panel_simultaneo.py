"""Acciones del panel de administración a la vez que otras (prompt 17): varios administradores (o varias pestañas)
ajustando puntos (RN11) y el administrador cancelando un partido mientras la gente se apunta.

Las rutas del panel siempre redirigen (302), también si la operación se rechaza: el resultado se mira en la base de
datos.
"""
import pytest

from tests.ayudas import jugador
from tests.concurrencia.conftest import Persona, a_la_vez, codigos

RONDAS = 3


def admins(servidor: str, cuantos: int) -> list[Persona]:
    return [Persona(servidor).entrar_como_admin() for _ in range(cuantos)]


def ajuste(email: str, puntos: int, nombre: str = "Jugador de puntos") -> dict:
    return {"email": email, "nombre": nombre, "puntos": str(puntos), "motivo": "prueba de concurrencia"}


def saldo(db, email: str) -> int:
    """Puntos del jugador: aquí solo hay ajustes manuales (no ha jugado ningún partido)."""
    return db.execute("SELECT COALESCE(SUM(puntos), 0) FROM ajustes_puntos WHERE email = ?", (email,)).fetchone()[0]


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn11_10_restas_simultaneas_no_dejan_al_jugador_en_negativo(servidor, db, ronda):
    """Tiene 100 puntos y 10 administradores le restan 30 a la vez: solo caben 3 restas (queda con 10)."""
    email = f"puntos{ronda}@example.com"
    primero, *resto = admins(servidor, 10)
    assert primero.post("/admin/jugadores/puntos", ajuste(email, 100)).status_code == 302
    respuestas = a_la_vez([lambda a=a: a.post("/admin/jugadores/puntos", ajuste(email, -30))
                           for a in [primero, *resto]])

    assert codigos(respuestas) == {302: 10}
    restas = db.execute("SELECT COUNT(*) FROM ajustes_puntos WHERE email = ? AND puntos < 0", (email,)).fetchone()[0]
    assert (restas, saldo(db, email)) == (3, 10)


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn11_5_altas_simultaneas_del_mismo_jugador_crean_un_solo_jugador(servidor, db, ronda):
    """Si el email no es jugador, el ajuste lo da de alta: hecho 5 veces a la vez, debe quedar un jugador (con una
    sola clave) y los 5 ajustes."""
    email = f"nuevo-puntos{ronda}@example.com"
    respuestas = a_la_vez([lambda a=a: a.post("/admin/jugadores/puntos", ajuste(email, 10))
                           for a in admins(servidor, 5)])

    assert codigos(respuestas) == {302: 5}
    assert db.execute("SELECT COUNT(*) FROM jugadores WHERE email = ?", (email,)).fetchone()[0] == 1
    assert saldo(db, email) == 50


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_el_admin_cancela_un_partido_mientras_5_personas_se_apuntan(servidor, db, ronda):
    """Gane quien gane, nadie se queda apuntado a un partido cancelado después de la cancelación, ni pasa de 3."""
    codigo, _ = Persona(servidor).reservar_ok(fecha=f"2026-12-{16 + ronda}", email="titular@example.com", abierta=1)
    administrador = Persona(servidor).entrar_como_admin()
    gente = [Persona(servidor) for _ in range(5)]
    respuestas = a_la_vez(
        [lambda: administrador.post(f"/admin/cancelar/{codigo}", {})]
        + [lambda p=p, n=n: p.post(f"/partidos/{codigo}", jugador(100 * ronda + n)) for n, p in enumerate(gente)])

    assert set(codigos(respuestas)) <= {302, 422}
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "cancelada"
    aceptadas = codigos(respuestas[1:])[302]
    apuntados = db.execute("SELECT COUNT(*) FROM participantes p JOIN reservas r ON r.id = p.reserva_id "
                           "WHERE r.codigo = ?", (codigo,)).fetchone()[0]
    assert apuntados == aceptadas <= 3, "solo constan las altas aceptadas, antes de la cancelación"
    rechazos = [r.text for r in respuestas[1:] if r.status_code == 422]
    assert all("cancelado" in t or "completo" in t for t in rechazos)
    # Después, ya nadie puede apuntarse
    despues = Persona(servidor).post(f"/partidos/{codigo}", jugador(999))
    assert despues.status_code == 422
    assert "cancelado" in despues.text
