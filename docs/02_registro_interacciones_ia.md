# Registro de interacciones con el asistente de IA

| Dato | Valor |
|---|---|
| Asistente | Claude Code (modelo Claude Opus 5.5) |
| Entorno | Terminal integrado en PyCharm (Windows 10) |
| Forma de trabajo | El alumno escribe prompts en lenguaje natural; el asistente lee el proyecto, genera las pruebas y la configuración, las ejecuta y documenta. El alumno no escribe código a mano. |

**Cómo se lleva este registro:** hay una entrada por cada prompt. El texto del alumno se copia **literal**. La respuesta
del asistente se **resume**, citando literalmente las preguntas y los fragmentos clave. Cada entrada indica también los
archivos cambiados, la verificación realizada y los problemas que surgieron. Las justificaciones de las decisiones
están en [03_decisiones.md](03_decisiones.md).

*Nota: esta actividad se empezó en la misma sesión de Claude Code que la actividad 1, justo después de cerrarla, así
que el asistente ya conocía la app.*

---

## Prompt 1: arranque de la actividad 2
**Fecha:** 14/12/2026 · **Tipo:** análisis y definición del alcance

**Alumno:**
> vamos con la segunda activiad está en la carpeta de DesarrolloTestsIA justo un nivel más atrás, vamos a hacer el desarrollo de la otra actividad, utilizando la misma metodología que hemos hecho para la primera actividad

**Asistente:**
1. Exploró la carpeta: solo había un `main.py` de ejemplo de PyCharm, un `.venv` vacío y el enunciado
   `psuiadesoft02_act2.docx`, del que extrajo las tareas y la rúbrica.
2. Hizo tres preguntas de opción múltiple:

> **¿Cómo incluimos en el proyecto de la actividad 2 la app de reservas de la actividad 1, que es la que vamos a probar?**
> - Copia en carpeta app/ (Recomendada): copio el código de la app desde el último commit de GitHub a una carpeta propia. El proyecto queda autocontenido y el profesor puede ejecutarlo sin nada más.
> - Clonar desde GitHub al instalar: el script de instalación descarga la app del repositorio de la actividad 1. Así no se duplica el código, pero hace falta internet y git.
> - Ruta a la carpeta vecina: las pruebas apuntan a ../DesarrolloAppIA. Es lo más sencillo, pero solo funciona en tu ordenador.
>
> **La app de la actividad 1 ya trae 103 pruebas. ¿Qué hacemos con ellas en esta actividad?**
> - Empezar de cero (Recomendada): diseñamos una batería nueva a partir del análisis de esta actividad. Las 103 antiguas no se copian y en el informe solo sirven para comparar.
> - Partir de ellas y ampliarlas: las reorganizamos por tipo (unitarias o de integración) y añadimos lo que falte. Va más rápido, pero buena parte del trabajo ya estaría hecho.
>
> **Además de las pruebas unitarias y de integración, ¿qué más incluimos en el entorno de pruebas?** *(varias opciones)*
> - Interfaz con Playwright (Recomendada): un navegador automático reserva, cancela y entra en el panel como lo haría un usuario. Hay que descargar Chromium, unos 150 MB.
> - Cobertura con pytest-cov (Recomendada): un informe que muestra qué líneas del código prueban los tests. Es una buena evidencia para el informe.
> - Pruebas basadas en propiedades: Hypothesis genera miles de entradas aleatorias para las validaciones y la normalización de textos.
> - Concurrencia: varias peticiones simultáneas intentan reservar la misma pista, para comprobar que nunca hay dobles reservas.

**Respuestas del alumno:**
- App: *«traete el código si lo necesitas a este proyecto, la entrega va a ser desde este proyecto»*
- Pruebas previas: *Empezar de cero (Recomendada)*
- Extras: *Interfaz con Playwright, Cobertura con pytest-cov, Pruebas basadas en propiedades, Concurrencia,
  «Pruebas de stress tambien»*

3. Copió la app en `app/` desde el commit `91e6f50` del repositorio de la actividad 1: el paquete `reservas/`,
   `main.py`, `requirements.txt` y la especificación como `app/REQUISITOS.md`. No copió las pruebas antiguas. Borró
   el `main.py` de ejemplo de PyCharm.
