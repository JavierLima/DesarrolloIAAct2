"""Lo que hace un jugador por HTTP (F3, F5, F8): Mis reservas (RF5), cancelar (RF6), partidos (RF13, RF15),
clave de jugador (RF17) y las reglas RN5, RN9, RN10 y RN12.

`nav` es el navegador con el que se reserva (queda identificado); `otro` es otro navegador (otro dispositivo).
"""
from datetime import datetime

import pytest

from tests.ayudas import H11, MANANA, jugador
from tests.integracion.conftest import avisos, clave_en_avisos, texto

# --------------------------------------------------------------------------- Mis reservas (RF5, RN12)


def test_mis_reservas_desde_otro_navegador_con_email_y_clave(nav, otro):
    codigo, clave = nav.reservar_ok()
    respuesta = otro.post("/mis-reservas", {"email": "ana@example.com", "clave": clave})
    assert respuesta.status_code == 200
    assert codigo in texto(respuesta)


def test_mis_reservas_muestra_el_nivel_del_jugador(nav, otro):
    """RF14: cada jugador ve su nivel y su progreso en «Mis reservas»."""
    _, clave = nav.reservar_ok()
    assert "Iniciación" in texto(otro.post("/mis-reservas", {"email": "ana@example.com", "clave": clave}))


def test_el_navegador_que_reservo_no_necesita_la_clave(nav):
    codigo, _ = nav.reservar_ok()
    assert codigo in texto(nav.post("/mis-reservas", {"email": "ana@example.com"}))


def test_sin_clave_no_se_ven_las_reservas_de_otro(nav, otro):
    codigo, _ = nav.reservar_ok()
    respuesta = otro.post("/mis-reservas", {"email": "ana@example.com"})
    assert respuesta.status_code == 401
    assert codigo not in texto(respuesta)


def test_el_mensaje_no_revela_si_el_email_es_de_un_jugador(nav, otro):
    """Una clave mal escrita y un email que no existe dan la misma respuesta."""
    nav.reservar_ok()
    clave_mal = otro.post("/mis-reservas", {"email": "ana@example.com", "clave": "AAAA-BBBB"})
    no_existe = otro.post("/mis-reservas", {"email": "nadie@example.com", "clave": "AAAA-BBBB"})
    assert clave_mal.status_code == no_existe.status_code == 401
    assert avisos(clave_mal) == avisos(no_existe)


def test_un_email_no_valido_da_422(nav):
    assert nav.post("/mis-reservas", {"email": "no-es-un-email"}).status_code == 422


def test_olvidar_hace_que_el_navegador_vuelva_a_pedir_la_clave(nav):
    """RF17: el navegador recuerda la clave y se puede «olvidar»."""
    nav.reservar_ok()
    respuesta = nav.post("/olvidar")
    assert respuesta.status_code == 302
    assert nav.post("/mis-reservas", {"email": "ana@example.com"}).status_code == 401


def test_tras_usar_la_clave_el_otro_navegador_queda_identificado(nav, otro):
    _, clave = nav.reservar_ok()
    otro.post("/mis-reservas", {"email": "ana@example.com", "clave": clave})
    assert otro.post("/mis-reservas", {"email": "ana@example.com"}).status_code == 200


def test_mis_reservas_no_muestra_las_de_otras_personas(nav, otro):
    nav.reservar_ok()
    codigo_luis, clave_luis = otro.reservar_ok(pista=2, nombre="Luis Gil", email="luis@example.com")
    pagina = texto(otro.post("/mis-reservas", {"email": "luis@example.com", "clave": clave_luis}))
    assert codigo_luis in pagina
    assert "Ana Pérez" not in pagina


# --------------------------------------------------------------------------- cancelar (RF6, RN5, RN12)


def test_cancelar_con_email_codigo_y_clave(nav, otro, db):
    codigo, clave = nav.reservar_ok()
    respuesta = otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com", "clave": clave})
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"] == f"/?fecha={MANANA}"
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "cancelada"


