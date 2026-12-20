#!/usr/bin/env bash
# Instala el APK en el emulador, abre la app, recorre las pestañas y guarda capturas.
set -u
APK="$1"; OUT="${2:-capturas_android}"
mkdir -p "$OUT"
adb install -r "$APK" || exit 1
PKG=$(adb shell pm list packages | tr -d '\r' | sed -n 's/^package://p' | grep -i gearlab | head -1)
echo "Paquete: $PKG"
adb logcat -c
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null
sleep 45
python3 .github/movil/recorrer_pestanas.py "$OUT"
adb logcat -d > "$OUT/logcat.txt"
if ! adb shell pidof "$PKG" >/dev/null; then
  echo "La app se cerró durante la prueba."
  grep -iE "python|traceback|fatal|exception" "$OUT/logcat.txt" | tail -80
  exit 1
fi
if grep -q "Traceback" "$OUT/logcat.txt"; then
  echo "Se registró un error de Python:"
  grep -A40 "Traceback" "$OUT/logcat.txt" | head -120
  exit 1
fi
echo "La app sigue abierta y sin errores de Python."
