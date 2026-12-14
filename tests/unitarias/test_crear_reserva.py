"""Crear reservas (F1): RF3, RF4, RF17 y las reglas RN1–RN4, RN7, RN8 y RN12.

Hora fija: martes 15/12/2026 a las 10:00. Por defecto se reserva la pista 1 mañana de 10:00 a 11:00.
"""
import hashlib
import re
from datetime import timedelta

import pytest

from reservas import servicios as sv
from tests.ayudas import AHORA, H10, H11, H21, HOY, MANANA, jugador, reservar

# --------------------------------------------------------------------------- RF4: código de reserva


def test_una_reserva_valida_devuelve_un_codigo_con_el_formato_esperado(db):
    codigo, _ = reservar(db)
    assert re.fullmatch(r"PR-[A-Z0-9]{6}", codigo)


def test_el_codigo_no_usa_caracteres_que_se_confunden(db):
    """El código se dicta y se copia a mano: no debe tener 0/O ni 1/I/L."""
    codigos = [reservar(db, pista=p, inicio=H10 + 60 * i, email=f"c{p}{i}@example.com")[0]
               for p in (1, 2, 3) for i in range(5)]
    assert not set("".join(c[3:] for c in codigos)) & set("01OIL")


def test_los_codigos_son_unicos(db):
    codigos = {reservar(db, pista=p, inicio=9 * 60 + 60 * i, email=f"u{p}{i}@example.com")[0]
               for p in (1, 2, 3) for i in range(12)}
    assert len(codigos) == 36


def test_si_el_codigo_generado_ya_existe_se_genera_otro(db, monkeypatch):
    """RF4: código único. Se fuerza que el generador repita el código de una reserva que ya existe."""
    existente, _ = reservar(db)
    codigos = iter([existente, "PR-NUEVO2"])
    monkeypatch.setattr("reservas.servicios.reservas.generar_codigo", lambda: next(codigos))
    codigo, _ = reservar(db, pista=2, email="otra@example.com")
    assert codigo == "PR-NUEVO2"


def test_la_reserva_queda_guardada_y_activa(db):
    codigo, _ = reservar(db, duracion=90, email="Ana@Example.com")
    fila = sv.obtener_reserva(db, codigo)
    assert fila["estado"] == "activa"
    assert (fila["pista"], fila["fecha"], fila["inicio"], fila["duracion"]) == (1, MANANA.isoformat(), H10, 90)
    assert fila["email"] == "ana@example.com"


@pytest.mark.parametrize(("duracion", "medias_horas"), [(60, 2), (90, 3)])
def test_la_reserva_ocupa_sus_medias_horas(db, duracion, medias_horas):
    """RF1: la cuadrícula es de medias horas; 60 min ocupan 2 y 90 min ocupan 3."""
    reservar(db, duracion=duracion)
    ocupadas = sv.ocupacion_dia(db, MANANA)
    assert sorted(m for (_, m) in ocupadas) == list(range(H10, H10 + duracion, 30))


# --------------------------------------------------------------------------- RN1: sin solapes en una pista


@pytest.mark.parametrize(("inicio", "duracion"), [
    (H10, 60),            # la misma franja
    (H10 + 30, 60),       # empieza en medio
    (H10 - 30, 60),       # termina en medio
    (H10 - 30, 90),       # la cubre entera
    (H10 + 30, 90),       # empieza en medio y termina después
])
def test_no_se_puede_reservar_una_franja_que_se_solapa_en_la_misma_pista(db, inicio, duracion):
    reservar(db)  # pista 1, 10:00–11:00
    with pytest.raises(sv.ReservaError):
        reservar(db, inicio=inicio, duracion=duracion, email="otra@example.com")


@pytest.mark.parametrize(("inicio", "duracion"), [(9 * 60, 60), (H11, 60), (H11, 90)])
def test_se_puede_reservar_justo_antes_o_justo_despues(db, inicio, duracion):
    reservar(db)  # pista 1, 10:00–11:00
    codigo, _ = reservar(db, inicio=inicio, duracion=duracion, email="otra@example.com")
    assert sv.obtener_reserva(db, codigo)["estado"] == "activa"


def test_la_misma_hora_en_otra_pista_esta_libre(db):
    reservar(db, pista=1)
    reservar(db, pista=2, email="otra@example.com")
    reservar(db, pista=3, email="tercera@example.com")
    assert len(sv.reservas_dia(db, MANANA)) == 3


