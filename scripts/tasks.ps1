# Windows task runner (no make needed). Usage: powershell -File scripts/tasks.ps1 <task>
# Tasks: setup, api, web, seed, test, lint, hospitals
param([Parameter(Mandatory = $true)][string]$Task)

$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "api\.venv\Scripts\python.exe"

switch ($Task) {
  "setup" {
    Push-Location (Join-Path $root "api")
    python -m venv .venv
    & $py -m pip install -e ".[dev]"
    Pop-Location
    Push-Location (Join-Path $root "web"); npm install; Pop-Location
  }
  "api" { Push-Location (Join-Path $root "api"); & $py -m uvicorn app.main:app --reload --port 8000; Pop-Location }
  "web" { Push-Location (Join-Path $root "web"); npm run dev; Pop-Location }
  "seed" { Push-Location (Join-Path $root "api"); & $py -m app.seed; Pop-Location }
  "test" { Push-Location (Join-Path $root "api"); & $py -m pytest -q; Pop-Location }
  "lint" {
    Push-Location (Join-Path $root "api"); & $py -m ruff check .; Pop-Location
    Push-Location (Join-Path $root "web"); npm run lint; npx tsc --noEmit; Pop-Location
  }
  "hospitals" { & $py (Join-Path $root "scripts\build_hospitals.py") }
  default { Write-Error "Unknown task '$Task'" }
}
