#!/usr/bin/env bash
# Instala la app en un simulador de iPhone, la abre y guarda una captura.
set -u
APP="$1"; OUT="${2:-capturas_ios}"
mkdir -p "$OUT"
UDID=$(xcrun simctl list devices available -j | python3 -c "
import json, sys
d = json.load(sys.stdin)['devices']
print(next(x['udid'] for r, l in sorted(d.items(), reverse=True) if 'iOS' in r for x in l if x['name'].startswith('iPhone')))")
echo "Simulador: $UDID"
xcrun simctl boot "$UDID" || true
xcrun simctl bootstatus "$UDID" -b
xcrun simctl install "$UDID" "$APP" || exit 1
BID=$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$APP/Info.plist")
xcrun simctl launch "$UDID" "$BID" || exit 1
sleep 45
xcrun simctl io "$UDID" screenshot "$OUT/01_inicio.png"
if ! xcrun simctl spawn "$UDID" launchctl list | grep -q "$BID"; then
  echo "La app se cerró durante la prueba."
  exit 1
fi
echo "La app sigue abierta en el simulador."
