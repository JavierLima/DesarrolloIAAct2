# Limitaciones, análisis de resultados y conclusiones

## 1. Limitaciones encontradas al trabajar con la IA

Observaciones reales del proceso, anotadas por el asistente en cada prompt.

| # | Prompt | Limitación observada | Cómo se gestionó |
|---|---|---|---|
| L1 | 1 | **Sesgo de autoevaluación:** la IA que escribió la app es la misma que va a escribir sus pruebas, y además ya conoce el código. Puede escribir pruebas que confirmen lo que hace el código en vez de lo que debería hacer. | Se fija como oráculo la especificación (`app/REQUISITOS.md`) y no el código (D8). Habrá que comprobar en los resultados si las pruebas encuentran algún fallo de verdad. |
| L2 | 1 | La IA dio cifras del análisis sin contarlas («15 módulos», «22 rutas»). | Al comprobarlas eran 13 y 18, y se corrigieron. **Lección:** pedir que se verifiquen los datos, no que se estimen. |
| L3 | 2 | Incompatibilidad entre versiones de las herramientas: pytest 9.2 avisa de que pytest-playwright usa una forma de fixture que pytest 10 eliminará. | La IA la detectó en la primera instalación, limitó pytest a `<10` y silenció solo ese aviso. **Lección:** las versiones sin límite superior pueden romper el entorno más adelante. |
| L4 | 2 | La IA añadió un filtro de avisos para un aviso que no había visto. | Lo quitó antes de ejecutar nada: un filtro así puede ocultar problemas reales. |
| L5 | 2 | Sin ninguna prueba de la app, la cobertura ya es del 35 %, porque arrancar la app ejecuta la configuración y las migraciones. | Se anota como **cobertura de partida**. La cifra final se comparará con ella: la cobertura mide líneas ejecutadas, no comprobadas. |
| L6 | 2 | `instalar.sh` no se pudo ejecutar, porque el equipo es Windows. | Solo se comprobó su sintaxis. Queda como limitación de la verificación. |
| L7 | 3 | **La IA generó una prueba incorrecta:** supuso que una clave incorrecta lanza `ReservaError`, pero la app lanza `IdentidadError`. | La prueba falló y la IA analizó si el error era de la app o de la prueba: era de la prueba. **Lección:** un fallo puede estar en la prueba, no en la app; hay que mirar cada uno antes de corregir. |
| L8 | 3 | **La verificación de la propia IA dio un resultado falso:** la primera prueba de mutación dijo «12 de 12 detectados» cuando no se había ejecutado ninguna prueba (una ruta mal pasada a pytest). | La IA desconfió porque no aparecía qué prueba detectaba cada fallo. Lo comprobó, lo corrigió y repitió la prueba. **Lección:** también hay que verificar la herramienta que verifica; un 100 % sin detalle es sospechoso. |
| L9 | 3 | Una prueba pasaba por el motivo equivocado: esperaba un error y lo obtenía, pero no el de la regla que quería probar. | Lo reveló la cobertura (la línea de esa validación nunca se ejecutaba). **Lección:** `pytest.raises` sin comprobar el mensaje puede dar por buena la prueba de una regla que no se ha ejecutado. |
| L10 | 3 | Para distinguir qué regla falla, las pruebas comprueban palabras del mensaje de error. Si se cambia la redacción de un mensaje, fallarán aunque la app funcione. | Se acepta (D23): sin eso, una prueba de la regla RN4 podría pasar porque salta la regla RN8. |
| L12 | 4 | La IA generó 5 pruebas suponiendo cómo se ve una página (la fecha en minúscula) sin haberla mirado. | Fallaron y se corrigieron mirando la plantilla. **Lección:** las pruebas que dependen del HTML exacto son frágiles; mejor comprobar valores estables (el selector de fecha). |
| L13 | 4 | Otra prueba suponía un requisito que no existe (el aviso de contraseña por defecto en la portada). | Se vio que el comportamiento de la app era mejor que el supuesto y se cambió la prueba. **Lección:** no todo fallo de una prueba es un fallo de la app. |
| L14 | 4 | La IA generó 3 pruebas de relleno que no comprobaban ningún requisito. | Ella misma las detectó al revisar y las quitó (D30). **Lección:** el número de pruebas no mide su calidad. |
| L16 | 5 | Un único error de la IA al elegir un localizador (la etiqueta «Email» también estaba dentro de la de la clave) hizo fallar 20 pruebas a la vez. | Se corrigió con coincidencia exacta. **Lección:** cuando falla casi todo a la vez, hay que buscar una causa común antes de tocar pruebas una a una. |
| L17 | 5 | Las pruebas de interfaz no miden cobertura: la app corre en un hilo de waitress y la cobertura de pytest-cov no lo sigue de forma fiable. | La cobertura ya está en el 99 % con unitarias e integración; la interfaz se valida con la prueba de mutación (6 de 6). |
| L18 | 5 | Solo se prueba en Chromium (D36). Un fallo propio de Firefox o Safari no se detectaría. | Se puede ampliar con `--browser firefox --browser webkit` tras instalar esos navegadores. *(Prompt 17: se decidió no hacerlo, D59.)* |
| L19 | 5 | El script de mutación de la IA se equivocó dos veces en el mismo prompt: primero contó como no detectados fallos que sí se detectaban, y al corregirlo rompió otra cosa. | Se vio porque el resultado no cuadraba con lo que decía pytest («1 failed»). **Lección:** el resultado de una herramienta de verificación también hay que verificarlo. |
| L20 | 5 | Las pruebas de accesibilidad son básicas (etiquetas, idioma, teclado, móvil). No sustituyen una auditoría con lector de pantalla ni comprueban el contraste. | Se podría añadir axe-core; queda fuera del alcance. |
| L21 | 9 | **Dos pruebas se cumplían sin poder fallar.** Con 4 emails, un fallo en RN9 era imposible de provocar. Además, una ruta mal escrita daba 404 y la propiedad «nunca un 500» se cumplía sin llegar a la exportación. | La primera la descubrió la mutación y la segunda, la revisión de las rutas. **Lección:** una propiedad que se cumple no demuestra nada si los datos no pueden romperla; hay que comprobar que se ejercita (eventos, mutación). |
| L22 | 9 | **Un resultado de la mutación era suerte.** El mutante de RN5 se detectaba o no según las secuencias que tocaran, y estas cambiaron al cambiar los datos. | Se añadieron operaciones dirigidas al límite. **Lección:** las pruebas aleatorias no sustituyen a las de valores límite; y con semilla fija, «detectado» puede depender de la semilla. |
| L23 | 9 | Las propiedades no cubren los puntos ni la clave: 3 de 16 mutantes no se detectan con ellas. | Los cubren las unitarias (12 de 12). Las propiedades complementan, no sustituyen. |
| L24 | 9 | El oráculo lo escribió la misma IA que había leído el código, así que puede compartir sus supuestos (por ejemplo, que en RN8 cuenta también estar apuntado a un partido). | Se escribió a partir de `app/REQUISITOS.md` y en SQL independiente del de la app. Aun así, conviene que el alumno lo revise (D39). |
| L25 | 12 | **El entorno no se instaló a la primera en Linux.** `instalar.sh` usa `python3`, que en este equipo es la 3.10; la 3.12 no tiene `venv` ni `pip`; un índice privado de pip configurado en el equipo rechazaba las descargas; y `playwright install --with-deps` necesita `sudo`. | La IA usó Python 3.13 (`PYTHON=python3.13`), PyPI solo para esa orden (`PIP_INDEX_URL`) y Chromium sin dependencias del sistema (ya estaban). Las 574 + 2 `xfail` pasaron igual que en Windows. No se cambió el script: queda como mejora posible. |
| L26 | 12 | Las pruebas de concurrencia muestran que **en estas rondas** no hubo carreras, no que sea imposible: el orden real de los hilos no se controla. Una prueba que pasa podría fallar con otro reparto. | Se repite cada escenario en 3 o 5 rondas y se comprueba con mutación que, si se quita la protección (transacción, `BEGIN IMMEDIATE`, espera), las pruebas lo detectan. FALLO-3 se reprodujo 5 de 5 veces. |
| L27 | 12 | Todas las peticiones salen de 127.0.0.1 y del mismo proceso: no se prueba con varios procesos ni servidores (el límite por IP vive en memoria del proceso, como avisa la propia app). | Fuera del alcance; se anota. Para que las altas no acabaran en 429, el límite se sube en todas las pruebas menos en las de RN13 (D46). |
| L28 | 12 | **La mutación dio un «detectado» por un motivo equivocado.** El mutante «BEGIN diferido» provocaba errores 503, con lo que se guardaban menos reservas y la prueba `xfail` de FALLO-3 pasaba (XPASS estricto = fallo). El motor lo contó como detectado sin que fallara ninguna prueba de reglas. Además, la IA escribió mal otro mutante (`timeout=10` aparece dos veces en `db.py`: «NO APLICABLE»). | La IA lo vio al leer qué prueba había detectado cada mutante. Se excluye de la mutación el archivo con la prueba `xfail` y se corrigió el texto del mutante. Repetida: 4 de 5. Como el motor para en el primer fallo (`-x`), se comprobó aparte que el mutante «sin transacción» también lo detectan, cada una por su cuenta, las pruebas de RN4, RN8, RN9 y de cancelar. **Lección (otra vez L19):** el resultado de la verificación también hay que verificarlo. |
| L29 | 12 | El mutante «sin modo WAL» no se detecta: con esta carga, la espera de 10 s de SQLite absorbe los bloqueos. No es un fallo de las pruebas (las reglas se siguen cumpliendo sin WAL), pero significa que no hay ninguna prueba que justifique esa configuración. | *(Prompt 13)* Medido con carga: sin WAL, con 200 y 300 usuarios, ninguna diferencia apreciable (`docs/evidencias/p13_estres/sin_wal.md`). Con esta mezcla de peticiones (sobre todo lecturas), WAL no aporta nada medible. |
| L30 | 13 | **Al corregir FALLO-1 fallaron 4 pruebas que no comprobaban un requisito**, sino la clase de la excepción (`ReservaError`, `PartidoError`). Las escribió la IA a partir del código (sesgo L1): el requisito solo dice que se rechaza y con qué mensaje. | Se cambiaron a `ErrorNegocio` y al mensaje exacto (D51). **Lección:** una prueba acoplada a cómo está hecho el código falla con una corrección correcta; hay que distinguir ese fallo de una regresión antes de «arreglar» la prueba. |
| L31 | 13 | **La primera ejecución del estrés daba «bien» hasta con 800 usuarios, y era falso.** Locust no cuenta las peticiones que nunca terminan: los usuarios que waitress no atendía (más de 100 conexiones) no aparecían en las estadísticas, y el P95 salía bajo. Lo delataron dos datos que no cuadraban: las peticiones por segundo no crecían a partir de 100 usuarios (unas 53) y el máximo era de 25–30 s. | La IA no dio por buenos los números: buscó la causa (`connection_limit=100`), añadió un tiempo máximo de 10 s por petición y lo confirmó repitiendo con 1000 conexiones. **Lección:** «sin errores» no basta; hay que comprobar que las cifras son coherentes entre sí (más usuarios deberían dar más peticiones). |
| L32 | 13 | Locust y la app se ejecutan en la misma máquina (16 núcleos) y la app en un solo proceso: las cifras sirven para comparar, no como capacidad real del servidor. Cada escalón es una sola ejecución de 30 s, así que diferencias pequeñas (p. ej. con y sin WAL) están dentro del ruido. Al cerrar el servidor con conexiones abiertas, waitress escribe trazas «Bad file descriptor» en el log: son ruido del cierre, no errores de la app. | Fuera del alcance (ya anotado en `docs/01`, apartado 3). Para cifras absolutas haría falta un servidor y una máquina de carga separados. |
| L33 | 13 | En el límite de contraseñas de admin, la carrera de FALLO-3 **no se pudo reproducir** (como mucho 5 de 15 intentos simultáneos), aunque el código tenía el mismo patrón. La petición no toca la base de datos y es tan rápida que no da tiempo a la carrera. | Se corrigió igual (D49) y su prueba se mantiene, pero no hay evidencia de que la corrección hiciera falta ahí: la prueba también pasaba con la app original. |
| L34 | 17 | La prueba unitaria con 50 hilos que apartan a la vez (`test_apartar_desde_muchos_hilos_a_la_vez_no_supera_el_maximo`) difícilmente detectaría un `apartar` sin cerrojo: con el GIL de Python, la carrera dentro de unas pocas líneas es muy rara. | Se deja como vigilancia del mecanismo. La prueba que demostró FALLO-3 es la de peticiones HTTP simultáneas; los 3 mutantes del limitador (unitarias, 15 de 15) los detectan otras pruebas deterministas. |
| L35 | 17 | Con el mutante «sin transacción», la prueba de restas de puntos simultáneas (RN11) solo falló en 1 de sus 3 rondas: detectar una carrera depende de cómo se repartan los hilos. | Por eso cada escenario se repite en varias rondas (D47). Las otras dos pruebas del panel fallaron en las 3 rondas. |
| L36 | 17 | **Otra detección que era suerte (como L22).** Al repetir la mutación de propiedades en Linux, el mutante «RF10 fórmulas en el CSV» (quitar «-» de los caracteres peligrosos) dejó de detectarse: 12 de 16 en vez de 13. Con la semilla fija, Python 3.12 en Windows generaba algún texto que empezaba por «-», y Python 3.13 en Linux no. | La propiedad genera ahora a propósito celdas que empiezan por cada carácter peligroso y tiene un ejemplo fijo (`@example`) para cada uno. Repetida: 13 de 16. **Lección:** «semilla fija» no significa «mismos datos» en otro Python o con otra versión de Hypothesis; lo que tiene que probarse siempre debe ir en ejemplos fijos. |
| L37 | 18 | **La IA hizo un commit con una imagen sin revisar.** El alumno había preparado `09_prompt_respuesta.png` para el commit, y la IA comprobó el estado y hizo el commit en la misma orden, sin leer antes la salida. La norma (desde el prompt 11) es revisar toda imagen nueva antes de cada commit. | La vio en la salida, la revisó (sin datos personales) y rehízo el commit antes del push. **Lección:** separar la comprobación del commit, y leer el resultado antes de seguir. |
| L38 | 20 | **La IA intentó borrar código de `app/` sin permiso.** Al ver el código muerto de `seguridad.py`, quiso quitarlo para recuperar cobertura. El sistema de permisos lo bloqueó: CLAUDE.md prohíbe tocar `app/` sin que lo pida el alumno. | Se dejó el código y se documentó (apartado 3.2); en el prompt 21 el alumno pidió borrarlo y se borró. **Lección:** la tentación de «arreglar» la métrica no debe pasar por encima de las reglas del proyecto; una cifra de cobertura algo más baja y explicada vale más. |
| L39 | 23 | **Al redactar el informe, la IA escribió dos datos sin comprobarlos** (como L2): «7 decisiones del alumno» (eran 6) y «todos los requisitos tienen pruebas de al menos dos tipos» (RF12 y RF18 solo tienen de integración). | Los vio al revisar el informe contra `docs/03` y la matriz, y los corrigió antes de terminar. **Lección:** un informe que resume otros documentos también hay que contrastarlo con ellos. |
| L15 | 4 | El fallo encontrado (FALLO-1) no lo detectaba ninguna regla escrita: sale de comparar dos comportamientos que la propia app pretendía igualar. | Se encontró por una duda anotada en el prompt anterior, no por la matriz de requisitos. **Lección:** anotar las dudas y volver a ellas es tan útil como seguir la especificación. |
| L11 | 3 | Las 328 unitarias **no encontraron ningún fallo de la app**. Puede ser porque la lógica es correcta, o por el sesgo L1: la IA escribió las pruebas conociendo el código. | La prueba de mutación muestra que las pruebas sí detectan fallos introducidos (12 de 12), pero no puede descartar un error que la IA cometió igual al escribir la app y al escribir las pruebas. |

