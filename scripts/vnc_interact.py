#!/usr/bin/env python3
"""vnc_interact.py — RFB client that can LOOK (screenshot) and TOUCH (click / type).

Used by samdroid to prove mouse+keyboard interactivity of the QEMU Android VM:
  vnc_interact.py shot <host> <port> out.png
  vnc_interact.py click <host> <port> X Y
  vnc_interact.py key <host> <port> <keysym-name,...>   e.g. enter, a, shift-a, tab
  vnc_interact.py type <host> <port> "some text"
  vnc_interact.py drag <host> <port> X1 Y1 X2 Y2
Pure stdlib; no external VNC client needed.
"""
import socket
import struct
import sys
import time

KEYSYM = {
    "enter": 0xFF0D, "backspace": 0xFF08, "tab": 0xFF09, "esc": 0xFF1B,
    "space": 0x0020, "up": 0xFF52, "down": 0xFF54, "left": 0xFF50, "right": 0xFF53,
    "home": 0xFF50, "end": 0xFF57, "del": 0xFFFF,
}


def keysym_for(name):
    if name in KEYSYM:
        return KEYSYM[name]
    if name.startswith("shift-") or name.startswith("ctrl-") or name.startswith("alt-"):
        mod, base = name.split("-", 1)
        if mod == "shift":
            return ord(base.upper()) if len(base) == 1 else KEYSYM.get(base)
    if len(name) == 1:
        return ord(name)
    raise KeyError(name)


