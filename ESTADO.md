# Estado del proyecto (para reanudar)

**Última actualización:** 14/12/2026, tras el prompt 6.
**Actividad:** *Actividad 2: Generación de entornos de pruebas y casos de test asistidos por IA* (enunciado en
`psuiadesoft02_act2.docx`, que no se publica).

## Cómo reanudar

Dile al asistente: *«Lee ESTADO.md y seguimos»*. Las normas de trabajo están en `CLAUDE.md`: documentar cada prompt
en `docs/02_registro_interacciones_ia.md`, no modificar la app y responder en español.

## Qué está hecho

| Prompt | Qué se hizo |
|---|---|
| 1 | App de la actividad 1 copiada en `app/` (commit `91e6f50`, sin sus pruebas). Análisis de la app: 11 funcionalidades priorizadas por riesgo, alcance, objetivos O1–O7 y plan de 8 iteraciones (`docs/01`). Estructura de documentación. |
| 2 | Entorno de pruebas: `requirements.txt`, `instalar.ps1`/`instalar.sh`, `pyproject.toml` (pytest, cobertura, ruff), fixtures comunes y 20 comprobaciones del entorno (`pytest -m entorno`), todas superadas. Evidencias en `docs/evidencias/p2_*`. |
| 3 | **328 pruebas unitarias** (`tests/unitarias/`), todas superadas. Lógica de negocio cubierta entre el 99 y el 100 %. Prueba de mutación manual: 12 de 12 fallos introducidos detectados. Ningún fallo de la app encontrado. |
| 4 | **165 pruebas de integración** (`tests/integracion/`): 164 superadas y 1 fallo conocido. Cobertura total del 99 %. Mutación de la capa web: 12 de 12. **Primer fallo real de la app: FALLO-1** (el límite de intentos delata si una reserva existe; gravedad baja). |
| 5 | **42 pruebas de interfaz** con Playwright (`tests/interfaz/`): 41 superadas y 1 fallo conocido. Mutación de la interfaz: 6 de 6. **FALLO-2**: el selector de fecha de la portada no tiene etiqueta accesible (gravedad baja). |
| 6 | Proyecto subido a GitHub: https://github.com/JavierLima/DesarrolloIAAct2 (rama `main`). |

**El entorno funciona.** Hay pruebas unitarias, de integración y de interfaz; faltan propiedades, concurrencia y estrés.

## Qué falta (según el plan de `docs/01`, apartado 7)

1. **Validar** la priorización, los objetivos y las decisiones de la IA (D5–D30 en `docs/03_decisiones.md`).
   **Decidir si se corrigen el FALLO-1 y el FALLO-2** en `app/` (ver `docs/04`, apartado 2). Si se corrigen, sus pruebas `xfail` pasarán a fallar como «XPASS» y habrá que quitarles la marca.
2. Iteración 6, las **pruebas**: propiedades con Hypothesis (siguiente), concurrencia y estrés.
3. Iteración 7: ejecución completa, cobertura y fallos encontrados.
4. Iteración 8: informe en PDF, README, repositorio o zip.

## Avisos

- **Haz capturas de la conversación sobre la marcha** (`docs/capturas/conv_NN_tema.png`): en la actividad 1 se
  perdieron.
- Comprobar todo: `.venv\Scripts\python.exe -m pytest` (553 superadas y 2 fallos conocidos: 20 del entorno, 328 unitarias, 165 de integración y 42 de interfaz; unos 100 s). Sin navegador: `-m "not interfaz"`.
- Los scripts de la prueba de mutación (unitarias, capa web e interfaz) están en la carpeta temporal de la sesión; si se quieren conservar, pedir que se pasen al proyecto.
- La app de `app/` crea su base de datos en `app/instance/` al arrancar. Está en `.gitignore`.
