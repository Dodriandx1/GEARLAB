@echo off
REM ==========================================================================
REM  Genera el ejecutable de Windows: dist\AnalisisCajasCambios.exe
REM  Requisitos: Python 3.10 o superior (python.org, con "Add to PATH").
REM ==========================================================================
cd /d "%~dp0"
python -m venv .venv || goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt || goto :error
python -m pytest -q || goto :error
pyinstaller --noconfirm --clean cajas.spec || goto :error
echo.
echo Ejecutable generado en: dist\AnalisisCajasCambios.exe
pause
exit /b 0
:error
echo.
echo *** Ocurrio un error durante la compilacion. ***
pause
exit /b 1
