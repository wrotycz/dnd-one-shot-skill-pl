param(
    [string] $Python = "python"
)

$ErrorActionPreference = "Stop"
$scriptDir = $PSScriptRoot
$skillDir = Split-Path -Parent $scriptDir
$venv = Join-Path $skillDir ".venv"

Write-Host "Tworzę środowisko: $venv"
& $Python -m venv $venv
if ($LASTEXITCODE -ne 0) {
    Write-Host "Nie udało się utworzyć venv. Sprawdź, czy Python 3.11+ jest w PATH." -ForegroundColor Red
    exit 1
}

$venvPython = Join-Path $venv "Scripts\python.exe"
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $scriptDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalacja zależności nie powiodła się." -ForegroundColor Red
    exit 1
}

Write-Host "Gotowe. Test:" -ForegroundColor Green
& $venvPython -c "import pymupdf; print('PyMuPDF', pymupdf.__version__ if hasattr(pymupdf, '__version__') else 'OK')"
