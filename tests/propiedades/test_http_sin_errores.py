"""Propiedad de robustez: con cualquier dato en formularios y en la dirección, la app nunca responde con un error
interno (500). Un dato incorrecto debe dar una página con su mensaje (400, 401, 404, 422...), nunca una excepción.

La app se crea una vez por módulo y acumula datos entre ejemplos, lo que añade variedad. La protección CSRF y los
límites de intentos se desactivan aquí: se prueba qué hace la app con los datos, no si deja pasar la petición (eso
ya lo prueban las pruebas de integración).
"""
import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.ayudas import crear_app

texto = st.text(st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"), max_size=30)
numero_o_texto = st.one_of(st.integers(-10**6, 10**6).map(str), texto)
codigo = st.one_of(st.from_regex(r"PR-[A-Z0-9]{6}", fullmatch=True), st.text("ABCDEFPR-0123456789", max_size=12))
SIN_LIMITES = (10**9, 60)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    return crear_app(tmp_path_factory.mktemp("http"), CSRF_ENABLED=False, LIMITE_LOGIN=SIN_LIMITES,
                     LIMITE_CLAVE=SIN_LIMITES, LIMITE_ALTAS=SIN_LIMITES)


@pytest.fixture(scope="module")
def publico(app):
    return app.test_client()


@pytest.fixture(scope="module")
def admin(app):
    cliente = app.test_client()
    assert cliente.post("/admin/login", data={"password": "admin-pruebas"}).status_code == 302
    return cliente


def sin_error_interno(respuesta):
    assert respuesta.status_code < 500, respuesta.get_data(as_text=True)[:500]


@given(st.fixed_dictionaries({}, optional={c: numero_o_texto for c in
                                          ["pista", "fecha", "inicio", "duracion", "nombre", "email", "telefono",
                                           "clave", "abierta"]}))
def test_reservar_con_cualquier_formulario(publico, formulario):
    sin_error_interno(publico.post("/reservar", data=formulario))


@given(st.fixed_dictionaries({}, optional={"pista": numero_o_texto, "fecha": numero_o_texto,
                                           "inicio": numero_o_texto}))
def test_abrir_el_formulario_con_cualquier_franja(publico, consulta):
    sin_error_interno(publico.get("/reservar", query_string=consulta))


@given(numero_o_texto)
def test_la_cuadricula_con_cualquier_fecha(publico, fecha):
    sin_error_interno(publico.get("/", query_string={"fecha": fecha}))


@given(numero_o_texto)
def test_los_partidos_con_cualquier_nivel(publico, nivel):
    sin_error_interno(publico.get("/partidos", query_string={"nivel": nivel}))


@given(st.fixed_dictionaries({}, optional={"codigo": codigo, "email": texto, "clave": texto}))
def test_cancelar_y_mis_reservas_con_cualquier_dato(publico, formulario):
    sin_error_interno(publico.post("/cancelar", data=formulario))
    sin_error_interno(publico.post("/mis-reservas", data=formulario))


@given(codigo, st.fixed_dictionaries({}, optional={"nombre": texto, "email": texto, "telefono": texto,
                                                   "clave": texto}))
def test_partidos_con_cualquier_codigo_y_formulario(publico, cod, formulario):
    sin_error_interno(publico.get(f"/partidos/{cod}"))
    sin_error_interno(publico.post(f"/partidos/{cod}", data=formulario))
    sin_error_interno(publico.post(f"/partidos/{cod}/salir", data=formulario))
    sin_error_interno(publico.get(f"/reserva/{cod}"))


@given(texto, numero_o_texto)
def test_el_panel_con_cualquier_busqueda_y_fecha(admin, busqueda, fecha):
    sin_error_interno(admin.get("/admin/", query_string={"q": busqueda, "fecha": fecha}))
    sin_error_interno(admin.get("/admin/exportar.csv", query_string={"fecha": fecha}))
    sin_error_interno(admin.get("/admin/jugadores", query_string={"q": busqueda}))


@given(st.fixed_dictionaries({}, optional={"email": texto, "nombre": texto, "puntos": numero_o_texto,
                                           "motivo": texto, "q": texto}))
def test_ajustar_puntos_con_cualquier_formulario(admin, formulario):
    sin_error_interno(admin.post("/admin/jugadores/puntos", data=formulario))
    sin_error_interno(admin.post("/admin/jugadores/subir", data=formulario))
    sin_error_interno(admin.post("/admin/jugadores/clave", data=formulario))


@given(texto)
def test_el_login_con_cualquier_destino(publico, siguiente):
    sin_error_interno(publico.get("/admin/login", query_string={"siguiente": siguiente}))
    sin_error_interno(publico.post("/admin/login", data={"password": "mala", "siguiente": siguiente}))
