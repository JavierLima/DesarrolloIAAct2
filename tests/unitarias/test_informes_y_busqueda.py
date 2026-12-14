"""Panel de administración (F9): estadísticas (RF7), búsqueda (RF9), CSV (RF10) y ocupación semanal (RF11)."""
import csv
import io
from datetime import date

import pytest

from reservas import servicios as sv
from tests.ayudas import AHORA, H10, H11, MANANA, reservar

MEDIAS_HORAS_DEL_DIA = 3 * 26   # 3 pistas × medias horas de 9:00 a 22:00

# --------------------------------------------------------------------------- estadísticas del día (RF7)


def test_estadisticas_de_un_dia_vacio(db):
    assert sv.estadisticas_dia(db, MANANA) == {"activas": 0, "canceladas": 0, "horas_reservadas": 0,
                                               "ocupacion": 0}


def test_estadisticas_cuentan_activas_canceladas_y_horas(db):
    reservar(db, pista=1, duracion=90)
    reservar(db, pista=2, email="b@example.com")
    cancelada, _ = reservar(db, pista=3, email="c@example.com")
    sv.cancelar_reserva(db, cancelada, None, AHORA, admin=True)
    estadisticas = sv.estadisticas_dia(db, MANANA)
    assert (estadisticas["activas"], estadisticas["canceladas"]) == (2, 1)
    assert estadisticas["horas_reservadas"] == 2.5
    assert estadisticas["ocupacion"] == round(5 * 100 / MEDIAS_HORAS_DEL_DIA)


def test_un_dia_completo_tiene_ocupacion_100(db):
    for pista in (1, 2, 3):
        for inicio in range(9 * 60, 22 * 60, 60):
            reservar(db, pista=pista, inicio=inicio, email=f"p{pista}-{inicio}@example.com")
    assert sv.estadisticas_dia(db, MANANA)["ocupacion"] == 100


# --------------------------------------------------------------------------- ocupación semanal (RF11)


def test_la_semana_va_de_lunes_a_domingo(db):
    semana = sv.ocupacion_semana(db, MANANA)   # miércoles 16/12/2026
    assert [d["fecha"] for d in semana] == [date(2026, 12, d) for d in range(14, 21)]


def test_la_semana_refleja_las_reservas_de_cada_dia(db):
    reservar(db, duracion=90)
    reservar(db, fecha="2026-12-18", email="b@example.com")
    por_dia = {d["fecha"]: d for d in sv.ocupacion_semana(db, MANANA)}
    assert (por_dia[MANANA]["reservas"], por_dia[MANANA]["horas"]) == (1, 1.5)
    assert (por_dia[date(2026, 12, 18)]["reservas"], por_dia[date(2026, 12, 18)]["horas"]) == (1, 1.0)
    assert por_dia[date(2026, 12, 14)]["ocupacion"] == 0


@pytest.mark.parametrize("dia", range(14, 21))
def test_cualquier_dia_de_la_semana_da_la_misma_semana(db, dia):
    assert sv.ocupacion_semana(db, date(2026, 12, dia))[0]["fecha"] == date(2026, 12, 14)


# --------------------------------------------------------------------------- búsqueda (RF9)


@pytest.mark.parametrize("texto", ["alvaro", "ÁLVARO", "Peña", "pena", "alvaro@exa", "ÁLVARO PEÑA"])
def test_busqueda_sin_tildes_ni_mayusculas(db, texto):
    reservar(db, nombre="Álvaro Peña", email="alvaro@example.com")
    reservar(db, pista=2, nombre="Otra Persona", email="otra@example.com")
    assert [r["nombre"] for r in sv.buscar_reservas(db, texto)] == ["Álvaro Peña"]


def test_la_busqueda_incluye_todas_las_fechas_y_las_canceladas(db):
    reservar(db, nombre="Álvaro Peña", email="alvaro@example.com")
    codigo, _ = reservar(db, fecha="2026-12-20", nombre="Álvaro Peña", email="alvaro@example.com")
    sv.cancelar_reserva(db, codigo, None, AHORA, admin=True)
    assert len(sv.buscar_reservas(db, "alvaro")) == 2


