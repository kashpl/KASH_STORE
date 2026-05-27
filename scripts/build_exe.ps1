$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location -LiteralPath $root

if (-not (Test-Path -LiteralPath ".venv\Scripts\python.exe")) {
    py -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt

if (-not (Test-Path -LiteralPath "icone.ico")) {
    powershell -NoProfile -ExecutionPolicy Bypass -File ".\scripts\create_icon.ps1"
}

Remove-Item -LiteralPath "build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath "dist" -Recurse -Force -ErrorAction SilentlyContinue

.\.venv\Scripts\python.exe -m PyInstaller `
    --onefile `
    --noconsole `
    --clean `
    --name "KASH_STORE" `
    --icon "icone.ico" `
    --add-data "sql;sql" `
    "src\main.py"

.\.venv\Scripts\python.exe -m PyInstaller `
    --onefile `
    --noconsole `
    --clean `
    --name "KASH_STORE_ADMIN" `
    --icon "icone.ico" `
    --add-data "sql;sql" `
    "src\admin.py"

Copy-Item -LiteralPath ".env.example" -Destination "dist\.env.example" -Force

Write-Host "Executaveis gerados em: $root\dist"
