@echo off
setlocal
REM Genera dist\AnalisisCajasCambios.exe con el entorno virtual del proyecto.
REM Requisito: Python 3.10 o superior (python.org, con "Add to PATH").
cd /d "%~dp0" || goto :error
python -m venv .venv || goto :error
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
python -m pip install -r requirements-dev.txt || goto :error
python -m pytest -q || goto :error
python assets\build_icon.py || goto :error
python -m PyInstaller --noconfirm --clean cajas.spec || goto :error
echo.
echo Ejecutable generado en: dist\AnalisisCajasCambios.exe
pause
exit /b 0
:error
echo.
echo *** Ocurrio un error durante la compilacion. ***
pause
exit /b 1
