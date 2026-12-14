# Informe técnico: entorno de pruebas y casos de test generados con un asistente de IA

- **Actividad:** Actividad 2: Generación de entornos de pruebas y casos de test asistidos por IA
- **Alumno:** Javier Lima Sanchez
- **Fecha:** 14/12/2026
- **Aplicación probada:** Club Pádel Ribera (actividad 1), commit `91e6f50`
- **Asistente:** Claude Code (modelo Claude Opus 5.5), en el terminal de PyCharm
- **Código de pruebas:** <https://github.com/JavierLima/DesarrolloIAAct2>

Este informe resume el proceso. El detalle está en el repositorio: el análisis y la matriz de trazabilidad
(`docs/01`), el registro literal de los 23 prompts (`docs/02`), las 63 decisiones (`docs/03`), las limitaciones, los
fallos y el análisis (`docs/04`) y las evidencias de ejecución (`docs/evidencias/`, `docs/capturas/`).

**Resultado en una línea:** 644 pruebas automáticas de siete tipos, todas superadas; cobertura del 99 % (líneas
99,9 %, ramas 97,8 %); 51 de 55 fallos introducidos a propósito detectados; 3 fallos reales de la app encontrados y
corregidos, que las 103 pruebas de la actividad 1 no detectaban.

## 1. Resumen del alcance de las pruebas

**Aplicación:** reservas de pistas de pádel hecha en la actividad 1. Python 3.12, Flask 3, SQLite sin ORM, plantillas
Jinja2; unas 2 300 líneas en 13 módulos y 18 rutas. Su especificación (`app/REQUISITOS.md`, 18 requisitos funcionales
RF1–RF18 y 13 reglas de negocio RN1–RN13) es el **oráculo**: las pruebas comprueban lo que dicen los requisitos, no lo
que hace el código.

**Funcionalidades críticas**, priorizadas por riesgo (impacto × probabilidad de fallo):

| Prioridad | Funcionalidades |
|---|---|
| **P1** crítica | F1 Crear una reserva (RN1–RN8) · F2 Sin dobles reservas con peticiones simultáneas · F3 Cancelar (identidad, plazo de 2 h) · F4 Seguridad (clave de jugador, límites de intentos, CSRF, sesión de administración, XSS) |
| **P2** alta | F5 Partidos abiertos (4 plazas) · F6 Puntos y niveles · F7 Disponibilidad · F8 Mis reservas y filtro por nivel |
| **P3** media | F9 Panel de administración (búsqueda, CSV, estadísticas) · F10 Infraestructura (configuración, migraciones, demo) · F11 Utilidades de presentación |

**Tipos de prueba** (elegidos por el alumno en el prompt 1, que añadió el estrés):

| Tipo | Herramienta | Pruebas |
|---|---|---|
| Comprobaciones del entorno | pytest | 20 |
| Unitarias | pytest, base de datos temporal | 339 |
| Integración | pytest + cliente de pruebas de Flask | 169 |
| Interfaz (E2E) | Playwright con Chromium | 42 |
| Basadas en propiedades | Hypothesis | 21 |
| Concurrencia | pytest + hilos + peticiones HTTP reales contra waitress | 52 |
| Estrés | Locust | 1 + carga escalonada de 10 a 500 usuarios |
| **Total** | | **644** |

**Objetivos medibles:** O1 cada regla de negocio con prueba de que se cumple y de que se rechaza, con valores
límite · O2 cada ruta con prueba de integración · O3 cobertura de líneas ≥ 90 % y de ramas ≥ 80 % · O4 recorridos
principales en un navegador · O5 nunca hay reservas solapadas, ni con peticiones simultáneas · O6 conocer el
comportamiento con carga · O7 pruebas reproducibles.

**Fuera del alcance:** navegadores distintos de Chromium, el aspecto visual exacto, una auditoría de accesibilidad
completa y el rendimiento en un servidor de producción real (el estrés se midió en local y sirve para comparar).

## 2. Metodología: cómo se trabajó con la IA

