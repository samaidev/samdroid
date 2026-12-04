#!/usr/bin/env python3
"""serial_drive.py — watch the Android installer's serial console (unix socket)
and automatically answer its prompts. Reads everything, logs to a file, sends
'y'+Enter when the confirmation dialog appears.

Usage: serial_drive.py <sock> <logfile> [--auto-install]
Detects: "Are you sure to do so?" → y/Enter
         "Do you want to start..." → y/Enter (GRUB question etc.)
Exits when 'Rebooting' or socket closes, or after --timeout seconds.
"""
import socket
import sys
import time

sock_path = sys.argv[1]
log_path = sys.argv[2]
timeout = 900
for a in sys.argv[3:]:
    if a.startswith("--timeout="):
        timeout = int(a.split("=")[1])

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(2)
s.connect(sock_path)
s.settimeout(1)

buf = b""
log = open(log_path, "ab")
start = time.time()
answered = set()
done = False
idle_deadline = start + 12  # blind-confirm fallback: installer waits on a dialog
                            # that may have been printed before we connected

while time.time() - start < timeout and not done:
    try:
        chunk = s.recv(4096)
        if not chunk:
            break
        buf += chunk
        log.write(chunk)
        log.flush()
        idle_deadline = time.time() + 12
    except socket.timeout:
        chunk = b""
    text = buf[-2000:].decode("utf-8", "replace")
    def send(line):
        s.sendall((line + "\n").encode())
        time.sleep(0.5)
    if time.time() > idle_deadline and "blind" not in answered:
        answered.add("blind")
        send("y")
        sys.stdout.write("[serial_drive] blind-confirm sent (y)\n")
        sys.stdout.flush()
        time.sleep(2)
        continue
    if "Are you sure to do so" in text and "confirm1" not in answered:
        answered.add("confirm1")
        send("y")
        print("[serial_drive] confirmed erase+install (y)")
    elif "Do you want to start" in text and "startgrub" not in answered:
        answered.add("startgrub")
        send("y")
        print("[serial_drive] confirmed GRUB start (y)")
    elif "Rebooting" in text or "rebooting" in text.lower() and "done" not in answered:
        answered.add("done")
        print("[serial_drive] installer finished; system rebooting")
        done = True
    # progress markers worth echoing
    for marker in ("Formatting", "Installing", "Copying", "Installing GRUB", "Done!"):
        if marker in text and marker not in answered:
            answered.add(marker)
            sys.stdout.write(f"[serial_drive] progress: {marker}\n")
            sys.stdout.flush()

print("[serial_drive] exit after", int(time.time() - start), "s; markers:", sorted(answered))
