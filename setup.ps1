# One-command setup script for Windows 11 PowerShell
# Usage: .\setup.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== Setting up Course Automation Agent (Phase 1) ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv")) {
    Write-Host "1. Creating Python virtual environment (.venv)..."
    python -m venv .venv
} else {
    Write-Host "1. Virtual environment (.venv) already exists."
}

Write-Host "2. Upgrading pip and installing Python dependencies..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Write-Host "3. Creating .env from .env.example (default browser: Microsoft Edge)..."
    Copy-Item ".env.example" ".env"
} else {
    Write-Host "3. .env already exists (leaving your settings unchanged)."
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "Note: Because Windows 11 already includes Microsoft Edge, no extra Chromium download is required."
Write-Host "Next step: Run the Phase 1 login test:" -ForegroundColor Yellow
Write-Host "  .\.venv\Scripts\python.exe scripts\phase1_login.py"
