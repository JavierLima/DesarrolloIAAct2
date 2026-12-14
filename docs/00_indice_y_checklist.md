# Documentación del proyecto: índice y checklist

## Documentos

| Archivo | Tarea del enunciado | Estado |
|---|---|---|
| [01_analisis_y_plan_pruebas.md](01_analisis_y_plan_pruebas.md) | Análisis de la aplicación: funcionalidades críticas, alcance y objetivos | ✔ Redactado (prompt 1); validado (prompt 20) |
| [02_registro_interacciones_ia.md](02_registro_interacciones_ia.md) | Interacciones con la IA | ✔ Al día; se actualiza en cada prompt |
| [03_decisiones.md](03_decisiones.md) | Decisiones tomadas | ⏳ 63 decisiones; todas validadas salvo D63 |
| [04_limitaciones_y_analisis.md](04_limitaciones_y_analisis.md) | Limitaciones, fallos encontrados, análisis y conclusiones | ✔ Completo (análisis en el prompt 20, conclusiones en el 23) |
| [05_informe_tecnico.md](05_informe_tecnico.md) | Informe final | ✔ Redactado (prompt 23); PDF en `docs/informe_tecnico.pdf` (13 páginas) |
| [evidencias/](evidencias/) | Logs de ejecución e informes de cobertura | ⏳ Entorno, todos los tipos de prueba, mutación, fallos antes y después de corregir, y estrés con Locust (prompts 2–13) |
| [capturas/](capturas/) | Capturas de la ejecución y de la conversación | ⏳ 7 de informes y 9 de la conversación (prompts 1–5, 9, 12, 13 y 17) |

Para reanudar el trabajo otro día, consulta [`ESTADO.md`](../ESTADO.md) en la raíz del proyecto.

## Checklist de entrega (según el enunciado y la rúbrica)

**Criterio 1: identificación y priorización de las funcionalidades a probar (20 %)**
- [x] Funcionalidades críticas identificadas y priorizadas por riesgo
- [x] Alcance y objetivos de las pruebas definidos
- [x] Validar la priorización y los objetivos (`03_decisiones.md`; todo validado en el prompt 20)

**Criterio 2: comunicación con la IA para generar y ajustar el entorno (25 %)**
- [x] Prompts para generar el entorno de pruebas (prompt 2)
- [x] Script de instalación de dependencias y configuración del framework (`instalar.ps1`, `instalar.sh`, `pyproject.toml`)
- [x] Prompts para pruebas unitarias, de integración y de interfaz (prompts 3, 4 y 5; también propiedades, concurrencia y estrés: 9, 12 y 13)
- [x] Iteraciones para ajustar y depurar las pruebas *(pruebas mal generadas y corregidas en los prompts 3, 4, 9, 12 y 13: L7–L9, L12–L14, L21, L28, L30 y L31)*
- [x] Peticiones de mejora o refactorización ante fallos o resultados inesperados *(prompt 13: corrección de FALLO-1, 2 y 3 a petición del alumno)*

**Criterio 3: cobertura y calidad de las pruebas (25 %)**
- [x] Pruebas unitarias (328, prompt 3)
- [x] Pruebas de integración (165, prompt 4)
- [x] Pruebas de interfaz (42 con Playwright, prompt 5)
- [x] Pruebas basadas en propiedades (21 con Hypothesis, prompt 9)
- [x] Pruebas de concurrencia (40 con peticiones HTTP simultáneas, prompt 12; FALLO-3; +9 del panel, prompt 17)
- [x] Pruebas de estrés (Locust: prueba de carga y carga escalonada hasta 400 usuarios, prompt 13)
- [x] Informe de cobertura y objetivos O1–O7 comprobados (prompts 20–21: 99 %, líneas 99,9 %, ramas 97,8 %; O1–O7 cumplidos)

**Criterio 4: documentación del proceso y de los resultados (20 %)**
- [x] Registro de cada prompt con el texto literal
- [x] Evidencias de ejecución: logs y capturas (`docs/evidencias/`, `docs/capturas/`)
- [x] Capturas de la conversación con la IA (9, de los prompts 1–5, 9, 12, 13 y 17; el alumno puede añadir más)
- [x] Análisis de resultados y conclusiones (prompts 20 y 23)

**Criterio 5: organización y presentación (10 %)**
- [x] Informe final en PDF (`docs/informe_tecnico.pdf`, prompt 23)
- [x] Código de pruebas en un repositorio público: https://github.com/JavierLima/DesarrolloIAAct2
- [x] `README.md` con las instrucciones de ejecución del entorno de pruebas
- [x] `requirements.txt` con las dependencias
