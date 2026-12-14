"""Lanza Locust sin interfaz (`--headless`) contra la app y resume sus resultados.

Locust se ejecuta en OTRO proceso: importarlo en el de pytest aplicaría los parches de gevent a todo el proceso
(sockets, hilos) y rompería el servidor waitress de las pruebas. La app se sirve en este proceso, con waitress, 8
hilos y 1000 conexiones, como en producción (`app/main.py --produccion`).
"""
import csv
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from flask import Flask

from tests.ayudas import HOY, crear_app

LOCUSTFILE = Path(__file__).with_name("locustfile.py")
HILOS_PRODUCCION = 8            # los de `serve(app, threads=8, ...)` en app/main.py
CONEXIONES_PRODUCCION = 1000    # su `connection_limit` (desde el prompt 15; waitress acepta 100 por defecto)


def app_de_estres(directorio: Path) -> Flask:
    """La app con los datos de demo (unas 300 reservas y 18 jugadores) y los límites por IP desactivados en la
    práctica: todos los usuarios simulados salen de 127.0.0.1 y, si no, casi todo acabaría en 429."""
    return crear_app(directorio, DATOS_DEMO=True, LIMITE_ALTAS=(10**9, 3600), LIMITE_CLAVE=(10**9, 900),
                     LIMITE_LOGIN=(10**9, 900))


@dataclass
class Resultado:
    usuarios: int
    peticiones: int
    errores: int
    mediana_ms: float
    p95_ms: float
    p99_ms: float
    maximo_ms: float
    por_segundo: float
    errores_por_tipo: dict[str, int]

    @property
    def porcentaje_errores(self) -> float:
        return 100 * self.errores / self.peticiones if self.peticiones else 0.0


def ejecutar_locust(url: str, usuarios: int, segundos: int, salida: Path, html: Path | None = None) -> Resultado:
    """Ejecuta Locust y devuelve el resumen de todas las peticiones (la fila «Aggregated» de su CSV)."""
    salida.parent.mkdir(parents=True, exist_ok=True)
    orden = [sys.executable, "-m", "locust", "-f", str(LOCUSTFILE), "--headless", "--host", url,
             "-u", str(usuarios), "-r", str(max(1, usuarios // 5)), "-t", f"{segundos}s",
             "--csv", str(salida), "--only-summary", "--exit-code-on-error", "0", "--stop-timeout", "5"]
    if html:
        orden += ["--html", str(html)]
    entorno = {"ESTRES_HOY": HOY.isoformat(), "ESTRES_PASSWORD": "admin-pruebas", "PYTHONIOENCODING": "utf-8"}
    proceso = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             env={**os.environ, **entorno}, timeout=segundos + 120)
    if proceso.returncode != 0:
        raise RuntimeError(f"Locust terminó con código {proceso.returncode}:\n{proceso.stderr[-3000:]}")

    with open(f"{salida}_stats.csv", encoding="utf-8") as f:
        total = next(fila for fila in csv.DictReader(f) if fila["Name"] == "Aggregated")
    with open(f"{salida}_failures.csv", encoding="utf-8") as f:
        errores = {f"{fila['Name']}: {fila['Error']}": int(fila["Occurrences"]) for fila in csv.DictReader(f)}
    return Resultado(
        usuarios=usuarios, peticiones=int(total["Request Count"]), errores=int(total["Failure Count"]),
        mediana_ms=float(total["50%"]), p95_ms=float(total["95%"]), p99_ms=float(total["99%"]),
        maximo_ms=float(total["Max Response Time"]), por_segundo=float(total["Requests/s"]),
        errores_por_tipo=errores,
    )

