#!/usr/bin/env python3
"""fb_dump.py — pull /dev/graphics/fb0 raw content via serial console base64
and rebuild it as PNG (800x600 RGB565). Output: logs/fb0.png."""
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

log = open("/home/mojo/samdroid/logs/fb0.log", "w", buffering=1)

def cmd(c, wait=4):
    s.sendall((c + "\n").encode())
    t = time.time()
    out = b""
    idle = 0
    while time.time() < t + wait and idle < 4:
        try:
            chunk = s.recv(65536)
            if chunk:
                out += chunk
                idle = 0
            else:
                idle += 1
        except socket.timeout:
            idle += 1
    return out.decode("utf-8", "replace")

log.write(cmd("cat /sys/class/graphics/fb0/virtual_size"))
log.write("fb0 base64 transfer start\n")
s.sendall(b"gzip -c /dev/graphics/fb0 > /data/local/tmp/fb0.gz && ls -la /data/local/tmp/fb0.gz\n")
time.sleep(6)
log.write(cmd("echo GZ_READY"))
log.write("fb0.gz base64 transfer start\n")
s.sendall(b"base64 /data/local/tmp/fb0.gz; echo B64_END\n")
buf = b""
t = time.time()
idle = 0
while time.time() < t + 600:
    if b"B64_END" in buf and idle >= 3:
        break
    try:
        chunk = s.recv(65536)
        if chunk:
            buf += chunk
            idle = 0
        else:
            idle += 1
    except socket.timeout:
        idle += 1

log.write(f"raw serial bytes: {len(buf)}\n")
# first line echoes the command; b64 lines follow; last line is wc output
lines = buf.decode("utf-8", "replace").splitlines()
b64parts = []
end_seen = any("B64_END" in ln for ln in lines)
for ln in lines:
    t2 = ln.strip()
    if "B64_END" in t2:
        t2 = t2.replace("B64_END", "")
    if t2 and all(ch.isalnum() or ch in "+/=" for ch in t2) and not t2.isdigit():
        b64parts.append(t2)
data = "".join(b64parts)
log.write(f"end_seen: {end_seen}\n")
log.write(f"b64 chars: {len(data)}\n")
try:
    import zlib as _zl
    comp = base64.b64decode(data + "=" * (-len(data) % 4))
    open("/home/mojo/samdroid/logs/fb0.gz.b64", "w").write(data)
    d = _zl.decompressobj(31)
    raw = d.decompress(comp)
    log.write(f"gz size: {len(comp)} raw: {len(raw)}\n")
    log.write(f"decoded: {len(raw)} bytes\n")
    open("/home/mojo/samdroid/logs/fb0.raw", "wb").write(raw)
    # rebuild RGB565 800x600
    import struct
    w, h = 800, 600
    need = w * h * 2
    if len(raw) >= need:
        px = bytearray(w * h * 3)
        for i in range(w * h):
            v = struct.unpack_from("<H", raw, i * 2)[0]
            r = ((v >> 11) & 0x1F) * 255 // 31
            g = ((v >> 5) & 0x3F) * 255 // 63
            b = (v & 0x1F) * 255 // 31
            px[i * 3] = r
            px[i * 3 + 1] = g
            px[i * 3 + 2] = b
        from PIL import Image
        im = Image.frombytes("RGB", (w, h), bytes(px))
        im.save("/home/z/my-project/samdroid/logs/fb0.png")
        im.save("/home/mojo/samdroid/logs/fb0.png")
        log.write("FB0_PNG_SAVED\n")
    else:
        log.write(f"short dump: {len(raw)} < {need}\n")
except Exception as e:
    log.write(f"decode fail: {e}\n")
log.write("FB0_DUMP_DONE\n")
