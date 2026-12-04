#!/usr/bin/env bash
# 50-proot-shell.sh — Android user-space shell under proot, no root.
# Verified working set on a locked-down 5.10 kernel:
#   PROOT_NO_PROCESS_VM=1 PROOT_NO_SECCOMP=1 PROOT_FORCE_KOMPAT=1
# (PROOT_FORCE_KOMPAT is the key on trixie-era proot 5.1.0)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
RFS="$ROOT/.cache/rootfs"
PROOT="$ROOT/.tmp-debs/usr/bin/proot"
export LD_LIBRARY_PATH="$ROOT/.tmp-debs/usr/lib/x86_64-linux-gnu:$ROOT/.tmp-debs/lib/x86_64-linux-gnu"
[ -d "$RFS/system" ] || { echo "run ./30-extract-rootfs.sh first" >&2; exit 1; }

ENVV=(PROOT_NO_PROCESS_VM=1 PROOT_NO_SECCOMP=1 PROOT_FORCE_KOMPAT=1)
B=(-b /proc -b /dev -b /sys)

case "${1:-}" in
  smoke)
    echo "— samdroid proot smoke —"
    env "${ENVV[@]}" "$PROOT" -r "$RFS" "${B[@]}" /system/bin/sh -c 'echo ANDROID_SH_OK; grep ro.build.version.sdk /system/build.prop'
    env "${ENVV[@]}" "$PROOT" -r "$RFS" "${B[@]}" /system/bin/toybox echo TOYBOX_OK
    echo "— THS APK in rootfs —"; ls -la "$RFS/data/local/tmp/ths.apk" 2>/dev/null || echo "(run ./60-install-apk.sh to place)" ;;
  sh|'')
    exec env "${ENVV[@]}" "$PROOT" -r "$RFS" "${B[@]}" -w / /system/bin/sh ;;
  *) echo "usage: $0 [smoke|sh]" >&2; exit 2 ;;
esac
