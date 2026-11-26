# One-time setup on Windows: creates .venv, installs packages, downloads the dataset if missing.
# Usage (from the project folder):  powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python -or $python -like "*WindowsApps*") {
    $python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
}
if (-not (Test-Path $python)) { throw "Python not found. Install it with: winget install Python.Python.3.12" }

if (-not (Test-Path ".venv\Scripts\python.exe")) { & $python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path "data\quran.json")) { & .\.venv\Scripts\python.exe scripts\download_quran.py }

Write-Host "`nSetup complete. Start the app with:" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\streamlit.exe run Dashboard.py   (or press F5 in VS Code)"
