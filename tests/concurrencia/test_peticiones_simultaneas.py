"""Peticiones simultáneas: las reglas de negocio se cumplen aunque muchas personas actúen a la vez (objetivo O5).

Cada escenario se repite en varias rondas (otra fecha u otra franja) para dar más ocasiones a una carrera.
Resultados aceptables de cada petición: 302 (aceptada) o 422 (rechazada con su motivo). Un 503 («servicio ocupado»,
cuando SQLite sigue bloqueada tras 10 s) o un 500 hacen fallar la prueba: con estas pocas peticiones no deberían
aparecer (decisión D45).
"""
from datetime import timedelta

import pytest

from tests.ayudas import H10, MANANA, jugador, se_solapan
from tests.concurrencia.conftest import Persona, a_la_vez, codigos

RONDAS = 3


def dia(ronda: int) -> str:
    """Una fecha distinta por ronda (mañana, pasado mañana...), dentro de los 14 días de antelación."""
    return (MANANA + timedelta(days=ronda)).isoformat()


def personas(servidor: str, cuantas: int) -> list[Persona]:
    return [Persona(servidor) for _ in range(cuantas)]


def contacto(n: int) -> dict:
    return {"nombre": f"Persona {n}", "email": f"p{n}@example.com"}


def solo_aceptadas_o_rechazadas(respuestas) -> None:
    inesperadas = {c: n for c, n in codigos(respuestas).items() if c not in (302, 422)}
    assert not inesperadas, f"Respuestas inesperadas (ni 302 ni 422): {inesperadas}"


@pytest.fixture
def ana(servidor):
    """Ana ya es jugadora: devuelve su clave (su primera reserva es dentro de 10 días, lejos de las pruebas)."""
    _, clave = Persona(servidor).reservar_ok(fecha=(MANANA + timedelta(days=10)).isoformat())
    assert clave
    return clave


# =========================================================================== RN1: una pista, una reserva


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn1_de_20_personas_que_reservan_la_misma_franja_a_la_vez_solo_gana_una(servidor, db, ronda):
    gente = personas(servidor, 20)
    respuestas = a_la_vez([lambda p=p, n=n: p.reservar(fecha=dia(ronda), **contacto(n))
                           for n, p in enumerate(gente)])

    assert codigos(respuestas) == {302: 1, 422: 19}
    assert all("acaba de ser reservada" in r.text for r in respuestas if r.status_code == 422)
    ganadora = next(n for n, r in enumerate(respuestas) if r.status_code == 302)
    guardadas = db.execute("SELECT email FROM reservas WHERE fecha = ?", (dia(ronda),)).fetchall()
    assert [f["email"] for f in guardadas] == [f"p{ganadora}@example.com"]


# Franjas de la misma pista que se solapan en parte unas con otras (inicio en minutos, duración)
FRANJAS_SOLAPADAS = [(540, 90), (570, 60), (600, 60), (600, 90), (630, 60), (660, 60), (660, 90), (690, 60)]


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn1_de_reservas_que_se_solapan_en_parte_solo_se_aceptan_las_compatibles(servidor, db, ronda):
    gente = personas(servidor, len(FRANJAS_SOLAPADAS))
    respuestas = a_la_vez([lambda p=p, n=n, f=f: p.reservar(fecha=dia(ronda), inicio=f[0], duracion=f[1],
                                                            **contacto(n))
                           for n, (p, f) in enumerate(zip(gente, FRANJAS_SOLAPADAS, strict=True))])

    solo_aceptadas_o_rechazadas(respuestas)
    aceptadas = [f for f, r in zip(FRANJAS_SOLAPADAS, respuestas, strict=True) if r.status_code == 302]
    rechazadas = [f for f, r in zip(FRANJAS_SOLAPADAS, respuestas, strict=True) if r.status_code == 422]
    assert aceptadas, "alguna tenía que ganar"
    # Las aceptadas no se solapan entre sí (también lo comprueba el fixture db) y cada rechazo tiene su motivo:
    # se solapa con alguna aceptada. Si no, la app habría rechazado una reserva válida.
    for rechazada in rechazadas:
        assert any(se_solapan(*rechazada, *aceptada) for aceptada in aceptadas), rechazada
    assert db.execute("SELECT COUNT(*) FROM reservas WHERE fecha = ?", (dia(ronda),)).fetchone()[0] == len(aceptadas)


