"""Seguridad por HTTP (F4): CSRF, cabeceras, cookies, límites de intentos (RN13), escape de HTML, inyección SQL,
páginas de error y registro de actividad (RF18).
"""
import logging
import re
import sqlite3

import pytest

from reservas import servicios as sv
from tests.ayudas import crear_app
from tests.integracion.conftest import Navegador, texto

# --------------------------------------------------------------------------- CSRF


@pytest.mark.parametrize(("ruta", "datos"), [
    ("/reservar", {"pista": "1", "fecha": "2026-12-16", "inicio": "600", "duracion": "60", "nombre": "Ana Pérez",
                   "email": "ana@example.com", "telefono": "600111222"}),
    ("/cancelar", {"codigo": "PR-ABC234", "email": "ana@example.com"}),
    ("/mis-reservas", {"email": "ana@example.com"}),
    ("/admin/login", {"password": "admin-pruebas"}),
    ("/olvidar", {}),
])
def test_un_formulario_sin_token_csrf_se_rechaza(nav, ruta, datos):
    assert nav.post(ruta, datos, csrf=False).status_code == 400


def test_un_token_csrf_falso_se_rechaza(nav):
    nav.token()   # la sesión ya tiene un token
    assert nav.post("/admin/login", {"password": "admin-pruebas", "csrf_token": "falso"}).status_code == 400


def test_el_token_de_otra_sesion_no_sirve(nav, otro):
    """Un atacante no puede usar su propio token en el navegador de la víctima."""
    assert otro.post("/admin/login", {"password": "admin-pruebas", "csrf_token": nav.token()}).status_code == 400


def test_una_peticion_rechazada_por_csrf_no_guarda_nada(nav, db):
    nav.post("/reservar", {"pista": "1", "fecha": "2026-12-16", "inicio": "600", "duracion": "60",
                           "nombre": "Ana Pérez", "email": "ana@example.com", "telefono": "600111222"}, csrf=False)
    assert db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == 0


# --------------------------------------------------------------------------- cabeceras y cookies


@pytest.mark.parametrize("ruta", ["/", "/partidos", "/no-existe", "/admin/login"])
def test_cabeceras_de_seguridad(nav, ruta):
    cabeceras = nav.get(ruta).headers
    csp = cabeceras["Content-Security-Policy"]
    assert "script-src 'self'" in csp
    assert "unsafe-inline" not in csp.split("script-src")[1].split(";")[0]   # sin scripts en línea
    assert "frame-ancestors 'none'" in csp
    assert cabeceras["X-Frame-Options"] == "DENY"
    assert cabeceras["X-Content-Type-Options"] == "nosniff"
    assert cabeceras["Referrer-Policy"] == "same-origin"


def test_la_cookie_de_sesion_es_httponly_y_samesite_lax(nav):
    cookie = nav.get("/cancelar").headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


@pytest.mark.parametrize("ruta", ["/", "/reservar?pista=1&fecha=2026-12-16&inicio=600", "/mis-reservas", "/cancelar",
                                  "/partidos", "/admin/login"])
def test_las_paginas_no_tienen_javascript_en_linea(nav, ruta):
    """La CSP prohíbe los scripts en línea: si una página los tuviera, no funcionarían."""
    pagina = texto(nav.get(ruta))
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", pagina)
    assert not re.search(r"\son[a-z]+\s*=", pagina)


# --------------------------------------------------------------------------- escape de HTML (XSS)

XSS = "<script>alert(1)</script>"


def test_un_nombre_con_html_se_muestra_escapado_en_la_confirmacion(nav):
    codigo, _ = nav.reservar_ok(nombre=XSS)
    pagina = texto(nav.get(f"/reserva/{codigo}"))
    assert XSS not in pagina
    assert "&lt;script&gt;" in pagina


@pytest.mark.parametrize("ruta", ["/admin/?fecha=2026-12-16", "/admin/jugadores", "/admin/?q=alert"])
def test_un_nombre_con_html_se_muestra_escapado_en_el_panel(nav, admin, ruta):
    """S6 de la actividad 1: un nombre de jugador se metía en un atributo onsubmit del panel."""
    nav.reservar_ok(nombre=XSS + "'\"")
    pagina = texto(admin.get(ruta))
    assert XSS not in pagina


# --------------------------------------------------------------------------- inyección SQL


@pytest.mark.parametrize("texto_busqueda", ["' OR 1=1 --", "%' OR '1'='1", "'; DROP TABLE reservas; --"])
def test_el_buscador_no_admite_inyeccion_sql(nav, admin, db, texto_busqueda):
    codigo, _ = nav.reservar_ok()
    respuesta = admin.get("/admin/", query_string={"q": texto_busqueda})
    assert respuesta.status_code == 200
    assert codigo not in texto(respuesta)   # el panel muestra hoy; la reserva es de mañana: solo saldría buscando
    assert db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == 1


# --------------------------------------------------------------------------- límites de intentos (RN13)


