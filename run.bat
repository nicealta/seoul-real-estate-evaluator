@echo off
title SEOUL REAL ESTATE EVALUATOR Launcher

echo ===================================================
echo   [EVALUATOR] Starting Value Evaluator Server...
echo ===================================================
echo.

:: 1. Check and Activate Virtual Environment
if exist "..\.venv\Scripts\activate.bat" goto TRY_PARENT
if exist ".venv\Scripts\activate.bat" goto TRY_CURRENT
goto CREATE_NEW_VENV

:TRY_PARENT
echo [INFO] Found parent virtual environment. Testing...
call "..\.venv\Scripts\activate.bat"
python -c "import sys" 2>nul
if %errorlevel% equ 0 (
    echo [INFO] Parent virtual environment is healthy and active.
    goto INSTALL_DEPS
)
echo [WARN] Parent virtual environment is broken.
call deactivate 2>nul
goto TRY_CURRENT

:TRY_CURRENT
if not exist ".venv\Scripts\activate.bat" goto CREATE_NEW_VENV
echo [INFO] Found local virtual environment. Testing...
call ".venv\Scripts\activate.bat"
python -c "import sys" 2>nul
if %errorlevel% equ 0 (
    echo [INFO] Local virtual environment is healthy and active.
    goto INSTALL_DEPS
)
echo [WARN] Local virtual environment is broken. Recreating...
call deactivate 2>nul
rd /s /q .venv 2>nul
goto CREATE_NEW_VENV

:CREATE_NEW_VENV
echo [INFO] Creating a fresh local virtual environment (.venv)...
python -m venv .venv
if %errorlevel% neq 0 goto PYTHON_ERROR
echo [INFO] Activating the fresh virtual environment...
call ".venv\Scripts\activate.bat"
goto INSTALL_DEPS

:PYTHON_ERROR
echo [ERROR] Python is not installed or not in your PATH.
echo Please install Python and make sure to check "Add Python to PATH".
pause
exit /b

:INSTALL_DEPS
:: 2. Install Required Dependencies
echo [INFO] Checking and installing required packages...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 goto DEPS_ERROR
goto RUN_SERVER

:DEPS_ERROR
echo [ERROR] Failed to install required packages.
pause
exit /b

:RUN_SERVER
:: 3. Automatically open web browser after a short delay
echo.
echo [INFO] Opening web browser at http://127.0.0.1:8000...
timeout /t 1 /nobreak > nul
start http://127.0.0.1:8000

:: 4. Run Uvicorn FastAPI Server on Port 8000
echo [INFO] Starting Uvicorn server on port 8000...
echo.
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