@pytest.mark.parametrize("texto", ["%", "_", "\\"])
def test_los_comodines_se_buscan_como_texto(db, texto):
    """`%` y `_` son comodines de SQL LIKE: buscarlos no debe devolver todas las reservas."""
    reservar(db, nombre="Ana Pérez")
    reservar(db, pista=2, nombre=f"Promo 50{texto} Luis", email="luis@example.com")
    assert [r["email"] for r in sv.buscar_reservas(db, texto)] == ["luis@example.com"]


@pytest.mark.parametrize("texto", ["", "   ", None])
def test_una_busqueda_vacia_no_devuelve_nada(db, texto):
    reservar(db)
    assert sv.buscar_reservas(db, texto) == []


def test_la_busqueda_no_mezcla_nombre_y_email(db):
    """«ana@» no debe encontrar a alguien llamado «...ana» con otro email."""
    reservar(db, nombre="Susana", email="luis@example.com")
    assert sv.buscar_reservas(db, "ana@") == []


# --------------------------------------------------------------------------- exportación CSV (RF10)


def leer_csv(texto):
    return list(csv.reader(io.StringIO(texto.lstrip("﻿")), delimiter=";"))


def test_csv_compatible_con_excel_en_espanol(db):
    """BOM UTF-8 (para que Excel lea las tildes), separador «;» y saltos de línea de Windows."""
    reservar(db)
    texto = sv.exportar_csv(sv.reservas_dia(db, MANANA))
    assert texto.startswith("﻿")
    assert texto.splitlines(keepends=True)[0].endswith("\r\n")
    assert ";" in texto.splitlines()[0]


def test_csv_contiene_una_fila_por_reserva_con_sus_datos(db):
    codigo, _ = reservar(db, duracion=90, nombre="Álvaro Peña")
    filas = leer_csv(sv.exportar_csv(sv.reservas_dia(db, MANANA)))
    assert filas[0][0] == "Código"
    assert len(filas) == 2
    assert filas[1][:7] == [codigo, MANANA.isoformat(), "10:00", "11:30", "90", "Pista 1 · Cristal", "Álvaro Peña"]


def test_csv_vacio_solo_tiene_la_cabecera(db):
    assert len(leer_csv(sv.exportar_csv([]))) == 1


@pytest.mark.parametrize("nombre", ["=HYPERLINK(1)", "+34 Ana", "-Ana", "@Ana"])
def test_csv_neutraliza_formulas(db, nombre):
    """Un nombre que empieza por = + - @ se ejecutaría como fórmula al abrir el CSV en Excel."""
    reservar(db, nombre=nombre)
    fila = leer_csv(sv.exportar_csv(sv.reservas_dia(db, MANANA)))[1]
    assert fila[6] == "'" + nombre


def test_csv_con_punto_y_coma_en_el_nombre(db):
    reservar(db, nombre="Ana; Luis")
    assert leer_csv(sv.exportar_csv(sv.reservas_dia(db, MANANA)))[1][6] == "Ana; Luis"


def test_reservas_del_dia_ordenadas_por_hora_y_pista(db):
    reservar(db, pista=2, inicio=H11, email="a@example.com")
    reservar(db, pista=3, inicio=H10, email="b@example.com")
    reservar(db, pista=1, inicio=H11, email="c@example.com")
    assert [(r["inicio"], r["pista"]) for r in sv.reservas_dia(db, MANANA)] == [(H10, 3), (H11, 1), (H11, 2)]


def test_mis_reservas_futuras(db):
    """RF5: solo las reservas futuras y activas del email."""
    pasada_hoy, _ = reservar(db, fecha="2026-12-15", inicio=H10 + 60)
    futura, _ = reservar(db)
    cancelada, _ = reservar(db, fecha="2026-12-18")
    sv.cancelar_reserva(db, cancelada, None, AHORA, admin=True)
    reservar(db, pista=2, email="otra@example.com")
    assert [r["codigo"] for r in sv.reservas_futuras_por_email(db, "ANA@example.com", AHORA)] == [pasada_hoy,
                                                                                                    futura]
    momento = AHORA.replace(hour=11, minute=30)   # la de hoy a las 11:00 ya ha empezado
    assert [r["codigo"] for r in sv.reservas_futuras_por_email(db, "ana@example.com", momento)] == [futura]
