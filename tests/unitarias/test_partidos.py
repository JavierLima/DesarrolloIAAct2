"""Partidos abiertos (F5): RF13, RF15, RN8, RN9 y RN10 (salir).

RN9: máximo 4 jugadores; no se apunta quien reservó ni quien ya está apuntado; no se apunta nadie a un partido
     empezado o cancelado.
RN10: se puede salir de un partido hasta 2 h antes de que empiece.
El partido de cada prueba es la reserva por defecto de Ana (mañana 10:00–11:00, pista 1) marcada como abierta.
"""
from datetime import datetime

import pytest

from reservas import servicios as sv
from tests.ayudas import AHORA, H10, H11, jugador, reservar


@pytest.fixture
def partido(db):
    codigo, _ = reservar(db, abierta=1)
    return codigo


def apuntados(db, codigo):
    return [p["email"] for p in sv.participantes_de(db, sv.obtener_reserva(db, codigo)["id"])]


# --------------------------------------------------------------------------- apuntarse


def test_alguien_se_apunta_a_un_partido_abierto(db, partido):
    reserva, clave = sv.unirse_partido(db, partido, jugador(1), AHORA)
    assert reserva["codigo"] == partido
    assert apuntados(db, partido) == ["j1@example.com"]
    assert clave is not None  # RF17: primera vez que usa su email


def test_caben_tres_jugadores_ademas_de_quien_reserva(db, partido):
    for n in (1, 2, 3):
        sv.unirse_partido(db, partido, jugador(n), AHORA)
    assert len(apuntados(db, partido)) == 3


def test_el_quinto_jugador_no_cabe(db, partido):
    for n in (1, 2, 3):
        sv.unirse_partido(db, partido, jugador(n), AHORA)
    with pytest.raises(sv.PartidoError, match="completo"):
        sv.unirse_partido(db, partido, jugador(4), AHORA)
    assert len(apuntados(db, partido)) == 3


def test_quien_reservo_no_se_puede_apuntar(db, partido):
    with pytest.raises(sv.PartidoError):
        sv.unirse_partido(db, partido, jugador(0, nombre="Ana Pérez", email="ana@example.com"), AHORA,
                          identificado=True)
    assert apuntados(db, partido) == []


def test_nadie_se_apunta_dos_veces(db, partido):
    _, clave = sv.unirse_partido(db, partido, jugador(1), AHORA)
    with pytest.raises(sv.PartidoError, match="Ya estás apuntado"):
        sv.unirse_partido(db, partido, jugador(1, clave=clave), AHORA)
    assert apuntados(db, partido) == ["j1@example.com"]


def test_nadie_se_apunta_dos_veces_aunque_cambie_las_mayusculas_del_email(db, partido):
    sv.unirse_partido(db, partido, jugador(1), AHORA)
    with pytest.raises(sv.ErrorNegocio):
        sv.unirse_partido(db, partido, jugador(1, email="J1@EXAMPLE.COM"), AHORA, identificado=True)
    assert apuntados(db, partido) == ["j1@example.com"]


@pytest.mark.parametrize("momento", [datetime(2026, 12, 16, 10, 0), datetime(2026, 12, 16, 10, 30)])
def test_no_se_puede_apuntar_a_un_partido_empezado(db, partido, momento):
    with pytest.raises(sv.PartidoError, match="empezado"):
        sv.unirse_partido(db, partido, jugador(1), momento)


def test_no_se_puede_apuntar_a_un_partido_cancelado(db, partido):
    sv.cancelar_reserva(db, partido, None, AHORA, admin=True)
    with pytest.raises(sv.PartidoError, match="cancelado"):
        sv.unirse_partido(db, partido, jugador(1), AHORA)


def test_no_se_puede_apuntar_a_una_reserva_que_no_busca_jugadores(db):
    codigo, _ = reservar(db)  # sin marcar como partido abierto
    with pytest.raises(sv.PartidoError):
        sv.unirse_partido(db, codigo, jugador(1), AHORA)


