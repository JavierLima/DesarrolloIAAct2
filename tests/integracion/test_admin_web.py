"""Panel de administración por HTTP (F9): RF7, RF9, RF10, RF11, RF16, RF17 y la sesión de admin de RN13."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from reservas import seguridad
from tests.ayudas import MANANA
from tests.integracion.conftest import Navegador, avisos, clave_en_avisos, texto

# --------------------------------------------------------------------------- acceso (RF7)

RUTAS_GET = ["/admin/", "/admin/jugadores", "/admin/exportar.csv"]
RUTAS_POST = ["/admin/cancelar/PR-ABC234", "/admin/jugadores/puntos", "/admin/jugadores/subir",
              "/admin/jugadores/clave"]


@pytest.mark.parametrize("ruta", RUTAS_GET)
def test_sin_login_el_panel_redirige_al_login(nav, ruta):
    respuesta = nav.get(ruta)
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].startswith("/admin/login?siguiente=")


@pytest.mark.parametrize("ruta", RUTAS_POST)
def test_sin_login_las_acciones_del_panel_no_hacen_nada(nav, ruta, db):
    respuesta = nav.post(ruta, {"email": "x@example.com", "nombre": "X Y", "puntos": "10"})
    assert respuesta.status_code == 302
    assert "/admin/login" in respuesta.headers["Location"]
    assert db.execute("SELECT COUNT(*) FROM ajustes_puntos").fetchone()[0] == 0


def test_contrasena_incorrecta(nav):
    respuesta = nav.login_admin("otra")
    assert respuesta.status_code == 401
    assert nav.get("/admin/").status_code == 302


def test_contrasena_correcta_entra_al_panel(nav):
    assert nav.login_admin().headers["Location"] == "/admin/"
    assert nav.get("/admin/").status_code == 200


def test_tras_el_login_vuelve_a_la_pagina_pedida(nav):
    nav.get("/admin/jugadores")
    respuesta = nav.post("/admin/login", {"password": "admin-pruebas", "siguiente": "/admin/jugadores"})
    assert respuesta.headers["Location"] == "/admin/jugadores"


@pytest.mark.parametrize("destino", ["https://malicioso.example", "//malicioso.example", "/\\malicioso.example",
                                     "javascript:alert(1)"])
def test_el_login_no_redirige_fuera_de_la_app(nav, destino):
    respuesta = nav.post("/admin/login", {"password": "admin-pruebas", "siguiente": destino})
    assert respuesta.headers["Location"] == "/admin/"


def test_cerrar_sesion(admin):
    assert admin.post("/admin/logout").status_code == 302
    assert admin.get("/admin/").status_code == 302


# --------------------------------------------------------------------------- caducidad de la sesión (RN13)


@pytest.fixture
def reloj(monkeypatch):
    estado = SimpleNamespace(segundos=1_000_000.0)
    monkeypatch.setattr(seguridad, "time", SimpleNamespace(time=lambda: estado.segundos,
                                                           monotonic=lambda: estado.segundos))
    return estado


def test_la_sesion_caduca_tras_60_minutos_sin_uso(app, reloj):
    admin = Navegador(app)
    admin.login_admin()
    reloj.segundos += 61 * 60
    respuesta = admin.get("/admin/")
    assert respuesta.status_code == 302
    assert any("caducado" in m for _, m in avisos(admin.get(respuesta.headers["Location"])))


def test_cada_visita_renueva_la_sesion(app, reloj):
    admin = Navegador(app)
    admin.login_admin()
    for _ in range(3):
        reloj.segundos += 59 * 60
        assert admin.get("/admin/").status_code == 200


# --------------------------------------------------------------------------- listado, estadísticas y búsqueda


def test_el_panel_lista_las_reservas_del_dia_con_estadisticas(nav, admin):
    codigo, _ = nav.reservar_ok(nombre="Álvaro Peña")
    pagina = texto(admin.get(f"/admin/?fecha={MANANA}"))
    assert codigo in pagina
    assert "Álvaro Peña" in pagina
    assert '<span class="kpi__valor">3%</span>' in pagina   # 2 de 78 medias horas ocupadas


def test_el_panel_sin_fecha_muestra_hoy(admin):
    assert 'value="2026-12-15"' in texto(admin.get("/admin/"))


@pytest.mark.parametrize("busqueda", ["alvaro", "PEÑA", "alvaro@"])
def test_buscador_del_panel(nav, admin, busqueda):
    """RF9: por nombre o email, en todas las fechas, sin mayúsculas ni tildes."""
    codigo, _ = nav.reservar_ok(nombre="Álvaro Peña", email="alvaro@example.com", fecha="2026-12-20")
    otra, _ = nav.reservar_ok(pista=2, nombre="Otra Persona", email="otra@example.com")
    pagina = texto(admin.get(f"/admin/?q={busqueda}"))
    assert codigo in pagina
    assert otra not in pagina


def test_grafico_semanal_del_panel(nav, admin):
    """RF11: lunes a domingo de la semana del día elegido."""
    nav.reservar_ok()
    pagina = texto(admin.get(f"/admin/?fecha={MANANA}"))
    assert "del lunes 14 al domingo 20 de diciembre" in pagina


# --------------------------------------------------------------------------- CSV (RF10)


def test_exportar_csv(nav, admin):
    codigo, _ = nav.reservar_ok()
    respuesta = admin.get(f"/admin/exportar.csv?fecha={MANANA}")
    assert respuesta.status_code == 200
    assert respuesta.mimetype == "text/csv"
    assert respuesta.headers["Content-Disposition"] == f'attachment; filename="reservas_{MANANA}.csv"'
    contenido = respuesta.get_data(as_text=True)
    assert contenido.startswith("﻿Código;")
    assert codigo in contenido


# --------------------------------------------------------------------------- cancelar como admin


def test_el_admin_cancela_cualquier_reserva_sin_plazo(app, nav, admin, db):
    """RN5: el administrador no tiene la limitación de las 2 horas."""
    codigo, _ = nav.reservar_ok()
    app.config["AHORA"] = datetime(2026, 12, 16, 9, 45)
    respuesta = admin.post(f"/admin/cancelar/{codigo}")
    assert respuesta.status_code == 302
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "cancelada"


def test_cancelar_dos_veces_avisa(nav, admin):
    codigo, _ = nav.reservar_ok()
    admin.post(f"/admin/cancelar/{codigo}")
    respuesta = admin.post(f"/admin/cancelar/{codigo}")
    assert any("ya estaba cancelada" in m for _, m in avisos(admin.get(respuesta.headers["Location"])))


# --------------------------------------------------------------------------- jugadores (RF16, RF17)


def test_pagina_de_jugadores_con_ranking(nav, admin):
    nav.reservar_ok(nombre="Álvaro Peña")
    assert "Álvaro Peña" in texto(admin.get("/admin/jugadores"))


def test_asignar_puntos_a_un_jugador_nuevo_muestra_su_clave(admin):
    respuesta = admin.post("/admin/jugadores/puntos", {"email": "nuevo@example.com", "nombre": "Jugador Nuevo",
                                                       "puntos": "120", "motivo": "Prueba de nivel"})
    pagina = admin.get(respuesta.headers["Location"])
    assert clave_en_avisos(pagina) is not None
    assert any("120 puntos" in m and "Intermedio" in m for _, m in avisos(pagina))


def test_un_ajuste_no_valido_muestra_el_error(admin):
    respuesta = admin.post("/admin/jugadores/puntos", {"email": "nuevo@example.com", "nombre": "Jugador Nuevo",
                                                       "puntos": "5000"})
    assert any(c == "error" for c, _ in avisos(admin.get(respuesta.headers["Location"])))


def test_subir_de_nivel_desde_el_panel(nav, admin):
    nav.reservar_ok()
    respuesta = admin.post("/admin/jugadores/subir", {"email": "ana@example.com"})
    assert any("Intermedio" in m for _, m in avisos(admin.get(respuesta.headers["Location"])))


def test_nueva_clave_desde_el_panel_sustituye_a_la_anterior(nav, otro, admin):
    _, antigua = nav.reservar_ok()
    respuesta = admin.post("/admin/jugadores/clave", {"email": "ana@example.com"})
    nueva = clave_en_avisos(admin.get(respuesta.headers["Location"]))
    assert nueva is not None
    assert nueva != antigua
    assert otro.post("/mis-reservas", {"email": "ana@example.com", "clave": antigua}).status_code == 401
    assert otro.post("/mis-reservas", {"email": "ana@example.com", "clave": nueva}).status_code == 200


def test_dar_puntos_a_un_jugador_existente_no_muestra_clave(nav, admin):
    nav.reservar_ok()
    respuesta = admin.post("/admin/jugadores/puntos", {"email": "ana@example.com", "puntos": "10"})
    assert clave_en_avisos(admin.get(respuesta.headers["Location"])) is None


@pytest.mark.parametrize("ruta", ["/admin/jugadores/subir", "/admin/jugadores/clave"])
def test_acciones_sobre_un_jugador_que_no_existe(admin, ruta):
    respuesta = admin.post(ruta, {"email": "nadie@example.com"})
    assert any(c == "error" for c, _ in avisos(admin.get(respuesta.headers["Location"])))


def test_la_busqueda_del_admin_se_mantiene_tras_una_accion(admin):
    respuesta = admin.post("/admin/jugadores/puntos", {"email": "nuevo@example.com", "nombre": "Jugador Nuevo",
                                                       "puntos": "10", "q": "nuevo"})
    assert respuesta.headers["Location"] == "/admin/jugadores?q=nuevo"