4. Escribió el análisis de la tarea 1 en `docs/01_analisis_y_plan_pruebas.md`:
   - 11 funcionalidades (F1–F11), con su prioridad por riesgo (P1 a P3);
   - el alcance por tipo de prueba y herramienta;
   - 7 objetivos medibles (O1–O7), entre ellos una cobertura de líneas ≥ 90 %;
   - la estrategia: los requisitos como oráculo, valores límite y aislamiento;
   - un plan de 8 iteraciones.
5. Montó la misma metodología que en la actividad 1: `CLAUDE.md`, `ESTADO.md`, `README.md`, `.gitignore` y `docs/`
   (índice y checklist, este registro, decisiones, limitaciones, plantilla del informe, `capturas/` y `evidencias/`).
6. No generó todavía ninguna prueba ni el entorno: propuso hacerlo en prompts separados, una tarea del enunciado en
   cada uno, para que el proceso quede documentado por fases.

**Archivos creados o cambiados:** `app/` (copia de la app), `CLAUDE.md`, `ESTADO.md`, `README.md`, `.gitignore`,
`docs/00` a `docs/05`, `docs/capturas/LEEME.md` y `docs/evidencias/LEEME.md`. Se borró `main.py` (el ejemplo de PyCharm).

**Verificación:**
- La copia es idéntica al commit `91e6f50`, sin contar los saltos de línea (`diff --strip-trailing-cr`).
- La app copiada arranca con una base de datos temporal: `/`, `/partidos` y `/mis-reservas` responden 200, y `/admin/`
  redirige al login (302).
- Las cifras del análisis (13 módulos, 13 plantillas, 18 rutas) se contaron en la app, no se estimaron.

**Problemas y correcciones:**
- El primer `diff` daba todos los archivos como distintos. La causa eran solo los saltos de línea: la copia de
  trabajo de Windows usa CRLF y el commit usa LF.
- El borrador del análisis decía «15 módulos» y «22 rutas». Al contarlos eran 13 y 18, y se corrigió.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 2: entorno de pruebas
**Fecha:** 14/12/2026 · **Tipo:** entorno

**Alumno:**
> prepara el entorno de pruebas y comprueba que funciona

**Asistente:** no hizo preguntas. Generó:
- `requirements.txt`: dependencias de la app (incluidas con `-r app/requirements.txt`) más pytest-cov, pytest-html,
  pytest-timeout, pytest-playwright, Hypothesis, Locust y ruff.
- `instalar.ps1` (Windows) e `instalar.sh` (Linux/macOS). Crean `.venv`, instalan las dependencias, descargan
  Chromium y terminan ejecutando las comprobaciones del entorno.
- `pyproject.toml`: configuración de pytest (un marcador por tipo de prueba, marcadores estrictos, `importlib` para
  admitir archivos con el mismo nombre en carpetas distintas, tiempo máximo de 120 s por prueba), de la cobertura
  (líneas y ramas de `app/reservas`) y de ruff (solo el código de pruebas).
- `tests/ayudas.py` y `tests/conftest.py`: fixtures comunes. Base de datos temporal en cada prueba, sin datos de
  demo, hora fija (martes 15/12/2026, 10:00) y la app servida con `waitress` en un puerto libre para el navegador.
- `tests/test_entorno.py`: 20 comprobaciones de que cada herramienta funciona. No prueban la app.
- `README.md` con las instrucciones de instalación y ejecución.

**Archivos creados o cambiados:** `requirements.txt`, `pyproject.toml`, `instalar.ps1`, `instalar.sh`,
`tests/__init__.py`, `tests/ayudas.py`, `tests/conftest.py`, `tests/test_entorno.py`, `README.md`,
`docs/evidencias/p2_*` y `docs/capturas/p2_*`.

**Verificación:**
- `instalar.ps1` ejecutado de principio a fin: **20 passed** (`docs/evidencias/p2_instalacion.log`). Una segunda
  ejecución también termina bien (`p2_instalacion_segunda_vez.log`).
- Informe de cobertura e informe HTML de pytest generados (`p2_informe_entorno.html` y capturas
  `p2_informe_pytest_entorno.png` y `p2_cobertura_inicial.png`). Versiones exactas en `p2_versiones_instaladas.txt`.
- `ruff check .`: sin avisos. `instalar.sh`: solo se comprobó la sintaxis (`sh -n`), porque el equipo es Windows.