## 2. Fallos de la aplicación descubiertos por las pruebas

| # | Prompt | Fallo | Gravedad | Prueba | Estado |
|---|---|---|---|---|---|
| FALLO-1 | 4 | **El límite de intentos delata si una reserva existe.** Al cancelar, una clave incorrecta y un código inexistente dan el mismo mensaje (422), pero solo lo primero cuenta para el límite. Tras 10 intentos, la respuesta es 429 solo si el código y el email son reales. Quien lo explote sabe que la reserva existe, aunque sin la clave no puede cancelarla. El mismo patrón estaba en «salir de un partido»: se comprobó con una prueba en el prompt 13 (el 429 delataba quién está apuntado). | Baja | `test_el_limite_de_intentos_no_revela_si_la_reserva_existe` y `test_el_limite_de_intentos_al_salir_no_revela_quien_esta_apuntado` | **Corregido en el prompt 13** (D50: `servicios/reservas.py` y `servicios/partidos.py`). Las dos pruebas fallan con la app original y pasan con la corregida |
| FALLO-2 | 5 | **El selector de fecha de la portada no tiene etiqueta accesible.** Le falta la etiqueta `<label>` o `aria-label`; el del panel de administración sí la tiene (`aria-label="Fecha"`). Un lector de pantalla lo anuncia sin decir para qué sirve. | Baja (accesibilidad) | `test_los_campos_tienen_etiqueta[chromium-/]` | **Corregido en el prompt 13** (`aria-label="Fecha"` en `templates/disponibilidad.html`). La prueba falla con la app original y pasa con la corregida |
| FALLO-3 | 12 | **El límite de reservas por IP (RN13) se salta enviándolas a la vez.** La app comprueba el límite al empezar la petición (`exigir_limite("altas")`) y lo cuenta al terminar (`contar("altas")`), sin nada que una las dos cosas. Con un límite de 5, 15 reservas simultáneas de la misma IP se aceptan **las 15** (5 de 5 ejecuciones). Una a una, la sexta sí se rechaza. Lo que se cuela en una ráfaga depende de los hilos del servidor (8 por defecto en waitress); después, el límite vuelve a funcionar. Afecta igual a apuntarse a partidos y al límite de claves incorrectas (comprobado en el prompt 13: con un límite de 5, entraban 10 claves fallidas a la vez). En el de contraseñas de admin no se pudo reproducir (L33). No rompe ninguna regla de reservas (RN1–RN9 se siguen cumpliendo). Se corregiría en `app/reservas/seguridad.py`, comprobando y apuntando el intento con el mismo cerrojo (apuntarlo al empezar y anularlo si la reserva falla). | Baja-media (protección contra abusos) | `tests/concurrencia/test_limites_simultaneos.py::test_rn13_15_reservas_simultaneas_de_la_misma_ip_no_superan_el_limite` y `test_rn13_15_intentos_fallidos_simultaneos_de_la_misma_ip_no_superan_el_limite` | **Corregido en el prompt 13** (D49: `seguridad.py` y `routes.py`). Las pruebas de altas y de claves fallan con la app original y pasan con la corregida (la de contraseñas de admin pasaba también antes, L33) |

