#!/usr/bin/env bash
# 60-install-apk.sh — sideload an APK into the running samdroid Android.
# Primary path: adb over QEMU user-net (hostfwd 5555). The THS APK is staged
# into the extracted rootfs at /data/local/tmp/ for inspection under proot too.
# usage: ./60-install-apk.sh [apk]   (default: .cache/ths.apk)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
APK="${1:-$ROOT/.cache/ths.apk}"
ADB="$ROOT/.tmp-debs/adb/platform-tools/adb"
RFS="$ROOT/.cache/rootfs"

[ -s "$APK" ] || { echo "no APK: $APK (run ./20-fetch-iso.sh)">&2; exit 1; }
[ "$(head -c 2 "$APK")" = "PK" ] || { echo "not a ZIP/APK: $APK">&2; exit 1; }
echo "[60-install-apk] APK valid ($(stat -c%s "$APK") bytes, PK magic)"

# stage into rootfs for proot-side inspection
mkdir -p "$RFS/data/local/tmp"
cp "$APK" "$RFS/data/local/tmp/ths.apk"
echo "[60-install-apk] staged at rootfs /data/local/tmp/ths.apk (proot can unzip -l here)"

# adb path (works once ./40-boot-qemu.sh has booted Android with GUI + adbd)
if [ -x "$ADB" ]; then
    if "$ADB" connect localhost:5555 2>/dev/null | grep -q connected; then
        echo "[60-install-apk] adb connected, installing…"
        if "$ADB" -s localhost:5555 install -r -g "$APK"; then
            echo "[60-install-apk] installed via adb ✓"
            "$ADB" -s localhost:5555 shell pm list packages | grep -iE 'hexin|10jqka|ths' || true
            exit 0
        fi
    fi
    echo "[60-install-apk] no adb device on :5555 — is Android GUI up + adbd started?"
    echo "    on the Android GUI: Settings → About → tap Build 7× → Developer options → USB debugging"
fi
echo "[60-install-apk] fallback: from a booted Android serial shell run:"
echo "    pm install /data/local/tmp/ths.apk"