def test_no_se_puede_apuntar_a_un_codigo_inexistente(db):
    with pytest.raises(sv.PartidoError):
        sv.unirse_partido(db, "PR-ZZZZZZ", jugador(1), AHORA)


@pytest.mark.parametrize("cambios", [{"nombre": ""}, {"email": "no-es-un-email"}, {"telefono": "123"}])
def test_los_datos_de_quien_se_apunta_se_validan(db, partido, cambios):
    with pytest.raises(sv.PartidoError):
        sv.unirse_partido(db, partido, jugador(1, **cambios), AHORA)


def test_no_se_puede_apuntar_quien_juega_a_la_misma_hora_en_otra_pista(db, partido):
    """RN8: también cuentan las reservas propias al apuntarse a un partido."""
    reservar(db, pista=2, inicio=H10 + 30, nombre="Jugador 1", email="j1@example.com")
    with pytest.raises(sv.PartidoError, match="coincide"):
        sv.unirse_partido(db, partido, jugador(1), AHORA, identificado=True)


def test_se_puede_apuntar_quien_juega_justo_despues(db, partido):
    reservar(db, pista=2, inicio=H11, nombre="Jugador 1", email="j1@example.com")
    sv.unirse_partido(db, partido, jugador(1), AHORA, identificado=True)
    assert apuntados(db, partido) == ["j1@example.com"]


def test_un_jugador_registrado_necesita_su_clave_para_apuntarse(db, partido):
    """RN12."""
    reservar(db, pista=2, inicio=H11 + 60, nombre="Jugador 1", email="j1@example.com", identificado=False)
    with pytest.raises(sv.IdentidadError):
        sv.unirse_partido(db, partido, jugador(1), AHORA)


def test_un_jugador_registrado_se_apunta_con_su_clave(db, partido):
    _, clave = reservar(db, pista=2, inicio=H11 + 60, nombre="Jugador 1", email="j1@example.com",
                        identificado=False)
    _, clave_nueva = sv.unirse_partido(db, partido, jugador(1, clave=clave), AHORA)
    assert clave_nueva is None
    assert apuntados(db, partido) == ["j1@example.com"]


# --------------------------------------------------------------------------- salir (RN10)


@pytest.fixture
def con_jugador(db, partido):
    """Partido con Jugador 1 apuntado: (código, clave de Jugador 1)."""
    _, clave = sv.unirse_partido(db, partido, jugador(1), AHORA)
    return partido, clave


def test_se_puede_salir_de_un_partido(db, con_jugador):
    codigo, clave = con_jugador
    sv.salir_partido(db, codigo, "j1@example.com", AHORA, clave=clave)
    assert apuntados(db, codigo) == []


def test_al_salir_queda_la_plaza_libre(db, con_jugador):
    codigo, clave = con_jugador
    for n in (2, 3):
        sv.unirse_partido(db, codigo, jugador(n), AHORA)
    sv.salir_partido(db, codigo, "j1@example.com", AHORA, clave=clave)
    sv.unirse_partido(db, codigo, jugador(4), AHORA)
    assert len(apuntados(db, codigo)) == 3


def test_se_puede_salir_justo_2_horas_antes(db, con_jugador):
    codigo, clave = con_jugador
    sv.salir_partido(db, codigo, "j1@example.com", datetime(2026, 12, 16, 8, 0), clave=clave)
    assert apuntados(db, codigo) == []


@pytest.mark.parametrize("momento", [datetime(2026, 12, 16, 8, 1), datetime(2026, 12, 16, 10, 30)])
def test_no_se_puede_salir_con_menos_de_2_horas(db, con_jugador, momento):
    codigo, clave = con_jugador
    with pytest.raises(sv.PartidoError, match="2 horas"):
        sv.salir_partido(db, codigo, "j1@example.com", momento, clave=clave)
    assert apuntados(db, codigo) == ["j1@example.com"]


def test_para_salir_hace_falta_la_clave(db, con_jugador):
    codigo, _ = con_jugador
    with pytest.raises(sv.IdentidadError):
        sv.salir_partido(db, codigo, "j1@example.com", AHORA)
    assert apuntados(db, codigo) == ["j1@example.com"]


