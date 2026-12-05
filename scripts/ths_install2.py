#!/usr/bin/env python3
"""ths_install2.py — install the injected THS APK and launch it, all via the
serial root shell. Logs to logs/ths-install2.txt, ends with INSTALL_PHASE_DONE.
"""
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

log = open("/home/mojo/samdroid/logs/ths-install2.txt", "w", buffering=1)

def run(cmd, total_wait, prompt="console:"):
    log.write(f"$ {cmd}\n")
    s.sendall((cmd + "\n").encode())
    buf = b""
    t0 = time.time()
    idle = 0
    while time.time() - t0 < total_wait and idle < 4:
        try:
            chunk = s.recv(65536)
            if chunk:
                buf += chunk
                idle = 0
            else:
                idle += 1
        except socket.timeout:
            idle += 1
        # stop early if prompt returned (command finished)
        if idle >= 1 and buf.rstrip().endswith(b"#") and len(buf) > len(cmd):
            break
    out = buf.decode("utf-8", "replace")
    log.write(out + "\n")
    log.flush()
    return out

run("ls -la /data/local/tmp/ths.apk", 8)
out = run("pm install -r /data/local/tmp/ths.apk", 600)
log.write("INSTALL_RC_SEARCH: Success=%d Failure=%d\n" %
          (out.count("Success"), out.count("Failure")))
run("pm list packages | grep -i hexin", 10)
run("monkey -p com.hexin.plat.android -c android.intent.category.LAUNCHER 1", 20)
run("sleep 25", 30)
run("am start -n com.hexin.plat.android/.newFalan.FalanSplash", 15)
run("dumpsys window | grep mCurrentFocus", 10)
run("screencap -p /data/local/tmp/ths-running.png", 30)
run("ls -la /data/local/tmp/ths-running.png", 8)
log.write("INSTALL_PHASE_DONE\n")