**Problemas y correcciones:**
- La primera ejecución dio un aviso: pytest 9.2 avisa de que la fixture `base_url` de **pytest-playwright** usa una
  forma que pytest 10 ya no admitirá. No afecta a los resultados de hoy. Se limitó pytest a `<10` en
  `requirements.txt` y se silenció solo ese aviso en `pyproject.toml`, explicando el motivo.
- Antes de ejecutar nada, la IA había añadido un filtro de avisos «por si acaso», para un aviso que no había visto.
  Lo quitó antes de la primera ejecución, porque podía ocultar problemas reales.
- El informe mostraba que **locust se carga como plugin de pytest**. Si aplicara los parches de gevent, los hilos de
  las futuras pruebas de concurrencia no serían hilos reales. Se comprobó con una prueba aparte que no los aplica.
- Sin ninguna prueba de la app, la cobertura ya es del **35 %**, solo por arrancarla (configuración y migraciones).

**Valoración del alumno:** *(pendiente)*

---

## Prompt 3: pruebas unitarias
**Fecha:** 14/12/2026 · **Tipo:** generación de pruebas

**Alumno:**
> genera las pruebas unitarias

**Asistente:** no hizo preguntas. Antes de escribir las pruebas, leyó la especificación (`app/REQUISITOS.md`) y
luego los módulos de servicios, y explicó qué sacaba de cada fuente: *«Los resultados esperados los saco de los
requisitos […]. Del código solo saco las firmas de las funciones y el tipo de error»*.

Generó **328 pruebas unitarias** en `tests/unitarias/`, en 9 archivos. Llaman directamente a la lógica de negocio con
una base de datos SQLite temporal, sin Flask ni HTTP. Usó valores límite en todas las reglas: reservar a 14 días sí
y a 15 no, cancelar a 2 h exactas sí y a 1 h 59 min no, ajustes de 1 y 1000 puntos sí y de 0 y 1001 no, la última
franja de las 21:00 solo de 60 min. También añadió fábricas de datos a `tests/ayudas.py` y el marcado automático de
cada prueba según su carpeta (`pytest -m unitaria`).

Al terminar, comprobó la calidad de las pruebas con una **prueba de mutación manual**. En una copia de la app, fuera
del proyecto, introdujo 12 fallos típicos (cambiar `<` por `<=` en los plazos y límites, quitar la comprobación de
la clave, quitar la protección del CSV…) y comprobó que las pruebas detectan cada uno.

**Archivos creados o cambiados:** `tests/unitarias/` (`conftest.py` y 9 archivos de prueba), `tests/ayudas.py`,
`tests/conftest.py`, `docs/evidencias/p3_*` y `docs/capturas/p3_cobertura_unitarias.png`.

**Verificación:**
- **328 superadas** (`docs/evidencias/p3_pytest_unitarias.log` y `p3_informe_unitarias.html`).
- Cobertura de la lógica de negocio: **100 %** en `comun`, `informes`, `jugadores` y `partidos`, y 99 % en
  `reservas`. La cobertura total es del 64 %, porque las rutas y la seguridad se prueban en la integración.
- Prueba de mutación: **12 de 12** fallos introducidos detectados, cada uno por una aserción concreta
  (`p3_mutaciones_unitarias.log`).
- `ruff check .`: sin avisos.

**Problemas y correcciones:**
- **Una prueba estaba mal generada.** Esperaba un `ReservaError` al cancelar con una clave incorrecta, pero la app
  lanza un `IdentidadError`, que no es un tipo de `ReservaError`. El error estaba en la prueba: lo que se quería
  comprobar era que el mensaje fuera el mismo que con un código inexistente, y eso se cumple. Se corrigió, y se dejó
  pendiente para la integración comprobar si la diferencia de tipo cambia la respuesta HTTP.
- **El primer resultado de la prueba de mutación era falso.** Dio «12 de 12 detectados», pero sin decir qué prueba
  detectaba cada fallo. La IA sospechó y lo miró: ninguna prueba se había ejecutado, porque el script pasaba la ruta
  de la copia con barras invertidas de Windows y pytest no encontraba la app. Corregido, el resultado de 12 de 12 sí
  es real.
- **Una prueba pasaba por el motivo equivocado.** El caso «configuración sin pistas» daba error porque faltaba la
  sección entera, no por la validación «debe haber al menos una pista», que nunca se ejecutaba. Lo descubrió la
  cobertura y se añadió el caso de una lista vacía.
