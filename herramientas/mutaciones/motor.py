"""Motor de la prueba de mutación manual.

Para cada mutante copia `app/` en una carpeta temporal, introduce un fallo a propósito (cambia un texto exacto de un
archivo) y ejecuta las pruebas de una carpeta contra esa copia. El mutante está «detectado» si alguna prueba falla.
La app original no se toca.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROYECTO = Path(__file__).resolve().parents[2]


def _detecciones(salida: str) -> list[str]:
    """Pruebas que han detectado el mutante, según el resumen de pytest (`-rfE`)."""
    lineas = salida.splitlines()
    fallidas = [linea.split("::", 1)[-1].split(" - ")[0] for linea in lineas if linea.startswith("FAILED ")]
    # Un ERROR de una prueba concreta (con «::») es un fallo en su cierre, como el de la vigilancia de la consola de
    # las pruebas de interfaz. Un ERROR sin «::» sería de carga del archivo y no cuenta como detección.
    fallidas += [linea.split("::", 1)[-1].split(" - ")[0] + " (al cerrar la prueba)"
                 for linea in lineas if linea.startswith("ERROR ") and "::" in linea]
    return fallidas


def ejecutar(mutantes: list[tuple[str, str, str, str]], carpeta_tests: str | list[str]) -> int:
    rutas = [carpeta_tests] if isinstance(carpeta_tests, str) else list(carpeta_tests)
    detectados = 0
    with tempfile.TemporaryDirectory() as trabajo:
        copia = Path(trabajo) / "app"
        for nombre, archivo, original, mutado in mutantes:
            shutil.rmtree(copia, ignore_errors=True)
            shutil.copytree(PROYECTO / "app", copia, ignore=shutil.ignore_patterns("instance", "__pycache__"))
            ruta = copia / "reservas" / archivo
            texto = ruta.read_text(encoding="utf-8")
            if texto.count(original) != 1:
                print(f"{'NO APLICABLE':13} | {nombre:30} | el texto original no aparece exactamente una vez")
                continue
            ruta.write_text(texto.replace(original, mutado), encoding="utf-8")
            r = subprocess.run([sys.executable, "-m", "pytest", *rutas, "-q", "-p", "no:cacheprovider", "-x",
                                "-rfE", "-o", f"pythonpath={copia.as_posix()} ."],
                               cwd=PROYECTO, capture_output=True, text=True, encoding="utf-8", errors="replace")
            salida = r.stdout + r.stderr
            pruebas = _detecciones(salida)
            detectado = r.returncode == 1 and bool(pruebas)   # 1 = alguna prueba falló (no un error de pytest)
            detectados += detectado
            detalle = pruebas[0] if pruebas else (salida.strip().splitlines() or ["sin salida"])[-1]
            print(f"{'DETECTADO' if detectado else 'NO DETECTADO':13} | {nombre:30} | {detalle}", flush=True)
    print(f"\n{detectados} de {len(mutantes)} mutantes detectados")
    return 0 if detectados == len(mutantes) else 1
