# Estado del proyecto (para reanudar)

**Última actualización:** 14/12/2026, tras el prompt 24.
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
   .venv\Scripts\python.exe -m pytest            # Windows: 644 superadas, ningún fallo conocido, unos 3 min
   .venv/bin/python -m pytest                    # Linux
   .venv\Scripts\ruff.exe check .                # sin avisos (Linux: .venv/bin/ruff check .)
   ```
   Si el `.venv` no existe (por ejemplo, en otro ordenador), créalo con `.\instalar.ps1` o `sh instalar.sh`.
   En el Linux del alumno hizo falta (L25): `PIP_INDEX_URL=https://pypi.org/simple PYTHON=python3.13 sh instalar.sh`
   y, como `playwright install --with-deps` pide `sudo`, después `.venv/bin/python -m playwright install chromium`.
4. Las 8 iteraciones del plan están terminadas (prompt 23). Solo queda la revisión del alumno y la entrega. Ver
   «Qué falta».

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
| 8 | Commit y push de lo anterior. |
| 9 | **21 pruebas basadas en propiedades** con Hypothesis (`tests/propiedades/`): máquina de estados con oráculo, validación y utilidades, y robustez HTTP. Superadas también con 2000 ejemplos aleatorios. La mutación detecta 13 de 16 (los 3 restantes, de puntos y clave, fuera de su alcance). Ningún fallo nuevo de la app. |
| 10 | Commit y push del prompt 9. |
| 11 | Commit y push de la captura nueva del alumno (`06_prompt_respuesta.png`). Se revisaron también las 04 y 05, que se habían subido sin revisar. |
| 12 | Entorno reinstalado en Linux (L25). **40 pruebas de concurrencia** (`tests/concurrencia/`): 39 superadas y 1 `xfail`. Peticiones HTTP reales y simultáneas contra waitress: RN1, RN4, RN8, RN9, RN12, cancelar y salir a la vez, y RN13. La mutación detecta 4 de 5 (el de WAL no, L29). **FALLO-3** encontrado. |
| 13 | **Corregidos FALLO-1, 2 y 3** en `app/` (permiso del alumno; D49–D51). El patrón de FALLO-3 estaba también en las claves (confirmado) y en el login de admin (no reproducido, L33); FALLO-1 también en «salir» (confirmado). 4 pruebas nuevas y 4 ajustadas (L30). **Estrés con Locust** (D11 confirmada): `tests/estres/` (prueba de carga, 30 usuarios) y `herramientas/estres.py` (escalonado). Degradaba a partir de unos 100 usuarios por el límite de 100 conexiones de waitress (L31). |
| 14 | Consulta de lo pendiente; se marcaron 2 casillas de `docs/00` que ya estaban hechas. |
| 15 | `connection_limit=1000` en `app/main.py` (D55); el estrés usa la misma configuración. Sin errores hasta 400 usuarios; degradada con 500 (por CPU). Commit de los prompts 12 a 15 (`327e037`). |
| 16 | El alumno hizo el push él mismo (en este Linux git no tiene credenciales de GitHub); comprobado: `main` = `origin/main` en `327e037`. Revisión de las pruebas que faltan. |
| 17 | Pruebas que faltaban: +11 unitarias del limitador, +3 del arranque (`main.py`), +9 de concurrencia del panel (RN11). Mutaciones repetidas con la app corregida (15/15, 13/13, 6/6, 13/16, 4/5); la propiedad del CSV se dirigió a los caracteres peligrosos (L36). **644 superadas.** |
| 18 | `ESTADO.md` al día y commit de los prompts 16 a 18 (`91f7e3c`). El push lo hizo el alumno. |
| 19 | Consulta de lo pendiente: ya solo queda la iteración 7 (cobertura final y análisis), la 8 (informe y entrega) y la validación del alumno. |
| 20 | El alumno validó todo (D5–D60 y las valoraciones de `docs/02`). **Iteración 7 hecha:** cobertura final del 99 % (líneas 99,4 %, ramas 96 %), análisis de resultados (`docs/04`, apartado 3) y O1–O7 cumplidos. Código muerto en `seguridad.py` documentado, no borrado (D61, L38). |
| 21 | A petición del alumno se borró el código muerto de `seguridad.py`: cobertura 99,9 % de líneas y 97,8 % de ramas; 644 superadas; mutación 15/15 y 13/13. Commit de los prompts 19 a 21 (`6917757`). |
| 22 | El alumno validó D62: todas las decisiones están validadas. |
| 23 | **Iteración 8:** conclusiones (`docs/04`, apartado 4), informe técnico completo (`docs/05`) y su PDF (`docs/informe_tecnico.pdf`, generado con `herramientas/informe_pdf.py`, D63). Comparación con las 103 pruebas de la actividad 1 (93 %, no detectaban los 3 fallos). README al día. |
| 24 | Commit de los prompts 22 a 24 (el push lo hace el alumno). |

### Estado de los objetivos (`docs/01`, apartado 4)