def test_tras_cancelar_la_franja_vuelve_a_estar_libre(nav):
    codigo, _ = nav.reservar_ok()
    nav.post("/cancelar", {"codigo": codigo, "email": "ana@example.com"})
    assert "75 franjas libres" in texto(nav.get(f"/?fecha={MANANA}"))


def test_el_codigo_se_acepta_en_minusculas(nav):
    codigo, _ = nav.reservar_ok()
    assert nav.post("/cancelar", {"codigo": codigo.lower(), "email": "ana@example.com"}).status_code == 302


def test_sin_la_clave_otro_navegador_no_cancela(nav, otro, db):
    codigo, _ = nav.reservar_ok()
    respuesta = otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com"})
    assert respuesta.status_code == 422
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "activa"


def test_una_clave_incorrecta_y_un_codigo_inexistente_responden_igual(nav, otro):
    """Pendiente de las unitarias: la app lanza errores de tipo distinto. ¿Lo nota quien hace la petición?"""
    codigo, _ = nav.reservar_ok()
    clave_mal = otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com", "clave": "AAAA-BBBB"})
    no_existe = otro.post("/cancelar", {"codigo": "PR-ZZZZZZ", "email": "ana@example.com", "clave": "AAAA-BBBB"})
    assert clave_mal.status_code == no_existe.status_code == 422
    assert avisos(clave_mal) == avisos(no_existe)


def test_el_limite_de_intentos_no_revela_si_la_reserva_existe(app, nav):
    """Tras 10 intentos fallidos, la respuesta debe ser la misma exista o no la reserva (FALLO-1, corregido en el
    prompt 13)."""
    from tests.integracion.conftest import Navegador

    codigo, _ = nav.reservar_ok()
    respuestas = {}
    for caso, cod, ip in [("existe", codigo, "198.51.100.1"), ("no_existe", "PR-ZZZZZZ", "198.51.100.2")]:
        atacante = Navegador(app, ip=ip)
        respuestas[caso] = [atacante.post("/cancelar", {"codigo": cod, "email": "ana@example.com",
                                                        "clave": "AAAA-BBBB"}).status_code for _ in range(12)]
    assert respuestas["existe"] == respuestas["no_existe"]


def test_no_se_cancela_con_menos_de_2_horas(app, nav):
    """RN5: se cambia la hora de la app para simular que ha pasado el tiempo."""
    codigo, _ = nav.reservar_ok()  # mañana a las 10:00
    app.config["AHORA"] = datetime(2026, 12, 16, 8, 30)
    respuesta = nav.post("/cancelar", {"codigo": codigo, "email": "ana@example.com"})
    assert respuesta.status_code == 422
    assert any("2 horas" in m for _, m in avisos(respuesta))


def test_la_pagina_de_cancelar_rellena_el_codigo_del_enlace(nav):
    assert 'value="PR-ABC234"' in texto(nav.get("/cancelar?codigo=PR-ABC234"))


# --------------------------------------------------------------------------- partidos abiertos (RF13, RF15, RN9)


@pytest.fixture
def partido(nav):
    codigo, _ = nav.reservar_ok(abierta=1)
    return codigo


def test_la_lista_de_partidos_muestra_el_partido(nav, partido):
    pagina = texto(nav.get("/partidos"))
    assert f"/partidos/{partido}" in pagina


@pytest.mark.parametrize(("nivel", "aparece"), [("", True), ("1", True), ("2", False), ("9", True), ("x", True)])
def test_filtrar_partidos_por_nivel(nav, partido, nivel, aparece):
    """RF15. Un nivel que no existe se ignora y se muestran todos."""
    assert (f"/partidos/{partido}" in texto(nav.get(f"/partidos?nivel={nivel}"))) is aparece


