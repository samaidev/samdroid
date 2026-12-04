#!/usr/bin/env bash
# 40-boot-qemu.sh — full-system boot of Android-x86 in QEMU (TCG, no KVM needed).
# usage: ./40-boot-qemu.sh              serial log → logs/qemu-boot-serial.log (background)
#        ./40-boot-qemu.sh --vnc        GUI via VNC :1
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEBS="$ROOT/.tmp-debs"
ISO="$ROOT/.cache/android.iso"
LOG="$ROOT/logs/qemu-boot-serial.log"
QEMU="$DEBS/qemux/usr/bin/qemu-system-x86_64"
export LD_LIBRARY_PATH="$DEBS/qemux/usr/lib/x86_64-linux-gnu:$DEBS/qemux/lib/x86_64-linux-gnu"

ARGS=(-L "$DEBS/qemux/usr/share/qemu"
      -cdrom "$ISO"
      -m 2048 -smp 2
      -netdev user,id=n0,hostfwd=tcp::5555-:5555
      -device e1000,netdev=n0
      -no-reboot)

if [ -e /dev/kvm ] && [ -w /dev/kvm ]; then
    ARGS+=(-enable-kvm -cpu host); echo "[qemu] KVM"
else
    echo "[qemu] TCG (no /dev/kvm) — slow but works"
fi

mkdir -p "$ROOT/logs"
case "${1:---bg}" in
  --vnc) exec "$QEMU" "${ARGS[@]}" -display none -vnc :1 -serial file:"$LOG" ;;
  --bg)  rm -f "$LOG"; nohup "$QEMU" "${ARGS[@]}" -display none -serial file:"$LOG" >/dev/null 2>&1 &
         echo "[qemu] pid=$! serial→$LOG" ;;
  *) echo "usage: $0 [--vnc|--bg]"; exit 1 ;;
esac
