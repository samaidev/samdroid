#!/usr/bin/env python3
"""ths_serial_install.py — install THS via the Android serial root shell.

No adb needed at all: the guest (user-mode NAT) downloads the APK from the
GitHub release with busybox wget, installs with pm, launches with am, and
screencaps to /sdcard. All output lands in logs/ths-serial.txt.
"""
import socket
import sys
import time

sock = "/tmp/android-serial.sock"
out = "/home/mojo/samdroid/logs/ths-serial.txt"

CMDS = [
    "mkdir -p /sdcard/samdroid",
    "cd /sdcard/samdroid && (busybox wget -q -O ths.apk "
    "https://github.com/samaidev/samdroid/releases/download/v0.2-assets/"
    "ths_android_V11_67_01.apk || echo DL_FAIL)",
    "ls -la /sdcard/samdroid/ths.apk",
    "pm install -r /sdcard/samdroid/ths.apk",
    "pm list packages | grep -i hexin",
    "am start -n com.hexin.plat.android/.newFalan.FalanSplash",
    "sleep 20",
    "screencap -p /sdcard/samdroid/ths-running.png",
    "ls -la /sdcard/samdroid/*.png",
    "echo SERIAL_INSTALL_DONE",
]

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(2)
s.connect(sock)
time.sleep(1)
try:
    s.recv(4096)
except socket.timeout:
    pass

log = open(out, "w", buffering=1)
for c in CMDS:
    log.write(f"$ {c}\n")
    s.sendall((c + "\n").encode())
    got = b""
    deadline = time.time() + 30 if "wget" in c else time.time() + 8
    while time.time() < deadline:
        try:
            got += s.recv(4096)
        except socket.timeout:
            pass
    log.write(got.decode("utf-8", "replace") + "\n")
    print(c, "->", len(got), "bytes")
log.write("DRIVER_EXIT\n")
log.close()