- La cobertura también señaló que no se probaba qué pasa si se repite un código de reserva. Se añadió la prueba.
- ruff pidió separar dos aserciones compuestas. Se separaron.
- Se quitó una aserción sin sentido que se había colado al final de una prueba de partidos.
- **Las unitarias no encontraron ningún fallo de la app.** Ver la limitación L11.

**Capturas de la conversación aportadas por el alumno:** `01_prompt_respuesta.png` y `02_prompt_respuesta.png`, con
las respuestas a los prompts 1 y 2.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 4: pruebas de integración
**Fecha:** 14/12/2026 · **Tipo:** generación de pruebas

**Alumno:**
> genera las pruebas de integracion

**Asistente:** no hizo preguntas. Leyó las rutas, la seguridad, las plantillas, los datos de demo y las migraciones.
Generó **165 pruebas de integración** en `tests/integracion/`, en 5 archivos: reservar (38), jugador (31), panel de
administración (35), seguridad (40) e infraestructura (21). Hacen peticiones HTTP completas con el cliente de pruebas
de Flask y la **protección CSRF activada**. Para ello creó un `Navegador` de pruebas que lee el token del formulario
como un navegador real, con su propia sesión: así se prueba, por ejemplo, que otro dispositivo necesita la clave de
jugador y el mismo no.

Cubren todas las rutas y, además:
- seguridad: CSRF, cabeceras, cookies, ausencia de JavaScript en línea, escape de HTML, inyección SQL, redirección
  abierta tras el login, límites de intentos por IP y caducidad de la sesión de administración (con un reloj simulado);
- infraestructura: datos de demo que cumplen las reglas, regenerar la demo sin borrar reservas reales, migración desde
  bases de datos de las versiones 1, 2 y 3, persistencia tras reiniciar, registro de actividad sin claves ni
  contraseñas, clave secreta y zona horaria.

Repitió la **prueba de mutación** con 12 fallos de la capa web (quitar el CSRF, una cabecera, el escape de HTML, la
protección de una ruta del panel…).

**Archivos creados o cambiados:** `tests/integracion/` (`conftest.py` y 5 archivos), `docs/evidencias/p4_*` y
`docs/capturas/p4_cobertura_unitarias_integracion.png`.

**Verificación:**
- **164 superadas y 1 fallo conocido** (`xfail`) (`docs/evidencias/p4_pytest_integracion.log` y
  `p4_informe_integracion.html`). En total, 512 superadas y 1 fallo conocido.
- Cobertura de unitarias más integración: **99 %**. Queda sin cubrir 1 línea de 1128 (99,9 %) y 6 ramas de 274
  (97,8 %) (`p4_cobertura_unitarias_integracion.log`).
- Prueba de mutación de la capa web: **12 de 12** detectados, cada uno con el nombre de la prueba que lo detecta
  (`p4_mutaciones_integracion.log`).
- `ruff check .`: sin avisos.

**Problemas y correcciones:**
- **Primer fallo real de la app (FALLO-1).** La IA lo encontró al resolver la duda que había dejado abierta en el
  prompt 3. Al cancelar, una clave incorrecta y un código inexistente dan el mismo mensaje, pero solo lo primero cuenta
  para el límite de intentos. Tras 10 intentos, la app responde 429 únicamente si la reserva existe, y así delata lo
  que el mensaje oculta. Se comprobó con un script (`[422 ×10, 429, 429]` frente a `[422 ×12]`) y se documentó con
  una prueba marcada como fallo conocido (`xfail` estricto). La app no se modificó.
- **5 pruebas mal generadas por suponer cómo se ve la página:** daban por hecho que la portada muestra la fecha en
  minúscula («martes 15…») y la muestra con mayúscula. Se cambiaron para comprobar el valor del selector de fecha.
- **Fallo del propio navegador de pruebas:** la app vacía la sesión al iniciar la de administrador, lo correcto para
  no heredar una sesión anterior, y el navegador de pruebas seguía enviando el token CSRF antiguo. Fallaban 8 pruebas
  del panel con 400. Se corrigió en el navegador de pruebas, no en la app.
- **Una prueba suponía un requisito que no existe:** esperaba que el aviso de «contraseña por defecto» saliera en la
  portada, pero solo lo ve el administrador, lo cual es mejor porque no da pistas a un atacante. Se reescribió para
  comprobar las dos cosas.
- La IA quitó **3 pruebas de relleno** que había generado y que no comprobaban ningún requisito, y dejó exacta una
  aserción que aceptaba dos formatos del porcentaje.
