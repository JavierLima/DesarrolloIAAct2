"""Jugadores, puntos y niveles (F6) y claves de jugador (F4): RF14, RF16, RF17, RN10, RN11 y RN12.

RF14: 10 puntos por hora jugada más los ajustes del admin; niveles Iniciación (0), Intermedio (100),
      Avanzado (250) y Experto (500).
RN10: solo dan puntos los partidos terminados y no cancelados.
RN11: un ajuste manual va de 1 a 1000 puntos (en positivo o negativo) y nunca deja al jugador en negativo.
"""
import re
from datetime import datetime

import pytest

from reservas import servicios as sv
from tests.ayudas import AHORA, H10, jugador, reservar

FIN_DEL_PARTIDO = datetime(2026, 12, 16, 11, 0)   # la reserva por defecto es mañana de 10:00 a 11:00

# --------------------------------------------------------------------------- niveles


@pytest.mark.parametrize(("puntos", "nivel"), [
    (0, "Iniciación"), (99, "Iniciación"), (100, "Intermedio"), (249, "Intermedio"),
    (250, "Avanzado"), (499, "Avanzado"), (500, "Experto"), (10_000, "Experto"),
])
def test_umbrales_de_nivel(puntos, nivel):
    assert sv.nivel_de(puntos)["nombre"] == nivel


def test_progreso_hacia_el_siguiente_nivel():
    nivel = sv.nivel_de(150)  # Intermedio: de 100 a 250
    assert (nivel["siguiente"], nivel["faltan"], nivel["progreso"]) == ("Avanzado", 100, 33)


def test_el_nivel_maximo_no_tiene_siguiente():
    nivel = sv.nivel_de(600)
    assert (nivel["siguiente"], nivel["faltan"], nivel["progreso"]) == (None, 0, 100)


def test_hay_cuatro_niveles_numerados():
    assert [sv.nivel_por_numero(n)[1] for n in (1, 2, 3, 4)] == ["Iniciación", "Intermedio", "Avanzado", "Experto"]
    assert sv.nivel_por_numero(5) is None
    assert sv.nivel_por_numero(None) is None


# --------------------------------------------------------------------------- puntos por jugar (RF14, RN10)


def puntos(db, email, momento):
    return sv.puntos_de(db, [email], momento).get(email, 0)


