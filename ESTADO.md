# Estado del proyecto (para reanudar)

**Última actualización:** 14/12/2026, tras el prompt 8.
**Actividad:** *Actividad 2: Generación de entornos de pruebas y casos de test asistidos por IA*. El enunciado está en
`psuiadesoft02_act2.docx`, que no se publica.
**Repositorio:** https://github.com/JavierLima/DesarrolloIAAct2 (rama `main`).

## Cómo reanudar

1. Dile al asistente: *«Lee ESTADO.md y seguimos»*.
2. El asistente debe leer también `CLAUDE.md`. Las normas de trabajo son:
   - documentar **cada** prompt en `docs/02`, con el texto literal;
   - no modificar `app/` sin permiso;
   - usar los requisitos como oráculo;
   - responder en español.
3. Comprueba que todo sigue en verde, desde la raíz del proyecto:
   ```
   .venv\Scripts\python.exe -m pytest            # 553 superadas y 2 fallos conocidos (xfail), unos 100 s
   .venv\Scripts\ruff.exe check .                # sin avisos
   ```
   Si el `.venv` no existe (por ejemplo, en otro ordenador), créalo con `.\instalar.ps1`.
4. El siguiente prompt previsto es **«genera las pruebas basadas en propiedades»**. Ver «Qué falta».

## Qué está hecho

| Prompt | Qué se hizo |
|---|---|
| 1 | Se copió la app de la actividad 1 en `app/` (commit `91e6f50`, sin sus pruebas). Se analizó la app: 11 funcionalidades priorizadas por riesgo, alcance, objetivos O1–O7 y un plan de 8 iteraciones (`docs/01`). Se creó la estructura de documentación. |
| 2 | Entorno de pruebas: `requirements.txt`, `instalar.ps1` y `instalar.sh`, `pyproject.toml` (pytest, cobertura y ruff), fixtures comunes y **20 comprobaciones del entorno**. |
| 3 | **328 pruebas unitarias**. La lógica de negocio queda cubierta entre el 99 y el 100 %. La mutación detecta 12 de 12. No se encontró ningún fallo de la app. |
| 4 | **165 pruebas de integración**: 164 superadas y 1 `xfail`. Cobertura total del 99 %. La mutación detecta 12 de 12. **FALLO-1** encontrado. |
| 5 | **42 pruebas de interfaz** con Playwright: 41 superadas y 1 `xfail`. La mutación detecta 6 de 6. **FALLO-2** encontrado. |
| 6 | Se subió el proyecto a GitHub: 2 commits (`631c386` y `29c5f23`). |
| 7 | Este `ESTADO.md`, reescrito para reanudar otro día. Los scripts de mutación se pasaron de la carpeta temporal al proyecto (`herramientas/mutaciones/`). |
| 8 | Commit y push de lo anterior. **Todo el trabajo está subido a GitHub.** |

### Estado de los objetivos (`docs/01`, apartado 4)

| Objetivo | Estado |
|---|---|
| O1: cada regla de negocio, con su caso válido y su caso rechazado | ✔ en unitarias e integración (matriz de `docs/01`, apartado 6) |
| O2: cada ruta, con prueba de integración | ✔ 18 de 18 |
| O3: cobertura de líneas ≥ 90 % y de ramas ≥ 80 % | ✔ líneas 99,9 % y ramas 97,8 % (unitarias + integración) |
| O4: recorridos principales en un navegador | ✔ |
| O5: nunca dos reservas solapadas, ni con peticiones simultáneas | ⏳ falta: **propiedades y concurrencia** |
| O6: comportamiento con carga | ⏳ falta: **estrés** |
| O7: pruebas reproducibles | ✔ hora fija, base de datos temporal por prueba y orden indiferente |

### Fallos de la app encontrados (`docs/04`, apartado 2)

Ninguno de los dos se ha corregido, porque `app/` no se toca sin permiso. **El alumno aún no ha respondido** si se
corrigen.

