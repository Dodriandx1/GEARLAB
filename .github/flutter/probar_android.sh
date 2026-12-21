#!/usr/bin/env bash
# Instala el APK en el emulador, recorre la app y falla si se cierra o registra un error.
set -u
APK="$1"; OUT="${2:-capturas}"
mkdir -p "$OUT"
adb install -r "$APK" || exit 1
adb logcat -c
adb shell monkey -p ec.edu.uide.gearlab -c android.intent.category.LAUNCHER 1 >/dev/null
sleep 25
FALLO=0
python3 .github/flutter/recorrer_app.py "$OUT" || FALLO=1
adb logcat -d > "$OUT/logcat.txt"
grep -E "flutter|AndroidRuntime|FATAL" "$OUT/logcat.txt" | tail -60
if ! adb shell pidof ec.edu.uide.gearlab >/dev/null; then echo "La app se cerró."; exit 1; fi
if grep -qE "FATAL EXCEPTION|E/flutter" "$OUT/logcat.txt"; then echo "Error registrado en la app."; exit 1; fi
[ "$FALLO" = 0 ] || { echo "Faltaron pantallas en el recorrido."; exit 1; }
echo "La app recorrió todas las pantallas sin errores."
