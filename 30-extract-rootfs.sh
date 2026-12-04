#!/usr/bin/env bash
# 30-extract-rootfs.sh — turn the ISO into a usable Android rootfs tree,
# 100% in user space: no mount, no loop device, no root.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
CACHE="$ROOT/.cache"
DEBS="$ROOT/.tmp-debs"
ISO="$CACHE/android.iso"
OUT="$CACHE/rootfs"
PY="$ROOT/scripts"

[ -s "$ISO" ] || { echo "ISO missing at $ISO" >&2; exit 1; }

echo "[30-extract-rootfs] 1/4 — extract system.sfs + ramdisk.img from the ISO"
python3 "$PY/iso_extract.py" "$ISO" extract /system.sfs   "$CACHE/system.sfs"
python3 "$PY/iso_extract.py" "$ISO" extract /ramdisk.img "$CACHE/ramdisk.img"
python3 "$PY/iso_extract.py" "$ISO" extract /initrd.img  "$CACHE/initrd.img"

echo "[30-extract-rootfs] 2/4 — unsquash system.sfs → system.img (ext2)"
UNSQUASH="$DEBS/usr/bin/unsquashfs"
[ -x "$UNSQUASH" ] || UNSQUASH="$DEBS/unsquashfs"
rm -rf "$CACHE/sfs2"
"$UNSQUASH" -no-progress -d "$CACHE/sfs2" "$CACHE/system.sfs" >/dev/null

echo "[30-extract-rootfs] 3/4 — unpack ramdisk (init, rc files) → rootfs/"
rm -rf "$OUT"
mkdir -p "$OUT/system"
python3 "$PY/cpio_extract.py" "$CACHE/ramdisk.img" "$OUT"

echo "[30-extract-rootfs] 4/4 — debugfs rdump system.img → rootfs/system/"
DBG="$DEBS/usr/sbin/debugfs"
[ -x "$DBG" ] || DBG="$DEBS/sbin/debugfs"
export LD_LIBRARY_PATH="$DEBS/lib/x86_64-linux-gnu:$DEBS/usr/lib/x86_64-linux-gnu"
"$DBG" -R "rdump / $OUT/system" "$CACHE/sfs2/system.img" 2>&1 | grep -v 'Operation not permitted' || true

fail=0
for f in "$OUT/init" \
         "$OUT/system/bin/sh" "$OUT/system/bin/toybox" "$OUT/system/bin/linker64" \
         "$OUT/system/bin/app_process" "$OUT/system/build.prop" \
         "$OUT/init.rc" "$OUT/sepolicy"; do
    if [ -e "$f" ]; then echo "  ✓ ${f#$OUT/}"; else echo "  ✗ MISSING ${f#$OUT/}"; fail=1; fi
done
du -sh "$OUT"
[ "$fail" = 0 ] && echo "[30-extract-rootfs] OK — rootfs ready at $OUT" \
                || { echo "[30-extract-rootfs] incomplete" >&2; exit 1; }

rm -rf "$CACHE/sfs2" "$CACHE/system.sfs"
echo "[30-extract-rootfs] intermediates cleaned; ISO kept for ./40-boot-qemu.sh"