- La cobertura mostró **casos importantes sin probar** y se añadieron 12 pruebas, entre ellas abrir el formulario de
  una franja ocupada, pasada o fuera de plazo, que no se ofrezcan 90 min donde no caben y las bases de datos antiguas
  sin número de versión.

**Capturas de la conversación aportadas por el alumno:** `03_prompt_respuesta.png` (respuesta al prompt 3).

**Valoración del alumno:** *(pendiente)*

---

## Prompt 5: pruebas de interfaz con Playwright
**Fecha:** 14/12/2026 · **Tipo:** generación de pruebas

**Alumno:**
> genera las pruebas de interfaz con playwright

**Asistente:** no hizo preguntas. La pregunta del prompt anterior («¿Corrijo el FALLO-1 en la app?») quedó sin
respuesta, así que la IA no tocó la app y lo dejó pendiente. Leyó el JavaScript de la app (`static/app.js`: confirmar
antes de cancelar y enviar el calendario al cambiar de fecha) y las plantillas, para buscar los elementos por su
texto, su etiqueta o su papel (botón, enlace), como lo haría una persona, y no por clases CSS.

Generó **42 pruebas de interfaz** en `tests/interfaz/`. Usan un Chromium real contra la app servida con waitress, en
español y en hora de Madrid:
- **Recorridos del jugador (16):** cuadrícula y navegación por días y con el calendario, reservar 60 y 90 min, errores
  del formulario, la clave mostrada una sola vez, Mis reservas desde el mismo navegador y desde otro, cancelar con el
  diálogo de confirmación (pulsando «No» y luego «Sí»), olvidar el navegador y partidos abiertos (apuntarse, filtrar y
  salir).
- **Recorridos del administrador (10):** login, volver a la página pedida tras el login, salir, cambiar de día con el
  calendario y las flechas, cancelar con confirmación, buscar sin tildes, descargar el CSV, la gráfica semanal, puntos
  y subir de nivel, y la validación del navegador en el campo de puntos.
- **Accesibilidad y móvil (16):** sin desplazamiento horizontal en un móvil de 390 px, reservar en el móvil, reservar
  solo con el teclado, campos con etiqueta, idioma de la página, reservar **sin JavaScript** y capturas de las
  pantallas principales.

Además, cada prueba **vigila la consola del navegador**: un error de JavaScript o algo bloqueado por la política de
seguridad (CSP) la hace fallar, aunque el recorrido haya ido bien.

**Archivos creados o cambiados:** `tests/interfaz/` (`conftest.py` y 3 archivos), `docs/evidencias/p5_*` y
`docs/capturas/p5_portada.png` y `p5_movil_confirmacion.png`.

**Verificación:**
- **41 superadas y 1 fallo conocido** (`docs/evidencias/p5_pytest_interfaz.log` y `p5_informe_interfaz.html`). En
  total, 553 superadas y 2 fallos conocidos (unos 100 s; la interfaz tarda unos 80).
- Prueba de mutación de la interfaz: **6 de 6** detectados (`p5_mutaciones_interfaz.log`): quitar la confirmación, el
  autoenvío del calendario o una etiqueta; romper el diseño móvil; un script en línea y un error de JavaScript. Para
  los dos últimos se comprobó a mano que el mensaje es el de la CSP («Executing inline script violates…») y el de
  JavaScript («noExiste is not defined»).
- La IA revisó a ojo las capturas que generan las pruebas.
- `ruff check .`: sin avisos.

**Problemas y correcciones:**
- **Segundo fallo real de la app (FALLO-2, accesibilidad).** El selector de fecha de la portada no tiene etiqueta ni
  `aria-label`, aunque el del panel sí. Un lector de pantalla lo anunciaría sin decir para qué sirve. Se documentó con
  un `xfail` estricto; la app no se modificó.
- **20 pruebas fallaron en la primera ejecución por un único error de la IA:** buscó el campo por la etiqueta
  «Email», y la etiqueta de la clave también contiene la palabra («…con este email»). Se cambió a coincidencia exacta.
- **La vigilancia de la consola era demasiado estricta:** Chromium anota cada respuesta 401 o 422, y la app las usa a
  propósito. Se filtraron esos avisos y se mantuvieron los errores de JavaScript y de la CSP.
- **Otra suposición sin comprobar:** la prueba esperaba que el diálogo de cancelar del panel dijera el nombre, pero
  dice el código.