class VNC:
    def __init__(self, host, port):
        self.s = socket.create_connection((host, port), timeout=15)
        self.s.settimeout(15)
        self.banner = self._rx(12)
        self.s.sendall(b"RFB 003.008\n")
        n = self._rx(1)[0]
        types = self._rx(n)
        assert 1 in types, f"no None-auth offered: {types}"
        self.s.sendall(struct.pack(">B", 1))
        self._rx(4)  # SecurityResult (3.8 sends it)
        self.s.sendall(struct.pack(">B", 0))  # ClientInit: exclusive=0
        si = self._rx(24)
        self.w, self.h = struct.unpack(">HH", si[:4])
        # Force 32bpp BGRA little-endian + true-colour, then raw-only encodings
        self.s.sendall(struct.pack(">B3sBBBBHHHBBB3s", 0, b"\x00\x00\x00", 32, 24,
                                   0, 1, 255, 255, 255, 0, 8, 16, b"\x00\x00\x00"))
        self.s.sendall(struct.pack(">BxH", 2, 1) + struct.pack(">i", 0))  # SetEncodings: raw
        self.name_len = struct.unpack(">H", si[20:22])[0]
        self.name = self._rx(self.name_len).decode("utf-8", "replace")
        # extra greeting some servers send (e.g. 'QEMU' over serial-mux setups)
        self.s.settimeout(0.5)
        try:
            self.s.recv(4096)
        except socket.timeout:
            pass
        self.s.settimeout(15)

    def _rx(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("vnc closed")
            buf += chunk
        return buf

    # ---- input (this is what proves mouse+keyboard work) ----
    def pointer(self, x, y, button=0):
        mask = {"left": 1, "mid": 2, "right": 4}.get(button, button)
        self.s.sendall(struct.pack(">BBHHH", 5, mask, x, y, 0))

    def click(self, x, y):
        self.pointer(x, y, 0)
        self.pointer(x, y, 1)
        time.sleep(0.08)
        self.pointer(x, y, 0)

    def key(self, sym, down):
        self.s.sendall(struct.pack(">BBII", 4, 1 if down else 0, sym, 0))

    def tap_key(self, name):
        sym = keysym_for(name)
        self.key(sym, True)
        time.sleep(0.05)
        self.key(sym, False)

    def type_text(self, text):
        for ch in text:
            if ch == " ":
                self.tap_key("space")
            elif ch == "\n":
                self.tap_key("enter")
            else:
                self.tap_key(ch)
            time.sleep(0.05)

    # ---- screen ----
    def framebuffer(self):
        self.s.sendall(struct.pack(">BBHHHH", 3, 0, 0, 0, self.w, self.h))
        time.sleep(1.0)
        self.s.settimeout(6)
        raw = b""
        try:
            while True:
                c = self.s.recv(65536)
                if not c:
                    break
                raw += c
                # header says how much to expect; keep reading until we have all
                if len(raw) >= 4 and raw[0] == 0:
                    nrect = struct.unpack(">H", raw[2:4])[0]
                    need = self._update_size(raw, nrect)
                    if need and len(raw) >= need:
                        break
        except socket.timeout:
            pass
        self.s.settimeout(15)
        if len(raw) < 4 or raw[0] != 0:
            raise RuntimeError(f"no framebuffer update (got {len(raw)}B, head={raw[:8].hex() if raw else '-'})")
        nrect = struct.unpack(">H", raw[2:4])[0]
        off = 4
        rects = []
        for _ in range(nrect):
            x, y, rw, rh = struct.unpack(">HHHH", raw[off:off + 8])
            enc = struct.unpack(">i", raw[off + 8:off + 12])[0]
            off += 12
            size = rw * rh * 4 if enc == 0 else 0
            rects.append((x, y, rw, rh, enc, off, size))
            off += size
        return rects, raw

    def _update_size(self, raw, nrect):
        """total bytes a FramebufferUpdate will occupy, or None if header not complete"""
        off = 4
        try:
            for _ in range(nrect):
                if off + 12 > len(raw):
                    return None
                rw, rh = struct.unpack(">HH", raw[off + 4:off + 8])
                enc = struct.unpack(">i", raw[off + 8:off + 12])[0]
                off += 12
                if enc != 0:
                    return None  # non-raw: bail, caller parses what it can
                off += rw * rh * 4
            return off
        except struct.error:
            return None

    def shot(self, out_png):
        from PIL import Image
        rects, raw = self.framebuffer()
        canvas = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 255))
        got = 0
        for x, y, rw, rh, enc, off, size in rects:
            if enc == 0 and size and off + size <= len(raw):
                im = Image.frombytes("RGBA", (rw, rh), raw[off:off + size], "raw", "BGRA")
                canvas.paste(im, (x, y))
                got += 1
        canvas.convert("RGB").save(out_png)
        return got

    def size_diff(self, other_png):
        from PIL import Image, ImageChops
        rects, raw = self.framebuffer()
        canvas = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 255))
        for x, y, rw, rh, enc, off, size in rects:
            if enc == 0 and size and off + size <= len(raw):
                im = Image.frombytes("RGBA", (rw, rh), raw[off:off + size], "raw", "BGRA")
                canvas.paste(im, (x, y))
        a = canvas.convert("L")
        b = Image.open(other_png).convert("L").resize(a.size)
        bbox = ImageChops.difference(a, b).getbbox()
        return bbox


def main():
    cmd, host, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
    v = VNC(host, port)
    if cmd == "shot":
        n = v.shot(sys.argv[4])
        print(f"saved {sys.argv[4]} ({v.w}x{v.h}, {n} raw rects)")
    elif cmd == "click":
        v.click(int(sys.argv[4]), int(sys.argv[5]))
        print("clicked")
    elif cmd == "key":
        for k in sys.argv[4].split(","):
            v.tap_key(k)
            time.sleep(0.1)
        print(f"typed keys {sys.argv[4]}")
    elif cmd == "type":
        v.type_text(sys.argv[4])
        print("typed text")
    elif cmd == "drag":
        x1, y1, x2, y2 = map(int, sys.argv[4:8])
        steps = 12
        v.pointer(x1, y1, 1)
        for i in range(1, steps + 1):
            v.pointer(x1 + (x2 - x1) * i // steps, y1 + (y2 - y1) * i // steps, 1)
            time.sleep(0.03)
        v.pointer(x2, y2, 0)
        print("dragged")
    else:
        raise SystemExit(f"unknown cmd {cmd}")


if __name__ == "__main__":
    main()
