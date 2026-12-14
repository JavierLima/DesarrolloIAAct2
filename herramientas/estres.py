"""Prueba de estrés escalonada con Locust (objetivo O6): ¿a partir de cuántos usuarios se degrada la app?

Para cada escalón arranca la app desde cero (datos de demo, base de datos temporal, waitress con 8 hilos), lanza
Locust sin interfaz durante el tiempo indicado y anota la mediana, el percentil 95, las peticiones por segundo y los
errores. Al acabar cada escalón comprueba que la base de datos sigue cumpliendo las reglas (RN1, RN4, RN8, RN9).

Se considera que la app está **degradada** en un escalón si el percentil 95 supera 1 s o si más del 1 % de las
peticiones dan error (D52).

Uso, desde la raíz del proyecto:
    .venv/bin/python herramientas/estres.py                       # escalones por defecto, 30 s, 1000 conexiones
    .venv/bin/python herramientas/estres.py 10 50 100 --segundos 60
    .venv/bin/python herramientas/estres.py 110 150 --conexiones 100   # como waitress sin configurar
(en Windows, `.venv\\Scripts\\python.exe herramientas\\estres.py`)

Deja el resumen (`conexiones_N_resumen.md`) y el informe HTML de Locust de algunos escalones en
`docs/evidencias/p13_estres/`.
"""
import argparse
import sys
import tempfile
from pathlib import Path

PROYECTO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROYECTO / "app"), str(PROYECTO)]

from reservas.db import conectar  # noqa: E402
from tests.ayudas import comprobar_invariantes, servidor_real  # noqa: E402
from tests.estres.lanzador import CONEXIONES_PRODUCCION, HILOS_PRODUCCION, app_de_estres, ejecutar_locust  # noqa: E402

ESCALONES = [10, 50, 100, 150, 200, 300, 400]
P95_MAXIMO_MS, ERRORES_MAXIMO = 1000, 1.0
HTML = {50, 150}
SALIDA = PROYECTO / "docs" / "evidencias" / "p13_estres"


def escalon(usuarios: int, segundos: int, conexiones: int, prefijo: str) -> tuple:
    with tempfile.TemporaryDirectory() as trabajo:
        app = app_de_estres(Path(trabajo))
        with servidor_real(app, hilos=HILOS_PRODUCCION, connection_limit=conexiones) as url:
            # Informe HTML (casi 1 MB cada uno) solo de algunos escalones; del resto, los CSV de Locust
            html = SALIDA / f"{prefijo}{usuarios:04d}_usuarios.html" if usuarios in HTML else None
            resultado = ejecutar_locust(url, usuarios, segundos, SALIDA / f"{prefijo}{usuarios:04d}_usuarios",
                                        html=html)
        conexion = conectar(app.config["DATABASE"])
        try:
            reservas = conexion.execute("SELECT COUNT(*) FROM reservas WHERE email LIKE 'estres-%'").fetchone()[0]
            try:
                comprobar_invariantes(conexion)
                reglas = "✔"
            except AssertionError as error:
                reglas = f"✘ {error}"
        finally:
            conexion.close()
    return resultado, reservas, reglas


def main() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("escalones", nargs="*", type=int, default=ESCALONES)
    argumentos.add_argument("--segundos", type=int, default=30)
    argumentos.add_argument("--conexiones", type=int, default=CONEXIONES_PRODUCCION,
                            help=f"conexiones simultáneas que acepta waitress (por defecto, {CONEXIONES_PRODUCCION}, "
                                 "las de app/main.py; las de waitress sin configurar son 100)")
    opciones = argumentos.parse_args()
    prefijo = f"conexiones_{opciones.conexiones}_"
    conexiones = opciones.conexiones
    SALIDA.mkdir(parents=True, exist_ok=True)

    lineas = [
        f"# Prueba de estrés escalonada ({opciones.segundos} s por escalón, waitress con {HILOS_PRODUCCION} hilos "
        f"y {conexiones} conexiones)",
        "",
        "| Usuarios | Peticiones | Pet./s | Mediana (ms) | P95 (ms) | P99 (ms) | Máximo (ms) | Errores | "
        "Reservas creadas | Reglas tras la carga | Estado |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    errores_detalle = []
    for usuarios in opciones.escalones:
        print(f"Escalón de {usuarios} usuarios...", flush=True)
        r, reservas, reglas = escalon(usuarios, opciones.segundos, opciones.conexiones, prefijo)
        degradada = r.p95_ms > P95_MAXIMO_MS or r.porcentaje_errores > ERRORES_MAXIMO
        fila = (f"| {usuarios} | {r.peticiones} | {r.por_segundo:.1f} | {r.mediana_ms:.0f} | {r.p95_ms:.0f} | "
                f"{r.p99_ms:.0f} | {r.maximo_ms:.0f} | {r.errores} ({r.porcentaje_errores:.2f} %) | {reservas} | "
                f"{reglas} | {'**degradada**' if degradada else 'bien'} |")
        lineas.append(fila)
        print(fila, flush=True)
        errores_detalle += [f"- {usuarios} usuarios · {tipo}: {n}" for tipo, n in r.errores_por_tipo.items()]

    lineas += ["", f"Degradada: P95 > {P95_MAXIMO_MS} ms o más del {ERRORES_MAXIMO:.0f} % de errores (D52).", "",
               "## Errores", ""] + (errores_detalle or ["Ninguno."])
    resumen = SALIDA / f"{prefijo}resumen.md"
    resumen.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"\nResumen en {resumen}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
