# Análisis de la aplicación y plan de pruebas

Documento de la tarea 1 del enunciado: *identificar funcionalidades críticas que requieren validación* y *definir el
alcance y objetivos de las pruebas*. Lo redactó el asistente en el prompt 1 a partir de la especificación
(`app/REQUISITOS.md`) y de la lectura del código. Las prioridades y los objetivos están pendientes de que el alumno
los valide (ver `03_decisiones.md`).

## 1. La aplicación bajo prueba

| Dato | Valor |
|---|---|
| Aplicación | Club Pádel Ribera: reservas de pistas de pádel (actividad 1) |
| Origen | Repositorio <https://github.com/JavierLima/DesarrolloIAAct1>, commit `91e6f50`, copiado sin cambios en `app/` |
| Tecnología | Python 3.12, Flask 3, SQLite (`sqlite3`, sin ORM), plantillas Jinja2, un archivo JavaScript |
| Tamaño | ~2 300 líneas de Python en 13 módulos, 13 plantillas, 18 rutas |
| Especificación | 18 requisitos funcionales (RF1–RF18) y 13 reglas de negocio (RN1–RN13), en `app/REQUISITOS.md` |

**Puntos de la arquitectura que facilitan las pruebas:**
- `create_app(test_config)` acepta la configuración. Se pueden usar una base de datos temporal, desactivar los datos
  de demo y fijar la **hora actual** (`AHORA`), de modo que las pruebas no dependen del día en que se ejecutan.
- La lógica de negocio (`reservas/servicios/`) no depende de Flask y se puede probar directamente con una conexión
  SQLite.
- `main.py --produccion` sirve la app con `waitress`, un servidor real multihilo. Sirve para las pruebas de interfaz,
  concurrencia y estrés.

## 2. Funcionalidades críticas y prioridad

La prioridad se asigna por **riesgo**: impacto si falla × probabilidad de que falle, según lo complejo que es el
código. **P1** = crítica, **P2** = alta y **P3** = media.

| # | Funcionalidad | Requisitos | Por qué es crítica | Prioridad |
|---|---|---|---|---|
| F1 | **Crear una reserva**: validación de datos, horario, duración de 60 o 90 min, sin solapes, nada en el pasado, máximo 14 días de antelación, 2 reservas por email y día, sin terminar después del cierre, una persona no está en dos pistas a la vez | RF3, RF4, RN1–RN8 | Es el núcleo de la app. Concentra casi todas las reglas de negocio y sus valores límite | **P1** |
| F2 | **Sin dobles reservas con peticiones simultáneas** (tabla `ocupaciones` y transacciones `BEGIN IMMEDIATE`) | RN1, RN8 | Un fallo solo aparece con concurrencia real y las pruebas normales no lo ven | **P1** |
| F3 | **Cancelar una reserva**: identidad (email y clave), plazo de 2 h, libera las franjas | RF6, RN5, RN12 | Toca datos de otras personas. En la actividad 1 hubo un fallo grave aquí (S1) | **P1** |
| F4 | **Seguridad**: clave de jugador (solo se guarda su hash), límites de intentos, CSRF, login y caducidad de la sesión de administración, cabeceras, escape de HTML | RF17, RN12, RN13 | El impacto de un fallo es alto: suplantación, XSS o acceso al panel | **P1** |
| F5 | **Partidos abiertos**: unirse y salir, 4 plazas, sin duplicados, sin solaparse con otras reservas del jugador | RF13, RN9 | Lógica con varios jugadores y estados; fácil equivocarse en los límites | **P2** |
| F6 | **Puntos y niveles**: cálculo por partidos jugados, umbrales de nivel, ajustes manuales con límites, subir de nivel | RF14, RF16, RN10, RN11 | Cálculos con valores límite (umbral exacto, ajustes negativos) | **P2** |
| F7 | **Disponibilidad**: cuadrícula de medias horas, navegación por días, franjas pasadas y no disponibles | RF1, RF2 | Es la primera pantalla. Un fallo confunde a todos los usuarios | **P2** |
| F8 | **Mis reservas** y filtro de partidos por nivel | RF5, RF15 | Consulta de datos propios, protegida con clave | **P2** |
| F9 | **Panel de administración**: listado, búsqueda sin tildes ni mayúsculas, exportación a CSV (evitando inyección de fórmulas), estadísticas y gráfico semanal | RF7, RF9–RF11 | Uso interno, pero con riesgos concretos (CSV, búsqueda con `%` y `_`) | **P3** |
| F10 | **Infraestructura**: configuración `club.toml` y su validación, migraciones del esquema v1→v4, datos de demo, registro de actividad | RF8, RF12, RF18 | Se ejecuta al arrancar; un fallo impide usar la app o pierde datos | **P3** |
| F11 | **Utilidades de presentación**: fechas en español, ocultar emails, formato de franjas | — | Bajo impacto y lógica sencilla | **P3** |

