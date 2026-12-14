# Entorno de pruebas de Club Pádel Ribera

Actividad 2: *Generación de entornos de pruebas y casos de test asistidos por IA*. Batería de pruebas automáticas
(unitarias, de integración, de interfaz, basadas en propiedades, de concurrencia y de estrés) para la app de reservas
de pistas de pádel de la actividad 1. Todo el código de pruebas lo ha generado un asistente de IA (Claude Code).

## Requisitos

- Python **3.12** o superior.
- Conexión a internet en la instalación: descarga las dependencias y el navegador Chromium de Playwright (~150 MB).

## Instalación

Desde la raíz del proyecto:

| Sistema | Comando |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File instalar.ps1` |
| Linux / macOS | `sh instalar.sh` |

El script crea el entorno virtual `.venv`, instala `requirements.txt`, descarga Chromium y termina ejecutando las
comprobaciones del entorno (`pytest -m entorno`). Si todas pasan, el entorno está listo. Se puede volver a ejecutar
sin problemas.

<details><summary>Instalación manual (sin script)</summary>

```
python -m venv .venv
.venv\Scripts\activate                 (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -m entorno
```
</details>

## Ejecutar las pruebas

Con el entorno activado (`.venv\Scripts\activate`; en Linux/macOS, `source .venv/bin/activate`):

| Qué | Comando |
|---|---|
| Todas las pruebas | `python -m pytest` |
| Un tipo concreto | `python -m pytest -m unitaria` (o `integracion`, `interfaz`, `propiedades`, `concurrencia`, `estres`, `entorno`) |
| Todo menos el navegador | `python -m pytest -m "not interfaz"` |
| Con cobertura | `python -m pytest -m "unitaria or integracion" --cov --cov-report=term --cov-report=html` → informe en `htmlcov/index.html` (99 %; las demás pruebas ejecutan la app en otro hilo y no se miden) |
| Informe HTML de la ejecución | `python -m pytest --html=informe.html --self-contained-html` |
| Ver el navegador mientras se prueba | `python -m pytest -m interfaz --headed --slowmo 300` |
| Propiedades a fondo (2000 ejemplos, semilla aleatoria) | `HYPOTHESIS_PROFILE=exploracion python -m pytest -m propiedades` (unos 5 min) |
| Linter del código de pruebas | `ruff check .` |
| Prueba de mutación (¿detectan fallos las pruebas?) | `python herramientas/mutaciones/unitarias.py` (o `integracion.py`, `interfaz.py`, `propiedades.py`, `concurrencia.py`) |
| Informe técnico en PDF | `python herramientas/informe_pdf.py` → `docs/informe_tecnico.pdf` |
| Estrés escalonado con Locust (¿a partir de cuántos usuarios se degrada?) | `python herramientas/estres.py` (unos 4 min; `--conexiones 100` para compararlo con waitress sin configurar) → `docs/evidencias/p13_estres/conexiones_1000_resumen.md` e informes HTML |

## Estructura

```
app/                 Aplicación bajo prueba: copia del commit 91e6f50 de la actividad 1
  REQUISITOS.md      Especificación de la app (el oráculo de las pruebas)
tests/
  ayudas.py          Configuración aislada (BD temporal, hora fija) y servidor real con waitress
  conftest.py        Fixtures comunes: app, cliente, servidor
  test_entorno.py    Comprobaciones de que el entorno funciona
  unitarias/         Lógica de negocio con una base de datos temporal (339 pruebas)
  integracion/       Peticiones HTTP completas, con CSRF, sesiones y base de datos (169 pruebas)
  interfaz/          Chromium real con Playwright: recorridos, móvil, teclado y accesibilidad (42 pruebas)
  propiedades/       Hypothesis: reglas con secuencias aleatorias y oráculo, validación y robustez HTTP (21 propiedades)
  concurrencia/      Peticiones HTTP simultáneas contra waitress: solapes, plazas, límites, panel (52 pruebas)
  estres/            Locust: prueba de carga con 30 usuarios (1 prueba) y su lanzador
docs/                Documentación del proceso: análisis, registro de prompts, decisiones, limitaciones, informe
  informe_tecnico.pdf  Informe final (generado desde 05_informe_tecnico.md)
  evidencias/        Logs e informes de ejecución
  capturas/          Capturas para el informe
herramientas/
  mutaciones/        Prueba de mutación: introduce fallos en una copia de la app y comprueba que las pruebas los detectan
  estres.py          Estrés escalonado con Locust
  informe_pdf.py     Genera el PDF del informe técnico
instalar.ps1 / .sh   Scripts de instalación
pyproject.toml       Configuración de pytest, cobertura y ruff
requirements.txt     Dependencias (app + pruebas)
```

**Cómo se aíslan las pruebas:** cada prueba usa una base de datos temporal nueva, sin datos de demo, y la hora actual
de la app está fijada al **martes 15/12/2026 a las 10:00**. Los resultados no dependen del día en que se ejecutan ni de
la base de datos real. Las pruebas de interfaz, concurrencia y estrés usan la app servida con `waitress`, el servidor
de producción, en un puerto libre.

## Resultado

644 pruebas, todas superadas; cobertura del 99 % (líneas 99,9 %, ramas 97,8 %); 51 de 55 mutantes detectados; 3 fallos
de la app encontrados y corregidos. Detalle en [`docs/informe_tecnico.pdf`](docs/informe_tecnico.pdf).
