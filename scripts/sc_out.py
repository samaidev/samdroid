#!/usr/bin/env python3
"""sc_out.py — unblank fb, screencap, and pull the PNG out over the serial
console as base64; decode to logs/sc.png on the laptop."""
import base64
import socket
import time

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(1)
s.connect("/tmp/android-serial.sock")
time.sleep(2)
try:
    s.recv(8192)
except Exception:
    pass

log = open("/home/mojo/samdroid/logs/sc-out.log", "w", buffering=1)

def cmd(c, wait=4):
    s.sendall((c + "\n").encode())
    t = time.time()
    out = b""
    while time.time() < t + wait:
        try:
            out += s.recv(65536)
        except socket.timeout:
            pass
    return out.decode("utf-8", "replace")

log.write(cmd("echo 0 > /sys/class/graphics/fb0/blank && echo UNBLANKED"))
log.write(cmd("getprop init.svc.bootanim\n"))
log.write("screencap...\n")
log.write(cmd("screencap -p /data/local/tmp/sc.png", 20))
log.write(cmd("ls -la /data/local/tmp/sc.png"))

# base64 dump — collect until we've seen the prompt return after the data
log.write("b64 transfer start\n")
s.sendall(b"base64 /data/local/tmp/sc.png\n")
buf = b""
t = time.time()
idle = 0
while time.time() < t + 120 and idle < 2:
    try:
        chunk = s.recv(65536)
        if chunk:
            buf += chunk
            idle = 0
        else:
            idle += 1
    except socket.timeout:
        idle += 1

log.write(f"b64 raw bytes: {len(buf)}\n")
lines = []
for ln in buf.decode("utf-8", "replace").splitlines():
    t2 = ln.strip()
    if len(t2) >= 60 and all(c.isalnum() or c in "+/=" for c in t2):
        lines.append(t2)
data = "".join(lines)
log.write(f"b64 clean chars: {len(data)}\n")
try:
    png = base64.b64decode(data + "=" * (-len(data) % 4))
    open("/home/mojo/samdroid/logs/sc.png", "wb").write(png)
    log.write(f"PNG saved: {len(png)} bytes\n")
except Exception as e:
    log.write(f"decode fail: {e}\n")
log.write("SC_OUT_DONE\n")
