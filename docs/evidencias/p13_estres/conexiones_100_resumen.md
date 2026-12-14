# Prueba de estrés escalonada (30 s por escalón, waitress con 8 hilos)

| Usuarios | Peticiones | Pet./s | Mediana (ms) | P95 (ms) | P99 (ms) | Máximo (ms) | Errores | Reservas creadas | Reglas tras la carga | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 158 | 5.3 | 9 | 15 | 22 | 27 | 0 (0.00 %) | 11 | ✔ | bien |
| 50 | 771 | 25.9 | 9 | 26 | 76 | 89 | 0 (0.00 %) | 46 | ✔ | bien |
| 90 | 1395 | 46.7 | 9 | 42 | 98 | 173 | 0 (0.00 %) | 69 | ✔ | bien |
| 110 | 1547 | 51.8 | 9 | 65 | 10000 | 10011 | 24 (1.55 %) | 79 | ✔ | **degradada** |
| 150 | 1654 | 48.6 | 10 | 10000 | 10000 | 10025 | 106 (6.41 %) | 76 | ✔ | **degradada** |
| 200 | 1795 | 51.5 | 10 | 10000 | 10000 | 10033 | 220 (12.26 %) | 88 | ✔ | **degradada** |
| 400 | 2281 | 65.4 | 13 | 10000 | 10000 | 10063 | 699 (30.64 %) | 75 | ✔ | **degradada** |

Degradada: P95 > 1000 ms o más del 1 % de errores (D52).

## Errores

- 110 usuarios · /partidos: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=39381): Read timed out. (read timeout=10)")): 3
- 110 usuarios · /?fecha=[día]: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=39381): Read timed out. (read timeout=10)")): 17
- 110 usuarios · /reservar [formulario]: CatchResponseError('código 0'): 4
- 150 usuarios · /reservar [enviar]: CatchResponseError('código 0'): 7
- 150 usuarios · /admin/login: CatchResponseError('código 0'): 3
- 150 usuarios · /mis-reservas: CatchResponseError('código 0'): 4
- 150 usuarios · /?fecha=[día]: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=44089): Read timed out. (read timeout=10)")): 39
- 150 usuarios · /reservar [formulario]: CatchResponseError('código 0'): 20
- 150 usuarios · /cancelar: CatchResponseError('sin token CSRF'): 18
- 150 usuarios · /partidos: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=44089): Read timed out. (read timeout=10)")): 15
- 200 usuarios · /reservar [enviar]: CatchResponseError('código 0'): 16
- 200 usuarios · /admin/login: CatchResponseError('código 0'): 8
- 200 usuarios · /?fecha=[día]: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=37167): Read timed out. (read timeout=10)")): 74
- 200 usuarios · /mis-reservas: CatchResponseError('código 0'): 10
- 200 usuarios · /partidos: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=37167): Read timed out. (read timeout=10)")): 42
- 200 usuarios · /reservar [formulario]: CatchResponseError('código 0'): 32
- 200 usuarios · /cancelar: CatchResponseError('sin token CSRF'): 38
- 400 usuarios · /reservar [enviar]: CatchResponseError('código 0'): 74
- 400 usuarios · /admin/login: CatchResponseError('código 0'): 24
- 400 usuarios · /mis-reservas: CatchResponseError('código 0'): 46
- 400 usuarios · /partidos: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=33945): Read timed out. (read timeout=10)")): 104
- 400 usuarios · /reservar [formulario]: CatchResponseError('código 0'): 97
- 400 usuarios · /cancelar: CatchResponseError('sin token CSRF'): 141
- 400 usuarios · /?fecha=[día]: ReadTimeout(ReadTimeoutError("HTTPConnectionPool(host='127.0.0.1', port=33945): Read timed out. (read timeout=10)")): 213