**Observaciones que no son fallos según los requisitos:**
- *(Prompt 13, estrés)* **A partir de unos 100 usuarios simultáneos, los que pasan de 100 no son atendidos.**
  waitress acepta 100 conexiones por defecto (`connection_limit`) y `app/main.py` no lo cambia. Con 90 usuarios no hay
  errores (P95 de 42 ms); con 110, el 1,6 % de las peticiones espera más de 10 s; con 400, el 31 %. La mediana de las
  atendidas sigue en unos 10 ms: el servidor no está saturado, solo no acepta más conexiones. Con
  `connection_limit=1000` la app aguanta 300 usuarios (145 peticiones/s, P95 de 330 ms) y se degrada con 400 (P95 de
  1,4 s), ya por CPU (un solo proceso). En ningún caso hubo errores 500 ni 503, y las reglas se cumplieron siempre.
  Los requisitos no fijan rendimiento. **Prompt 15:** a petición del alumno, `app/main.py` sirve ahora con
  `connection_limit=1000` (D55). Repetida la carga: sin errores hasta 400 usuarios (P95 de 830 ms, 162 pet./s) y
  degradada con 500 (P95 de 2,1 s, sin errores). Evidencias: `docs/evidencias/p13_estres/conexiones_100_resumen.md`
  (antes) y `conexiones_1000_resumen.md` (después).
