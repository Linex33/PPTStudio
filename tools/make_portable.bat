@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make_portable.ps1"
if errorlevel 1 (
  echo Portable runtime setup failed.
  pause
  exit /b 1
)
pause