- **Herramienta:** Claude Code (Claude Opus 5.5) en el terminal de PyCharm, con acceso al proyecto para leer,
  escribir y ejecutar.
- **Norma principal:** el alumno no escribe código. Todo el código de pruebas, la configuración y los scripts los
  genera la IA, y el proceso queda documentado. Las normas están en `CLAUDE.md`, que la IA lee en cada sesión:
  registrar cada prompt de forma literal, anotar cada decisión indicando quién la tomó, documentar limitaciones y
  fallos sin inventar nada, guardar evidencias y **no modificar la app sin permiso del alumno**.
- **Continuidad entre sesiones:** `ESTADO.md` recoge lo hecho, lo que falta y los avisos. El trabajo se hizo en
  varias sesiones (en Windows y después en Linux).

**Ciclo de trabajo en cada prompt:**

1. el alumno pide una tarea en pocas palabras;
2. si hay decisiones abiertas, la IA pregunta con opciones y una recomendada (prompt 1);
3. la IA genera las pruebas y las **ejecuta**;
4. ante un fallo, analiza si es de la prueba o de la app, y si es de la app lo documenta y pregunta;
5. comprueba la calidad de las pruebas con una **prueba de mutación** (introduce fallos en una copia de la app);
6. documenta: registro del prompt, decisiones, limitaciones, matriz de trazabilidad y evidencias;
7. el alumno valida (las decisiones de la IA quedan marcadas «☐» hasta entonces).

**Prompts del alumno** (texto literal, con sus erratas):

| # | Prompt | Qué se hizo |
|---|---|---|
| 1 | «vamos con la segunda activiad está en la carpeta de DesarrolloTestsIA justo un nivel más atrás, vamos a hacer el desarrollo de la otra actividad, utilizando la misma metodología que hemos hecho para la primera actividad» | Tres preguntas (cómo traer la app, qué hacer con las 103 pruebas antiguas, qué tipos de prueba). Copia de la app, análisis, alcance, objetivos y plan de 8 iteraciones |
| 2 | «prepara el entorno de pruebas y comprueba que funciona» | Dependencias, scripts de instalación, configuración de pytest, cobertura y Playwright; 20 comprobaciones del entorno |
| 3 | «genera las pruebas unitarias» | 328 unitarias; primera prueba de mutación (12 de 12) |
| 4 | «genera las pruebas de integracion» | 165 de integración; cobertura del 99 %; **FALLO-1** |
| 5 | «genera las pruebas de interfaz con playwright» | 42 de interfaz; **FALLO-2** |
| 6–8, 10, 11 | «git remote add origin …», «prepara un estado.md …», «commit y push» | Repositorio en GitHub, `ESTADO.md`, commits |
| 9 | «genera las pruebas basadas en propiedades y actualiza el estado» | 21 propiedades con Hypothesis, con oráculo SQL independiente |
| 12 | «lee el estado y continua con los tests de concurrencia» | 40 pruebas con peticiones simultáneas; **FALLO-3** |
| 13 | «corrije los fallos y una vez estén corregidos pasa con las pruebas de estress usando Locust» | Corrección de los 3 fallos (permitida por el alumno); estrés con Locust |
| 14, 16, 19 | «que queda por hacer?», «ya hice push, actualiza el estado y dime que mas pruebas quedan por hacer?» | Revisión de lo pendiente |
| 15 | «sube el límite de conexiones y haz commit y push» | `connection_limit=1000` en `app/main.py`; estrés repetido |
| 17 | «si haz todas las pruebas que consideres necesarias» | +23 pruebas (limitador, arranque, concurrencia del panel); mutaciones repetidas |
| 18, 21 | «actualiza el estado y haz el commit», «borra el código muerto y haz commit» | Commits; borrado del código sin uso de `seguridad.py` |
| 20, 22 | «todo ha sido validado, perfecto, vamos con el cierre de la ejecución, adelante», «haz la D62» | Validación del alumno; cobertura final y análisis |
| 23 | «vamos con la iteración 8, adelante» | Conclusiones, este informe y el PDF |

