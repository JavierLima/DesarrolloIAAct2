# Decisiones tomadas

Cada decisión indica **quién la tomó**: el alumno (A) o el asistente (IA). Las que tomó la IA por su cuenta tienen la
casilla «¿Validada?» para que el alumno confirme si está de acuerdo o pida un cambio.

| # | Prompt | Decisión | Quién | Justificación | ¿Validada? |
|---|---|---|---|---|---|
| D1 | 1 | Traer el código de la app a este proyecto; la entrega se hace desde aquí | A | El proyecto queda autocontenido: quien lo corrija puede ejecutar la app y las pruebas sin la actividad 1. | ✔ |
| D2 | 1 | Hacer la batería de pruebas **de cero**, sin reutilizar las 103 de la actividad 1 | A | La actividad evalúa la generación de pruebas. Las antiguas solo sirven para comparar en el informe. | ✔ |
| D3 | 1 | Además de unitarias e integración: interfaz (Playwright), cobertura (pytest-cov), propiedades (Hypothesis), concurrencia y estrés | A | Cubrir todos los tipos de prueba razonables para la app. El estrés lo añadió el alumno por su cuenta. | ✔ |
| D4 | 1 | Misma metodología que en la actividad 1: `CLAUDE.md`, `ESTADO.md`, registro literal de cada prompt, decisiones y limitaciones | A + IA | Funcionó en la actividad 1 y cubre el criterio 4 de la rúbrica (documentación del proceso). | ✔ |
| D5 | 1 | La app va en `app/`, copiada **sin cambios** del commit `91e6f50`, con la especificación como `app/REQUISITOS.md` | IA | Separa lo que se prueba de las pruebas, y el commit deja claro qué versión se prueba. | ☐ |
| D6 | 1 | No modificar `app/`. Si una prueba encuentra un fallo, se documenta y el alumno decide si se corrige | IA | El objetivo es probar la app, no cambiarla. Corregirla sin decirlo ocultaría resultados. | ☐ |
| D7 | 1 | Prioridad de las funcionalidades por **riesgo** (impacto × probabilidad), en tres niveles P1–P3 | IA | Es el criterio habitual para decidir qué probar primero, y responde al criterio 1 de la rúbrica. | ☐ |
| D8 | 1 | Los **requisitos** son el oráculo de las pruebas, no el código | IA | La misma IA escribió la app. Si las pruebas se basaran en el código, confirmarían sus errores. | ☐ |
| D9 | 1 | Objetivos medibles O1–O7, entre ellos cobertura de líneas ≥ 90 % y de ramas ≥ 80 % | IA | Dan un criterio para saber cuándo hay suficientes pruebas. Los umbrales son una propuesta. | ☐ |
| D10 | 1 | Pruebas en carpetas por tipo (`tests/unitarias`, `integracion`, `interfaz`, `propiedades`, `concurrencia`, `estres`) | IA | Permite ejecutar cada tipo por separado y contar cuántas hay de cada uno. | ☐ |
| D11 | 1 | Locust para las pruebas de estrés *(propuesta; se confirma en su iteración)* | IA | Es la herramienta habitual en Python para simular muchos usuarios, y genera un informe HTML que sirve de evidencia. | ☐ |
| D12 | 1 | Hacer el trabajo en prompts separados, uno por tarea del enunciado, en lugar de generarlo todo de golpe | IA | Deja el proceso documentado por fases. En la actividad 1, generar mucho código de golpe hizo difícil revisarlo. | ☐ |
| D13 | 2 | Un solo `requirements.txt`, que incluye el de la app (`-r app/requirements.txt`) | IA | Una sola orden instala todo, sin duplicar las dependencias de la app. | ☐ |
| D14 | 2 | Scripts de instalación para Windows (`instalar.ps1`) y Linux/macOS (`instalar.sh`), que terminan comprobando el entorno | IA | El enunciado pide scripts de instalación. Comprobar al final dice si la instalación ha funcionado, sin tener que adivinarlo. | ☐ |
| D15 | 2 | Pruebas aisladas: base de datos temporal en cada prueba, sin datos de demo, hora fija (martes 15/12/2026, 10:00) y contraseña de administración distinta de la de por defecto | IA | Reproducibilidad (objetivo O7): ni la fecha ni la base de datos real influyen en los resultados. | ☐ |
| D16 | 2 | Interfaz, concurrencia y estrés contra la app servida con **waitress** (el servidor de producción) en un puerto libre | IA | Prueba la app como se publica, con varios hilos reales. El servidor de desarrollo de Flask no es representativo. | ☐ |
| D17 | 2 | Un marcador por tipo de prueba, más `entorno` para las 20 comprobaciones del entorno, que no cuentan como pruebas de la app | IA | Permite ejecutar cada tipo por separado y no inflar el número de pruebas. | ☐ |
| D18 | 2 | Limitar pytest a `<10` y silenciar solo el aviso de pytest-playwright | IA | El aviso viene del plugin, no de nuestro código. Con pytest 10 las pruebas de interfaz dejarían de funcionar. | ☐ |
| D19 | 2 | Evidencias en `docs/evidencias/` (logs, informes HTML, versiones) y capturas de los informes hechas con Playwright | IA | El enunciado pide evidencias de ejecución. `htmlcov/` se regenera y no se versiona. | ☐ |
| D20 | 2 | ruff revisa solo el código de pruebas, no `app/` | IA | La app no se modifica (D6). | ☐ |
| D21 | 3 | Las unitarias llaman a la lógica de negocio con una base de datos SQLite **real y temporal**, sin simularla (sin *mocks*) | IA | Buena parte de las reglas están en SQL (solapes, puntos, búsqueda). Con una base de datos simulada no se probarían. | ☐ |
| D22 | 3 | Fábricas de datos (`formulario`, `jugador`, `reservar`) con valores por defecto válidos; cada prueba cambia solo lo que prueba | IA | Pruebas cortas y legibles. `reservar` usa por defecto un navegador identificado, salvo en las pruebas de la clave. | ☐ |
| D23 | 3 | Para saber qué regla ha fallado (varias lanzan el mismo tipo de error), se comprueba una palabra del mensaje («máximo», «cierre», «a la vez») | IA | Distingue las reglas, a cambio de depender del texto de los mensajes (ver L10). | ☐ |
| D24 | 3 | Comprobar la calidad de las pruebas con una **prueba de mutación manual**: 12 fallos introducidos en una copia de la app | IA | Que las pruebas pasen no demuestra que detecten fallos (lección de la actividad 1). Se hace sin añadir otra herramienta y sin tocar `app/`. | ☐ |
| D25 | 3 | Usar la cobertura para buscar casos que faltan, no como objetivo en sí | IA | Las líneas sin cubrir descubrieron una prueba que pasaba por el motivo equivocado y un caso sin probar. | ☐ |
| D26 | 4 | Integración con el cliente de pruebas de Flask y la **protección CSRF activada**, mediante un `Navegador` que lee el token del formulario | IA | Desactivar el CSRF en las pruebas dejaría sin probar una protección real. El `Navegador` imita a un navegador: sesión propia, token de la página. | ☐ |
| D27 | 4 | Varias sesiones en la misma prueba (`nav`, `otro`, `admin`) para simular dispositivos distintos | IA | La clave de jugador depende de que el navegador ya esté identificado. Sin dos sesiones no se puede probar RN12. | ☐ |
| D28 | 4 | Cambiar la hora de la app (`AHORA`) y el reloj de la seguridad a mitad de prueba para simular el paso del tiempo | IA | Permite probar el plazo de 2 h y la caducidad de 60 min sin esperar. | ☐ |
| D29 | 4 | Un fallo de la app se documenta con una prueba `xfail(strict=True)` y no se corrige la app sin permiso | IA | La batería sigue en verde y el fallo queda visible en cada ejecución. Si se corrige, pytest avisa de que sobra la marca. Aplica D6. | ☐ |
| D30 | 4 | Quitar las pruebas que no comprueban ningún requisito, aunque suban el número de pruebas | IA | Contar pruebas de relleno daría una idea falsa de la cobertura de la batería. | ☐ |
| D31 | 5 | Buscar los elementos por texto, etiqueta o papel accesible (`get_by_role`, `get_by_label`), no por clases CSS | IA | Las pruebas se parecen a lo que hace una persona y no se rompen si cambia el diseño. Además, comprueban de paso la accesibilidad. | ☐ |
| D32 | 5 | Cada prueba de interfaz vigila la consola y falla ante un error de JavaScript o un bloqueo de la CSP (ignora los avisos de respuestas 4xx) | IA | La CSP de la app bloquea en silencio lo que no cumple. Sin esto, un script roto pasaría desapercibido. | ☐ |
| D33 | 5 | Las pruebas de interfaz parten de una base de datos vacía y crean sus datos con el propio navegador (no con los datos de demo, como preveía el plan) | IA | Cada recorrido es independiente y reproducible; con la demo, los resultados dependerían de qué franjas estuvieran ocupadas. Cambia lo previsto en `docs/01`. | ☐ |
| D34 | 5 | Navegador en español y hora de Madrid (`locale`, `timezone_id` y `--lang=es-ES`) | IA | Es como lo usarán los socios del club; sin ello, el selector de fecha se ve en formato estadounidense. | ☐ |
| D35 | 5 | Capturas para revisarlas a ojo, sin comparación píxel a píxel | IA | La comparación exacta falla con cualquier cambio de tipografía o de versión del navegador. | ☐ |
| D36 | 5 | Solo Chromium (no Firefox ni WebKit) | IA | Reduce el tiempo de ejecución a la tercera parte; la app no usa nada propio de un navegador. Queda como limitación (L18). | ☐ |
