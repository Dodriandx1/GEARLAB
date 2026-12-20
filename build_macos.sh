#!/usr/bin/env bash
# Compila GEARLAB.app para macOS (en un Mac con Python 3.10+ de python.org o Homebrew con Tk).
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Falta Python 3. Instálalo desde https://www.python.org/downloads/macos/" >&2
  exit 1
fi
python3 -c "import tkinter" 2>/dev/null || {
  echo "Este Python no incluye Tkinter. Usa el instalador de python.org o: brew install python-tk" >&2
  exit 1
}

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python -m pytest -q
python assets/build_icon.py
pyinstaller --noconfirm --clean cajas.spec
ditto -c -k --keepParent dist/GEARLAB.app "dist/GEARLAB-macOS-$(uname -m).zip"

echo
echo "Aplicación creada en: dist/GEARLAB.app"
echo "Para distribuirla: dist/GEARLAB-macOS-$(uname -m).zip"