Decisiones: de las 63 registradas, 6 las tomó el alumno, solo o junto con la IA (D1–D4, D55 y D61), y el resto la
IA. El alumno confirmó una de ellas durante el trabajo (D11), revocó otra (D54) y validó todas las demás en los
prompts 20 y 22; solo queda sin validar la D63, de este último prompt.

## 3. Entorno de pruebas

- **Dependencias** (`requirements.txt`): las de la app (Flask, waitress, tzdata) más pytest (< 10, por una
  incompatibilidad con pytest-playwright, L3), pytest-cov, pytest-html, pytest-timeout, pytest-playwright,
  Hypothesis, requests, Locust y ruff. Para generar el PDF de este informe, `markdown`.
- **Instalación** con un solo comando: `instalar.ps1` (Windows) o `instalar.sh` (Linux/macOS). Crean `.venv`,
  instalan las dependencias, descargan Chromium y terminan ejecutando las 20 comprobaciones del entorno. En Linux hubo
  que adaptar la instalación (versión de Python y un índice de paquetes privado del equipo, L25).
- **Configuración** (`pyproject.toml`): rutas de importación, un marcador por tipo de prueba asignado por carpeta
  (`pytest -m unitaria`, `-m interfaz`, …), tiempo máximo de 120 s por prueba, cobertura de líneas y ramas sobre
  `app/reservas/`, y ruff para el estilo del código de pruebas.
- **Aislamiento y reproducibilidad (O7):** cada prueba crea la app con una base de datos temporal nueva, sin datos de
  demo y con la hora fijada al martes 15/12/2026 a las 10:00. Los resultados no dependen del día ni del orden. Las
  pruebas de interfaz, concurrencia y estrés levantan la app con `waitress`, el servidor de producción, en un puerto
  libre. Hypothesis usa una semilla fija y 100 ejemplos (perfil `exploracion`: 2000 aleatorios).
- **Herramientas propias** (`herramientas/`): un motor de prueba de mutación (copia la app, introduce un fallo y
  comprueba que alguna prueba falla) con un catálogo por tipo de prueba, y el estrés escalonado con Locust.

```
app/            Aplicación bajo prueba (commit 91e6f50 + correcciones pedidas por el alumno)
tests/          ayudas.py, conftest.py, test_entorno.py y una carpeta por tipo:
                unitarias/ integracion/ interfaz/ propiedades/ concurrencia/ estres/
herramientas/   mutaciones/ (motor y catálogos), estres.py, informe_pdf.py
docs/           00 índice, 01 análisis, 02 registro, 03 decisiones,
                04 limitaciones y análisis, 05 informe
                evidencias/ (logs, informes HTML), capturas/
```
![Informe HTML de pytest con las 20 comprobaciones del entorno](capturas/p2_informe_pytest_entorno.png)

## 4. Casos de prueba generados

| Tipo | Archivos (pruebas) | Qué comprueban |
|---|---|---|
| Unitarias (339) | `test_validacion` (59), `test_crear_reserva` (52), `test_jugadores` (60), `test_utilidades` (42), `test_partidos` (39), `test_informes_y_busqueda` (36), `test_cancelar_reserva` (18), `test_limitador` (17), `test_configuracion` (16) | Las reglas de negocio con **valores límite**: reservar justo a 14 días y a 15, cancelar a 2 h exactas y a 1 h 59 min, terminar a las 22:00 y a las 22:30, el quinto jugador de un partido, ajustes de 1000 y 1001 puntos, el CSV sin fórmulas, la búsqueda con `%` y `_` |
| Integración (169) | `test_seguridad_web` (40), `test_reservar_web` (38), `test_admin_web` (35), `test_jugador_web` (32), `test_infraestructura` (24) | Las 18 rutas con formularios, redirecciones, sesión y CSRF; cabeceras de seguridad, XSS, redirección abierta, caducidad de la sesión, límites de intentos, migraciones y el arranque en producción |
| Interfaz (42) | `test_recorridos_jugador` (16), `test_recorridos_admin` (10), `test_accesibilidad_y_movil` (16) | Los recorridos completos en Chromium (reservar, consultar, cancelar, unirse a un partido, panel), móvil de 390 px, uso con teclado, sin JavaScript y etiquetas accesibles |
| Propiedades (21) | `test_reglas_de_reserva` (máquina de estados con un oráculo en SQL independiente), `test_validacion_y_utilidades`, `test_http_sin_errores` | Que ninguna secuencia de reservas, cancelaciones y altas en partidos rompe RN1–RN9; que ningún dato de formulario provoca un error 500 |
| Concurrencia (52) | `test_peticiones_simultaneas` (38), `test_panel_simultaneo` (9), `test_limites_simultaneos` (5) | Hasta 20 personas a la vez por la misma franja, el mismo partido o el mismo jugador; tras cada escenario se comprueban en SQL los invariantes de RN1, RN4, RN8 y RN9 |
| Estrés (1 + escalonada) | `test_carga`, `herramientas/estres.py` | 30 usuarios durante 30 s sin errores y con P95 < 1 s; carga escalonada para saber dónde se degrada la app |

