param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $RemainingArgs
)

$ErrorActionPreference = "Stop"
$scriptDir = $PSScriptRoot
$skillDir = Split-Path -Parent $scriptDir
$projectDir = (Resolve-Path (Join-Path $skillDir "..\..\..")).Path

$candidates = @()
if ($env:DND_ONESHOT_PYTHON) { $candidates += $env:DND_ONESHOT_PYTHON }
$candidates += (Join-Path $skillDir ".venv\Scripts\python.exe")
$candidates += (Join-Path $projectDir "Vaeril\build\venv\Scripts\python.exe")

function Test-PyMuPDF([string] $python) {
    & $python -c "import pymupdf" 2>$null
    return ($LASTEXITCODE -eq 0)
}

# Allow `run.ps1 build_adventure.py ...` from any working directory.
$argsToPass = @($RemainingArgs)
if ($argsToPass.Count -gt 0) {
    $first = [string]$argsToPass[0]
    if (-not [System.IO.Path]::IsPathRooted($first) -and -not $first.Contains("\") -and -not $first.Contains("/")) {
        $candidateScript = Join-Path $scriptDir $first
        if (Test-Path $candidateScript) { $argsToPass[0] = $candidateScript }
    }
}

foreach ($candidate in $candidates) {
    if (-not (Test-Path $candidate)) { continue }
    if (-not (Test-PyMuPDF $candidate)) { continue }
    & $candidate @argsToPass
    exit $LASTEXITCODE
}

$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) {
    if (-not (Test-PyMuPDF $python.Source)) {
        Write-Host "Python jest, ale brak PyMuPDF. Uruchom:" -ForegroundColor Yellow
        Write-Host "  .\scripts\setup_env.ps1" -ForegroundColor Yellow
        exit 4
    }
    & $python.Source @argsToPass
    exit $LASTEXITCODE
}

Write-Host "Nie znaleziono Pythona ani środowiska z PyMuPDF." -ForegroundColor Red
Write-Host "Zainstaluj Python 3.11+ i uruchom .\scripts\setup_env.ps1" -ForegroundColor Red
exit 5