## 3. Alcance

**Dentro del alcance:** todas las funcionalidades F1–F11, con las pruebas de la tabla siguiente.

| Tipo de prueba | Qué cubre | Herramienta | Carpeta |
|---|---|---|---|
| Unitarias | Funciones puras y servicios con una base de datos temporal: validaciones, cálculos, reglas de negocio | `pytest` | `tests/unitarias/` |
| Integración | Rutas HTTP completas con el cliente de pruebas de Flask: formularios, redirecciones, sesión, CSRF, base de datos | `pytest` + cliente de Flask | `tests/integracion/` |
| Interfaz (E2E) | Recorridos de usuario en un navegador real contra la app servida con `waitress` | Playwright | `tests/interfaz/` |
| Basadas en propiedades | Invariantes con miles de entradas generadas: normalización de textos, validaciones, ninguna secuencia de reservas produce solapes | Hypothesis | `tests/propiedades/` |
| Concurrencia | Peticiones simultáneas que compiten por la misma pista o el mismo partido | `pytest` + hilos | `tests/concurrencia/` |
| Estrés | Comportamiento con muchos usuarios simultáneos: tiempos de respuesta, errores, punto de saturación | Locust *(propuesta, se confirma en su iteración)* | `tests/estres/` |
| Cobertura | Qué líneas y ramas del código ejecutan las pruebas | `pytest-cov` | informe en `docs/evidencias/` |

**Fuera del alcance:**
- El aspecto visual exacto (píxeles, colores) y otros navegadores distintos de Chromium.
- La accesibilidad y la usabilidad.
- El rendimiento en un servidor de producción real: el estrés se mide en local y sirve para comparar, no como cifra
  absoluta.
- Cambiar la app. Si una prueba descubre un fallo, se documenta y el alumno decide si se corrige.

## 4. Objetivos

| # | Objetivo | Cómo se mide |
|---|---|---|
| O1 | Cada regla de negocio (RN1–RN13) tiene al menos una prueba de que se cumple y otra de que se rechaza lo que la incumple, incluidos los valores límite | Matriz de trazabilidad (apartado 6) |
| O2 | Cada ruta de la app tiene al menos una prueba de integración | Matriz de trazabilidad |
| O3 | Cobertura de **líneas ≥ 90 %** y de ramas ≥ 80 % en `app/reservas/` | Informe de `pytest-cov` |
| O4 | Los recorridos principales funcionan en un navegador: reservar, consultar, cancelar, unirse a un partido, panel de administración | Pruebas de Playwright |
| O5 | Nunca hay dos reservas solapadas, ni siquiera con peticiones simultáneas | Pruebas de concurrencia y de propiedades |
| O6 | Conocer el comportamiento con carga: tiempo de respuesta (mediana y percentil 95), errores y a partir de cuántos usuarios se degrada | Informe de la prueba de estrés |
| O7 | Todas las pruebas son reproducibles: no dependen de la fecha, del orden ni de la base de datos real | Hora fija (`AHORA`), base de datos temporal por prueba |

## 5. Estrategia

- **Oráculo:** las pruebas se escriben a partir de los requisitos (`app/REQUISITOS.md`), no del código. La misma IA
  que escribió la app escribe ahora las pruebas, y si las basara en el código confirmaría sus propios errores.
- **Técnicas de diseño:** particiones de equivalencia y **valores límite** (por ejemplo, reservar justo a 14 días y a
  15; cancelar a 2 h y 1 min, y a 1 h y 59 min), tablas de decisión para las reglas combinadas, y casos negativos.
- **Aislamiento:** base de datos temporal en cada prueba, datos de demo desactivados y hora fija.
- **Datos:** fábricas sencillas para crear reservas y jugadores. Las pruebas de interfaz crean sus datos con el propio
  navegador, sobre una base de datos vacía (D33); los datos de demo se reservan para las de estrés.

## 6. Matriz de trazabilidad

Se rellena a medida que se generan las pruebas.

