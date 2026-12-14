# Documentación del proyecto: índice y checklist

## Documentos

| Archivo | Tarea del enunciado | Estado |
|---|---|---|
| [01_analisis_y_plan_pruebas.md](01_analisis_y_plan_pruebas.md) | Análisis de la aplicación: funcionalidades críticas, alcance y objetivos | ✔ Redactado (prompt 1); prioridades y objetivos pendientes de validar |
| [02_registro_interacciones_ia.md](02_registro_interacciones_ia.md) | Interacciones con la IA | ✔ Al día; se actualiza en cada prompt |
| [03_decisiones.md](03_decisiones.md) | Decisiones tomadas | ⏳ 43 decisiones, 39 de la IA sin validar |
| [04_limitaciones_y_analisis.md](04_limitaciones_y_analisis.md) | Limitaciones, fallos encontrados, análisis y conclusiones | ⏳ Se va rellenando |
| [05_informe_tecnico.md](05_informe_tecnico.md) | Informe final (se exportará a PDF) | ⏳ Plantilla |
| [evidencias/](evidencias/) | Logs de ejecución e informes de cobertura | ⏳ Entorno, unitarias, integración, interfaz y propiedades, con pruebas de mutación (prompts 2–9) |
| [capturas/](capturas/) | Capturas de la ejecución y de la conversación | ⏳ 6 de informes y 6 de la conversación (prompts 1–5 y 9) |

Para reanudar el trabajo otro día, consulta [`ESTADO.md`](../ESTADO.md) en la raíz del proyecto.

## Checklist de entrega (según el enunciado y la rúbrica)

**Criterio 1: identificación y priorización de las funcionalidades a probar (20 %)**
- [x] Funcionalidades críticas identificadas y priorizadas por riesgo
- [x] Alcance y objetivos de las pruebas definidos
- [ ] Validar la priorización y los objetivos (`03_decisiones.md`)

**Criterio 2: comunicación con la IA para generar y ajustar el entorno (25 %)**
- [x] Prompts para generar el entorno de pruebas (prompt 2)
- [x] Script de instalación de dependencias y configuración del framework (`instalar.ps1`, `instalar.sh`, `pyproject.toml`)
- [ ] Prompts para pruebas unitarias, de integración y de interfaz
- [ ] Iteraciones para ajustar y depurar las pruebas *(en el prompt 3 ya hubo depuración: una prueba mal generada y la prueba de mutación)*
- [ ] Peticiones de mejora o refactorización ante fallos o resultados inesperados

**Criterio 3: cobertura y calidad de las pruebas (25 %)**
- [x] Pruebas unitarias (328, prompt 3)
- [x] Pruebas de integración (165, prompt 4)
- [x] Pruebas de interfaz (42 con Playwright, prompt 5)
- [x] Pruebas basadas en propiedades (21 con Hypothesis, prompt 9)
- [ ] Pruebas de concurrencia
- [ ] Pruebas de estrés
- [ ] Informe de cobertura y objetivos O1–O7 comprobados

**Criterio 4: documentación del proceso y de los resultados (20 %)**
- [x] Registro de cada prompt con el texto literal
- [ ] Evidencias de ejecución: logs y capturas
- [ ] Capturas de la conversación con la IA
- [ ] Análisis de resultados y conclusiones

**Criterio 5: organización y presentación (10 %)**
- [ ] Informe final en PDF
- [x] Código de pruebas en un repositorio público: https://github.com/JavierLima/DesarrolloIAAct2
- [x] `README.md` con las instrucciones de ejecución del entorno de pruebas
- [x] `requirements.txt` con las dependencias
