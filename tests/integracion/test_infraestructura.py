"""Infraestructura (F10): persistencia (RF8), datos de demo (RF12), migraciones del esquema, registro en archivo
(RF18), clave secreta y zona horaria.
"""
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from reservas.db import VERSION_ESQUEMA, conectar
from reservas.demo import CLAVE_DEMO, EMAIL_DEMO
from tests.ayudas import crear_app
from tests.integracion.conftest import Navegador, avisos, texto

# --------------------------------------------------------------------------- persistencia (RF8)


def test_las_reservas_se_conservan_al_reiniciar_la_app(tmp_path):
    codigo, clave = Navegador(crear_app(tmp_path)).reservar_ok()
    reiniciada = crear_app(tmp_path)              # misma base de datos, app nueva
    pagina = texto(Navegador(reiniciada).post("/mis-reservas", {"email": "ana@example.com", "clave": clave}))
    assert codigo in pagina


# --------------------------------------------------------------------------- datos de demo (RF12)


def con_demo(tmp_path):
    return crear_app(tmp_path, DATOS_DEMO=True)


def test_la_app_no_arranca_vacia(tmp_path):
    app = con_demo(tmp_path)
    db = conectar(app.config["DATABASE"])
    assert db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] > 50
    assert db.execute("SELECT COUNT(*) FROM jugadores").fetchone()[0] > 10


def solapes(db, condicion: str) -> int:
    """Pares de reservas activas del mismo día que coinciden en el tiempo y cumplen `condicion`."""
    return db.execute(
        "SELECT COUNT(*) FROM reservas a JOIN reservas b ON a.id < b.id AND a.fecha = b.fecha "
        "AND a.estado = 'activa' AND b.estado = 'activa' "
        f"AND a.inicio < b.inicio + b.duracion AND b.inicio < a.inicio + a.duracion AND {condicion}"
    ).fetchone()[0]


def test_los_datos_de_demo_cumplen_las_reglas(tmp_path):
    """Las reservas de demo deben ser posibles según RN1, RN4, RN7 y RN8."""
    db = conectar(con_demo(tmp_path).config["DATABASE"])
    # RN4: como máximo 2 reservas activas por email y día
    assert db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM reservas WHERE estado = 'activa' "
                      "GROUP BY email, fecha)").fetchone()[0] <= 2
    # RN7: ninguna termina después de las 22:00
    assert db.execute("SELECT COUNT(*) FROM reservas WHERE inicio + duracion > 22 * 60").fetchone()[0] == 0
    # RN1: ninguna reserva activa se solapa con otra de la misma pista
    assert solapes(db, "a.pista = b.pista") == 0
    # RN8: nadie está en dos reservas activas a la vez (como titular)
    assert solapes(db, "a.email = b.email") == 0
    # RN9: ningún partido tiene más de 4 jugadores
    assert (db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM participantes GROUP BY reserva_id)")
            .fetchone()[0] or 0) <= 3


def test_las_reservas_canceladas_de_demo_no_ocupan_franjas(tmp_path):
    db = conectar(con_demo(tmp_path).config["DATABASE"])
    assert db.execute("SELECT COUNT(*) FROM reservas WHERE estado = 'cancelada'").fetchone()[0] > 0
    assert db.execute("SELECT COUNT(*) FROM ocupaciones o JOIN reservas r ON r.id = o.reserva_id "
                      "WHERE r.estado = 'cancelada'").fetchone()[0] == 0


def test_el_usuario_de_demo_entra_con_su_clave(tmp_path):
    respuesta = Navegador(con_demo(tmp_path)).post("/mis-reservas", {"email": EMAIL_DEMO, "clave": CLAVE_DEMO})
    assert respuesta.status_code == 200


