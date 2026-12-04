#!/usr/bin/env python3
"""serial_run.py — run shell commands on the Android serial console and
capture output to a file. Robust one-shot runner.

Usage: serial_run.py <sock> <outfile> "cmd1" "cmd2" ...
Sends each command, waits, collects output, writes decoded text to outfile.
"""
import socket
import sys
import time

sock, out = sys.argv[1], sys.argv[2]
cmds = sys.argv[3:]

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(2)
s.connect(sock)
time.sleep(1)
try:
    s.recv(4096)  # drain banner
except socket.timeout:
    pass

buf = []
for c in cmds:
    s.sendall((c + "\n").encode())
    time.sleep(2.5)
    got = b""
    try:
        while True:
            got += s.recv(4096)
    except socket.timeout:
        pass
    buf.append(f"$ {c}\n" + got.decode("utf-8", "replace"))

open(out, "w").write("\n".join(buf))
print("WROTE", out)