Ejemplos de nombres de prueba (describen el requisito, no el código):
`test_se_puede_reservar_justo_a_14_dias`, `test_un_email_no_puede_tener_tres_reservas_el_mismo_dia`,
`test_el_limite_de_intentos_no_revela_si_la_reserva_existe`,
`test_rn1_de_20_personas_que_reservan_la_misma_franja_a_la_vez_solo_gana_una`,
`test_rn11_10_restas_simultaneas_no_dejan_al_jugador_en_negativo`.

**Trazabilidad:** la matriz completa está en `docs/01`, apartado 6. Los 31 requisitos (RF1–RF18, RN1–RN13) tienen
pruebas; todos menos dos (RF12 datos de demo y RF18 registro de actividad, que solo prueba la integración) tienen pruebas de al menos dos tipos.
Las reglas críticas tienen más: RN1 y RN8, de los cinco tipos funcionales; RN4, RN9 y RN12, de cuatro.

**Calidad: prueba de mutación.** Que una prueba pase no demuestra que detecte fallos. Por eso, para cada tipo, se
introdujeron fallos realistas en una copia de la app (quitar una comprobación, cambiar un límite, desactivar el CSRF,
quitar la transacción…) y se comprobó que alguna prueba falla:

| Tipo | Mutantes detectados |
|---|---|
| Unitarias | 15 de 15 |
| Integración | 13 de 13 |
| Interfaz | 6 de 6 |
| Propiedades | 13 de 16 (los 3 restantes, de puntos y clave, los detectan las unitarias) |
| Concurrencia | 4 de 5 (quitar el modo WAL no tiene efecto medible con esta carga) |
| **Total** | **51 de 55** |

## 5. Ejecución: capturas y logs

**Batería completa:** `python -m pytest` → **644 superadas** en unos 3 minutos
(`docs/evidencias/p21_pytest_completo.log`; informe HTML en `p17_informe_completo.html`).

**Cobertura** (unitarias + integración; las demás ejecutan la app en otro hilo y no se miden de forma fiable, L17):

| Momento | Cobertura total |
|---|---|
| Solo arrancar la app, sin pruebas (prompt 2) | 35 % |
| Unitarias (prompt 3) | 64 % |
| Unitarias + integración (prompt 4) | 99 % |
| **Final (prompt 21)** | **99 %: líneas 99,9 % (1 de 1154 sin ejecutar), ramas 97,8 %** |

![Cobertura de partida: 35 % solo por arrancar la app](capturas/p2_cobertura_inicial.png)

![Cobertura final: 99 %](capturas/p21_cobertura_final.png)

**Interfaz con Playwright:** las pruebas guardan capturas de las pantallas principales para revisarlas.

![Portada con un partido abierto, en Chromium controlado por Playwright](capturas/p5_portada.png)

**Estrés con Locust** (30 s por escalón; waitress con 8 hilos y 1000 conexiones; `docs/evidencias/p13_estres/`):