@pytest.mark.parametrize(("duracion", "esperados"), [(60, 10), (90, 15)])
def test_puntos_por_hora_jugada(db, duracion, esperados):
    reservar(db, duracion=duracion)
    fin = datetime(2026, 12, 16, 10 + duracion // 60, duracion % 60)
    assert puntos(db, "ana@example.com", fin) == esperados


def test_un_partido_sin_terminar_no_da_puntos(db):
    reservar(db)
    assert puntos(db, "ana@example.com", AHORA) == 0
    assert puntos(db, "ana@example.com", datetime(2026, 12, 16, 10, 59)) == 0


def test_un_partido_cancelado_no_da_puntos(db):
    codigo, _ = reservar(db)
    sv.cancelar_reserva(db, codigo, None, AHORA, admin=True)
    assert puntos(db, "ana@example.com", FIN_DEL_PARTIDO) == 0


def test_quien_se_apunta_a_un_partido_tambien_suma_puntos(db):
    codigo, _ = reservar(db, abierta=1)
    sv.unirse_partido(db, codigo, jugador(1), AHORA)
    assert puntos(db, "j1@example.com", FIN_DEL_PARTIDO) == 10
    assert puntos(db, "ana@example.com", FIN_DEL_PARTIDO) == 10


def test_los_puntos_se_acumulan(db):
    reservar(db, inicio=H10)
    reservar(db, fecha="2026-12-17", inicio=H10, duracion=90)
    assert puntos(db, "ana@example.com", datetime(2026, 12, 18, 9, 0)) == 25


def test_los_ajustes_se_suman_a_los_puntos_de_juego(db):
    reservar(db)
    sv.ajustar_puntos(db, "ana@example.com", None, 50, "Torneo", AHORA)
    jugadora = sv.obtener_jugador(db, "ana@example.com", FIN_DEL_PARTIDO)
    assert (jugadora["puntos_juego"], jugadora["puntos_ajuste"], jugadora["puntos"]) == (10, 50, 60)


def test_un_email_desconocido_no_es_un_jugador(db):
    assert sv.obtener_jugador(db, "nadie@example.com", AHORA) is None
    assert sv.puntos_de(db, [], AHORA) == {}


# --------------------------------------------------------------------------- ajustes manuales (RN11, RF16)


@pytest.mark.parametrize("cantidad", [1, 1000])
def test_ajustes_en_los_limites_permitidos(db, cantidad):
    jugador_ = sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", cantidad, None, AHORA)
    assert jugador_["puntos"] == cantidad


@pytest.mark.parametrize("cantidad", [0, 1001, -1001, "abc", "", None, "1.5"])
def test_ajustes_fuera_de_los_limites(db, cantidad):
    with pytest.raises(sv.JugadorError):
        sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", cantidad, None, AHORA)
    assert sv.obtener_jugador(db, "nuevo@example.com", AHORA) is None


def test_se_pueden_restar_puntos_hasta_cero(db):
    sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", 100, None, AHORA)
    assert sv.ajustar_puntos(db, "nuevo@example.com", None, -100, None, AHORA)["puntos"] == 0


def test_un_ajuste_no_puede_dejar_puntos_negativos(db):
    sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", 100, None, AHORA)
    with pytest.raises(sv.JugadorError, match="negativos"):
        sv.ajustar_puntos(db, "nuevo@example.com", None, -101, None, AHORA)
    assert sv.obtener_jugador(db, "nuevo@example.com", AHORA)["puntos"] == 100


def test_un_jugador_nuevo_necesita_nombre(db):
    with pytest.raises(sv.JugadorError, match="nombre"):
        sv.ajustar_puntos(db, "nuevo@example.com", "", 10, None, AHORA)


def test_dar_puntos_a_un_jugador_nuevo_le_crea_una_clave(db):
    """RF16: se pueden asignar puntos a jugadores nuevos; RF17: el admin le entrega la clave."""
    resultado = sv.ajustar_puntos(db, "Nuevo@Example.com", "Jugador Nuevo", 10, None, AHORA)
    assert resultado["email"] == "nuevo@example.com"
    assert re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", resultado["clave_nueva"])


def test_dar_puntos_a_un_jugador_existente_no_cambia_su_clave(db):
    _, clave = reservar(db, identificado=False)
    assert sv.ajustar_puntos(db, "ana@example.com", None, 10, None, AHORA)["clave_nueva"] is None
    assert sv.verificar_clave(db, "ana@example.com", clave)


def test_email_no_valido_en_un_ajuste(db):
    with pytest.raises(sv.JugadorError, match="email"):
        sv.ajustar_puntos(db, "no-es-un-email", "Jugador", 10, None, AHORA)


def test_motivo_demasiado_largo(db):
    with pytest.raises(sv.JugadorError, match="motivo"):
        sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", 10, "x" * 121, AHORA)


def test_historial_de_ajustes(db):
    sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", 10, "Primero", AHORA)
    sv.ajustar_puntos(db, "nuevo@example.com", None, 20, "", AHORA)
    historial = sv.ultimos_ajustes(db)
    assert [(a["puntos"], a["motivo"]) for a in historial] == [(20, "Ajuste manual del administrador"),
                                                                (10, "Primero")]


# --------------------------------------------------------------------------- subir de nivel (RF16)


@pytest.mark.parametrize(("inicial", "nivel_final", "puntos_finales"), [
    (1, "Intermedio", 100), (150, "Avanzado", 250), (499, "Experto", 500),
])
def test_subir_de_nivel_suma_justo_lo_que_falta(db, inicial, nivel_final, puntos_finales):
    sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", inicial, None, AHORA)
    resultado = sv.subir_nivel(db, "nuevo@example.com", AHORA)
    assert (resultado["nivel"]["nombre"], resultado["puntos"]) == (nivel_final, puntos_finales)


def test_no_se_sube_mas_alla_del_nivel_maximo(db):
    sv.ajustar_puntos(db, "nuevo@example.com", "Jugador Nuevo", 500, None, AHORA)
    with pytest.raises(sv.JugadorError, match="máximo"):
        sv.subir_nivel(db, "nuevo@example.com", AHORA)


def test_no_se_sube_de_nivel_a_quien_no_existe(db):
    with pytest.raises(sv.JugadorError):
        sv.subir_nivel(db, "nadie@example.com", AHORA)


# --------------------------------------------------------------------------- ranking y búsqueda (RF16)


def test_el_ranking_va_de_mas_a_menos_puntos(db):
    sv.ajustar_puntos(db, "b@example.com", "Beatriz", 100, None, AHORA)
    sv.ajustar_puntos(db, "a@example.com", "Alberto", 300, None, AHORA)
    sv.ajustar_puntos(db, "c@example.com", "Carmen", 200, None, AHORA)
    assert [j["nombre"] for j in sv.listar_jugadores(db, AHORA)] == ["Alberto", "Carmen", "Beatriz"]


@pytest.mark.parametrize("texto", ["alvaro", "ÁLVARO", "peña", "PENA", "alvaro@"])
def test_buscar_jugadores_sin_tildes_ni_mayusculas(db, texto):
    sv.ajustar_puntos(db, "alvaro@example.com", "Álvaro Peña", 10, None, AHORA)
    sv.ajustar_puntos(db, "otra@example.com", "Otra Persona", 10, None, AHORA)
    assert [j["nombre"] for j in sv.listar_jugadores(db, AHORA, texto)] == ["Álvaro Peña"]


# --------------------------------------------------------------------------- claves de jugador (RF17, RN12)


def test_formato_de_la_clave():
    for _ in range(50):
        assert re.fullmatch(r"[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4}-[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4}", sv.generar_clave())


def test_las_claves_son_aleatorias():
    assert len({sv.generar_clave() for _ in range(200)}) == 200


@pytest.mark.parametrize(("escrita", "normalizada"), [
    ("abcd-efgh", "ABCDEFGH"), (" ABCD EFGH ", "ABCDEFGH"), ("abcdefgh", "ABCDEFGH"), ("", ""), (None, ""),
])
def test_normalizar_clave(escrita, normalizada):
    assert sv.normalizar_clave(escrita) == normalizada


def test_verificar_clave(db):
    _, clave = reservar(db, identificado=False)
    assert sv.verificar_clave(db, "ana@example.com", clave) is True
    assert sv.verificar_clave(db, "ANA@example.com", clave.lower()) is True
    assert sv.verificar_clave(db, "ana@example.com", "AAAA-BBBB") is False
    assert sv.verificar_clave(db, "ana@example.com", "") is False
    assert sv.verificar_clave(db, "nadie@example.com", clave) is False


def test_un_email_nuevo_no_necesita_clave(db):
    sv.comprobar_identidad(db, "nuevo@example.com", None, identificado=False)


def test_un_jugador_anterior_a_las_claves_debe_pedirla_en_el_club(db):
    """RN12: los jugadores anteriores a las claves (clave_hash vacía) no pueden usar su email sin pedirla."""
    reservar(db)
    db.execute("UPDATE jugadores SET clave_hash = NULL WHERE email = 'ana@example.com'")
    with pytest.raises(sv.IdentidadError, match="club"):
        sv.comprobar_identidad(db, "ana@example.com", "AAAA-BBBB", identificado=False)


def test_el_admin_genera_una_clave_nueva_y_la_anterior_deja_de_valer(db):
    _, antigua = reservar(db, identificado=False)
    nueva = sv.nueva_clave(db, "ana@example.com")
    assert nueva != antigua
    assert sv.verificar_clave(db, "ana@example.com", nueva)
    assert not sv.verificar_clave(db, "ana@example.com", antigua)


def test_no_hay_clave_nueva_para_quien_no_es_jugador(db):
    with pytest.raises(sv.JugadorError):
        sv.nueva_clave(db, "nadie@example.com")


def test_reservar_actualiza_el_nombre_del_jugador(db):
    reservar(db, nombre="Ana")
    reservar(db, inicio=H10 + 120, nombre="Ana Pérez García")
    assert sv.obtener_jugador(db, "ana@example.com", AHORA)["nombre"] == "Ana Pérez García"