def test_apuntarse_a_un_partido(otro, partido):
    respuesta = otro.post(f"/partidos/{partido}", jugador(1))
    assert respuesta.status_code == 302
    pagina = otro.get(respuesta.headers["Location"])
    assert clave_en_avisos(pagina) is not None      # RF17: primera vez de ese email
    assert "Jugador 1" in texto(pagina)


def test_un_jugador_registrado_se_apunta_con_su_clave_y_no_recibe_otra(nav, otro, partido):
    _, clave = otro.reservar_ok(pista=2, inicio=H11 + 60, nombre="Jugador 1", email="j1@example.com")
    from tests.integracion.conftest import Navegador

    tercero = Navegador(otro.app)
    respuesta = tercero.post(f"/partidos/{partido}", jugador(1, clave=clave))
    assert respuesta.status_code == 302
    assert clave_en_avisos(tercero.get(respuesta.headers["Location"])) is None


def test_un_partido_completo_no_admite_mas(app, partido):
    from tests.integracion.conftest import Navegador

    for n in (1, 2, 3):
        assert Navegador(app).post(f"/partidos/{partido}", jugador(n)).status_code == 302
    respuesta = Navegador(app).post(f"/partidos/{partido}", jugador(4))
    assert respuesta.status_code == 422
    assert any("completo" in m for _, m in avisos(respuesta))


def test_una_reserva_que_no_es_partido_da_404(nav):
    codigo, _ = nav.reservar_ok()
    assert nav.get(f"/partidos/{codigo}").status_code == 404
    assert nav.post(f"/partidos/{codigo}", jugador(1)).status_code == 404


def test_el_limite_de_intentos_al_salir_no_revela_quien_esta_apuntado(app, partido):
    """FALLO-1, en «salir de un partido» (prompt 13): tras 10 intentos con una clave incorrecta, la respuesta debe
    ser la misma tanto si el email está apuntado al partido como si no."""
    from tests.integracion.conftest import Navegador

    assert Navegador(app).post(f"/partidos/{partido}", jugador(1)).status_code == 302
    respuestas = {}
    casos = [("apuntado", "j1@example.com", "198.51.100.3"), ("no", "nadie@example.com", "198.51.100.4")]
    for caso, email, ip in casos:
        atacante = Navegador(app, ip=ip)
        respuestas[caso] = [atacante.post(f"/partidos/{partido}/salir", {"email": email, "clave": "AAAA-BBBB"})
                            .status_code for _ in range(12)]
    assert respuestas["apuntado"] == respuestas["no"]


def test_el_partido_aparece_en_mis_reservas_de_quien_se_apunta(otro, partido):
    otro.post(f"/partidos/{partido}", jugador(1))
    assert partido in texto(otro.post("/mis-reservas", {"email": "j1@example.com"}))


def test_salir_de_un_partido(otro, partido, db):
    otro.post(f"/partidos/{partido}", jugador(1))
    respuesta = otro.post(f"/partidos/{partido}/salir", {"email": "j1@example.com"})
    assert respuesta.status_code == 302
    assert db.execute("SELECT COUNT(*) FROM participantes").fetchone()[0] == 0


def test_salir_sin_clave_desde_otro_navegador_no_funciona(app, otro, partido, db):
    from tests.integracion.conftest import Navegador

    otro.post(f"/partidos/{partido}", jugador(1))
    respuesta = Navegador(app).post(f"/partidos/{partido}/salir", {"email": "j1@example.com"})
    assert respuesta.status_code == 302               # vuelve a la lista con un mensaje de error
    assert db.execute("SELECT COUNT(*) FROM participantes").fetchone()[0] == 1


def test_apuntarse_con_un_email_ocupado_a_esa_hora(nav, partido):
    """RN8: quien reservó otra pista a la misma hora no puede apuntarse."""
    nav.reservar_ok(pista=2, nombre="Jugador 1", email="j1@example.com", inicio=H11 - 30)
    respuesta = nav.post(f"/partidos/{partido}", jugador(1))
    assert respuesta.status_code == 422