# --------------------------------------------------------------------------- RN2: nada en el pasado


def test_no_se_puede_reservar_un_dia_pasado(db):
    with pytest.raises(sv.ReservaError, match="pasada"):
        reservar(db, fecha=(HOY - timedelta(days=1)).isoformat())


@pytest.mark.parametrize("inicio", [9 * 60, 9 * 60 + 30, H10])
def test_no_se_puede_reservar_una_franja_de_hoy_que_ya_ha_empezado(db, inicio):
    """Son las 10:00: la franja de las 10:00 ya ha empezado."""
    with pytest.raises(sv.ReservaError, match="pasada"):
        reservar(db, fecha=HOY.isoformat(), inicio=inicio)


def test_se_puede_reservar_hoy_una_franja_que_aun_no_ha_empezado(db):
    codigo, _ = reservar(db, fecha=HOY.isoformat(), inicio=H10 + 30)
    assert sv.obtener_reserva(db, codigo) is not None


# --------------------------------------------------------------------------- RN3: 14 días de antelación


def test_se_puede_reservar_justo_a_14_dias(db):
    codigo, _ = reservar(db, fecha=(HOY + timedelta(days=14)).isoformat())
    assert sv.obtener_reserva(db, codigo) is not None


def test_no_se_puede_reservar_a_15_dias(db):
    with pytest.raises(sv.ReservaError, match="antelación"):
        reservar(db, fecha=(HOY + timedelta(days=15)).isoformat())


# --------------------------------------------------------------------------- RN4: 2 reservas por email y día


def test_un_email_puede_tener_dos_reservas_el_mismo_dia(db):
    reservar(db, inicio=H10)
    reservar(db, inicio=H11 + 60)
    assert len(sv.reservas_dia(db, MANANA)) == 2


def test_un_email_no_puede_tener_tres_reservas_el_mismo_dia(db):
    reservar(db, inicio=H10)
    reservar(db, inicio=H11 + 60)
    with pytest.raises(sv.ReservaError, match="máximo"):
        reservar(db, inicio=H11 + 180)


def test_el_maximo_cuenta_el_email_sin_distinguir_mayusculas(db):
    reservar(db, inicio=H10, email="ana@example.com")
    reservar(db, inicio=H11 + 60, email="ANA@example.com")
    with pytest.raises(sv.ReservaError, match="máximo"):
        reservar(db, inicio=H11 + 180, email="Ana@Example.com")


def test_el_maximo_es_por_dia(db):
    reservar(db, inicio=H10)
    reservar(db, inicio=H11 + 60)
    codigo, _ = reservar(db, fecha=(MANANA + timedelta(days=1)).isoformat())
    assert sv.obtener_reserva(db, codigo) is not None


def test_una_reserva_cancelada_no_cuenta_para_el_maximo(db):
    codigo, _ = reservar(db, inicio=H10)
    reservar(db, inicio=H11 + 60)
    sv.cancelar_reserva(db, codigo, None, AHORA, admin=True)
    reservar(db, inicio=H11 + 180)
    assert len([r for r in sv.reservas_dia(db, MANANA) if r["estado"] == "activa"]) == 2


# --------------------------------------------------------------------------- RN7: nada termina tras el cierre


def test_a_las_21_se_puede_reservar_60_minutos(db):
    codigo, _ = reservar(db, inicio=H21, duracion=60)
    assert sv.obtener_reserva(db, codigo) is not None


@pytest.mark.parametrize(("inicio", "duracion"), [(H21, 90), (H21 + 30, 60), (H21 + 30, 90)])
def test_no_se_puede_terminar_despues_de_las_22(db, inicio, duracion):
    with pytest.raises(sv.ReservaError, match="cierre"):
        reservar(db, inicio=inicio, duracion=duracion)


@pytest.mark.parametrize(("inicio", "duracion", "cabe"), [
    (H21, 60, True), (H21, 90, False), (H21 + 30, 60, False), (H10, 90, True),
])
def test_cabe_respeta_el_cierre(inicio, duracion, cabe):
    assert sv.cabe({}, 1, inicio, duracion) is cabe


# --------------------------------------------------------------------------- RN8: una persona, una pista a la vez


def test_una_persona_no_puede_reservar_dos_pistas_a_la_vez(db):
    reservar(db, pista=1, inicio=H10, duracion=90)
    with pytest.raises(sv.ReservaError, match="a la vez"):
        reservar(db, pista=2, inicio=H11)  # 11:00 cae dentro de 10:00–11:30


