# NETRATRACE One-Command Windows Startup Script
# Launches FastAPI backend (http://127.0.0.1:8000) and Vite React frontend (http://localhost:5173)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

# Locate allowed Python executable
$UvPython = Join-Path $env:APPDATA "uv\python\cpython-3.14.7-windows-x86_64-none\python.exe"
$VenvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (Test-Path $UvPython) {
    $PythonExe = $UvPython
} elseif (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
} else {
    $PythonExe = "python"
}

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  NETRATRACE - TN Police Hackathon 2026 Command Hub  " -ForegroundColor White
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "Using Python: $PythonExe" -ForegroundColor Gray

# Start Backend API in a new window
Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\backend'; & '$PythonExe' run.py"
)

Start-Sleep -Seconds 2

# Start Frontend Vite Dev Server in a new window
Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\frontend'; npm run dev"
)

Write-Host ""
Write-Host "Services launching:" -ForegroundColor Green
Write-Host "  Frontend Dashboard : http://localhost:5173" -ForegroundColor Cyan
Write-Host "  Backend API        : http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "  Swagger Docs       : http://127.0.0.1:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Demo Credentials:" -ForegroundColor Yellow
Write-Host "  Investigator : investigator / NetraOfficer@2026"
Write-Host "  Admin        : admin        / NetraAdmin@2026"
