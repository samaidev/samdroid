#!/usr/bin/env bash
# 80-install-ths.sh — drive the Android installer & THS APK install headlessly.
# Requires the VM running with VNC on :1 (70-run.sh --headless) OR just run the
# installer manually in the GTK window — both paths end with THS installed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
ADB="$ROOT/.tmp-debs/adb/platform-tools/adb"
PY="$ROOT/scripts"
VNC="${VNC:-localhost:5901}"
VNCHOST="${VNC%%:*}"; VNCPORT="${VNC##*:}"

echo "[80] 1/3 wait for Android to finish booting (adb on :5555)…"
for i in $(seq 1 60); do
    if "$ADB" connect 127.0.0.1:5555 2>/dev/null | grep -q connected; then break; fi
    sleep 5
done
"$ADB" connect 127.0.0.1:5555 >/dev/null 2>&1 || true
"$ADB" devices | grep -q 5555 || { echo "[80] no adb device — boot not finished?" >&2; exit 1; }

echo "[80] 2/3 install THS APK (204 MB, takes a minute)…"
"$ADB" -s 127.0.0.1:5555 install -r -g "$ROOT/.cache/ths.apk"

echo "[80] 3/3 launch THS + screenshot…"
"$ADB" -s 127.0.0.1:5555 shell monkey -p com.hexin.plat.android 1 >/dev/null 2>&1 || true
sleep 12
"$ADB" -s 127.0.0.1:5555 exec-out screencap -p > "$ROOT/logs/ths-running.png" || true
python3 "$PY/vnc_interact.py" shot "$VNCHOST" "$VNCPORT" "$ROOT/logs/vnc-ths.png" || true
echo "[80] done: logs/ths-running.png (adb) + logs/vnc-ths.png (VNC)"
"$ADB" -s 127.0.0.1:5555 shell pm list packages | grep -i hexin || true
