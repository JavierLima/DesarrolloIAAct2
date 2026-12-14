"""Utilidades de tiempo, textos y presentación (F11).

Prioridad baja (P3). Para el formato de presentación no hay requisito escrito: el oráculo es el texto que la app
muestra en español (por ejemplo, «miércoles 16 de diciembre de 2026»).
"""
from datetime import date, datetime

import pytest

from reservas import servicios as sv
from reservas import utils

# --------------------------------------------------------------------------- tiempo


def test_la_cuadricula_va_de_9_a_22_en_medias_horas():
    """RF1: 26 medias horas, de 9:00 a 21:30 (la última termina a las 22:00)."""
    inicios = list(sv.inicios())
    assert (inicios[0], inicios[-1], len(inicios)) == (9 * 60, 21 * 60 + 30, 26)
    assert all(b - a == 30 for a, b in zip(inicios, inicios[1:], strict=False))


@pytest.mark.parametrize(("minutos", "texto"), [(0, "00:00"), (9 * 60, "09:00"), (21 * 60 + 30, "21:30"),
                                                (22 * 60, "22:00")])
def test_hhmm(minutos, texto):
    assert sv.hhmm(minutos) == texto


def test_medias_horas_de_una_reserva():
    assert list(sv.medias_horas(600, 90)) == [600, 630, 660]


@pytest.mark.parametrize(("ahora", "pasada"), [
    (datetime(2026, 12, 16, 9, 59), False), (datetime(2026, 12, 16, 10, 0), True),
    (datetime(2026, 12, 16, 10, 1), True), (datetime(2026, 12, 15, 23, 59), False),
])
def test_franja_pasada(ahora, pasada):
    """RN2: una franja ya no se puede reservar en cuanto empieza."""
    assert sv.franja_pasada(date(2026, 12, 16), 600, ahora) is pasada


def test_fecha_maxima_de_reserva():
    """RN3: hasta 14 días después de hoy."""
    assert sv.fecha_max(datetime(2026, 12, 15, 23, 0)) == date(2026, 12, 29)


@pytest.mark.parametrize(("texto", "fecha"), [("2026-12-16", date(2026, 12, 16)), ("", None), (None, None),
                                               ("16/12/2026", None), ("2026-13-01", None)])
def test_parsear_fecha(texto, fecha):
    assert sv.parsear_fecha(texto) == fecha


@pytest.mark.parametrize("dia", range(14, 21))
def test_lunes_de_la_semana(dia):
    assert sv.lunes_de(date(2026, 12, dia)) == date(2026, 12, 14)


# --------------------------------------------------------------------------- textos


@pytest.mark.parametrize(("texto", "normalizado"), [
    ("ÁLVARO Peña", "alvaro pena"), ("José María", "jose maria"), ("ÜBER", "uber"), ("", ""), (None, ""),
])
def test_normalizar_texto(texto, normalizado):
    assert sv.normalizar_texto(texto) == normalizado


@pytest.mark.parametrize(("email", "normalizado"), [(" Ana@Example.COM ", "ana@example.com"), (None, "")])
def test_normalizar_email(email, normalizado):
    assert sv.normalizar_email(email) == normalizado


def test_codigo_de_reserva():
    """RF4: «PR-» y 6 caracteres sin 0/O ni 1/I/L."""
    codigos = [sv.generar_codigo() for _ in range(200)]
    assert all(c.startswith("PR-") and len(c) == 9 for c in codigos)
    assert not set("".join(c[3:] for c in codigos)) & set("01OIL")
    assert len(set(codigos)) == 200


# --------------------------------------------------------------------------- presentación


@pytest.mark.parametrize(("valor", "texto"), [
    (date(2026, 12, 16), "miércoles 16 de diciembre de 2026"),
    ("2026-01-04", "domingo 4 de enero de 2026"),
])
def test_fecha_larga(valor, texto):
    assert utils.fecha_larga(valor) == texto


def test_franja():
    assert utils.franja(600, 90) == "10:00 – 11:30"


@pytest.mark.parametrize(("horas", "texto"), [(2.5, "2,5 h"), (3.0, "3 h"), (0, "0 h")])
def test_horas_en_espanol(horas, texto):
    assert utils.horas_es(horas) == texto


def test_dia_corto():
    assert [utils.dia_corto(date(2026, 12, d)) for d in (14, 20)] == ["Lun", "Dom"]


def test_rango_de_una_semana():
    assert utils.rango_semana(date(2026, 12, 14), date(2026, 12, 20)) == "del lunes 14 al domingo 20 de diciembre"
    assert (utils.rango_semana(date(2026, 12, 28), date(2027, 1, 3))
            == "del lunes 28 de diciembre al domingo 3 de enero")


@pytest.mark.parametrize("email", ["ana.perez@example.com", "ab@example.com", "a@example.com"])
def test_ocultar_email_no_muestra_el_usuario_entero(email):
    usuario, dominio = email.split("@")
    oculto = utils.ocultar_email(email)
    assert oculto.endswith("@" + dominio)
    assert oculto.split("@")[0] != usuario or len(usuario) < 2
    assert "•" in oculto