- **El script de mutación dio dos resultados falsos, uno en cada sentido:**
  - Primero marcó como «no detectados» dos fallos que sí se detectaban. La vigilancia de la consola falla al cerrar
    la prueba, y pytest lo cuenta como *error* y no como *failed*.
  - Al corregirlo, la IA cambió una opción de pytest (`-rE`) y dejó de ver las pruebas fallidas: otros 4 aparecieron
    como «no detectados».
  - Ambos fallos eran del script y no de las pruebas, y se corrigieron.
- **Las capturas mostraban la fecha en formato estadounidense** (12/16/2026). Fijar el idioma de la página no bastó:
  el control de fecha de Chromium sigue el idioma con el que arranca el programa (`--lang=es-ES`). La IA lo comprobó
  con capturas de los dos casos antes de cambiarlo.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 6: subir el proyecto a GitHub
**Fecha:** 14/12/2026 · **Tipo:** control de versiones

**Alumno:**
> git remote add origin https://github.com/JavierLima/DesarrolloIAAct2.git
> git branch -M main
> git push -u origin main

**Asistente:** no hizo preguntas. Vio que la carpeta aún no era un repositorio de git, así que los comandos no podían
funcionar tal cual: `git branch -M main` falla sin ningún commit. Antes de subir nada, revisó qué entraría:
- que no entraran `instance/` (base de datos real y clave secreta), el enunciado `.docx` ni bases de datos;
- que no apareciera el email del alumno ni la reserva real de la actividad 1.

Después inicializó el repositorio, hizo un primer commit con todo lo hecho en los prompts 1 a 5 y ejecutó los tres
comandos del alumno.

**Archivos creados o cambiados:** repositorio de git (`.git/`); este registro, `ESTADO.md` y `docs/00`.

**Verificación:** `git push` correcto: rama `main` creada en GitHub y enlazada con `origin/main`. Se subieron 98
archivos.

**Problemas:** ninguno. Git avisa de que convertirá los finales de línea LF a CRLF en Windows; no afecta al contenido.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 7: estado del proyecto para otra sesión
**Fecha:** 14/12/2026 · **Tipo:** documentación del proceso

**Alumno:**
> prepara un estado.md con el estado del proyecto para que otras sesiones puedan trabajar con el estado actual en otro dia

**Asistente:** no hizo preguntas. Reescribió `ESTADO.md` como guía para reanudar el trabajo sin el contexto de esta
conversación. Recoge:
- cómo reanudar y cómo comprobar que todo sigue en verde;
- qué se hizo en cada prompt y el estado de los objetivos O1–O7;
- los dos fallos de la app, con dónde se corregirían, y la decisión del alumno que sigue pendiente;
- qué falta, con indicaciones concretas para propiedades, concurrencia y estrés;
- cómo está montado el código de pruebas y las **trampas ya encontradas**, para no repetirlas;
- los avisos.

Al revisar lo que necesitaría otra sesión, la IA vio que los **scripts de la prueba de mutación solo existían en la
carpeta temporal de la sesión**: otro día se habrían perdido y no se podrían repetir las evidencias de los prompts 3
a 5. Los pasó al proyecto (`herramientas/mutaciones/`). Además, los reorganizó: los tres scripts repetían el mismo
código, así que quedaron como un motor común y tres listas de fallos. Ya no necesitan argumentos. El motor incluye la
corrección del prompt 5, que cuenta como detección un ERROR al cerrar una prueba.

**Archivos creados o cambiados:** `ESTADO.md` (reescrito), `herramientas/mutaciones/` (`motor.py`, `unitarias.py`,
`integracion.py` e `interfaz.py`), `pyproject.toml` (excepción de línea larga para las listas de mutantes), `README.md`
y este registro, `docs/03` y `docs/00`.

**Verificación:**
- Los tres scripts, ejecutados desde su nueva ubicación, dan los mismos resultados que antes: 12/12, 12/12 y 6/6.
- `ruff check .`: sin avisos.
- Se comprobaron los datos que cita `ESTADO.md`:
  - la función `_fallo_de_identidad` existe en `routes.py`;
  - el campo sin etiqueta está en la línea 15 de `disponibilidad.html`;
  - las pruebas sin navegador tardan unos 19 s (512 superadas y 1 `xfail`).

**Problemas:** ninguno. Los cambios quedan **sin commit ni push**; así se indica en `ESTADO.md`.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 8: commit y push
**Fecha:** 14/12/2026 · **Tipo:** control de versiones