| Objetivo | Estado |
|---|---|
| O1: cada regla de negocio, con su caso válido y su caso rechazado | ✔ en unitarias e integración; RN1–RN9 también con propiedades (matriz de `docs/01`, apartado 6) |
| O2: cada ruta, con prueba de integración | ✔ 18 de 18 |
| O3: cobertura de líneas ≥ 90 % y de ramas ≥ 80 % | ✔ líneas 99,9 % y ramas 97,8 % (unitarias + integración) |
| O4: recorridos principales en un navegador | ✔ |
| O5: nunca dos reservas solapadas, ni con peticiones simultáneas | ✔ secuencial (propiedades) y concurrente (20 peticiones a la vez; también RN4, RN8 y RN9) |
| O6: comportamiento con carga | ✔ con 1000 conexiones (producción desde el prompt 15): sin errores hasta 400 usuarios (~160 pet./s); degradada con 500 (P95 de 2,1 s). Nunca 500/503 ni reglas rotas |
| O7: pruebas reproducibles | ✔ hora fija, base de datos temporal por prueba, orden indiferente y semilla fija de Hypothesis |

### Fallos de la app encontrados (`docs/04`, apartado 2): todos corregidos en el prompt 13

| Fallo | Qué pasaba | Corrección | Pruebas (fallan con la app original, pasan con la corregida: `p13_fallos_antes_y_despues.log`) |
|---|---|---|---|
| FALLO-1 | Al cancelar o salir de un partido, solo contaban para el límite las claves incorrectas de reservas o apuntados **existentes**: el 429 delataba qué existe. | D50: `servicios/reservas.py` y `servicios/partidos.py` lanzan `IdentidadError` también para «no existe» / «no estás apuntado» | `integracion/test_jugador_web.py`: `test_el_limite_de_intentos_no_revela_si_la_reserva_existe` y `..._al_salir_no_revela_quien_esta_apuntado` |
| FALLO-2 | El selector de fecha de la portada no tenía etiqueta accesible. | `aria-label="Fecha"` en `templates/disponibilidad.html` | `interfaz/test_accesibilidad_y_movil.py::test_los_campos_tienen_etiqueta[chromium-/]` |
| FALLO-3 | Los límites por IP se comprobaban al empezar y se contaban al terminar: con peticiones simultáneas se saltaban (altas y claves). | D49: `Limitador.apartar`/`devolver` y el contexto `intento(tipo)` en `seguridad.py`, usado en `routes.py` | `concurrencia/test_limites_simultaneos.py` |

**Contrapartida de D49:** una petición en curso ocupa un hueco del límite. Si una IP lanza a la vez más peticiones que
su límite, alguna recibe 429. Por eso las apps de concurrencia y de estrés suben los límites.

**Límite de conexiones (D55, prompt 15):** `app/main.py` sirve con `connection_limit=1000`; antes, con las 100 de
waitress, los usuarios que pasaban de 100 no eran atendidos.

## Qué falta (plan de `docs/01`, apartado 7)

**Pruebas:** hechas todas las previstas (prompt 17). Firefox, WebKit y axe-core se descartaron (D59).

1. **Revisión del alumno** del informe (`docs/05_informe_tecnico.md` y `docs/informe_tecnico.pdf`, 13 páginas) y
   validación de D63. Si se cambia el informe, regenerar el PDF con `python herramientas/informe_pdf.py`.
2. **Entrega:** commit y push (el push lo hace el alumno), y subir el PDF y el enlace al repositorio donde pida el
   enunciado. Si se pide un zip, está en `.gitignore`.
3. Opcional: más capturas de la conversación (hay 9) y añadirlas al apartado 6 del informe.

## Cómo está montado (lo que hace falta saber para seguir)

**Entorno:** Python 3.12 en `.venv` (3.13 en el Linux del alumno), con pytest 9 (limitado a `<10`, L3), pytest-cov, pytest-html, pytest-timeout,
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
| `propiedades/conftest.py` | Perfiles de Hypothesis (`defecto`: 100 ejemplos y semilla fija; `exploracion`: 2000 aleatorios, con `HYPOTHESIS_PROFILE=exploracion`) y `base_de_datos_nueva()`, una base de datos por ejemplo (no usar fixtures de pytest por prueba con `@given`) |
| `propiedades/test_reglas_de_reserva.py` | Máquina de estados `ReglasDelClub`: operaciones, oráculo (`motivos` y `comprobar_con_el_oraculo`), invariantes en SQL, reloj propio (`self.ahora`) y `registrar()` para contar los rechazos (`--hypothesis-show-statistics`) |
| `concurrencia/conftest.py` | `Persona(url)`: sesión de `requests` con su token CSRF (`reservar`, `reservar_ok`, `post`); `a_la_vez(peticiones)` (barrera: las suelta juntas); `codigos()`; `comprobar_invariantes(db)` en SQL, que el fixture `db` ejecuta al terminar cada prueba; app con `LIMITE_ALTAS` y `LIMITE_CLAVE` altos y waitress con 16 hilos. Los invariantes (`comprobar_invariantes`, `se_solapan`) están en `ayudas.py` |
| `estres/` | `locustfile.py` (lo ejecuta Locust en otro proceso, no pytest: perfiles `Visitante`, `Jugador` y `Administrador`; 10 s máximo por petición), `lanzador.py` (`app_de_estres`, con demo y sin límites; `ejecutar_locust()` → `Resultado` con mediana, P95, errores…) y `test_carga.py` (30 usuarios, 30 s) |
| `interfaz/conftest.py` | Vigilancia de la consola (falla ante errores de JS o de la CSP; ignora los 4xx), navegador en español (`locale` + `--lang=es-ES`), fixture `otra_pagina` y funciones `reservar(page, servidor)`, `entrar_como_admin` y `aviso` |