def test_reservas_simultaneas_de_franjas_libres_distintas_se_aceptan_todas(servidor, db):
    """Sin conflicto no hay rechazo: 3 pistas × 6 horas a la vez, cada una de una persona distinta."""
    franjas = [(pista, hora * 60) for pista in (1, 2, 3) for hora in range(12, 18)]
    gente = personas(servidor, len(franjas))
    respuestas = a_la_vez([lambda p=p, n=n, f=f: p.reservar(pista=f[0], inicio=f[1], **contacto(n))
                           for n, (p, f) in enumerate(zip(gente, franjas, strict=True))])

    assert codigos(respuestas) == {302: len(franjas)}
    assert db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == len(franjas)


# =========================================================================== RN4 y RN8: una misma persona


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn4_una_persona_que_pide_6_reservas_del_mismo_dia_a_la_vez_solo_consigue_2(servidor, db, ana, ronda):
    """Desde 6 dispositivos con su clave, a horas distintas que no coinciden (para que no entre en juego RN8)."""
    horas = [h * 60 for h in range(12, 18)]
    gente = personas(servidor, len(horas))
    respuestas = a_la_vez([lambda p=p, h=h: p.reservar(fecha=dia(ronda), inicio=h, clave=ana)
                           for p, h in zip(gente, horas, strict=True)])

    assert codigos(respuestas) == {302: 2, 422: 4}
    assert all("máximo permitido" in r.text for r in respuestas if r.status_code == 422)
    assert db.execute("SELECT COUNT(*) FROM reservas WHERE email = 'ana@example.com' AND fecha = ?",
                      (dia(ronda),)).fetchone()[0] == 2


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn8_una_persona_que_reserva_3_pistas_a_la_misma_hora_a_la_vez_solo_consigue_una(servidor, db, ana, ronda):
    # 10:00–11:30, 10:30–11:30 y 11:00–12:00: cada una coincide con las otras dos
    franjas = [(1, 600, 90), (2, 630, 60), (3, 660, 60)]
    gente = personas(servidor, len(franjas))
    respuestas = a_la_vez([lambda p=p, f=f: p.reservar(fecha=dia(ronda), pista=f[0], inicio=f[1], duracion=f[2],
                                                       clave=ana)
                           for p, f in zip(gente, franjas, strict=True)])

    assert codigos(respuestas) == {302: 1, 422: 2}
    assert all("No se pueden reservar dos pistas a la vez" in r.text for r in respuestas if r.status_code == 422)


# =========================================================================== RN12: clave de jugador


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn12_un_email_nuevo_desde_5_navegadores_a_la_vez_solo_recibe_una_clave(servidor, db, ronda):
    """La primera reserva de un email nuevo no pide clave; en cuanto existe, las demás deben pedirla."""
    email = f"nuevo{ronda}@example.com"
    gente = personas(servidor, 5)
    respuestas = a_la_vez([lambda p=p, h=h: p.reservar(fecha=dia(ronda), inicio=h * 60, email=email)
                           for p, h in zip(gente, range(12, 17), strict=True)])

    assert codigos(respuestas) == {302: 1, 422: 4}
    assert all("escribe tu clave de jugador" in r.text for r in respuestas if r.status_code == 422)
    assert db.execute("SELECT COUNT(*) FROM jugadores WHERE email = ?", (email,)).fetchone()[0] == 1
    # Solo el navegador que ganó ve la clave nueva en su confirmación
    ganadora, respuesta = next((p, r) for p, r in zip(gente, respuestas, strict=True) if r.status_code == 302)
    assert "clave-nueva" in ganadora.get(respuesta.headers["Location"]).text


# =========================================================================== RN9: partidos abiertos


def partido(servidor: str, ronda: int, pista: int = 1, email: str = "titular@example.com") -> str:
    """Crea un partido abierto (titular + 3 plazas libres) y devuelve su código."""
    codigo, _ = Persona(servidor).reservar_ok(fecha=dia(ronda), pista=pista, email=email, abierta=1)
    return codigo


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn9_de_10_personas_que_se_apuntan_a_la_vez_solo_entran_3(servidor, db, ronda):
    codigo = partido(servidor, ronda)
    gente = personas(servidor, 10)
    respuestas = a_la_vez([lambda p=p, n=n: p.post(f"/partidos/{codigo}", jugador(100 * ronda + n))
                           for n, p in enumerate(gente)])

    assert codigos(respuestas) == {302: 3, 422: 7}
    assert all("ya está completo" in r.text for r in respuestas if r.status_code == 422)
    assert db.execute("SELECT COUNT(*) FROM participantes p JOIN reservas r ON r.id = p.reserva_id "
                      "WHERE r.codigo = ?", (codigo,)).fetchone()[0] == 3


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_rn8_una_persona_que_se_apunta_a_3_partidos_a_la_misma_hora_solo_entra_en_uno(servidor, db, ana, ronda):
    codigos_partidos = [partido(servidor, ronda, pista=pista, email=f"titular{pista}@example.com")
                        for pista in (1, 2, 3)]
    gente = personas(servidor, 3)
    datos = {"nombre": "Ana Pérez", "email": "ana@example.com", "telefono": "600111222", "clave": ana}
    respuestas = a_la_vez([lambda p=p, c=c: p.post(f"/partidos/{c}", datos)
                           for p, c in zip(gente, codigos_partidos, strict=True)])

    assert codigos(respuestas) == {302: 1, 422: 2}
    assert all("coincide con este horario" in r.text for r in respuestas if r.status_code == 422)


