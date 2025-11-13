:: run.bat
:: Usage: run.bat <URL> [--dest .\mirror] [--concurrency auto|N] [other args]
@echo off
setlocal enabledelayedexpansion

where py >nul 2>nul
if %errorlevel%==0 (
  set "PYCMD=py -3"
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    set "PYCMD=python"
  ) else (
    echo Python not found.& exit /b 1
  )
)

if not exist ".venv" (
  %PYCMD% -m venv .venv
  if %errorlevel% neq 0 ( echo Failed to create venv.& exit /b 1 )
)

call ".venv\Scripts\activate.bat"
if %errorlevel% neq 0 ( echo Failed to activate venv.& exit /b 1 )

python -m pip install --upgrade pip
if %errorlevel% neq 0 ( echo pip upgrade failed.& exit /b 1 )

python -m pip install -r requirements.txt
if %errorlevel% neq 0 ( echo Requirements install failed.& exit /b 1 )

python main.py %*
endlocal
