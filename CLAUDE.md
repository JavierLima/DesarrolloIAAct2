# Instrucciones para el asistente

Proyecto de la *Actividad 2: Generación de entornos de pruebas y casos de test asistidos por IA*. Se prueba la app de
reservas de la actividad 1 (Club Pádel Ribera). El alumno no escribe código: todo el código de pruebas y toda la
configuración los genera el asistente. Por eso el proceso **debe quedar documentado**.

## Al empezar y al terminar una sesión
Lee `ESTADO.md` al empezar para saber en qué punto está el proyecto. Al terminar, o cuando el alumno lo pida,
actualízalo: lo hecho, lo que falta y los avisos.

## Norma obligatoria: documentar cada prompt
Tras responder a **cada** prompt del alumno, añade una entrada a `docs/02_registro_interacciones_ia.md` con la
plantilla que hay al final del archivo:
- el prompt del alumno copiado **literal** (incluidas sus erratas);
- un resumen de tu respuesta, citando literalmente las preguntas que hiciste y las opciones que ofreciste;
- los archivos creados o cambiados, la verificación hecha (ejecución de pruebas, logs, capturas) y los problemas.

Además:
- `docs/01_analisis_y_plan_pruebas.md`: mantén al día la matriz de trazabilidad (requisito → pruebas) y los resultados.
- `docs/03_decisiones.md`: añade cada decisión, indicando si la tomó el alumno (A) o la IA. Las de la IA se marcan
  «☐» (sin validar).
- `docs/04_limitaciones_y_analisis.md`: anota las limitaciones o errores reales que aparezcan, incluidas las pruebas
  mal generadas y los fallos de la app que descubran las pruebas. No inventes nada.
- `docs/00_indice_y_checklist.md`: actualiza el estado de la entrega.
- Guarda las evidencias de ejecución (logs, informes de cobertura, capturas) en `docs/evidencias/`.
- Responde siempre en español.

## Proyecto
- `app/`: la aplicación bajo prueba, copiada sin cambios del commit `91e6f50` del repositorio de la actividad 1.
  Su especificación está en `app/REQUISITOS.md`, que es el **oráculo** de las pruebas: las pruebas comprueban lo que
  dicen los requisitos, no lo que hace el código.
- **No modifiques `app/`** salvo que el alumno lo pida. Si una prueba descubre un fallo de la app, documéntalo y pregunta.
- `tests/`: las pruebas, separadas por tipo. No reutilices las pruebas de la actividad 1: esta batería se hace de cero.
- Nunca subas `instance/` ni datos personales del alumno.