**Alumno:**
> commit y push

**Asistente:** no hizo preguntas. Antes del commit comprobó que no se subían el email del alumno ni la reserva real.
Hizo el commit de los cambios del prompt 7 (`8979f39`) y lo subió. Después corrigió `ESTADO.md`, que decía que esos
cambios estaban sin subir, registró este prompt y subió también esa corrección.

**Archivos creados o cambiados:** `ESTADO.md` y este registro.

**Verificación:** `git status` muestra la rama local igual que `origin/main`.

**Problemas:** ninguno.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 9: pruebas basadas en propiedades
**Fecha:** 14/12/2026 · **Tipo:** generación de pruebas

**Alumno:**
> genera las pruebas basadas en propiedades y actualiza el estado

**Asistente:** no hizo preguntas. La pregunta pendiente sobre el FALLO-1 y el FALLO-2 sigue sin respuesta, así que no
tocó la app. Leyó las funciones de la lógica de negocio, midió cuánto tarda crear una base de datos (13 ms, una por
ejemplo) y generó **21 propiedades con Hypothesis** en `tests/propiedades/`:
- **Reglas de reserva (máquina de estados):** genera secuencias aleatorias de reservar, cancelar, apuntarse, salir y
  hacer pasar el tiempo. Tras cada paso comprueba los invariantes RN1, RN4, RN7, RN8 y RN9, y que las franjas
  ocupadas sean exactamente las de las reservas activas. Además, compara cada operación con un **oráculo** escrito a
  partir de los requisitos: una consulta independiente decide si debía rechazarse. La app debe aceptar exactamente lo
  que el oráculo acepta, así que se detecta tanto lo que se cuela como lo que se rechaza sin motivo.
