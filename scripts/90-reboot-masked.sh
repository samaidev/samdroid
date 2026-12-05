#!/usr/bin/env bash
# 90-reboot-masked.sh — relaunch the Android-x86 VM with identity masking.
# Base command identical to the session-verified launch, plus:
#   * SMBIOS tables mimicking a Xiaomi MIX 2 (chiron) DMI
# Everything else (disk, serial sock, VNC, ports) unchanged so all existing
# tooling keeps working.
set -euo pipefail
cd /home/mojo/samdroid
export LD_LIBRARY_PATH=$PWD/.tmp-debs/qemux/usr/lib/x86_64-linux-gnu:$PWD/.tmp-debs/qemux/lib/x86_64-linux-gnu

# clean stale sock
rm -f /tmp/android-serial.sock

nohup .tmp-debs/qemux/usr/bin/qemu-system-x86_64 \
  -L .tmp-debs/qemux/usr/share/qemu \
  -enable-kvm -cpu host \
  -m 2048 -smp 2 \
  -drive file=.cache/samdroid-data.img,format=raw,if=virtio \
  -boot c,menu=off \
  -netdev user,id=n0,hostfwd=tcp::5555-:5555 \
  -device e1000,netdev=n0 \
  -usb -device usb-tablet \
  -vga std -display none -vnc :1 \
  -smbios type=1,manufacturer=Xiaomi,product="MIX 2",serial=9123456,version=1.0,sku=chiron,family=Msm8998 \
  -smbios type=2,manufacturer=Xiaomi,product="MIX 2 Mainboard",version=1.0,serial=MB9123456 \
  -smbios type=3,manufacturer=Xiaomi,version=1.0,asset="MIX2-CHIRON" \
  -chardev socket,id=ser0,path=/tmp/android-serial.sock,server=on,wait=off,logfile=logs/qemu-disk.log \
  -serial chardev:ser0 \
  > logs/qemu-stderr.log 2>&1 &

echo "QEMU_PID=$!"
sleep 3
ls -la /tmp/android-serial.sock || echo "sock not yet up"
