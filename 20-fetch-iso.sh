#!/usr/bin/env bash
# 20-fetch-iso.sh — download Android-x86 9.0-r2 (x86_64) ISO + the THS APK.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
CACHE="$ROOT/.cache"; mkdir -p "$CACHE"; cd "$CACHE"
ISO=android.iso
EXPECT=965738496
THS_URL="https://sp.thsi.cn/staticS3/mobileweb-upload-static-server.file/app_6/downloadcenter/ths_android_V11_67_01.apk"
ISO_URL="https://sourceforge.net/projects/android-x86/files/Release%209.0/android-x86_64-9.0-r2.iso/download"

if [ -s "$ISO" ] && [ "$(stat -c%s "$ISO")" = "$EXPECT" ]; then
    echo "[20-fetch-iso] cached: $ISO ($(stat -c%s "$ISO") bytes)"
else
    echo "[20-fetch-iso] downloading Android-x86 9.0-r2 (~921 MiB)…"
    curl -L --retry 3 -o "$ISO" "$ISO_URL"
fi
magic=$(dd if="$ISO" bs=2048 skip=16 count=1 2>/dev/null | head -c 6)
[ "$(printf '\001CD001')" = "$magic" ] || { echo "[20-fetch-iso] ERROR not ISO9660" >&2; exit 1; }
echo "[20-fetch-iso] ISO OK ($(stat -c%s "$ISO") bytes, CD001 magic)"

if [ ! -s ths.apk ]; then
    echo "[20-fetch-iso] downloading THS APK V11_67_01 (~204 MiB)…"
    curl -L --retry 3 -o ths.apk "$THS_URL"
fi
[ "$(head -c 2 ths.apk)" = "PK" ] || { echo "[20-fetch-iso] ERROR ths.apk not ZIP" >&2; exit 1; }
echo "[20-fetch-iso] THS APK OK ($(stat -c%s ths.apk) bytes, PK magic)"
