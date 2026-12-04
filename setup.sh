#!/usr/bin/env bash
# setup.sh — SamDroid one-click setup: fetch everything, build rootfs, ready to boot.
# Big assets come from the GitHub release v0.2-assets (one click pull);
# falls back to direct sources if the release is unavailable.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
CACHE="$ROOT/.cache"; mkdir -p "$CACHE"; cd "$CACHE"
REL="https://github.com/samaidev/samdroid/releases/download/v0.2-assets"
ISO_NAME="android-x86_64-9.0-r2.iso"
APK_NAME="ths_android_V11_67_01.apk"

fetch() { # $1=url $2=dest $3=expected_min_size
    local url="$1" dest="$2" min="${3:-1000}"
    if [ -s "$dest" ] && [ "$(stat -c%s "$dest")" -ge "$min" ]; then
        echo "[setup] cached $dest ($(stat -c%s "$dest") B)"; return 0
    fi
    echo "[setup] downloading $dest from $url"
    curl -L --retry 3 -o "$dest" "$url"
    [ "$(stat -c%s "$dest")" -ge "$min" ] || { echo "[setup] ERROR $dest too small" >&2; exit 1; }
}

echo "=== 1/4 toolchain (rootless proot/qemu/adb) ==="
if [ ! -x "$ROOT/.tmp-debs/qemux/usr/bin/qemu-system-x86_64" ]; then
    mkdir -p "$ROOT/.tmp-debs"
    if ! curl -fsSL --retry 2 -o tools.tgz "$REL/samdroid-tools-linux64.tar.gz"; then
        echo "[setup] release fetch failed — building toolchain from apt instead"
        (cd "$ROOT" && ./10-fetch-tools.sh)
    else
        tar xzf tools.tgz -C "$ROOT/.tmp-debs" && rm -f tools.tgz
        # adb/ and usr/ live at archive root; qemux/ re-nested — normalize layout
        [ -d "$ROOT/.tmp-debs/qemux/usr/bin" ] || { mkdir -p "$ROOT/.tmp-debs/qemux"; mv "$ROOT/.tmp-debs/qemux_usr" "$ROOT/.tmp-debs/qemux/usr" 2>/dev/null || true; }
    fi
fi
"$ROOT/.tmp-debs/adb/platform-tools/adb" version 2>/dev/null | head -1 || true

echo "=== 2/4 Android-x86 ISO ==="
fetch "$REL/$ISO_NAME" android.iso 900000000 \
  || fetch "https://sourceforge.net/projects/android-x86/files/Release%209.0/$ISO_NAME/download" android.iso 900000000

echo "=== 3/4 THS APK ==="
fetch "$REL/$APK_NAME" ths.apk 200000000 \
  || fetch "https://sp.thsi.cn/staticS3/mobileweb-upload-static-server.file/app_6/downloadcenter/$APK_NAME" ths.apk 200000000

echo "=== 4/4 rootfs from ISO (user-space, no mount) ==="
[ -d "$ROOT/.cache/rootfs/system/bin" ] || (cd "$ROOT" && ./30-extract-rootfs.sh)

echo
echo "setup complete. next:"
echo "  ./70-run.sh        # boot Android with KVM: GTK window (your mouse+keyboard) + VNC :1"
echo "  ./80-install-ths.sh  # adb install the THS APK and grab a screenshot"
