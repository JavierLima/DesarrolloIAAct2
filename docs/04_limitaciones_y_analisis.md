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
| L18 | 5 | Solo se prueba en Chromium (D36). Un fallo propio de Firefox o Safari no se detectaría. | Se puede ampliar con `--browser firefox --browser webkit` tras instalar esos navegadores. |
| L19 | 5 | El script de mutación de la IA se equivocó dos veces en el mismo prompt: primero contó como no detectados fallos que sí se detectaban, y al corregirlo rompió otra cosa. | Se vio porque el resultado no cuadraba con lo que decía pytest («1 failed»). **Lección:** el resultado de una herramienta de verificación también hay que verificarlo. |
| L20 | 5 | Las pruebas de accesibilidad son básicas (etiquetas, idioma, teclado, móvil). No sustituyen una auditoría con lector de pantalla ni comprueban el contraste. | Se podría añadir axe-core; queda fuera del alcance. |
| L21 | 9 | **Dos pruebas se cumplían sin poder fallar.** Con 4 emails, un fallo en RN9 era imposible de provocar. Además, una ruta mal escrita daba 404 y la propiedad «nunca un 500» se cumplía sin llegar a la exportación. | La primera la descubrió la mutación y la segunda, la revisión de las rutas. **Lección:** una propiedad que se cumple no demuestra nada si los datos no pueden romperla; hay que comprobar que se ejercita (eventos, mutación). |
| L22 | 9 | **Un resultado de la mutación era suerte.** El mutante de RN5 se detectaba o no según las secuencias que tocaran, y estas cambiaron al cambiar los datos. | Se añadieron operaciones dirigidas al límite. **Lección:** las pruebas aleatorias no sustituyen a las de valores límite; y con semilla fija, «detectado» puede depender de la semilla. |
| L23 | 9 | Las propiedades no cubren los puntos ni la clave: 3 de 16 mutantes no se detectan con ellas. | Los cubren las unitarias (12 de 12). Las propiedades complementan, no sustituyen. |
| L24 | 9 | El oráculo lo escribió la misma IA que había leído el código, así que puede compartir sus supuestos (por ejemplo, que en RN8 cuenta también estar apuntado a un partido). | Se escribió a partir de `app/REQUISITOS.md` y en SQL independiente del de la app. Aun así, conviene que el alumno lo revise (D39). |
| L15 | 4 | El fallo encontrado (FALLO-1) no lo detectaba ninguna regla escrita: sale de comparar dos comportamientos que la propia app pretendía igualar. | Se encontró por una duda anotada en el prompt anterior, no por la matriz de requisitos. **Lección:** anotar las dudas y volver a ellas es tan útil como seguir la especificación. |
| L11 | 3 | Las 328 unitarias **no encontraron ningún fallo de la app**. Puede ser porque la lógica es correcta, o por el sesgo L1: la IA escribió las pruebas conociendo el código. | La prueba de mutación muestra que las pruebas sí detectan fallos introducidos (12 de 12), pero no puede descartar un error que la IA cometió igual al escribir la app y al escribir las pruebas. |

## 2. Fallos de la aplicación descubiertos por las pruebas

| # | Prompt | Fallo | Gravedad | Prueba | Estado |
|---|---|---|---|---|---|
| FALLO-1 | 4 | **El límite de intentos delata si una reserva existe.** Al cancelar, una clave incorrecta y un código inexistente dan el mismo mensaje (422), pero solo lo primero cuenta para el límite. Tras 10 intentos, la respuesta es 429 solo si el código y el email son reales. Quien lo explote sabe que la reserva existe, aunque sin la clave no puede cancelarla. El mismo patrón está en «salir de un partido» (no comprobado con una prueba). | Baja | `test_el_limite_de_intentos_no_revela_si_la_reserva_existe` (`xfail` estricto) | Documentado; pendiente de que el alumno decida si se corrige la app |
| FALLO-2 | 5 | **El selector de fecha de la portada no tiene etiqueta accesible.** Le falta la etiqueta `<label>` o `aria-label`; el del panel de administración sí la tiene (`aria-label="Fecha"`). Un lector de pantalla lo anuncia sin decir para qué sirve. | Baja (accesibilidad) | `test_los_campos_tienen_etiqueta[chromium-/]` (`xfail` estricto) | Documentado; pendiente de que el alumno decida si se corrige la app |

**Observaciones que no son fallos según los requisitos:**
- `ocultar_email` muestra entero un usuario de 1 o 2 letras (`ab@example.com` → `ab•@example.com`). Los requisitos no
  dicen cómo ocultar el email; se anota por privacidad.
- Al cancelar con una clave incorrecta, la app lanza un tipo de error distinto (`IdentidadError`) que con un código
  inexistente (`ReservaError`), aunque el mensaje es el mismo. La respuesta HTTP inmediata es igual (422 y mismo
  mensaje), pero la diferencia se nota en el límite de intentos: es el FALLO-1.

## 3. Análisis de resultados

*(Se rellena al final.)*

## 4. Conclusiones

*(Se rellena al final.)*