| Usuarios | Pet./s | Mediana | P95 | Errores | Estado |
|---|---|---|---|---|---|
| 10 | 5,4 | 9 ms | 18 ms | 0 | bien |
| 100 | 51,8 | 10 ms | 43 ms | 0 | bien |
| 200 | 100,8 | 10 ms | 90 ms | 0 | bien |
| 300 | 147,5 | 35 ms | 230 ms | 0 | bien |
| 400 | 162,0 | 470 ms | 830 ms | 0 | bien |
| 500 | 143,3 | 1600 ms | 2100 ms | 0 | **degradada** |

Tras cada escalón se comprobó en la base de datos que no se había roto ninguna regla. Con la configuración original
(100 conexiones) la app dejaba sin atender a los usuarios a partir de unos 100:

![Locust con 150 usuarios y 100 conexiones: peticiones que esperan más de 10 s](capturas/p13_estres_150_usuarios.png)

**Otras evidencias** (`docs/evidencias/`): instalación, cada tipo de prueba por separado con su informe HTML, todas
las ejecuciones de la prueba de mutación, la exploración de Hypothesis con 2000 ejemplos, los tres fallos antes y
después de corregirlos (`p13_fallos_antes_y_despues.log`) y las 103 pruebas de la actividad 1 con su cobertura
(`p23_actividad1_103_pruebas_cobertura.log`).

## 6. Conversaciones relevantes con la IA

Extractos literales de `docs/02_registro_interacciones_ia.md`, que tiene la conversación completa.

**Prompt 1: decisiones de partida.** La IA preguntó antes de empezar, con opciones y una recomendada:

> **La app de la actividad 1 ya trae 103 pruebas. ¿Qué hacemos con ellas en esta actividad?**
>
> - Empezar de cero (Recomendada): diseñamos una batería nueva a partir del análisis de esta actividad. Las 103 antiguas no se copian y en el informe solo sirven para comparar.
> - Partir de ellas y ampliarlas: las reorganizamos por tipo (unitarias o de integración) y añadimos lo que falte. Va más rápido, pero buena parte del trabajo ya estaría hecho.

El alumno eligió empezar de cero, y en la pregunta de los tipos de prueba añadió por su cuenta: *«Pruebas de stress
tambien»*.

![Respuesta de la IA al prompt 1](capturas/01_prompt_respuesta.png)

**Prompt 13: corregir los fallos.** El alumno escribió «corrije los fallos y una vez estén corregidos pasa con las
pruebas de estress usando Locust». Antes de tocar la app, la IA buscó el mismo patrón en otros sitios y escribió
primero las pruebas que lo demostraban:

> - claves de jugador: con un límite de 5, entraban 10 intentos fallidos simultáneos: **confirmado**;
> - salir de un partido: el 429 delataba quién está apuntado: **confirmado**;
> - contraseñas de admin: **no se reprodujo** (L33).

**Prompt 17: «si haz todas las pruebas que consideres necesarias».** Al repetir la mutación de propiedades salió 12
de 16 en vez de 13:

> La IA vio que no era por la corrección: con la semilla fija, en Python 3.13 la propiedad del CSV no generaba ningún
> texto que empezara por «-». La cambió para generar a propósito celdas que empiezan por cada carácter peligroso, con
> un ejemplo fijo para cada uno (L36), y volvió a dar 13 de 16.

**Prompt 20: la IA se salta una norma y el sistema de permisos la frena.**

> Vio que `seguridad.py` bajó al 93 % y lo investigó: son `contar()` y `exigir_limite()`, que nadie llama desde la
> corrección de FALLO-3. **Intentó borrarlas y el sistema de permisos lo bloqueó**, porque CLAUDE.md prohíbe tocar
> `app/` sin permiso. Las dejó y lo documentó (D61, L38).

En el prompt siguiente, el alumno pidió borrarlas («borra el código muerto y haz commit»).

![Respuesta de la IA al prompt 17](capturas/09_prompt_respuesta.png)

Las capturas de la conversación están en `docs/capturas/` (`01`–`09_prompt_respuesta.png`); `LEEME.md` indica a qué
prompt corresponde cada una.

## 7. Fallos encontrados y ajustes

