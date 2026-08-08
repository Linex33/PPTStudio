@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PYTHON_EXE="
if exist "%~dp0runtime\python\python.exe" set "PYTHON_EXE=%~dp0runtime\python\python.exe"
if not defined PYTHON_EXE (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_EXE=python"
)
if not defined PYTHON_EXE (
  echo [ERROR] Python not found.
  echo Run tools\make_portable.bat once to create a portable runtime,
  echo or install Python 3.10+ and add it to PATH.
  pause
  exit /b 1
)

if exist "%~dp0runtime\python\Lib\site-packages\PySide6\plugins\platforms" (
  set "QT_QPA_PLATFORM_PLUGIN_PATH=%~dp0runtime\python\Lib\site-packages\PySide6\plugins\platforms"
  set "QT_PLUGIN_PATH=%~dp0runtime\python\Lib\site-packages\PySide6\plugins"
)

"%PYTHON_EXE%" -c "import PySide6, pptx, docx, openpyxl, pdfplumber, requests" >nul 2>nul
if errorlevel 1 (
  echo [INFO] Installing dependencies...
  "%PYTHON_EXE%" -m pip install -r "%~dp0requirements.txt"
  if errorlevel 1 (
    echo [ERROR] Dependency install failed.
    pause
    exit /b 1
  )
)

"%PYTHON_EXE%" "%~dp0app\main.py"
pause
