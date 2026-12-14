"""Configuración del club (F10): club.toml y su validación.

Primero se comprueba que la configuración que trae la app coincide con los requisitos; después, que un archivo
mal escrito se rechaza con un error claro en lugar de arrancar con valores absurdos.
"""
import pytest

from reservas import servicios as sv
from reservas.servicios.comun import RUTA_CONFIG

VALIDA = """
[horario]
apertura = "09:00"
cierre = "22:00"
[reglas]
dias_antelacion = 14
max_reservas_dia_por_email = 2
horas_min_cancelacion = 2
[partidos]
plazas = 4
puntos_por_hora = 10
max_ajuste_puntos = 1000
[[pistas]]
numero = 1
nombre = "Pista 1"
[[niveles]]
nombre = "Iniciación"
minimo = 0
[[niveles]]
nombre = "Intermedio"
minimo = 100
"""


def escribir(tmp_path, texto):
    ruta = tmp_path / "club.toml"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def test_la_configuracion_de_la_app_coincide_con_los_requisitos():
    conf = sv.cargar_configuracion(RUTA_CONFIG)
    assert len(conf["PISTAS"]) == 3                                          # RF1
    assert (conf["APERTURA"], conf["CIERRE"]) == (9 * 60, 22 * 60)           # RF1, RN7
    assert conf["DIAS_ANTELACION"] == 14                                     # RN3
    assert conf["MAX_RESERVAS_DIA_POR_EMAIL"] == 2                           # RN4
    assert conf["HORAS_MIN_CANCELACION"] == 2                                # RN5, RN10
    assert conf["PLAZAS_PARTIDO"] == 4                                       # RN9
    assert conf["PUNTOS_POR_HORA"] == 10                                     # RF14
    assert conf["MAX_AJUSTE_PUNTOS"] == 1000                                 # RN11
    assert [(n[1], n[2]) for n in conf["NIVELES"]] == [                      # RF14
        ("Iniciación", 0), ("Intermedio", 100), ("Avanzado", 250), ("Experto", 500)]


def test_una_configuracion_valida_se_carga(tmp_path):
    conf = sv.cargar_configuracion(escribir(tmp_path, VALIDA))
    assert conf["PISTAS"] == {1: "Pista 1"}
    assert conf["NIVELES"] == [(1, "Iniciación", 0), (2, "Intermedio", 100)]


@pytest.mark.parametrize(("cambio", "nuevo"), [
    ('apertura = "09:00"', 'apertura = "09:15"'),             # no cae en una media hora
    ('cierre = "22:00"', 'cierre = "08:00"'),                 # cierra antes de abrir
    ('cierre = "22:00"', 'cierre = "09:00"'),                 # abre y cierra a la vez
    ("minimo = 0", "minimo = 10"),                            # el primer nivel no empieza en 0
    ("minimo = 100", "minimo = 0"),                           # niveles repetidos
    ("plazas = 4", "plazas = 1"),                             # un partido de una persona
    ("dias_antelacion = 14", "dias_antelacion = muchos"),     # TOML mal escrito
    ("dias_antelacion = 14", 'dias_antelacion = "catorce"'),  # no es un número
    ('apertura = "09:00"', 'apertura = "nueve"'),             # hora mal escrita
    ("[[pistas]]\nnumero = 1\nnombre = \"Pista 1\"", ""),     # falta la sección de pistas
    ("[partidos]", "[partido]"),                              # falta una sección
])
def test_una_configuracion_no_valida_se_rechaza(tmp_path, cambio, nuevo):
    assert cambio in VALIDA
    with pytest.raises(sv.ConfiguracionError):
        sv.cargar_configuracion(escribir(tmp_path, VALIDA.replace(cambio, nuevo)))


def test_una_lista_de_pistas_vacia_se_rechaza(tmp_path):
    """Distinto de que falte la sección: aquí la sección existe pero no tiene ninguna pista."""
    texto = "pistas = []\n" + VALIDA.replace('[[pistas]]\nnumero = 1\nnombre = "Pista 1"', "")
    with pytest.raises(sv.ConfiguracionError, match="al menos una pista"):
        sv.cargar_configuracion(escribir(tmp_path, texto))


def test_un_archivo_inexistente_se_rechaza(tmp_path):
    with pytest.raises(sv.ConfiguracionError):
        sv.cargar_configuracion(tmp_path / "no-existe.toml")


def test_el_error_explica_que_falla(tmp_path):
    with pytest.raises(sv.ConfiguracionError, match="plazas"):
        sv.cargar_configuracion(escribir(tmp_path, VALIDA.replace("plazas = 4", "plazas = 1")))