**Fallos de la app** (detalle en `docs/04`, apartado 2). Los tres se corrigieron en el prompt 13 a petición del
alumno; las pruebas que los demuestran fallan con la app original y pasan con la corregida.

| Fallo | Qué pasaba | Lo encontró |
|---|---|---|
| FALLO-1 | **El límite de intentos delataba si una reserva existe.** Una clave incorrecta contaba para el límite y un código inexistente no, así que el 429 solo llegaba si la reserva era real. Lo mismo al salir de un partido. | Integración (prompt 4) |
| FALLO-2 | **El selector de fecha de la portada no tenía etiqueta accesible**; el del panel sí. | Interfaz (prompt 5) |
| FALLO-3 | **El límite de reservas por IP (RN13) se saltaba enviándolas a la vez:** con un límite de 5, 15 reservas simultáneas entraban las 15. La app comprobaba al empezar y contaba al terminar. | Concurrencia (prompt 12) |

Además, el estrés mostró que waitress solo atendía 100 conexiones (no es un fallo según los requisitos); a petición
del alumno se subió a 1000 (prompt 15).

**Pruebas que la IA generó mal y cómo se depuraron** (detalle en `docs/04`, apartados 1 y 3.4):

| Error de la IA | Ejemplos | Cómo se detectó |
|---|---|---|
| Suponer cómo es la app sin mirarla | Clase de excepción equivocada (L7), texto de una página (L12), un requisito que no existe (L13), un localizador que hizo fallar 20 pruebas a la vez (L16) | La prueba falló al ejecutarla |
| Comprobar el código en vez del requisito | 4 pruebas atadas a la clase interna de una excepción (L30) | Fallaron al corregir FALLO-1, aunque la app cumplía el requisito |
| Pruebas que no pueden fallar | Una pasaba por el motivo equivocado (L9), pruebas de relleno (L14), una propiedad imposible de violar (L21) | Cobertura, revisión y mutación |
| Resultados que eran suerte | Datos aleatorios (L22, L36), reparto de hilos (L35) | Al repetir la mutación |
| Medidas engañosas | El script de mutación daba «12 de 12» sin ejecutar ninguna prueba (L8, L19); el estrés daba «bien» con 800 usuarios porque Locust no contaba lo que no terminaba (L31) | Resultados que no cuadraban con otra fuente |
| Saltarse normas del proyecto | Commit con una imagen sin revisar (L37); intento de borrar código de la app sin permiso (L38) | Al leer la salida; el sistema de permisos |

## 8. Análisis de resultados

**Objetivos:**

| Objetivo | Resultado |
|---|---|
| O1 Reglas con prueba positiva y negativa, con valores límite | ✔ Matriz completa RN1–RN13 |
| O2 Cada ruta con prueba de integración | ✔ 18 de 18 |
| O3 Líneas ≥ 90 %, ramas ≥ 80 % | ✔ 99,9 % y 97,8 % |
| O4 Recorridos principales en un navegador | ✔ Los 5, en Chromium |
| O5 Nunca reservas solapadas, ni con peticiones simultáneas | ✔ Propiedades, concurrencia (20 a la vez) y estrés (500 usuarios) |
| O6 Comportamiento con carga | ✔ Sin errores hasta 400 usuarios (P95 830 ms); degradada con 500 |
| O7 Pruebas reproducibles | ✔ Hora fija y base de datos temporal; se han ejecutado en Windows (prompts 2–9) y en Linux (desde el prompt 12). Las de concurrencia y estrés dependen del reparto de hilos (L26) |

**Comparación con las 103 pruebas de la actividad 1** (ejecutadas de nuevo en el prompt 23 sobre la app de
entonces):

| | Actividad 1 | Actividad 2 |
|---|---|---|
| Pruebas | 103 | 644 |
| Tipos | Solo HTTP con el cliente de Flask | 7 tipos (unitarias a estrés) |
| Cobertura | 93 % (líneas 94,5 %, ramas 85,4 %) | 99 % (líneas 99,9 %, ramas 97,8 %) |
| Calidad medida | No | Prueba de mutación: 51 de 55 |
| Fallos de la app detectados | Ninguno: pasaban con los 3 fallos dentro | 3, corregidos |