- `ocultar_email` muestra entero un usuario de 1 o 2 letras (`ab@example.com` → `ab•@example.com`). Los requisitos no
  dicen cómo ocultar el email; se anota por privacidad.
- Al cancelar con una clave incorrecta, la app lanza un tipo de error distinto (`IdentidadError`) que con un código
  inexistente (`ReservaError`), aunque el mensaje es el mismo. La respuesta HTTP inmediata es igual (422 y mismo
  mensaje), pero la diferencia se nota en el límite de intentos: es el FALLO-1.

## 3. Análisis de resultados

*(Prompts 20 y 21, iteración 7. Datos de la batería final: `docs/evidencias/p21_pytest_completo.log` y
`p21_cobertura_final.log`.)*

### 3.1 Qué hay y qué encontró cada tipo de prueba

| Tipo | Pruebas | Mutantes detectados | Fallos de la app encontrados |
|---|---|---|---|
| Entorno | 20 | — | — |
| Unitarias | 339 | 15 de 15 | Ninguno (L11) |
| Integración | 169 | 13 de 13 | **FALLO-1** (el límite de intentos delata si una reserva existe) |
| Interfaz (Playwright) | 42 | 6 de 6 | **FALLO-2** (selector de fecha sin etiqueta accesible) |
| Propiedades (Hypothesis) | 21 | 13 de 16 (L23) | Ninguno, ni con 2000 ejemplos |
| Concurrencia | 52 | 4 de 5 (L29) | **FALLO-3** (el límite por IP se salta con peticiones simultáneas) |
| Estrés (Locust) | 1 + carga escalonada | — | Observación: límite de 100 conexiones de waitress |
| **Total** | **644, todas superadas** | **51 de 55** | 3 fallos, corregidos en el prompt 13 |

