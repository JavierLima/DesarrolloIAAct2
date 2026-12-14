"""Prueba de mutación de las pruebas de concurrencia (prompt 12).

Mutantes propios de la concurrencia: fallos que no se notan con una petición cada vez, solo cuando varias compiten
por la base de datos. Las pruebas unitarias, de integración y de propiedades ejecutan una operación detrás de otra.

Uso, desde la raíz del proyecto: `.venv/bin/python herramientas/mutaciones/concurrencia.py`
(en Windows, `.venv\\Scripts\\python.exe herramientas\\mutaciones\\concurrencia.py`)
"""
from motor import ejecutar

MUTANTES = [
    # Sin transacción: cada sentencia se confirma sola, así que comprobar y escribir dejan de ser atómicos
    ("Sin transacción", "servicios/comun.py", "if db.in_transaction:", "if True:"),
    # Transacción diferida: dos peticiones leen a la vez y chocan al escribir (SQLite no espera: «locked»)
    ("BEGIN diferido", "servicios/comun.py", 'db.execute("BEGIN IMMEDIATE")', 'db.execute("BEGIN")'),
    # Sin espera: si otra petición está escribiendo, «database is locked» al instante (503)
    ("Sin espera ante bloqueo", "db.py", "sqlite3.connect(ruta, timeout=10", "sqlite3.connect(ruta, timeout=0"),
    # Sin WAL: los lectores bloquean al que escribe. Con esta carga se espera que NO se detecte: la espera de 10 s
    # lo absorbe. Se deja para medir su efecto en el estrés.
    ("Sin modo WAL", "db.py", 'db.execute("PRAGMA journal_mode = WAL")', 'db.execute("SELECT 1")'),
    # Sin comprobar la franja: solo queda la clave primaria de `ocupaciones` (error 500 en vez de 422)
    ("Sin comprobar franja ocupada", "servicios/reservas.py", "            if ocupada:", "            if False:"),
]

if __name__ == "__main__":
    # Solo las pruebas de reglas: `test_limites_simultaneos.py` tiene la prueba `xfail` de FALLO-3, y un mutante que
    # provoque errores 503 la haría pasar (XPASS), lo que contaría como «detectado» por un motivo equivocado (L28).
    ejecutar(MUTANTES, ["tests/concurrencia/test_peticiones_simultaneas.py",
                        "tests/concurrencia/test_panel_simultaneo.py"])  # prompt 17
