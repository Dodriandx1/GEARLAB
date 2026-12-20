#!/usr/bin/env bash
# Instala un lanzador de GEARLAB en el menú de aplicaciones del usuario.
set -euo pipefail
APP_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
DESKTOP_DIR="$HOME/.local/share/applications"
mkdir -p "$ICON_DIR" "$DESKTOP_DIR"
install -m 644 "$APP_DIR/icono.png" "$ICON_DIR/gearlab.png"
cat > "$DESKTOP_DIR/gearlab.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=GEARLAB
Comment=Análisis de relaciones de transmisión automotriz
Exec="$APP_DIR/GEARLAB"
Icon=$ICON_DIR/gearlab.png
Terminal=false
Categories=Education;Science;Engineering;
StartupWMClass=GEARLAB
EOF
chmod +x "$APP_DIR/GEARLAB"
echo "GEARLAB quedó agregado al menú de aplicaciones."
echo "Puedes buscar GEARLAB en el menú de tu entorno de escritorio."
