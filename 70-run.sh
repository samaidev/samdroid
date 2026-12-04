#!/usr/bin/env bash
# 70-run.sh — boot Android-x86 with KVM acceleration.
#   Desktop hosts (X11/Wayland): opens a GTK window — your physical mouse and
#   keyboard control Android directly.
#   Headless hosts: add --headless, then connect a VNC client to :5901.
# Everything (ISO → disk install → boot from disk) runs inside the window.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEBS="$ROOT/.tmp-debs"
CACHE="$ROOT/.cache"
ISO="$CACHE/android.iso"
DISK="$CACHE/samdroid-data.img"
LOG="$ROOT/logs/android-run.log"
QEMU="$DEBS/qemux/usr/bin/qemu-system-x86_64"
export LD_LIBRARY_PATH="$DEBS/qemux/usr/lib/x86_64-linux-gnu:$DEBS/qemux/lib/x86_64-linux-gnu"
mkdir -p "$ROOT/logs"

[ -s "$ISO" ] || { echo "run ./setup.sh first" >&2; exit 1; }
[ -s "$DISK" ] || truncate -s 8G "$DISK"

ARGS=(-L "$DEBS/qemux/usr/share/qemu"
      -m 2048 -smp 2
      -drive file="$DISK",format=raw,if=virtio
      -netdev user,id=n0,hostfwd=tcp::5555-:5555
      -device e1000,netdev=n0
      -device virtio-gpu-pci  # GPU; falls back to VGA on old qemu
      -usb -device usb-tablet # proper pointer integration for the GTK window
      -boot once=d,menu=off   # first boot: ISO (installer); later boots: disk
      -no-reboot)

if [ -e /dev/kvm ] && [ -w /dev/kvm ]; then
    ARGS+=(-enable-kvm -cpu host); MODE=kvm
else
    MODE=tcg; echo "[run] NOTE: no /dev/kvm — TCG fallback, slow (watchdog may fire)"
fi

if [ "${1:-}" = "--headless" ]; then
    ARGS+=(-display none -vnc :1)
    echo "[run] headless: VNC on :5901 (passwordless, local only)"
else
    ARGS+=(-display gtk,gl=off)
    echo "[run] GTK window: use your mouse & keyboard on Android directly"
fi

echo "[run] mode=$MODE  disk=$DISK"
echo "[run] first boot shows the Android-x86 installer → choose 'Auto Install to specified harddisk' (or run ./80-install-ths.sh which drives it via VNC)"
exec "$QEMU" "${ARGS[@]}" -cdrom "$ISO" -serial file:"$LOG"