@pytest.mark.parametrize("ronda", range(5))
def test_rn8_reservar_una_pista_y_apuntarse_a_un_partido_a_la_misma_hora_a_la_vez_solo_sale_uno(
        servidor, db, ana, ronda):
    codigo = partido(servidor, ronda, pista=1)
    reserva, apuntarse = personas(servidor, 2)
    datos = {"nombre": "Ana Pérez", "email": "ana@example.com", "telefono": "600111222", "clave": ana}
    respuestas = a_la_vez([lambda: reserva.reservar(fecha=dia(ronda), pista=2, inicio=H10, clave=ana),
                           lambda: apuntarse.post(f"/partidos/{codigo}", datos)])

    assert codigos(respuestas) == {302: 1, 422: 1}


# =========================================================================== cancelar y salir a la vez


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_una_reserva_cancelada_5_veces_a_la_vez_se_cancela_una_sola_vez(servidor, db, ana, ronda):
    codigo, _ = Persona(servidor).reservar_ok(fecha=dia(ronda), clave=ana)
    gente = personas(servidor, 5)
    datos = {"codigo": codigo, "email": "ana@example.com", "clave": ana}
    respuestas = a_la_vez([lambda p=p: p.post("/cancelar", datos) for p in gente])

    assert codigos(respuestas) == {302: 1, 422: 4}
    assert all("ya estaba cancelada" in r.text for r in respuestas if r.status_code == 422)
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "cancelada"


@pytest.mark.parametrize("ronda", range(5))
def test_cancelar_y_reservar_la_misma_franja_a_la_vez_deja_la_base_de_datos_coherente(servidor, db, ana, ronda):
    """Si la nueva reserva entra, es porque la cancelación ya había liberado la franja (nunca dos activas)."""
    codigo, _ = Persona(servidor).reservar_ok(fecha=dia(ronda), clave=ana)
    cancela, reserva = personas(servidor, 2)
    respuestas = a_la_vez([
        lambda: cancela.post("/cancelar", {"codigo": codigo, "email": "ana@example.com", "clave": ana}),
        lambda: reserva.reservar(fecha=dia(ronda), **contacto(ronda)),
    ])

    assert respuestas[0].status_code == 302, "la cancelación no compite con nadie: siempre debe salir"
    assert respuestas[1].status_code in (302, 422)
    activas = db.execute("SELECT email FROM reservas WHERE fecha = ? AND estado = 'activa'", (dia(ronda),)).fetchall()
    assert [f["email"] for f in activas] == ([f"p{ronda}@example.com"] if respuestas[1].status_code == 302 else [])


@pytest.mark.parametrize("ronda", range(RONDAS))
def test_si_alguien_sale_de_un_partido_completo_mientras_5_intentan_entrar_entra_como_mucho_uno(servidor, db, ronda):
    codigo = partido(servidor, ronda)
    apuntados = personas(servidor, 3)
    for n, p in enumerate(apuntados):
        assert p.post(f"/partidos/{codigo}", jugador(n)).status_code == 302
    # El primer apuntado (su navegador ya está identificado) sale mientras otros 5 intentan entrar
    aspirantes = personas(servidor, 5)
    respuestas = a_la_vez(
        [lambda: apuntados[0].post(f"/partidos/{codigo}/salir", {"email": "j0@example.com"})]
        + [lambda p=p, n=n: p.post(f"/partidos/{codigo}", jugador(10 + n)) for n, p in enumerate(aspirantes)])

    solo_aceptadas_o_rechazadas(respuestas)
    emails = {f[0] for f in db.execute("SELECT p.email FROM participantes p JOIN reservas r ON r.id = p.reserva_id "
                                       "WHERE r.codigo = ?", (codigo,))}
    assert "j0@example.com" not in emails, "salir no compite con nadie: siempre debe salir"
    # Si las altas llegan antes que la salida, el partido aún está completo y no entra nadie: 0 o 1.
    entran = codigos(respuestas[1:])[302]
    assert entran <= 1
    assert len(emails) == 2 + entran
