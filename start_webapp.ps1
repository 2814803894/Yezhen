param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8765,
    [string]$Python
)

$ErrorActionPreference = "Stop"

if (-not $Python) {
    $Python = (Get-Command python -ErrorAction Stop).Source
}

$env:PYTHONDONTWRITEBYTECODE = "1"
Push-Location -LiteralPath $PSScriptRoot
try {
    & $Python -m uvicorn webapp.app:app --host 127.0.0.1 --port $Port
    if ($LASTEXITCODE -ne 0) {
        throw "The server exited with code $LASTEXITCODE."
    }
} finally {
    Pop-Location
}