def test_tampoco_con_el_email_en_mayusculas(db):
    reservar(db, pista=1, email="ana@example.com")
    with pytest.raises(sv.ReservaError, match="a la vez"):
        reservar(db, pista=2, email="ANA@EXAMPLE.COM")


def test_se_permiten_reservas_seguidas_en_pistas_distintas(db):
    reservar(db, pista=1, inicio=H10, duracion=90)
    codigo, _ = reservar(db, pista=2, inicio=H11 + 30)  # empieza justo cuando acaba la otra
    assert sv.obtener_reserva(db, codigo) is not None


def test_cuenta_tambien_un_partido_al_que_se_ha_apuntado(db):
    """RN8 (prompt 5): los partidos a los que alguien se apunta también ocupan su tiempo."""
    codigo, _ = reservar(db, abierta=1)  # Ana, pista 1, 10:00–11:00, partido abierto
    sv.unirse_partido(db, codigo, jugador(1), AHORA)
    with pytest.raises(sv.ReservaError, match="a la vez"):
        reservar(db, pista=2, inicio=H10 + 30, nombre="Jugador 1", email="j1@example.com")


def test_otra_persona_si_puede_reservar_a_la_misma_hora_en_otra_pista(db):
    reservar(db, pista=1)
    codigo, _ = reservar(db, pista=2, email="otra@example.com")
    assert sv.obtener_reserva(db, codigo) is not None


# --------------------------------------------------------------------------- RF17 y RN12: clave de jugador


def test_la_primera_reserva_de_un_email_da_una_clave_de_jugador(db):
    _, clave = reservar(db, identificado=False)
    assert re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", clave)


def test_las_siguientes_reservas_no_dan_otra_clave(db):
    _, clave = reservar(db, identificado=False)
    _, otra = reservar(db, inicio=H11 + 60, clave=clave, identificado=False)
    assert otra is None


def test_un_email_registrado_necesita_su_clave_para_reservar(db):
    reservar(db, identificado=False)
    with pytest.raises(sv.IdentidadError):
        reservar(db, inicio=H11 + 60, identificado=False)


def test_una_clave_incorrecta_no_sirve(db):
    reservar(db, identificado=False)
    with pytest.raises(sv.IdentidadError):
        reservar(db, inicio=H11 + 60, clave="AAAA-BBBB", identificado=False)


def test_la_clave_de_otro_jugador_no_sirve(db):
    _, clave_ana = reservar(db, identificado=False)
    reservar(db, pista=2, email="luis@example.com", identificado=False)
    with pytest.raises(sv.IdentidadError):
        reservar(db, pista=2, inicio=H11 + 60, email="luis@example.com", clave=clave_ana, identificado=False)


@pytest.mark.parametrize("escribir", [str.lower, lambda c: c.replace("-", ""), lambda c: f"  {c}  "])
def test_la_clave_se_acepta_en_minusculas_sin_guion_o_con_espacios(db, escribir):
    _, clave = reservar(db, identificado=False)
    codigo, _ = reservar(db, inicio=H11 + 60, clave=escribir(clave), identificado=False)
    assert sv.obtener_reserva(db, codigo) is not None


def test_un_navegador_identificado_no_necesita_la_clave(db):
    reservar(db, identificado=False)
    codigo, _ = reservar(db, inicio=H11 + 60, identificado=True)
    assert sv.obtener_reserva(db, codigo) is not None


def test_la_clave_no_se_guarda_en_claro(db):
    """Requisito de seguridad: las claves de jugador se guardan como hash."""
    _, clave = reservar(db, identificado=False)
    guardada = db.execute("SELECT clave_hash FROM jugadores WHERE email = 'ana@example.com'").fetchone()[0]
    assert clave not in guardada
    assert clave.replace("-", "") not in guardada
    assert guardada == hashlib.sha256(clave.replace("-", "").encode()).hexdigest()


def test_una_reserva_rechazada_no_deja_nada_guardado(db):
    """Si una regla falla, no queda ni la reserva, ni sus franjas, ni un jugador nuevo."""
    reservar(db)
    with pytest.raises(sv.ReservaError):
        reservar(db, email="nuevo@example.com")
    assert len(sv.reservas_dia(db, MANANA)) == 1
    assert db.execute("SELECT COUNT(*) FROM jugadores WHERE email = 'nuevo@example.com'").fetchone()[0] == 0