def test_la_demo_no_se_vuelve_a_cargar_al_reiniciar(tmp_path):
    app = con_demo(tmp_path)
    antes = conectar(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
    con_demo(tmp_path)
    despues = conectar(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
    assert antes == despues


def test_el_comando_demo_no_duplica_datos(tmp_path):
    resultado = con_demo(tmp_path).test_cli_runner().invoke(args=["demo"])
    assert resultado.exit_code != 0
    assert "Ya hay datos de demostración" in resultado.output


def test_regenerar_la_demo_conserva_las_reservas_reales(tmp_path):
    """Lección de la actividad 1 (L11): regenerar la demo no debe borrar reservas reales."""
    app = con_demo(tmp_path)
    codigo, _ = Navegador(app).reservar_ok(email="real@correo.es", fecha="2026-12-28", inicio=21 * 60)
    resultado = app.test_cli_runner().invoke(args=["demo", "--reiniciar"])
    assert resultado.exit_code == 0, resultado.output
    db = conectar(app.config["DATABASE"])
    assert db.execute("SELECT estado FROM reservas WHERE codigo = ?", (codigo,)).fetchone()[0] == "activa"
    assert db.execute("SELECT COUNT(*) FROM reservas WHERE email LIKE '%@example.com'").fetchone()[0] > 50


# --------------------------------------------------------------------------- migraciones del esquema


def base_de_datos_v1(ruta):
    """Base de datos de la primera versión de la app (prompt 1 de la actividad 1): reservas de 1 h con `hora`."""
    db = sqlite3.connect(ruta)
    db.executescript("""
        CREATE TABLE reservas (
            id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT NOT NULL UNIQUE, pista INTEGER NOT NULL,
            fecha TEXT NOT NULL, hora INTEGER NOT NULL, nombre TEXT NOT NULL, email TEXT NOT NULL,
            telefono TEXT NOT NULL, estado TEXT NOT NULL DEFAULT 'activa', creada_en TEXT NOT NULL,
            cancelada_en TEXT);
        INSERT INTO reservas (codigo, pista, fecha, hora, nombre, email, telefono, estado, creada_en)
        VALUES ('PR-ANTIG2', 2, '2026-12-16', 18, 'Álvaro Antiguo', 'antiguo@correo.es', '600111222', 'activa',
                '2026-12-01T10:00:00'),
               ('PR-CANCE2', 1, '2026-12-16', 12, 'Otra Antigua', 'otra@correo.es', '600111222', 'cancelada',
                '2026-12-01T11:00:00');
    """)
    db.commit()
    db.close()


def test_una_base_de_datos_v1_se_migra_a_la_version_actual(tmp_path):
    base_de_datos_v1(tmp_path / "reservas.sqlite3")
    app = crear_app(tmp_path)
    db = conectar(app.config["DATABASE"])
    assert db.execute("PRAGMA user_version").fetchone()[0] == VERSION_ESQUEMA
    antigua = db.execute("SELECT * FROM reservas WHERE codigo = 'PR-ANTIG2'").fetchone()
    assert (antigua["inicio"], antigua["duracion"], antigua["estado"]) == (18 * 60, 60, "activa")
    ocupadas = db.execute("SELECT minuto FROM ocupaciones WHERE reserva_id = ? ORDER BY minuto",
                          (antigua["id"],)).fetchall()
    assert [o[0] for o in ocupadas] == [18 * 60, 18 * 60 + 30]
    assert db.execute("SELECT COUNT(*) FROM ocupaciones WHERE reserva_id = (SELECT id FROM reservas "
                      "WHERE codigo = 'PR-CANCE2')").fetchone()[0] == 0


def test_tras_migrar_la_franja_antigua_sigue_ocupada(tmp_path):
    base_de_datos_v1(tmp_path / "reservas.sqlite3")
    respuesta = Navegador(crear_app(tmp_path)).reservar(pista=2, inicio=18 * 60, email="nuevo@example.com")
    assert respuesta.status_code == 422


def test_tras_migrar_la_busqueda_encuentra_las_reservas_antiguas(tmp_path):
    base_de_datos_v1(tmp_path / "reservas.sqlite3")
    admin = Navegador(crear_app(tmp_path))
    admin.login_admin()
    assert "PR-ANTIG2" in texto(admin.get("/admin/?q=alvaro"))


@pytest.mark.parametrize("version", [2, 3])
def test_bases_de_datos_v2_y_v3_sin_numero_de_version_se_migran(tmp_path, version):
    """Las versiones 2 y 3 no guardaban `user_version`: la app debe deducirla por las columnas."""
    from reservas import db as modulo_db
    from reservas.servicios import transaccion

    conexion = conectar(str(tmp_path / "reservas.sqlite3"))
    with transaccion(conexion):
        modulo_db._v2_reservas_por_minutos(conexion)
        if version == 3:
            modulo_db._v3_partidos_y_jugadores(conexion)
    assert conexion.execute("PRAGMA user_version").fetchone()[0] == 0
    conexion.close()
    app = crear_app(tmp_path)
    db = conectar(app.config["DATABASE"])
    assert db.execute("PRAGMA user_version").fetchone()[0] == VERSION_ESQUEMA
    assert Navegador(app).reservar().status_code == 302


def test_un_jugador_anterior_a_las_claves_debe_pedirla_en_el_club(tmp_path):
    """RN12: los jugadores anteriores a las claves deben pedirla en el club."""
    base_de_datos_v1(tmp_path / "reservas.sqlite3")
    respuesta = Navegador(crear_app(tmp_path)).reservar(email="antiguo@correo.es", fecha="2026-12-17")
    assert respuesta.status_code == 422
    assert any("club" in m for _, m in avisos(respuesta))


def test_migrar_dos_veces_no_cambia_nada(tmp_path):
    base_de_datos_v1(tmp_path / "reservas.sqlite3")
    crear_app(tmp_path)
    crear_app(tmp_path)
    db = conectar(str(tmp_path / "reservas.sqlite3"))
    assert db.execute("SELECT COUNT(*) FROM reservas").fetchone()[0] == 2


def test_la_base_de_datos_usa_wal(app):
    assert conectar(app.config["DATABASE"]).execute("PRAGMA journal_mode").fetchone()[0] == "wal"


# --------------------------------------------------------------------------- registro en archivo (RF18)


def test_el_registro_se_escribe_en_el_archivo(tmp_path):
    archivo = tmp_path / "app.log"
    app = crear_app(tmp_path, LOG_ARCHIVO=str(archivo))
    try:
        Navegador(app).reservar_ok()
        contenido = archivo.read_text(encoding="utf-8")
        assert "reserva_creada" in contenido
    finally:
        # El manejador del archivo se añade al logger «reservas», compartido por todas las apps de la prueba.
        import logging

        for manejador in list(logging.getLogger("reservas").handlers):
            if getattr(manejador, "baseFilename", None) == str(archivo):
                logging.getLogger("reservas").removeHandler(manejador)
                manejador.close()


# --------------------------------------------------------------------------- clave secreta y zona horaria


def test_la_clave_secreta_se_guarda_y_se_reutiliza(tmp_path, monkeypatch):
    """Sin SECRET_KEY, la app crea una y la guarda: tras reiniciar, las sesiones siguen valiendo."""
    monkeypatch.delenv("SECRET_KEY", raising=False)
    archivo = tmp_path / "secret_key"
    primera = crear_app(tmp_path, SECRET_KEY=None, ARCHIVO_SECRET_KEY=str(archivo))
    segunda = crear_app(tmp_path, SECRET_KEY=None, ARCHIVO_SECRET_KEY=str(archivo))
    assert archivo.exists()
    assert len(primera.config["SECRET_KEY"]) >= 32
    assert primera.config["SECRET_KEY"] == segunda.config["SECRET_KEY"]


def test_la_clave_secreta_del_entorno_tiene_prioridad(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "clave-del-entorno")
    app = crear_app(tmp_path, SECRET_KEY=None, ARCHIVO_SECRET_KEY=str(tmp_path / "secret_key"))
    assert app.config["SECRET_KEY"] == "clave-del-entorno"
    assert not (tmp_path / "secret_key").exists()


def test_una_zona_horaria_desconocida_no_impide_arrancar(tmp_path, caplog):
    from reservas.utils import ahora

    app = crear_app(tmp_path, AHORA=None, ZONA_HORARIA="Marte/Olympus")
    with app.app_context():
        assert abs((datetime.now() - ahora()).total_seconds()) < 60
    assert "Zona horaria" in caplog.text


def test_sin_hora_fijada_se_usa_la_hora_de_madrid(tmp_path):
    from reservas.utils import ahora

    app = crear_app(tmp_path, AHORA=None)
    with app.app_context():
        momento = ahora()
    real = datetime.now(ZoneInfo("Europe/Madrid")).replace(tzinfo=None)
    assert abs((real - momento).total_seconds()) < 60
    assert momento.tzinfo is None


# --------------------------------------------------------------------------- arranque (app/main.py, prompt 17)
# Requisito: «en producción, `python main.py --produccion` (waitress)». Importar main.py crearía la app real en
# app/instance/, así que se sustituye `create_app` por la app de pruebas y `waitress.serve` por una que solo anota.


@pytest.fixture
def arrancar(tmp_path, monkeypatch):
    """Ejecuta main.main() con los argumentos dados y devuelve lo que recibió serve() o app.run()."""
    import importlib
    import sys

    import waitress

    import reservas

    def ejecutar(*argumentos, **config):
        llamadas = {}
        app = crear_app(tmp_path, **config)
        monkeypatch.setattr(reservas, "create_app", lambda *a, **k: app)
        monkeypatch.setattr(waitress, "serve", lambda app, **opciones: llamadas.update(serve=opciones))
        monkeypatch.setattr(app, "run", lambda **opciones: llamadas.update(run=opciones))
        monkeypatch.setattr(sys, "argv", ["main.py", *argumentos])
        monkeypatch.delitem(sys.modules, "main", raising=False)
        importlib.import_module("main").main()
        return llamadas
    return ejecutar


def test_en_produccion_se_sirve_con_waitress_8_hilos_y_1000_conexiones(arrancar, monkeypatch):
    monkeypatch.setenv("PORT", "8123")
    monkeypatch.delenv("HOST", raising=False)
    llamadas = arrancar("--produccion")
    assert llamadas == {"serve": {"host": "127.0.0.1", "port": 8123, "threads": 8, "connection_limit": 1000}}


def test_en_produccion_no_arranca_con_la_contrasena_por_defecto(arrancar):
    with pytest.raises(SystemExit, match="ADMIN_PASSWORD"):
        arrancar("--produccion", ADMIN_PASSWORD="admin123")


def test_sin_produccion_usa_el_servidor_de_desarrollo(arrancar, monkeypatch):
    monkeypatch.setenv("PORT", "5050")
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    assert arrancar() == {"run": {"debug": False, "port": 5050}}
