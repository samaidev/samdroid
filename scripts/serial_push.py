#!/usr/bin/env python3
"""serial_push.py — push a local file into the Android VM through the
serial console using base64 chunks (no adb needed).

Usage: serial_push.py <sock> <local_file> <remote_path> [capture_log]
Sends: base64 lines in chunks, then decodes remotely.
"""
import socket
import sys
import time
import base64
import os

sock_path, local, remote = sys.argv[1], sys.argv[2], sys.argv[3]
log = sys.argv[4] if len(sys.argv) > 4 else None

data = open(local, "rb").read()
b64 = base64.b64encode(data).decode()

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(3)
s.connect(sock_path)
time.sleep(1)
try:
    s.recv(4096)
except Exception:
    pass

out = []
def cmd(c, wait=1.5):
    s.sendall((c + "\n").encode())
    time.sleep(wait)
    got = b""
    try:
        while True:
            got += s.recv(4096)
    except socket.timeout:
        pass
    out.append(f"$ {c}\n" + got.decode("utf-8", "replace"))

# clean remote target
cmd(f"rm -f {remote}.b64 {remote}")

# stream base64 in 512-char chunks, appending to the b64 file
CH = 512
for i in range(0, len(b64), CH):
    chunk = b64[i:i+CH]
    cmd(f"echo {chunk} >> {remote}.b64", 0.35)

# decode + verify size
cmd(f"base64 -d {remote}.b64 > {remote} 2>/dev/null || toybox base64 -d {remote}.b64 > {remote}", 1.5)
cmd(f"wc -c {remote}", 1)
cmd(f"md5sum {remote} 2>/dev/null || ls -la {remote}", 1)

if log:
    open(log, "w").write("\n".join(out))
print("PUSHED", remote, "bytes:", len(data))