Los tres fallos aparecieron en las capas **más alejadas del código**: en las peticiones HTTP, en el navegador y con
peticiones simultáneas. Ninguno estaba en la lógica de negocio, que es donde se concentraron más pruebas (unitarias y
propiedades). Hay dos explicaciones posibles, compatibles entre sí. La lógica de reservas está bien hecha: la
prueba de mutación confirma que las pruebas detectarían un error en ella. O bien la IA comparte supuestos con el
código que escribió (L1, L24). Las pruebas de capa externa son menos vulnerables a ese sesgo porque comprueban lo que ve
el usuario, no cómo está hecho.

Cada fallo lo encontró un tipo distinto de prueba, y ninguno lo habría encontrado otro tipo: FALLO-2 no se ve sin un
navegador, y FALLO-3 no se ve sin peticiones reales a la vez. Es el argumento principal para tener varios tipos de
prueba y no muchas de uno solo.

### 3.2 Cobertura

| Momento | Líneas | Ramas | Total |
|---|---|---|---|
| Solo arrancar la app (prompt 2) | — | — | 35 % (L5) |
| Unitarias (prompt 3) | — | — | 64 % |
| Unitarias + integración (prompt 4) | 99,9 % | 97,8 % | 99 % |
| Con la app corregida (prompt 20) | 99,4 % (7 de 1162 sin ejecutar) | 96 % | 99 % |
| **Final, sin el código muerto (prompt 21)** | **99,9 %** (1 de 1154 sin ejecutar) | **97,8 %** (272 de 278) | **99 %** |