**Estrés escalonado:** `herramientas/estres.py [usuarios...] [--segundos N] [--conexiones N]` (por defecto, 1000 como producción) → `docs/evidencias/p13_estres/conexiones_N_resumen.md`.

**Prueba de mutación:** `herramientas/mutaciones/` contiene un motor común (`motor.py`) y cinco listas de fallos:
`unitarias.py`, `integracion.py`, `interfaz.py`, `propiedades.py` y `concurrencia.py`. Se ejecutan sin argumentos, por ejemplo
`.venv\Scripts\python.exe herramientas\mutaciones\unitarias.py`. Copian `app/` en una carpeta temporal, así que la app
real no se toca. Resultados actuales (prompt 17, con la app corregida): 15/15, 13/13, 6/6, 13/16 (ver L23 y L36) y 4/5 (ver L29). La de concurrencia prueba `test_peticiones_simultaneas.py` y `test_panel_simultaneo.py`, no la de límites (L28). `unitarias.py` añade `MUTANTES_LIMITADOR` (no los usa `propiedades.py`). El motor acepta una ruta o una lista. La de interfaz tarda unos 6 minutos; la de propiedades, unos 3.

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
- Con Hypothesis, una propiedad que se cumple puede no probar nada: comprobar con `event()` y con la mutación que
  los datos llegan a romperla (L21). Las secuencias aleatorias no alcanzan solas los valores límite: añadir
  operaciones dirigidas a ellos (L22).
- En `herramientas/mutaciones/`, un mutante tiene que ser un texto que aparezca **exactamente una vez** en su archivo;
  si no, el motor lo marca como «NO APLICABLE».
- En `herramientas/mutaciones/`, una prueba `xfail(strict=True)` en la carpeta probada puede dar un «detectado» falso (XPASS): excluirla (L28). El motor usa `-x`: solo muestra la primera prueba que detecta.
- En concurrencia, no suponer un orden: si una salida compite con altas, las altas pueden llegar antes.
- No usar `pkill -f` con un patrón que aparezca en la propia orden: se mata a sí misma.
- Con Hypothesis, «semilla fija» no significa los mismos datos en otra versión de Python: lo que debe probarse siempre, en `@example` (L36).
- Importar `app/main.py` crea la app real: en las pruebas, sustituir antes `reservas.create_app` (ver `test_infraestructura.py`).
- Una prueba que comprueba la **clase** de una excepción no comprueba un requisito: usar `ErrorNegocio` y el mensaje (L30).
- En estrés, Locust no cuenta las peticiones que nunca terminan: siempre con tiempo máximo, y comprobar que más
  usuarios dan más peticiones por segundo (L31).
- En el Linux del alumno, `pip` tiene configurado un índice privado: usar `PIP_INDEX_URL=https://pypi.org/simple` (L25).
- Cada ejecución de la app crea `app/instance/`. Está en `.gitignore`, pero conviene borrarla al acabar.

## Avisos

- Último commit: prompts 22–24 (prompt 24). **Falta el push**, que hace el alumno. Comprobarlo con `git fetch` y `git status -sb`. En este Linux git no tiene
  credenciales de GitHub: el push lo hace el alumno. Comprobarlo con `git fetch` y `git status -sb`. **En el Linux del alumno, git no tiene credenciales
  de GitHub:** el push lo hace el alumno. El commit y el push se hacen solo cuando el alumno los pide.
- Para seguir en otro ordenador: `git clone`, `.\instalar.ps1` y leer este archivo.
- **Nunca subir** `instance/` (base de datos real y clave secreta), el enunciado `.docx` ni datos personales del
  alumno. Las capturas deben mostrar solo datos de prueba (`ana@example.com`, etc.).
- **Haz capturas de la conversación sobre la marcha** (`docs/capturas/NN_prompt_respuesta.png`, numeradas en orden
  de captura; `docs/capturas/LEEME.md` dice a qué prompt corresponde cada una). Hay de los prompts 1–5, 9, 12, 13 y 17.
- **Antes de cada commit, revisar toda imagen nueva** de `docs/capturas/`, aunque no se mencione: no debe mostrar
  datos personales. Mirar `git status` en una orden aparte y leer su salida antes de hacer el commit: el alumno a veces
  deja capturas ya preparadas para el commit (L37).
- Ejecutar solo un tipo: `pytest -m unitaria` (o `integracion`, `interfaz`, `propiedades`, `concurrencia`, `estres`,
  `entorno`). Sin navegador: `-m "not interfaz"` (unos 2 min). Para ver el navegador: `-m interfaz --headed --slowmo 300`.
