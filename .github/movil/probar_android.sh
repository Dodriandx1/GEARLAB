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
sleep 60
FALLO=0
python3 .github/movil/recorrer_pestanas.py "$OUT" || FALLO=1
adb logcat -d > "$OUT/logcat.txt"
echo "----- Registro de la app (Python y errores de Android) -----"
grep -E "MainActivity|python\.std|AndroidRuntime|Chaquopy|chaquopy|briefcase|Briefcase|FATAL" "$OUT/logcat.txt" | tail -150
echo "----- Fin del registro -----"
# Capturas reducidas en base64 para poder verlas desde el registro del trabajo.
for f in "$OUT"/*.png; do
  B64=$(python3 - "$f" <<'PY'
import base64, io, sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
im.thumbnail((360, 800))
buf = io.BytesIO(); im.save(buf, "JPEG", quality=70)
print(base64.b64encode(buf.getvalue()).decode())
PY
)
  echo "CAPTURA $(basename "$f") $B64"
done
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
if [ "$FALLO" = 1 ]; then
  echo "Falló la prueba de interacción (ver arriba)."
  exit 1
fi
echo "La app sigue abierta y sin errores de Python."
