#!/usr/bin/env bash
# 10-fetch-tools.sh — fetch every binary samdroid needs into .tmp-debs/, rootless.
# Uses `apt-get download` (works unprivileged) — no system package writes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="$ROOT/.tmp-debs"
mkdir -p "$DEST"; cd "$DEST"
log(){ echo "[10-fetch-tools] $*"; }

# proot + extraction tools
for p in proot libtalloc2 squashfs-tools e2fsprogs libext2fs2t64 libss2 libcom-err2; do
    apt-get download "$p" 2>/dev/null || log "WARN missing $p"
done
for d in *.deb; do dpkg-deb -x "$d" . 2>/dev/null; done
# qemu full-system + roms
for p in qemu-system-x86 qemu-system-common qemu-system-data seabios ipxe-qemu; do
    apt-get download "$p" 2>/dev/null || log "WARN missing $p"
done
for d in qemu-system-x86_*.deb qemu-system-common_*.deb qemu-system-data_*.deb seabios_*.deb ipxe-qemu_*.deb; do
    dpkg-deb -x "$d" ./qemux 2>/dev/null
done
# qemu runtime libs (trixie t64 variants)
for p in libcapstone5 libpmem1 libfdt1 librdmacm1t64 libibverbs1 libslirp0 libvdeplug2t64 \
         libfuse3-4 libaio1t64 liburing2 libndctl6 libdaxctl1 libnl-3-200 libnl-route-3-200 \
         libkmod2 libseccomp2 libpixman-1-0 libglib2.0-0t64; do
    apt-get download "$p" 2>/dev/null || true
done
for d in libcapstone5_*.deb libpmem1_*.deb libfdt1_*.deb librdmacm1t64_*.deb libibverbs1_*.deb \
         libslirp0_*.deb libvdeplug2t64_*.deb libfuse3-4_*.deb libaio1t64_*.deb liburing2_*.deb \
         libndctl6_*.deb libdaxctl1_*.deb libnl-3-200_*.deb libnl-route-3-200_*.deb libkmod2_*.deb \
         libseccomp2_*.deb libpixman-1-0_*.deb libglib2.0-0t64_*.deb; do
    dpkg-deb -x "$d" ./qemux 2>/dev/null
done
# adb (google platform-tools)
if [ ! -x ./adb/platform-tools/adb ]; then
    curl -sL -o /tmp/pt.zip "https://dl.google.com/android/repository/platform-tools-latest-linux.zip"
    unzip -q -o /tmp/pt.zip -d ./adb && rm -f /tmp/pt.zip
fi
# BIOS files into qemu share (so -L single path works)
cp ./qemux/usr/share/seabios/bios-256k.bin ./qemux/usr/share/qemu/ 2>/dev/null || true
cp ./qemux/usr/share/seabios/vgabios-*.bin ./qemux/usr/share/qemu/ 2>/dev/null || true

echo "== versions =="
LD_LIBRARY_PATH="$DEST/usr/lib/x86_64-linux-gnu:$DEST/lib/x86_64-linux-gnu" "$DEST/usr/bin/proot" --version 2>/dev/null | head -1
LD_LIBRARY_PATH="$DEST/qemux/usr/lib/x86_64-linux-gnu:$DEST/qemux/lib/x86_64-linux-gnu" "$DEST/qemux/usr/bin/qemu-system-x86_64" --version 2>/dev/null | head -1
"$DEST/usr/bin/unsquashfs" --version 2>/dev/null | head -1
LD_LIBRARY_PATH="$DEST/lib/x86_64-linux-gnu:$DEST/usr/lib/x86_64-linux-gnu" "$DEST/usr/sbin/debugfs" -V 2>/dev/null | head -1
./adb/platform-tools/adb --version 2>/dev/null | head -1
log "done."