- **Oráculo de una reserva aislada:** en un club vacío, se acepta si y solo si cumple RN2, RN3 y RN7.
- **Validación y utilidades (10):**
  - cualquier formulario se acepta o se rechaza con un mensaje, nunca con una excepción, y lo aceptado cumple RN6;
  - la búsqueda equivale a «contiene» con cualquier texto, sin que `%`, `_` o `\` actúen como comodines (RF9);
  - ninguna celda del CSV empieza por una fórmula (RF10);
  - los niveles son monótonos y coherentes;
  - la clave se acepta en minúsculas y con o sin guion;
  - el email oculto conserva el dominio;
  - la fecha máxima está siempre a 14 días.
- **HTTP (9):** ningún dato en los formularios ni en la dirección provoca un error 500, en todas las rutas.

Dos perfiles: `defecto` (100 ejemplos y semilla fija, reproducible) y `exploracion` (2000 ejemplos y semilla
aleatoria). Con `event()`, la IA comprobó que las secuencias provocan de verdad cada tipo de rechazo: todos aparecen
en al menos el 8 % de ellas.

**Archivos creados o cambiados:** `tests/propiedades/` (`conftest.py` y 3 archivos),
`herramientas/mutaciones/propiedades.py`, `docs/evidencias/p9_*`, la documentación y `ESTADO.md`.

**Verificación:**
- **21 superadas** en unos 11 s (`docs/evidencias/p9_pytest_propiedades.log` y `p9_informe_propiedades.html`, con
  las estadísticas de Hypothesis).
- Perfil de exploración: las 21 se cumplen con 2000 ejemplos cada una, más de 40 000 casos en 4,5 minutos
  (`p9_exploracion_2000_ejemplos.log`).
- Mutación: **13 de 16** detectados (`p9_mutaciones_propiedades.log`). Se reutilizaron los 12 mutantes de la lógica de
  negocio y se añadieron 4 propios. Los 3 no detectados tratan de puntos y de la clave (RN10 en su parte de puntos,
  RN11 y RN12), que las propiedades no cubren; los detectan las unitarias.
- Total: **574 superadas y 2 fallos conocidos**. `ruff check .`: sin avisos.

**Problemas y correcciones:**
- **La mutación demostró que una propiedad no podía fallar.** Con solo 4 emails, el titular y 3 apuntados agotaban
  todos los jugadores, y nadie podía intentar entrar en un partido completo. Por eso el mutante de RN9 no se
  detectaba, aunque había una comprobación para RN9. Se añadió un quinto email.
- **Un «detectado» era suerte.** Al añadir el quinto email, el mutante de RN5 (cancelar a 2 h exactas) dejó de
  detectarse. Las secuencias aleatorias habían caído antes en el minuto exacto del límite por casualidad, y al cambiar
  los datos cambiaron las secuencias. Se añadieron operaciones que llevan el reloj justo al límite antes de cancelar o
  de salir de un partido.
- **Una prueba pasaba sin probar nada.** La IA escribió mal la ruta del CSV (`/admin/exportar` en vez de
  `/admin/exportar.csv`): la petición daba 404 y la propiedad «nunca un 500» se cumplía sin llegar a exportar. Lo vio
  al revisar las rutas.
- **Hypothesis encontró un contraejemplo de una prueba mal escrita:** con el email `0@A.ae` (usuario de una letra) la
  prueba comparaba dos caracteres. Se miraron los requisitos: no dicen nada de enmascarar el email, así que no es un
  fallo de la app (sigue como observación en `docs/04`).
- Antes de la primera ejecución, la IA revisó lo que había escrito y quitó o corrigió cuatro cosas:
  - una aserción enrevesada que no comprobaba nada claro;
  - una prueba que usaba Hypothesis solo de adorno;
  - un parámetro sin usar;
  - una línea que no hacía nada.
- El linter avisó de aserciones dentro de `except`. Se reorganizó el código con una función `intentar()` que deja las
  comprobaciones fuera.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 10: commit y push
**Fecha:** 14/12/2026 · **Tipo:** control de versiones

**Alumno:**
> commit y push

**Asistente:** no hizo preguntas. Para no repetir lo del prompt 8, cuando `ESTADO.md` quedó diciendo «sin subir»
tras el push, actualizó `ESTADO.md` y este registro **antes** del commit. Así todo fue en un solo commit. Antes de
hacerlo comprobó que no se subían el email del alumno, la reserva real ni `instance/`. Después hizo el commit de los
cambios del prompt 9 y lo subió.

**Archivos creados o cambiados:** `ESTADO.md` y este registro.

**Verificación:** `git status` muestra la rama local igual que `origin/main`.

**Problemas:** ninguno.

**Valoración del alumno:** *(pendiente)*

---

## Prompt 11: subir una captura nueva
**Fecha:** 14/12/2026 · **Tipo:** control de versiones

**Alumno:**
> vuelve a hacer commit y push de los cambios meti una imagen nueva en capturas

**Asistente:** no hizo preguntas. Revisó la captura nueva, `06_prompt_respuesta.png`, y, al listar la carpeta, vio
que `04_prompt_respuesta.png` y `05_prompt_respuesta.png` se habían subido en el primer commit (prompt 6) sin que nadie
las revisara. Revisó las tres: solo muestran las respuestas de la IA, sin el email del alumno ni otros datos
personales. Por su contenido, corresponden a los prompts 4, 5 y 9.

Las registró en `docs/capturas/LEEME.md`, donde aclaró que el número de la captura no es el del prompt, y en
`docs/00`. Actualizó `ESTADO.md` y este registro antes del commit, e hizo el commit y el push.

**Archivos creados o cambiados:** `docs/capturas/06_prompt_respuesta.png` (del alumno), `docs/capturas/LEEME.md`,
`docs/00`, este registro y `ESTADO.md`.

**Verificación:** las tres capturas, revisadas a ojo; `git status` muestra la rama local igual que `origin/main`.

**Problemas:** las capturas 04 y 05 llevaban subidas a GitHub desde el prompt 6 sin revisar. No tenían datos
personales, pero desde ahora la IA revisa toda imagen antes de cada commit, no solo las que se le mencionan.

**Capturas de la conversación aportadas por el alumno:** `04_prompt_respuesta.png` (prompt 4),
`05_prompt_respuesta.png` (prompt 5) y `06_prompt_respuesta.png` (prompt 9).

**Valoración del alumno:** *(pendiente)*

---

<!-- PLANTILLA para nuevas entradas (el asistente la rellena tras cada prompt)

## Prompt N: título corto
**Fecha:** DD/MM/AAAA · **Tipo:** análisis | entorno | generación de pruebas | depuración | ejecución | documentación

**Alumno:**
> texto literal del prompt

**Asistente:** resumen de la respuesta, con citas literales de lo importante

**Archivos creados o cambiados:** …

**Verificación:** pruebas ejecutadas, resultado y evidencias

**Problemas y correcciones:** …

**Valoración del alumno:** …
-->