**Qué tipo de prueba encontró qué.** Los tres fallos aparecieron en las capas más alejadas del código: las
peticiones HTTP, el navegador y las peticiones simultáneas. Ninguno estaba en la lógica de negocio, que es donde se
concentraron más pruebas (339 unitarias y 21 propiedades). Cada fallo solo lo podía ver un tipo de prueba: FALLO-2 no
existe sin un navegador y FALLO-3 no existe sin peticiones reales a la vez.

**Cobertura frente a mutación.** La cobertura llegó al 99 % en el prompt 4, antes de las pruebas que encontraron dos
de los tres fallos. Una línea ejecutada no es una línea probada (L21: una prueba ejecutaba el código sin poder fallar).
La prueba de mutación midió mejor la calidad y fue la herramienta que más errores de las propias pruebas encontró.

## 9. Conclusiones

1. **Varios tipos de prueba encuentran fallos que uno solo no ve.** Con 103 pruebas de un solo tipo y un 93 % de
   cobertura, la actividad 1 no detectó ninguno de los tres fallos; cada uno lo encontró aquí un tipo distinto.
2. **La cobertura alta no garantiza pruebas buenas.** La prueba de mutación fue mejor medida de la calidad, y además
   descubrió pruebas de la IA que no podían fallar o que acertaban por suerte.
3. **La IA genera mucho y deprisa, pero no se puede dar por bueno lo que genera.** 19 de las 39 limitaciones
   registradas son errores de la IA, y casi todos pasaron la primera ejecución sin aviso. Lo que funcionó fue
   contrastar cada resultado con otra fuente y desconfiar de los resultados demasiado buenos.
4. **El sesgo de autoevaluación es real.** La misma IA escribió la app y sus pruebas. Usar los requisitos como oráculo
   lo reduce, pero no lo elimina (L30). Las pruebas que miran la app desde fuera fueron las más productivas.
5. **La documentación del proceso sirvió de control.** El registro literal, las decisiones pendientes de validar y la
   norma de no tocar la app sin permiso mantuvieron al alumno al mando: las correcciones de la app y los cambios de
   configuración se hicieron porque el alumno lo pidió, y el sistema de permisos frenó a la IA cuando quiso borrar
   código por su cuenta.
6. **Queda abierto:** otros navegadores, una auditoría de accesibilidad completa, varios procesos o servidores, y el
   rendimiento en un servidor real (L18, L20, L27, L32). Las pruebas de concurrencia muestran que no hubo carreras en
   las rondas ejecutadas, no que sean imposibles (L26).

## Anexo: instrucciones de ejecución

Requisitos: Python 3.12 o superior y conexión a internet durante la instalación (dependencias y Chromium, ~150 MB).

| Qué | Comando |
|---|---|
| Instalar (Windows) | `powershell -ExecutionPolicy Bypass -File instalar.ps1` |
| Instalar (Linux / macOS) | `sh instalar.sh` |
| Activar el entorno | `.venv\Scripts\activate` (Linux/macOS: `source .venv/bin/activate`) |
| Todas las pruebas | `python -m pytest` |
| Un tipo concreto | `python -m pytest -m unitaria` (o `integracion`, `interfaz`, `propiedades`, `concurrencia`, `estres`, `entorno`) |
| Con cobertura | `python -m pytest -m "unitaria or integracion" --cov --cov-report=html` → `htmlcov/index.html` |
| Informe HTML | `python -m pytest --html=informe.html --self-contained-html` |
| Ver el navegador | `python -m pytest -m interfaz --headed --slowmo 300` |
| Propiedades a fondo | `HYPOTHESIS_PROFILE=exploracion python -m pytest -m propiedades` |
| Prueba de mutación | `python herramientas/mutaciones/unitarias.py` (o `integracion`, `interfaz`, `propiedades`, `concurrencia`) |
| Estrés escalonado | `python herramientas/estres.py` |
| Generar el PDF de este informe | `python herramientas/informe_pdf.py` |
