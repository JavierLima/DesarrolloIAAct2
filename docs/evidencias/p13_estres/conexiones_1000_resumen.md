# Prueba de estrés escalonada (30 s por escalón, waitress con 8 hilos y 1000 conexiones)

| Usuarios | Peticiones | Pet./s | Mediana (ms) | P95 (ms) | P99 (ms) | Máximo (ms) | Errores | Reservas creadas | Reglas tras la carga | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 158 | 5.4 | 9 | 18 | 28 | 45 | 0 (0.00 %) | 6 | ✔ | bien |
| 50 | 763 | 25.5 | 9 | 29 | 76 | 125 | 0 (0.00 %) | 36 | ✔ | bien |
| 100 | 1542 | 51.8 | 10 | 43 | 110 | 152 | 0 (0.00 %) | 80 | ✔ | bien |
| 150 | 2254 | 75.4 | 10 | 66 | 140 | 274 | 0 (0.00 %) | 115 | ✔ | bien |
| 200 | 3014 | 100.8 | 10 | 90 | 210 | 327 | 0 (0.00 %) | 120 | ✔ | bien |
| 300 | 4426 | 147.5 | 35 | 230 | 300 | 388 | 0 (0.00 %) | 171 | ✔ | bien |
| 400 | 4934 | 162.0 | 470 | 830 | 1000 | 1215 | 0 (0.00 %) | 162 | ✔ | bien |
| 500 | 4490 | 143.3 | 1600 | 2100 | 2200 | 2330 | 0 (0.00 %) | 143 | ✔ | **degradada** |

Degradada: P95 > 1000 ms o más del 1 % de errores (D52).

## Errores

Ninguno.

*(Prompt 15, con `connection_limit=1000` ya en `app/main.py`. El escalón de 500 se ejecutó aparte, con `herramientas/estres.py 500`. En la ejecución del prompt 13, el de 400 dio P95 de 1,4 s: 400 usuarios está en el límite y varía de una ejecución a otra, L32.)*