| Fallo | Qué pasa | Dónde se corregiría | Prueba `xfail(strict=True)` |
|---|---|---|---|
| FALLO-1 | Al cancelar, solo las claves incorrectas de reservas **existentes** cuentan para el límite de intentos. Tras 10 intentos, el 429 delata que la reserva existe. Lo mismo ocurre en «salir de un partido». | `app/reservas/routes.py` (`_fallo_de_identidad`) | `tests/integracion/test_jugador_web.py::test_el_limite_de_intentos_no_revela_si_la_reserva_existe` |
| FALLO-2 | El selector de fecha de la portada no tiene `<label>` ni `aria-label`, aunque el del panel sí. | `app/reservas/templates/disponibilidad.html` (línea 15) | `tests/interfaz/test_accesibilidad_y_movil.py::test_los_campos_tienen_etiqueta[chromium-/]` |

Si se corrigen, sus pruebas darán **XPASS (strict)**, que pytest cuenta como fallo. Hay que quitarles la marca
`xfail` y anotarlo en `docs/02`, `docs/04` y `docs/03`.

## Qué falta (plan de `docs/01`, apartado 7)

1. **Iteración 6: propiedades, concurrencia y estrés** (carpetas `tests/propiedades/`, `tests/concurrencia/` y
   `tests/estres/`, que aún no existen; el marcador se asigna solo por el nombre de la carpeta).
   - *Propiedades (Hypothesis):* para cualquier secuencia de reservas y cancelaciones, nunca hay solapes (RN1/RN8),
     cada reserva termina antes del cierre (RN7) y la validación nunca lanza un error inesperado. Usar `HOY`, `MANANA` y
     `AHORA` de `tests/ayudas.py`, y limitar `max_examples` para que el tiempo sea razonable.
   - *Concurrencia:* muchos hilos reservando la misma franja contra `servidor_real(app, hilos=8)`: solo una reserva
     debe ganar (O5). La app devuelve 503 si SQLite responde «database is locked».
   - *Estrés (Locust):* la decisión **D11 sigue como propuesta**; hay que confirmarla al empezar. Usar datos de demo
     (`DATOS_DEMO=True`) y medir la mediana, el percentil 95, los errores y el número de usuarios a partir del cual se
     degrada (O6). Se puede lanzar Locust sin interfaz (`--headless`) desde una prueba o como script aparte.
2. **Iteración 7:** ejecución completa, cobertura final, resumen de fallos y, si el alumno lo pide, corrección de
   FALLO-1 y FALLO-2.
3. **Iteración 8:** rellenar `docs/05_informe_tecnico.md` (ahora es una plantilla), generar el PDF, revisar el README y
   preparar la entrega (repositorio o zip). El zip está en `.gitignore`.
4. **Validación del alumno:** D5–D37 en `docs/03_decisiones.md` están marcadas «☐» (sin validar). En `docs/02`, las
   entradas tienen «Valoración del alumno: *(pendiente)*».

## Cómo está montado (lo que hace falta saber para seguir)

**Entorno:** Python 3.12 en `.venv`, con pytest 9 (limitado a `<10`, L3), pytest-cov, pytest-html, pytest-timeout,
pytest-playwright con Chromium, Hypothesis, Locust, waitress y ruff. La configuración está en `pyproject.toml`:
- `pythonpath = ["app", "."]` e `--import-mode=importlib`;
- marcadores estrictos y tiempo máximo de 120 s por prueba;
- la cobertura mide `app/reservas` con ramas;
- ruff revisa todo menos `app/`.

**Estructura de `tests/`:**