Objetivo O3 (líneas ≥ 90 %, ramas ≥ 80 %): **cumplido**. En el prompt 20 la cobertura de líneas bajó un poco porque la
corrección de FALLO-3 dejó en `seguridad.py` dos funciones que ya no llamaba nadie (`contar` y `exigir_limite`, 6
líneas): era **código muerto**, no una falta de pruebas. La IA no lo borró sin permiso (L38); en el prompt 21 el alumno
pidió borrarlo, y la cobertura volvió a las cifras del prompt 4. La línea restante (`__init__.py`, 69) y las ramas
parciales ya estaban sin cubrir entonces.

La cobertura no mide si las pruebas comprueban algo (L5, L21): una línea ejecutada no es una línea probada. Por eso se
complementa con la prueba de mutación.

### 3.3 Prueba de mutación

De 55 fallos introducidos a propósito, las pruebas detectaron 51. Los 4 que no se detectan están explicados:
- 3 de propiedades (puntos y clave): las propiedades no cubren esas funciones, pero sí las unitarias (L23).
- 1 de concurrencia (sin WAL): con esta carga no tiene ningún efecto medible (L29). No es un fallo de las pruebas: no
  hay ninguna prueba que justifique esa configuración.

La mutación fue también la herramienta que **más errores de las propias pruebas encontró**. Descubrió pruebas que no
podían fallar (L21), detecciones que eran suerte (L22, L36) y una detección por el motivo equivocado (L28). Y dos veces
el propio script de mutación de la IA dio un resultado falso (L8, L19).

### 3.4 Pruebas que la IA generó mal

| Error | Ejemplos | Cómo se detectó |
|---|---|---|
| Suponer cómo es la app sin mirarla | L7 (clase de excepción), L12 (texto de una página), L13 (un requisito que no existe), L16 (localizador) | La prueba falló al ejecutarla |
| Comprobar el código en vez del requisito | L30 (4 pruebas atadas a la clase de excepción) | Fallaron al corregir FALLO-1, aunque la app cumplía el requisito |
| Pruebas que no pueden fallar | L9 (pasaba por el motivo equivocado), L14 (pruebas de relleno), L21 | Cobertura, revisión y mutación |
| Resultados que eran suerte | L22, L36 (datos aleatorios), L35 (reparto de hilos) | Al repetir la mutación |
| Medidas engañosas | L8, L19 (el script de mutación), L31 (estrés «bien» con 800 usuarios) | Resultados que no cuadraban con otra fuente |

