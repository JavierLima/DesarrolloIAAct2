# Efecto del modo WAL con carga (L29)

Misma prueba escalonada (`herramientas/estres.py`, 30 s, waitress con 8 hilos y 1000 conexiones) con una copia de la
app en la que `PRAGMA journal_mode = WAL` se sustituyó por `SELECT 1` (el mutante «Sin modo WAL» de
`herramientas/mutaciones/concurrencia.py`). La app real no se tocó.

| Usuarios | Modo | Pet./s | Mediana (ms) | P95 (ms) | P99 (ms) | Errores | Reservas creadas | Reglas |
|---|---|---|---|---|---|---|---|---|
| 200 | con WAL (app real) | 101.2 | 11 | 120 | 250 | 0 | 131 | ✔ |
| 200 | sin WAL | 101.2 | 11 | 100 | 230 | 0 | 137 | ✔ |
| 300 | con WAL (app real) | 145.4 | 51 | 330 | 460 | 0 | 157 | ✔ |
| 300 | sin WAL | 140.8 | 180 | 370 | 460 | 0 | 151 | ✔ |

Conclusión: con esta mezcla de peticiones (sobre todo lecturas; unas 150 reservas en 30 s) no hay diferencia medible.
Cada fila es una sola ejecución: diferencias de este tamaño están dentro de lo que varía de una ejecución a otra.
