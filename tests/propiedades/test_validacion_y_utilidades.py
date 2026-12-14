"""Propiedades de la validación y de las funciones auxiliares: RN6, RF9, RF10, RF14 y RF17."""
import csv
import io
import sqlite3
from datetime import date, datetime, timedelta

from hypothesis import assume, example, given
from hypothesis import strategies as st

from reservas import servicios as sv
from reservas.servicios.comun import normalizar_texto, patron_like
from reservas.servicios.jugadores import generar_clave, hash_clave, nivel_de, normalizar_clave
from reservas.utils import ocultar_email

# Texto cualquiera, salvo el carácter nulo y los sustitutos sueltos de UTF-16, que no pueden llegar en un formulario.
texto = st.text(st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"), max_size=40)
CAMPOS = ["pista", "fecha", "inicio", "duracion", "nombre", "email", "telefono", "abierta"]

# --------------------------------------------------------------------------- validación (RN6)


@given(st.dictionaries(st.sampled_from(CAMPOS), texto))
def test_la_validacion_de_un_formulario_cualquiera_solo_falla_con_un_error_de_negocio(formulario):
    """Con cualquier formulario, o se aceptan los datos o se rechazan con un mensaje para el usuario, nunca con una
    excepción inesperada (que sería un error 500)."""
    try:
        sv.validar_datos(formulario)
        mensaje = None
    except sv.ReservaError as error:
        mensaje = str(error)
    assert mensaje is None or mensaje.strip()      # si se rechaza, con un mensaje no vacío


formulario_casi_valido = st.fixed_dictionaries({
    "pista": st.sampled_from(["1", "2", "3", "0", "4", "-1", " 2"]),
    "fecha": st.dates(date(2026, 1, 1), date(2027, 12, 31)).map(date.isoformat),
    "inicio": st.integers(0, 24 * 60).map(str),
    "duracion": st.sampled_from(["30", "60", "90", "120"]),
    "nombre": texto,
    "email": st.one_of(st.emails(), texto),
    "telefono": st.from_regex(r"\+?[0-9 ]{7,17}", fullmatch=True),
})


@given(formulario_casi_valido)
def test_lo_que_se_acepta_cumple_rn6(formulario):
    """Si la validación acepta los datos, cumplen los requisitos: pista existente, media hora de la cuadrícula, 60 o
    90 min, nombre de 2 a 80 caracteres, email con formato válido y teléfono de 9 a 15 dígitos."""
    try:
        datos = sv.validar_datos(formulario)
    except sv.ReservaError:
        return
    assert datos.pista in sv.PISTAS
    assert sv.APERTURA <= datos.inicio < sv.CIERRE
    assert datos.inicio % 30 == 0
    assert datos.duracion in (60, 90)
    assert 2 <= len(datos.nombre) <= 80
    assert datos.nombre == datos.nombre.strip()
    assert datos.email == datos.email.strip().lower()
    assert "@" in datos.email
    assert len(datos.email) <= 120
    digitos = datos.telefono.replace(" ", "").lstrip("+")
    assert digitos.isdigit()


# --------------------------------------------------------------------------- búsqueda sin tildes (RF9)


@given(texto)
def test_normalizar_es_idempotente_y_quita_tildes(cualquiera):
    normalizado = normalizar_texto(cualquiera)
    assert normalizar_texto(normalizado) == normalizado
    assert not any(letra in normalizado for letra in "áéíóúÁÉÍÓÚüÜ")


@given(buscado=texto, antes=texto, despues=texto, otro=texto)
@example(buscado="%", antes="", despues="", otro="abc")      # comodín de LIKE
@example(buscado="_", antes="", despues="", otro="a")        # comodín de un carácter
@example(buscado="\\", antes="", despues="", otro="x")       # carácter de escape
@example(buscado="peña", antes="", despues="", otro="PENA")
def test_la_busqueda_encuentra_exactamente_lo_que_contiene_el_texto(buscado, antes, despues, otro):
    """El patrón de búsqueda equivale a «contiene» sobre el texto normalizado, sin que %, _ o \\ actúen como
    comodines. Se comprueba en SQLite, con el mismo LIKE ... ESCAPE que usa la app."""
    patron = patron_like(buscado)
    assume(patron is not None)
    aguja = normalizar_texto(buscado).strip()
    db = sqlite3.connect(":memory:")
    for pajar in (normalizar_texto(antes + buscado + despues), normalizar_texto(otro)):
        encontrado = db.execute("SELECT ? LIKE ? ESCAPE '\\'", (pajar, patron)).fetchone()[0] == 1
        assert encontrado == (aguja in pajar), (pajar, patron)


# --------------------------------------------------------------------------- CSV sin fórmulas (RF10)


# Caracteres con los que una hoja de cálculo empieza una fórmula. Un texto al azar casi nunca empieza por ellos: con la
# semilla fija, que se probara o no cada uno dependía de la versión de Python (prompt 17, L36). Por eso se generan a
# propósito y, además, hay un ejemplo fijo para cada uno.
PELIGROSOS = ("=", "+", "-", "@", "\t", "\r")
celda = st.one_of(texto, st.builds(lambda inicio, resto: inicio + resto, st.sampled_from(PELIGROSOS), texto))

fila_csv = st.fixed_dictionaries({
    "codigo": celda, "fecha": celda, "inicio": st.sampled_from(range(540, 1320, 30)),
    "duracion": st.sampled_from([60, 90]),
    "pista": st.integers(0, 5), "nombre": celda, "email": celda, "telefono": celda, "estado": celda,
})


def _fila_con(inicio: str) -> dict:
    return {"codigo": "PR-ABC234", "fecha": "2026-12-16", "inicio": 600, "duracion": 60, "pista": 1,
            "nombre": f"{inicio}Ana", "email": "ana@example.com", "telefono": "600111222", "estado": "activa"}


@given(st.lists(fila_csv, max_size=5))
@example([_fila_con("=")])
@example([_fila_con("+")])
@example([_fila_con("-")])
@example([_fila_con("@")])
@example([_fila_con("\t")])
@example([_fila_con("\r")])
def test_ninguna_celda_del_csv_empieza_por_una_formula(filas):
    """Lo que escriba un usuario no puede ejecutarse como fórmula al abrir el CSV en una hoja de cálculo, y quitando
    la comilla de protección se recupera el texto original."""
    contenido = sv.exportar_csv(filas)
    leidas = list(csv.reader(io.StringIO(contenido.lstrip("﻿"), newline=""), delimiter=";"))
    assert len(leidas) == len(filas) + 1
    for fila, original in zip(leidas[1:], filas, strict=True):
        for celda in fila:
            assert celda[:1] not in ("=", "+", "-", "@", "\t", "\r")
        nombre = fila[6]
        assert (nombre[1:] if nombre.startswith("'") and original["nombre"][:1] in "=+-@\t\r" else nombre) \
            == original["nombre"]


# --------------------------------------------------------------------------- niveles (RF14)


@given(st.integers(-5000, 5000), st.integers(0, 5000))
def test_mas_puntos_nunca_bajan_de_nivel(puntos, mas):
    assert nivel_de(puntos + mas)["numero"] >= nivel_de(puntos)["numero"]


@given(st.integers(-5000, 5000))
def test_el_nivel_es_coherente(puntos):
    nivel = nivel_de(puntos)
    assert 0 <= nivel["progreso"] <= 100
    assert nivel["faltan"] >= 0
    if nivel["numero"] > 1:
        assert puntos >= nivel["minimo"]
    if nivel["siguiente"] is not None:
        # con los puntos que «faltan» se sube exactamente un nivel, y con uno menos todavía no
        assert nivel_de(puntos + nivel["faltan"])["numero"] == nivel["numero"] + 1
        assert nivel_de(puntos + nivel["faltan"] - 1)["numero"] == nivel["numero"]


# --------------------------------------------------------------------------- clave de jugador (RF17)


@given(st.sampled_from(["", "-", " ", "  ", " - "]), st.booleans())
def test_la_clave_se_acepta_en_minusculas_y_con_o_sin_guion(separador, minusculas):
    clave = generar_clave()
    escrita = clave.replace("-", separador)
    escrita = escrita.lower() if minusculas else escrita
    assert normalizar_clave(escrita) == normalizar_clave(clave)
    assert hash_clave(escrita) == hash_clave(clave)


# --------------------------------------------------------------------------- privacidad


@given(st.emails())
def test_ocultar_email_conserva_el_dominio_y_oculta_el_usuario(email):
    usuario, _, dominio = email.partition("@")
    oculto = ocultar_email(email)
    assert oculto.endswith("@" + dominio)
    assert oculto.startswith(usuario[:2])
    if len(usuario) > 2:
        assert usuario not in oculto


# --------------------------------------------------------------------------- calendario


@given(st.datetimes(datetime(2026, 1, 1), datetime(2027, 12, 31)).map(lambda d: d.replace(second=0, microsecond=0)))
def test_la_fecha_maxima_es_siempre_14_dias_despues(ahora):
    assert sv.fecha_max(ahora) - ahora.date() == timedelta(days=sv.DIAS_ANTELACION)
