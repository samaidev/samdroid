#!/usr/bin/env python3
"""mini_vnc_viewer.py — a tiny GTK3 VNC viewer for the samdroid Android VM.

Runs on the host laptop itself: python3 scripts/mini_vnc_viewer.py [host] [port]
Gives the user a real window — physical mouse clicks and keyboard input control
Android directly. Stdlib + PyGObject only (no cairo/gi-cairo needed: frames go
through Gdk.Pixbuf + Gtk.Image).

Protocol: RFB 3.8, None auth, force 32bpp BGRA + raw-only encoding.
"""
import socket
import struct
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, GLib, Gdk, GdkPixbuf


class RFB:
    def __init__(self, host, port):
        self.s = socket.create_connection((host, port), timeout=10)
        self.s.settimeout(10)
        self.s.recv(12)
        self.s.sendall(b"RFB 003.008\n")
        n = self.s.recv(1)[0]
        self.s.recv(n)
        self.s.sendall(struct.pack(">B", 1))
        self.s.recv(4)
        self.s.sendall(struct.pack(">B", 0))  # ClientInit
        si = self._rx(24)
        self.w, self.h = struct.unpack(">HH", si[:4])
        self.s.sendall(struct.pack(">B3sBBBBHHHBBB3s", 0, b"\0\0\0", 32, 24, 0, 1,
                                   255, 255, 255, 0, 8, 16, b"\0\0\0"))
        self.s.sendall(struct.pack(">BBH", 2, 0, 1) + struct.pack(">i", 0))  # raw only
        self.s.settimeout(0.2)
        self.frame = bytearray(self.w * self.h * 4)  # BGRA

    def _rx(self, n):
        buf = b""
        while len(buf) < n:
            c = self.s.recv(n - len(buf))
            if not c:
                raise ConnectionError("vnc closed")
            buf += c
        return buf

    # ---- input ----
    def pointer(self, x, y, buttons):
        self.s.sendall(struct.pack(">BBHHH", 5, buttons, x, y, 0))

    def key(self, keysym, down):
        self.s.sendall(struct.pack(">BBII", 4, 1 if down else 0, keysym & 0xFFFFFFFF, 0))

    # ---- frame ----
    def poll(self):
        try:
            self.s.sendall(struct.pack(">BBHHHH", 3, 0, 0, 0, self.w, self.h))
        except OSError:
            return False
        hdr = b""
        deadline = time.time() + 2.0
        while len(hdr) < 4 and time.time() < deadline:
            try:
                hdr += self.s.recv(4 - len(hdr))
            except socket.timeout:
                pass
            except OSError:
                return False
        if len(hdr) < 4 or hdr[0] != 0:
            return False
        nrect = struct.unpack(">H", hdr[2:4])[0]
        got = 0
        updated = False
        while got < nrect:
            h = self._rx_timeout(12, deadline)
            if h is None:
                return updated
            x, y, rw, rh = struct.unpack(">HHHH", h[:8])
            enc = struct.unpack(">i", h[8:12])[0]
            if enc != 0:
                return updated
            data = self._rx_timeout(rw * rh * 4, deadline)
            if data is None:
                return updated
            got += 1
            row = rw * 4
            for j in range(rh):
                off = ((y + j) * self.w + x) * 4
                self.frame[off:off + row] = data[j * row:(j + 1) * row]
            updated = True
        return updated

    def _rx_timeout(self, n, deadline):
        buf = b""
        while len(buf) < n:
            if time.time() > deadline:
                return None
            try:
                c = self.s.recv(min(65536, n - len(buf)))
                if not c:
                    return None
                buf += c
            except socket.timeout:
                continue
            except OSError:
                return None
        return buf


class Viewer(Gtk.Window):
    def __init__(self, host, port):
        super().__init__(title=f"SamDroid — Android VM (VNC {host}:{port})")
        self.rfb = RFB(host, port)
        self.w, self.h = self.rfb.w, self.rfb.h
        self.set_default_size(self.w, self.h)
        self.connect("destroy", Gtk.main_quit)

        self.img = Gtk.Image()
        self.add(self.img)
        # window-level input (Image widgets can't grab focus reliably)
        self.set_events(Gdk.EventMask.BUTTON_PRESS_MASK |
                        Gdk.EventMask.BUTTON_RELEASE_MASK |
                        Gdk.EventMask.POINTER_MOTION_MASK |
                        Gdk.EventMask.KEY_PRESS_MASK |
                        Gdk.EventMask.KEY_RELEASE_MASK)
        self.connect("button-press-event", self.on_btn)
        self.connect("button-release-event", self.on_btn)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("key-press-event", self.on_key)
        self.connect("key-release-event", self.on_key)
        self.set_can_focus(True)

        self.buttons = 0
        self.show_all()
        GLib.timeout_add(150, self.tick)

    def tick(self):
        ok = False
        try:
            ok = self.rfb.poll()
        except (ConnectionError, OSError):
            pass
        if ok:
            # BGRA → RGBA: swap B and R planes via C-speed slice assignment
            out = bytearray(self.rfb.frame)
            out[0::4] = self.rfb.frame[2::4]
            out[2::4] = self.rfb.frame[0::4]
            pb = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes(bytes(out)), GdkPixbuf.Colorspace.RGB,
                                                 True, 8, self.w, self.h, self.w * 4)
            self.img.set_from_pixbuf(pb)
        return True

    # ---- input events → VNC ----
    def on_btn(self, w, ev):
        x, y = int(ev.x), int(ev.y)
        bit = {1: 1, 2: 2, 3: 4}.get(ev.button, 0)
        if ev.type == Gdk.EventType.BUTTON_PRESS:
            self.buttons |= bit
        elif ev.type == Gdk.EventType.BUTTON_RELEASE:
            self.buttons &= ~bit
        self.rfb.pointer(x, y, self.buttons)

    def on_motion(self, w, ev):
        self.rfb.pointer(int(ev.x), int(ev.y), self.buttons)

    def on_key(self, w, ev):
        # GDK keyval IS an X keysym — exactly what VNC wants
        self.rfb.key(ev.keyval, ev.type == Gdk.EventType.KEY_PRESS)
        return True


if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "localhost"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5901
    Viewer(host, port)
    Gtk.main()
