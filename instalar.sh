#!/usr/bin/env sh
# Instala el entorno de pruebas en Linux o macOS.
# Uso (desde la raíz del proyecto):  sh instalar.sh
#
# 1. Crea el entorno virtual .venv (si no existe) con Python 3.12 o superior.
# 2. Instala las dependencias de requirements.txt (app + pruebas).
# 3. Descarga el navegador Chromium para Playwright (con sus dependencias del sistema en Linux).
# 4. Ejecuta las comprobaciones del entorno (pytest -m entorno).
set -e
cd "$(dirname "$0")"

paso() { printf '\n==> %s\n' "$1"; }

paso "Comprobando Python"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else "Hace falta Python 3.12 o superior")'

if [ ! -x .venv/bin/python ]; then
    paso "Creando el entorno virtual .venv"
    "$PYTHON" -m venv .venv
fi
PY=.venv/bin/python

paso "Instalando dependencias"
"$PY" -m pip install --upgrade pip --quiet
"$PY" -m pip install -r requirements.txt

paso "Instalando el navegador Chromium de Playwright"
if [ "$(uname)" = "Linux" ]; then
    "$PY" -m playwright install --with-deps chromium
else
    "$PY" -m playwright install chromium
fi

paso "Comprobando el entorno"
"$PY" -m pytest -m entorno

paso "Entorno listo. Ejecuta las pruebas con:  .venv/bin/python -m pytest"
