#!/usr/bin/env bash
# Compila GEARLAB para la distribución Linux donde se ejecuta.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Falta Python 3. Instala Python 3 antes de continuar." >&2
  exit 1
fi

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python -m pytest -q
python assets/build_icon.py
pyinstaller --noconfirm --clean cajas.spec

echo
echo "GEARLAB compilado en: dist/GEARLAB"
echo "Ejecuta: chmod +x dist/GEARLAB && ./dist/GEARLAB"