def test_no_puede_salir_quien_no_esta_apuntado(db, con_jugador):
    codigo, _ = con_jugador
    with pytest.raises(sv.ErrorNegocio, match="No estás apuntado a ese partido"):
        sv.salir_partido(db, codigo, "j2@example.com", AHORA, identificado=True)


# --------------------------------------------------------------------------- lista de partidos (RF13, RF15)


def test_la_lista_muestra_el_partido_con_sus_plazas_libres(db, partido):
    sv.unirse_partido(db, partido, jugador(1), AHORA)
    [encontrado] = sv.partidos_abiertos(db, AHORA)
    assert encontrado["r"]["codigo"] == partido
    assert encontrado["plazas"] == 2
    assert [j["email"] for j in encontrado["jugadores"]] == ["ana@example.com", "j1@example.com"]


def test_un_partido_completo_no_aparece_en_la_lista(db, partido):
    for n in (1, 2, 3):
        sv.unirse_partido(db, partido, jugador(n), AHORA)
    assert sv.partidos_abiertos(db, AHORA) == []


def test_un_partido_empezado_no_aparece_en_la_lista(db, partido):
    assert sv.partidos_abiertos(db, datetime(2026, 12, 16, 10, 0)) == []


def test_un_partido_cancelado_no_aparece_en_la_lista(db, partido):
    sv.cancelar_reserva(db, partido, None, AHORA, admin=True)
    assert sv.partidos_abiertos(db, AHORA) == []


def test_una_reserva_normal_no_aparece_en_la_lista(db):
    reservar(db)
    assert sv.partidos_abiertos(db, AHORA) == []


def test_la_lista_va_ordenada_por_fecha_y_hora(db):
    reservar(db, inicio=H11 + 60, abierta=1, email="b@example.com")
    reservar(db, inicio=H10, abierta=1, email="a@example.com")
    reservar(db, fecha="2026-12-15", inicio=H11 + 120, abierta=1, email="c@example.com")
    horas = [(p["r"]["fecha"], p["r"]["inicio"]) for p in sv.partidos_abiertos(db, AHORA)]
    assert horas == sorted(horas)


def test_el_nivel_del_partido_es_la_media_de_sus_jugadores(db, partido):
    """RF15: 300 puntos (Avanzado) y 0 puntos (Iniciación) dan una media de 150: Intermedio."""
    sv.ajustar_puntos(db, "ana@example.com", None, 300, None, AHORA)
    sv.unirse_partido(db, partido, jugador(1), AHORA)
    [encontrado] = sv.partidos_abiertos(db, AHORA)
    assert encontrado["puntos_medios"] == 150
    assert encontrado["nivel"]["nombre"] == "Intermedio"


@pytest.mark.parametrize(("nivel", "aparece"), [(None, True), (3, True), (1, False), (2, False), (4, False)])
def test_filtrar_partidos_por_nivel(db, partido, nivel, aparece):
    sv.ajustar_puntos(db, "ana@example.com", None, 300, None, AHORA)  # Avanzado (nivel 3)
    assert bool(sv.partidos_abiertos(db, AHORA, nivel=nivel)) is aparece


def test_detalle_de_un_partido(db, partido):
    sv.unirse_partido(db, partido, jugador(1), AHORA)
    detalle = sv.detalle_partido(db, sv.obtener_reserva(db, partido), AHORA)
    assert detalle["plazas"] == 2
    assert detalle["jugadores"][0]["titular"] is True
    assert detalle["jugadores"][1]["titular"] is False


def test_mis_partidos_futuros(db, partido):
    sv.unirse_partido(db, partido, jugador(1), AHORA)
    assert [r["codigo"] for r in sv.participaciones_futuras_por_email(db, "J1@example.com", AHORA)] == [partido]
    assert sv.participaciones_futuras_por_email(db, "j1@example.com", datetime(2026, 12, 16, 10, 0)) == []