| Archivo o carpeta | Qué hay |
|---|---|
| `ayudas.py` | Hora fija `AHORA` (martes 15/12/2026, 10:00), `HOY`, `MANANA` y las horas `H09`, `H10`, `H11` y `H21` (en minutos); `config_prueba`, `crear_app(tmp_path, **config)`, `servidor_real(app)` (waitress en un puerto libre), `formulario(**cambios)`, `jugador(n)` y `reservar(db, ...)` (por servicios) |
| `conftest.py` | Marcador automático por carpeta y fixtures `app`, `cliente` y `servidor` |
| `test_entorno.py` | 20 comprobaciones del entorno (`-m entorno`) |
| `unitarias/` | Servicios contra una base de datos temporal; fixture `db` |
| `integracion/conftest.py` | `Navegador(app, ip)`: cliente HTTP con sesión propia y **CSRF activado**, con los métodos `token()`, `post()`, `reservar()`, `reservar_ok()` (devuelve el código y la clave) y `login_admin()`. Fixtures `nav`, `otro`, `admin` y `db`; funciones `texto`, `avisos` y `clave_en_avisos` |
| `interfaz/conftest.py` | Vigilancia de la consola (falla ante errores de JS o de la CSP; ignora los 4xx), navegador en español (`locale` + `--lang=es-ES`), fixture `otra_pagina` y funciones `reservar(page, servidor)`, `entrar_como_admin` y `aviso` |

**Prueba de mutación:** `herramientas/mutaciones/` contiene un motor común (`motor.py`) y tres listas de fallos:
`unitarias.py`, `integracion.py` e `interfaz.py`. Se ejecutan sin argumentos, por ejemplo
`.venv\Scripts\python.exe herramientas\mutaciones\unitarias.py`. Copian `app/` en una carpeta temporal, así que la app
real no se toca. Resultados actuales: 12/12, 12/12 y 6/6. La de interfaz tarda unos 6 minutos.

**Evidencias:** `docs/evidencias/pN_*` (logs, informes HTML de pytest y logs de mutación) y `docs/capturas/` (las
capturas `pN_*` son de la IA y las `0N_prompt_respuesta.png`, del alumno). Para regenerar la cobertura:
`pytest -m "unitaria or integracion" --cov --cov-report=term --cov-report=html` (genera `htmlcov/`, que no se sube).

**Trampas ya encontradas (no repetirlas):**
- La app vacía la sesión al iniciar la de administrador: el token CSRF cambia. `Navegador.login_admin` ya lo tiene en
  cuenta.
- La etiqueta de la clave contiene la palabra «email». En Playwright hay que usar `get_by_label("Email", exact=True)`.
- La portada muestra la fecha con mayúscula («Martes 15 de diciembre…»). Para no depender del texto, comprobar el
  `value` del selector de fecha.
- `IdentidadError` es un `JugadorError`, **no** un `ReservaError`. Para capturar cualquier error de negocio, usar
  `ErrorNegocio`.
- Un fallo en la vigilancia de la consola de Playwright aparece como **ERROR** al cerrar la prueba, no como FAILED.
- Al pasar rutas de Windows a `pytest -o pythonpath=...`, usar `as_posix()`.
- Cada ejecución de la app crea `app/instance/`. Está en `.gitignore`, pero conviene borrarla al acabar.

## Avisos

- El repositorio local y GitHub están al día. Para seguir en otro ordenador: `git clone`, `.\instalar.ps1` y leer este
  archivo. El commit y el push se hacen solo cuando el alumno los pide.
- **Nunca subir** `instance/` (base de datos real y clave secreta), el enunciado `.docx` ni datos personales del
  alumno. Las capturas deben mostrar solo datos de prueba (`ana@example.com`, etc.).
- **Haz capturas de la conversación sobre la marcha** (`docs/capturas/0N_prompt_respuesta.png`). Hay del prompt 1 al
  3; faltan las de los prompts 4 en adelante.
- Ejecutar solo un tipo: `pytest -m unitaria` (o `integracion`, `interfaz`, `entorno`…). Sin navegador:
  `-m "not interfaz"` (unos 20 s). Para ver el navegador: `-m interfaz --headed --slowmo 300`.