Archivos de `tests/unitarias/`: **val** = `test_validacion`, **crear** = `test_crear_reserva`, **cancelar** =
`test_cancelar_reserva`, **part** = `test_partidos`, **jug** = `test_jugadores`, **inf** = `test_informes_y_busqueda`,
**conf** = `test_configuracion`, **lim** = `test_limitador`, **util** = `test_utilidades`.
Archivos de `tests/integracion/`: **reservar** = `test_reservar_web`, **jugador** = `test_jugador_web`, **admin** =
`test_admin_web`, **seguridad** = `test_seguridad_web`, **infra** = `test_infraestructura`.
Archivos de `tests/interfaz/`: **jug-ui** = `test_recorridos_jugador`, **adm-ui** = `test_recorridos_admin`, **acc** =
`test_accesibilidad_y_movil` (móvil, teclado, sin JavaScript, etiquetas).
Archivos de `tests/propiedades/`: **reglas** = `test_reglas_de_reserva` (máquina de estados con oráculo), **val** =
`test_validacion_y_utilidades`, **http** = `test_http_sin_errores` (ningún dato provoca un error 500).
Archivos de `tests/concurrencia/`: **simul** = `test_peticiones_simultaneas` (peticiones HTTP reales a la vez contra waitress), **lim-c** = `test_limites_simultaneos`, **panel** = `test_panel_simultaneo` (prompt 17).
Estrés (`tests/estres/`, Locust): no se asigna a un requisito concreto sino al objetivo O6; **test_carga** comprueba además, tras la carga, los invariantes de RN1, RN4, RN8 y RN9.

| Requisito | Unitarias | Integración | Interfaz | Propiedades | Concurrencia |
|---|---|---|---|---|---|
| RF1 Cuadrícula de medias horas | crear, util, conf | reservar | jug-ui | | |
| RF2 Navegación entre días | — | reservar | jug-ui | | |
| RF3 Reservar 60 o 90 min | val, crear | reservar | jug-ui, acc | | |
| RF4 Código único | crear, util | reservar | jug-ui | | |
| RF5 Mis reservas | inf | jugador | jug-ui | | |
| RF6 Cancelar | cancelar | jugador | jug-ui | | simul |
| RF7 Panel y estadísticas | inf | admin | adm-ui | | panel (cancelar mientras se apuntan) |
| RF8 Persistencia SQLite | todas (base de datos real) | infra | | | |
| RF9 Buscador sin tildes | inf, jug | admin | adm-ui | val | |
| RF10 CSV | inf | admin | adm-ui | val | |
| RF11 Ocupación semanal | inf | admin | adm-ui | | |
| RF12 Datos de demo | — | infra | | | |
| RF13 Partidos abiertos | part, val | reservar, jugador | jug-ui | reglas | simul |
| RF14 Puntos y niveles | jug, conf | jugador, admin | jug-ui, adm-ui | val | |
| RF15 Filtro por nivel | part | jugador | jug-ui | | |
| RF16 Página de jugadores | jug | admin | adm-ui | | |
| RF17 Clave de jugador | crear, jug | reservar, jugador, admin | jug-ui, adm-ui, acc | val, reglas | simul |
| RF18 Registro de actividad | — | seguridad, infra | | | |
| RN1 Sin solapes en una pista | crear | reservar, infra | jug-ui | reglas | simul |
| RN2 Nada en el pasado | crear, util | reservar | jug-ui | reglas | |
| RN3 14 días | crear, util, conf | reservar | | reglas | |
| RN4 2 reservas por día | crear, conf | reservar, infra | | reglas | simul |
| RN5 Cancelar hasta 2 h antes | cancelar, conf | jugador, admin | | reglas | |
| RN6 Datos válidos | val, part | reservar | jug-ui | val, http | |
| RN7 Nada tras el cierre | crear | reservar, infra | jug-ui | reglas | |
| RN8 Una pista a la vez | crear, part | reservar, jugador, infra | jug-ui | reglas | simul |
| RN9 4 jugadores por partido | part, conf | jugador, infra | | reglas | simul |
| RN10 Puntos de partidos terminados; salir hasta 2 h antes | jug, part | jugador | jug-ui | reglas (salir) | simul (salir) |
| RN11 Ajustes de 1 a 1000 | jug, conf | admin | adm-ui | | panel (restas y altas simultáneas) |
| RN12 Identidad con clave | crear, cancelar, part, jug | reservar, jugador, infra | jug-ui | | simul |
| RN13 Límites de intentos | lim (mecanismo; desde el prompt 17 también `apartar`, `devolver` e `intento`) | seguridad, admin, jugador (FALLO-1) | | | lim-c (FALLO-3, también claves y admin) |

## 7. Plan de iteraciones (prompts previstos)

Cada iteración corresponde a una o varias tareas del enunciado.

| Iteración | Contenido | Tarea del enunciado |
|---|---|---|
| 1 | Análisis de la app, alcance, objetivos y estructura del proyecto *(este documento)* ✔ | Análisis de la aplicación |
| 2 | Entorno: dependencias, script de instalación, configuración de pytest, cobertura y Playwright ✔ | Interacción inicial |
| 3 | Pruebas unitarias ✔ | Generación de casos |
| 4 | Pruebas de integración ✔ | Generación de casos |
| 5 | Pruebas de interfaz con Playwright ✔ | Generación de casos |
| 6 | Propiedades ✔, concurrencia ✔ y estrés ✔ | Generación de casos |
| 7 | Ejecución completa, cobertura, fallos encontrados y correcciones o mejoras *(correcciones de FALLO-1, 2 y 3 hechas en el prompt 13)* | Ejecución y verificación |
| 8 | Informe final, README y entrega | Documentación |