def test_tras_5_contrasenas_fallidas_se_bloquea_el_login(nav):
    for _ in range(5):
        assert nav.login_admin("mala").status_code == 401
    assert nav.login_admin("mala").status_code == 429
    assert nav.login_admin().status_code == 429          # ni siquiera con la buena


def test_el_bloqueo_es_por_ip(app, nav):
    for _ in range(5):
        nav.login_admin("mala")
    assert Navegador(app, ip="192.168.1.50").login_admin().status_code == 302


def test_tras_10_claves_fallidas_se_bloquea_mis_reservas(nav, otro):
    nav.reservar_ok()
    for _ in range(10):
        assert otro.post("/mis-reservas", {"email": "ana@example.com", "clave": "AAAA-BBBB"}).status_code == 401
    assert otro.post("/mis-reservas", {"email": "ana@example.com", "clave": "AAAA-BBBB"}).status_code == 429


def test_las_claves_fallidas_al_cancelar_tambien_cuentan(nav, otro):
    codigo, _ = nav.reservar_ok()
    for _ in range(10):
        otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com", "clave": "AAAA-BBBB"})
    assert otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com"}).status_code == 429


def test_tras_20_reservas_en_una_hora_se_bloquea_reservar(nav):
    for i in range(20):
        nav.reservar_ok(pista=i % 3 + 1, inicio=9 * 60 + 60 * (i // 3), email=f"p{i}@example.com")
    respuesta = nav.reservar(pista=1, inicio=20 * 60, email="p20@example.com")
    assert respuesta.status_code == 429
    assert "Demasiados intentos" in texto(respuesta)


# --------------------------------------------------------------------------- páginas de error


def test_pagina_404_propia(nav):
    respuesta = nav.get("/no-existe")
    assert respuesta.status_code == 404
    assert "No encontrado" in texto(respuesta)


def test_metodo_no_permitido(nav):
    assert nav.get("/olvidar").status_code == 405
    assert nav.get("/partidos/PR-ABC234/salir").status_code == 405


def test_base_de_datos_ocupada_da_503(nav, monkeypatch):
    def ocupada(*_args, **_kwargs):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(sv, "partidos_abiertos", ocupada)
    respuesta = nav.get("/partidos")
    assert respuesta.status_code == 503
    assert "Servicio ocupado" in texto(respuesta)


def test_un_error_de_base_de_datos_no_muestra_detalles_internos(nav, monkeypatch):
    def rota(*_args, **_kwargs):
        raise sqlite3.OperationalError("no such table: secreta_interna")

    monkeypatch.setattr(sv, "partidos_abiertos", rota)
    respuesta = nav.get("/partidos")
    assert respuesta.status_code == 500
    assert "secreta_interna" not in texto(respuesta)


def test_aviso_de_contrasena_por_defecto_solo_para_el_admin(tmp_path):
    """Si no se cambia la contraseña de admin, el panel lo avisa; al público no se le dice (sería una pista)."""
    app = crear_app(tmp_path, ADMIN_PASSWORD="admin123")
    admin, publico = Navegador(app), Navegador(app)
    admin.login_admin("admin123")
    assert "contraseña de administración por defecto" in texto(admin.get("/admin/"))
    assert "contraseña de administración por defecto" not in texto(publico.get("/"))


def test_sin_contrasena_por_defecto_no_hay_aviso(admin):
    assert "contraseña de administración por defecto" not in texto(admin.get("/admin/"))


# --------------------------------------------------------------------------- registro de actividad (RF18)


def test_se_registran_las_acciones_importantes(nav, otro, caplog):
    caplog.set_level(logging.INFO, logger="reservas.auditoria")
    codigo, clave = nav.reservar_ok()
    otro.post("/cancelar", {"codigo": codigo, "email": "ana@example.com", "clave": "AAAA-BBBB"})
    otro.login_admin("mala")
    nav.post("/cancelar", {"codigo": codigo, "email": "ana@example.com"})
    eventos = [r.getMessage().split(" ")[0] for r in caplog.records if r.name == "reservas.auditoria"]
    assert eventos == ["reserva_creada", "clave_incorrecta", "admin_login_fallido", "reserva_cancelada"]


def test_el_registro_no_guarda_claves_ni_contrasenas(nav, otro, caplog):
    caplog.set_level(logging.INFO)
    _, clave = nav.reservar_ok()
    otro.post("/mis-reservas", {"email": "ana@example.com", "clave": clave})
    otro.login_admin("contrasena-secreta")
    otro.login_admin()
    registro = caplog.text
    assert clave not in registro
    assert clave.replace("-", "") not in registro
    assert "contrasena-secreta" not in registro
    assert "admin-pruebas" not in registro


def test_el_registro_incluye_la_ip(app, caplog):
    caplog.set_level(logging.INFO, logger="reservas.auditoria")
    Navegador(app, ip="203.0.113.7").login_admin("mala")
    assert "ip=203.0.113.7" in caplog.text
