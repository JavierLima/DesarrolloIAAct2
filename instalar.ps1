# Instala el entorno de pruebas en Windows.
# Uso (desde la raíz del proyecto):  powershell -ExecutionPolicy Bypass -File instalar.ps1
#
# 1. Crea el entorno virtual .venv (si no existe) con Python 3.12 o superior.
# 2. Instala las dependencias de requirements.txt (app + pruebas).
# 3. Descarga el navegador Chromium para Playwright.
# 4. Ejecuta las comprobaciones del entorno (pytest -m entorno).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Paso($texto) { Write-Host "`n==> $texto" -ForegroundColor Green }

Paso "Comprobando Python"
$version = & python -c "import sys; print('%d.%d' % sys.version_info[:2])"
if ([version]$version -lt [version]"3.12") { throw "Hace falta Python 3.12 o superior (encontrado $version)." }
Write-Host "Python $version"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Paso "Creando el entorno virtual .venv"
    & python -m venv .venv
}
$py = ".venv\Scripts\python.exe"

Paso "Instalando dependencias"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación de dependencias." }

Paso "Instalando el navegador Chromium de Playwright"
& $py -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw "Falló la descarga de Chromium." }

Paso "Comprobando el entorno"
& $py -m pytest -m entorno
if ($LASTEXITCODE -ne 0) { throw "El entorno no funciona: revisa la salida de pytest." }

Paso "Entorno listo. Ejecuta las pruebas con:  .venv\Scripts\python.exe -m pytest"
