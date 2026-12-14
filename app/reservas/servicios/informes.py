"""Estadísticas de ocupación y exportación a CSV para el panel de administración."""
import csv
import io
import sqlite3
from datetime import date, timedelta

from .comun import PASO, PISTAS, hhmm, inicios, lunes_de


def _medias_horas_totales_dia() -> int:
    return len(PISTAS) * len(inicios())


def estadisticas_dia(db: sqlite3.Connection, fecha: date) -> dict:
    f = fecha.isoformat()
    activas, canceladas = db.execute(
        "SELECT COALESCE(SUM(estado = 'activa'), 0), COALESCE(SUM(estado = 'cancelada'), 0) "
        "FROM reservas WHERE fecha = ?", (f,),
    ).fetchone()
    ocupadas = db.execute("SELECT COUNT(*) FROM ocupaciones WHERE fecha = ?", (f,)).fetchone()[0]
    total = _medias_horas_totales_dia()
    return {
        "activas": activas,
        "canceladas": canceladas,
        "horas_reservadas": ocupadas * PASO / 60,
        "ocupacion": round(ocupadas * 100 / total),
    }


def ocupacion_semana(db: sqlite3.Connection, fecha: date) -> list[dict]:
    """Ocupación (%) de cada día de la semana (lunes a domingo) que contiene `fecha`."""
    lunes = lunes_de(fecha)
    dias = [lunes + timedelta(days=i) for i in range(7)]
    conteos = dict(db.execute(
        "SELECT fecha, COUNT(*) FROM ocupaciones WHERE fecha BETWEEN ? AND ? GROUP BY fecha",
        (dias[0].isoformat(), dias[-1].isoformat()),
    ).fetchall())
    reservas = dict(db.execute(
        "SELECT fecha, COUNT(*) FROM reservas WHERE estado = 'activa' AND fecha BETWEEN ? AND ? "
        "GROUP BY fecha",
        (dias[0].isoformat(), dias[-1].isoformat()),
    ).fetchall())
    total = _medias_horas_totales_dia()
    return [
        {
            "fecha": d,
            "ocupacion": round(conteos.get(d.isoformat(), 0) * 100 / total),
            "horas": conteos.get(d.isoformat(), 0) * PASO / 60,
            "reservas": reservas.get(d.isoformat(), 0),
        }
        for d in dias
    ]


_CABECERA_CSV = ["Código", "Fecha", "Inicio", "Fin", "Duración (min)", "Pista",
                 "Nombre", "Email", "Teléfono", "Estado"]


def _celda_segura(valor) -> str:
    """Evita la inyección de fórmulas al abrir el CSV en Excel o LibreOffice."""
    texto = str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def exportar_csv(reservas: list[sqlite3.Row]) -> str:
    """CSV con separador ';' y BOM UTF-8, para que Excel en español lo abra bien."""
    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(_CABECERA_CSV)
    for r in reservas:
        escritor.writerow([_celda_segura(v) for v in (
            r["codigo"], r["fecha"], hhmm(r["inicio"]), hhmm(r["inicio"] + r["duracion"]),
            r["duracion"], PISTAS.get(r["pista"], f"Pista {r['pista']}"), r["nombre"], r["email"],
            r["telefono"], r["estado"],
        )])
    return salida.getvalue()
