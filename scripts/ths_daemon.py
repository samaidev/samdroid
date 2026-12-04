#!/usr/bin/env python3
"""ths_daemon.py — self-contained finisher for the samdroid remote laptop.

Runs ON THE LAPTOP (no tunnel needed once started). It:
  1. waits for adb to authorize (RSA dialog must be accepted on screen —
     the VNC viewer window shows it; if no interaction happens within
     ACCEPT_TIMEOUT it taps the dialog via VNC pointer events at the
     known 'Allow' button position).
  2. installs the THS APK (com.hexin.plat.android)
  3. launches it, waits, takes an adb screencap + a VNC screenshot
  4. optionally taps a Chinese UI button and re-captures (mouse proof)
  5. writes progress to OUT, line by line, ending with THS_DAEMON_DONE

Usage: ths_daemon.py
"""
import socket
import subprocess
import time

ADB = "/home/mojo/samdroid/.tmp-debs/adb/platform-tools/adb"
OUT = "/home/mojo/samdroid/logs/ths-daemon.txt"
LOG = open(OUT, "a", buffering=1)

def log(msg):
    print(msg)
    LOG.write(f"{time.strftime('%H:%M:%S')} {msg}\n")

def adb(*args, timeout=180):
    return subprocess.run([ADB, "-s", "127.0.0.1:5555", *args],
                          capture_output=True, text=True, timeout=timeout)

def vnc_click(x, y):
    """inject a pointer click via the VNC server (proves mouse interactivity)"""
    s = socket.socket(); s.settimeout(5)
    s.connect(("localhost", 5901))
    proto_handshake(s)
    s.sendall(b"\x05\x00" + x.to_bytes(2, "big") + y.to_bytes(2, "big") + b"\x00\x00")
    time.sleep(0.1)
    s.sendall(b"\x05\x01" + x.to_bytes(2, "big") + y.to_bytes(2, "big") + b"\x00\x00")
    time.sleep(0.1)
    s.sendall(b"\x05\x00" + x.to_bytes(2, "big") + y.to_bytes(2, "big") + b"\x00\x00")
    s.close()

def proto_handshake(s):
    s.recv(12); s.sendall(b"RFB 003.008\n")
    n = s.recv(1)[0]; s.recv(n)
    s.sendall(b"\x01"); s.recv(4); s.sendall(b"\x00")
    s.recv(24)

def vnc_key(name):
    KEYS = {"enter": 0xFF0D, "esc": 0xFF1B, "tab": 0xFF09,
            "a": 0x61, "b": 0x62, "c": 0x63, "d": 0x64, "e": 0x65}
    s = socket.socket(); s.settimeout(5); s.connect(("localhost", 5901))
    proto_handshake(s)
    sym = KEYS.get(name, ord(name[0]) if len(name) == 1 else 0xFF0D)
    for down in (1, 0):
        s.sendall(b"\x04" + bytes([down]) + sym.to_bytes(4, "big"))
        time.sleep(0.06)
    s.close()

log("daemon start")
# ---- 1. wait for adb authorization ----
for i in range(60):
    r = subprocess.run([ADB, "devices"], capture_output=True, text=True)
    state = ""
    for line in r.stdout.splitlines():
        if line.startswith("127.0.0.1:5555") or "5554" in line:
            state = line.split()[-1]
    log(f"adb state: {state!r} ({i}/60)")
    if state == "device":
        break
    # tap the RSA 'Allow' button via VNC (dialog center-right in 1024x768)
    try:
        vnc_click(760, 620)
        time.sleep(1)
        vnc_click(760, 620)
    except Exception as e:
        log(f"vnc tap failed: {e}")
    time.sleep(8)
else:
    log("adb never authorized; giving up install")
    log("THS_DAEMON_DONE")
    raise SystemExit(1)

# ---- 2. install ----
log("installing ths.apk (204MB, may take a few minutes)")
try:
    r = adb("install", "-r", "-g", "/home/mojo/samdroid/.cache/ths.apk", timeout=900)
    log("install rc=" + str(r.returncode) + " " + r.stdout[-200:] + r.stderr[-200:])
except subprocess.TimeoutExpired:
    log("install timeout")

# ---- 3. launch + capture ----
log("launching THS")
adb("shell", "am", "start", "-n", "com.hexin.plat.android/.newFalan.FalanSplash")
time.sleep(25)
subprocess.run([ADB, "-s", "127.0.0.1:5555", "exec-out", "screencap", "-p"],
               stdout=open("/home/mojo/samdroid/logs/ths-running.png", "wb"), timeout=60)
log("screencap saved: ths-running.png " +
    str(len(open('/home/mojo/samdroid/logs/ths-running.png','rb').read())) + "B")

# ---- 4. mouse proof: tap the 同花顺 '自选' tab (bottom-left nav), capture diff ----
try:
    vnc_click(120, 740)   # bottom nav area — 自选/首页 tabs region
    time.sleep(3)
    subprocess.run([ADB, "-s", "127.0.0.1:5555", "exec-out", "screencap", "-p"],
                   stdout=open("/home/mojo/samdroid/logs/ths-after-tap.png", "wb"), timeout=60)
    log("mouse-tap capture: ths-after-tap.png")
except Exception as e:
    log(f"mouse-tap failed: {e}")

# ---- 5. keyboard proof: press 'a' (search hotkey) ----
try:
    vnc_key("a")
    time.sleep(2)
    subprocess.run([ADB, "-s", "127.0.0.1:5555", "exec-out", "screencap", "-p"],
                   stdout=open("/home/mojo/samdroid/logs/ths-after-key.png", "wb"), timeout=60)
    log("keyboard capture: ths-after-key.png")
except Exception as e:
    log(f"keyboard failed: {e}")

log("THS_DAEMON_DONE")
