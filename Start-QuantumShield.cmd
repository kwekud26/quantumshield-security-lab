@echo off
setlocal
cd /d "%~dp0"
title QuantumShield Security Lab
set "PYTHON=.venv\Scripts\python.exe"
set "STAMP=.venv\quantumshield-requirements.txt"
set "PYTHONNOUSERSITE=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"

if exist "%PYTHON%" goto check_python
echo Creating the project virtual environment...
where py >nul 2>nul
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if not exist "%PYTHON%" goto python_error

:check_python
"%PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto python_error
if not exist "%STAMP%" goto install
fc /b requirements.txt "%STAMP%" >nul 2>nul
if not errorlevel 1 goto launch

:install
echo Installing QuantumShield dependencies. First-time setup needs internet access.
"%PYTHON%" -m pip install --upgrade "pip>=26.2"
if errorlevel 1 goto install_error
"%PYTHON%" -m pip install --no-compile -r requirements.txt
if errorlevel 1 goto install_error
copy /y requirements.txt "%STAMP%" >nul
if errorlevel 1 goto install_error

:launch
echo If your browser does not open automatically, use the local URL printed below.
echo Press Ctrl+C in this window to stop the lab.
set "HEADLESS=false"
if /i "%~1"=="--headless" set "HEADLESS=true"
"%PYTHON%" -m streamlit run app.py --server.headless=%HEADLESS%
if errorlevel 1 (
    echo QuantumShield did not start successfully. Check the error above.
    pause
    exit /b 1
)
exit /b 0

:python_error
echo Install 64-bit Python 3.11 or newer, then re-open this launcher.
echo If .venv was made with an older Python, remove it before trying again.
pause
exit /b 1

:install_error
echo Dependency installation failed. Check your internet connection and the error above.
pause
exit /b 1