Ninguno de estos errores llegó al resultado final, pero casi todos pasaron la primera ejecución sin aviso. Lo que los
detectó fue **desconfiar de un resultado demasiado bueno** y contrastarlo con otra fuente: la cobertura, la mutación o
el log de pytest. Una prueba que pasa no demuestra nada si no se ha visto fallar.

### 3.5 Objetivos

| Objetivo | Resultado |
|---|---|
| O1 Cada regla con prueba de que se cumple y de que se rechaza, con valores límite | ✔ Matriz de trazabilidad completa (RN1–RN13) |
| O2 Cada ruta con prueba de integración | ✔ 18 de 18 rutas |
| O3 Líneas ≥ 90 %, ramas ≥ 80 % | ✔ 99,9 % y 97,8 % |
| O4 Recorridos principales en un navegador | ✔ Los 5 recorridos, en Chromium (no en Firefox ni WebKit: L18, D59) |
| O5 Nunca hay reservas solapadas, ni con peticiones simultáneas | ✔ Propiedades (secuencial) y concurrencia (hasta 20 peticiones a la vez); también con 400 usuarios de estrés |
| O6 Comportamiento con carga | ✔ Sin errores hasta 400 usuarios (P95 de 830 ms); degradada con 500 (L32: cifras para comparar) |
| O7 Pruebas reproducibles | ✔ Hora fija, base de datos temporal, semilla fija; la misma batería pasa en Windows y en Linux. Excepción: las de concurrencia y estrés dependen del reparto de hilos (L26) |

## 4. Conclusiones

*(Prompt 23, iteración 8.)*

1. **Varios tipos de prueba encuentran fallos que uno solo no ve.** Las 103 pruebas de la actividad 1 (todas con el
   cliente HTTP de Flask) daban un 93 % de cobertura y pasaban con los tres fallos dentro de la app. La batería nueva
   los encontró, cada uno con un tipo distinto de prueba: integración, navegador y peticiones simultáneas.
2. **La cobertura alta no garantiza pruebas buenas.** Ya había un 99 % antes de las pruebas de interfaz, concurrencia
   y estrés, que fueron las que encontraron dos de los tres fallos. La prueba de mutación midió mejor la calidad (51 de
   55), y además descubrió pruebas de la IA que no podían fallar o que acertaban por suerte.
3. **La IA genera mucho y deprisa, pero no se puede dar por bueno lo que genera.** 19 de las 39 limitaciones
   son errores de la IA (L2, L4, L7–L9, L12–L14, L16, L19, L21, L22, L28, L30, L31, L36–L39): pruebas que suponen cómo es la app sin mirarla, pruebas atadas al código en vez de al requisito,
   pruebas que no pueden fallar, medidas engañosas y, dos veces, saltarse una norma del proyecto (L37, L38). Casi todos
   pasaron la primera ejecución sin avisar. Lo que funcionó fue contrastar cada resultado con otra fuente (cobertura,
   mutación, el log de pytest) y desconfiar de los resultados demasiado buenos.
4. **El sesgo de autoevaluación es real (L1).** La IA que escribió la app escribió también sus pruebas. Fijar los
   requisitos como oráculo lo reduce, pero no lo elimina: 4 pruebas comprobaban la clase interna de una excepción y
   no el requisito (L30). Las pruebas que miran la app desde fuera (navegador, HTTP, carga) fueron las más
   productivas, en parte porque son las menos expuestas a ese sesgo.
5. **La metodología de documentación sirvió de control.** El registro literal de cada prompt, las decisiones
   marcadas como «sin validar» hasta que el alumno las revisa y la norma de no tocar `app/` sin permiso mantuvieron al
   alumno al mando: las tres correcciones de la app y el cambio de configuración (1000 conexiones) se hicieron porque el alumno
   lo pidió, y el sistema de permisos frenó a la IA cuando quiso borrar código por su cuenta.
6. **Lo que queda abierto:** la app solo se ha probado en Chromium, sin auditoría de accesibilidad completa, en una
   sola máquina y un solo proceso (L18, L20, L27, L32). Las pruebas de concurrencia muestran que no hubo carreras en
   las rondas ejecutadas, no que sean imposibles (L26).
