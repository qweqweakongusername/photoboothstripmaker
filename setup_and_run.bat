@echo off
setlocal
echo ========================================================
echo   Setting up Sony Photobooth App Dependencies
echo ========================================================
echo.

REM Check Python installation
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python was not found on your system PATH.
    echo Please install Python (version 3.10 or newer) and make sure
    echo "Add Python to PATH" is checked during installation.
    echo.
    pause
    exit /b 1
)

echo [1/2] Installing required Python libraries from requirements.txt...
python -m pip install -r requirements.txt

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [WARNING] Some dependencies failed to install. Please check your internet connection or Python setup.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo [2/2] Launching Application...
echo.
python main.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo An error occurred while running the application.
    pause
)