## 8. Resultados

| Momento | Pruebas | Cobertura total (líneas + ramas) |
|---|---|---|
| Entorno listo, sin pruebas de la app (prompt 2) | 20 comprobaciones del entorno | 35 % (punto de partida: solo arrancar la app) |
| Pruebas unitarias (prompt 3) | 328 unitarias, todas superadas; 12 de 12 mutantes detectados | 64 % total; lógica de negocio (`servicios/`) entre el 99 y el 100 % |
| Pruebas de integración (prompt 4) | 164 de integración superadas + 1 fallo conocido (FALLO-1); 12 de 12 mutantes de la capa web detectados | **99 %** (líneas 99,9 %, ramas 97,8 %): objetivo O3 cumplido; O2 cumplido (18 de 18 rutas) |
| Pruebas de interfaz (prompt 5) | 41 de interfaz superadas + 1 fallo conocido (FALLO-2, accesibilidad); 6 de 6 mutantes de interfaz detectados | No se mide: el servidor corre en otro hilo con waitress (L17). **O4 cumplido**: los 5 recorridos del objetivo pasan en Chromium |
| Pruebas basadas en propiedades (prompt 9) | 21 propiedades superadas (100 ejemplos fijos cada una; también con 2000 aleatorios); 13 de 16 mutantes detectados (los 3 restantes, de puntos y clave, fuera de su alcance) | Ningún fallo nuevo de la app. O5 cumplido en su parte secuencial; falta la concurrente |
| Pruebas de concurrencia (prompt 12) | 39 superadas + 1 fallo conocido (FALLO-3: el límite por IP se salta con peticiones simultáneas); 4 de 5 mutantes de concurrencia detectados (el de WAL no se nota con esta carga) | No se mide (servidor en otro hilo, L17). **O5 cumplido**: ni con 20 peticiones a la vez hay solapes ni se superan RN4, RN8 o RN9 |
| Corrección de FALLO-1, 2 y 3 (prompt 13) | 620 superadas, 0 fallos conocidos. 4 pruebas nuevas (salir de un partido, claves y contraseñas simultáneas, reservas simultáneas justo en el límite). Las pruebas de los fallos fallan con la app original y pasan con la corregida; mutación de integración 12 de 12 | — |
| Pruebas de estrés con Locust (prompt 13) | 1 prueba de carga (30 usuarios, 30 s: 0 errores, mediana de 9 ms, P95 de 21 ms) + carga escalonada de 10 a 400 usuarios | **O6 cumplido**: bien hasta unos 90–100 usuarios; a partir de ahí, los que pasan de las 100 conexiones de waitress esperan más de 10 s (1,6 % de errores con 110 usuarios, 31 % con 400). Con 1000 conexiones, bien hasta 300 usuarios (145 pet./s) y degradada con 400 (P95 de 1,4 s). Nunca hubo errores 500 ni 503 ni se rompió una regla |
| Límite de conexiones subido a 1000 en `app/main.py` (prompt 15) | 621 superadas; carga escalonada repetida con la configuración de producción | Sin errores hasta 400 usuarios (162 pet./s, P95 de 830 ms); degradada con 500 (P95 de 2,1 s) por CPU, sin errores ni reglas rotas |
| Pruebas pendientes (prompt 17) | **644 superadas**: +11 unitarias del limitador nuevo (`apartar`, `devolver`, `intento`), +3 del arranque (`app/main.py`), +9 de concurrencia en el panel (RN11 y cancelar mientras se apuntan). Mutación repetida con la app corregida: unitarias 15/15, integración 13/13, interfaz 6/6, propiedades 13/16 (tras dirigir la propiedad del CSV, L36), concurrencia 4/5; exploración de Hypothesis con 2000 ejemplos sin fallos | Ningún fallo nuevo de la app |
| **Cierre de la ejecución (prompt 20)** | **644 superadas** (20 de entorno, 339 unitarias, 169 de integración, 42 de interfaz, 21 de propiedades, 52 de concurrencia y 1 de estrés); 51 de 55 mutantes detectados | **99 %** (líneas 99,4 %, ramas 96 %). Las 6 líneas nuevas sin cubrir son código muerto que dejó la corrección de FALLO-3. **O1–O7 cumplidos** (análisis en `docs/04`, apartado 3) |
| Código muerto borrado de `seguridad.py` (prompt 21) | 644 superadas; mutación de unitarias 15/15 e integración 13/13 | **99 %** (líneas 99,9 %, ramas 97,8 %), `seguridad.py` al 100 % |
