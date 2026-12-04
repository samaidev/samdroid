#!/usr/bin/env python3
"""Minimal ISO9660 reader: list files / extract the Android squashfs rootfs.

Written for samdroid verification: works fully in user space (no mount, no root).
Rock Ridge names are recovered via the SUSP 'NM' entries when present.
"""
import sys
import os

SECTOR = 2048


def _u16(b, off):
    return b[off] | (b[off + 1] << 8)


def _u32(b, off):
    return b[off] | (b[off + 1] << 8) | (b[off + 2] << 16) | (b[off + 3] << 24)


class ISO9660:
    def __init__(self, path):
        self.f = open(path, "rb")
        self._find_pvd()

    def _read_sector(self, lba, count=1):
        self.f.seek(lba * SECTOR)
        return self.f.read(SECTOR * count)

    def _find_pvd(self):
        pvd = None
        for lba in range(16, 64):
            sec = self._read_sector(lba)
            if sec[1:6] == b"CD001":
                pvd = sec
                break
        else:
            raise RuntimeError("no ISO9660 PVD found")
        self.pvd = pvd
        root_dr_off = 156
        self.root_extent = _u32(pvd, root_dr_off + 2)
        self.root_size = _u32(pvd, root_dr_off + 10)

    def _parse_dir(self, data):
        entries = []
        off = 0
        while off < len(data):
            rec_len = data[off]
            if rec_len == 0:
                off = (off // SECTOR + 1) * SECTOR
                continue
            rec = data[off:off + rec_len]
            extent = _u32(rec, 2)
            size = _u32(rec, 10)
            flags = rec[25]
            ident_len = rec[32]
            ident = rec[33:33 + ident_len]
            name = self._rockridge_name(rec, ident)
            if name is not None and name not in ("\x00", "\x01"):
                entries.append((name, extent, size, flags))
            off += rec_len
        return entries

    def _rockridge_name(self, rec, ident):
        base = 33 + rec[32]
        if base % 2:
            base += 1
        while base + 4 <= len(rec):
            sig = rec[base:base + 2]
            if sig != b"NM":
                slen = rec[base + 2]
                if slen < 4:
                    break
                base += slen
                continue
            slen = rec[base + 2]
            nm = rec[base + 5:base + slen]
            return nm.decode("utf-8", "replace")
        raw = ident.decode("utf-8", "replace")
        return raw.split(";")[0]

    def walk(self, path="/", extent=None, size=None):
        if extent is None:
            extent, size = self.root_extent, self.root_size
        data = self._read_sector(extent, (size + SECTOR - 1) // SECTOR)
        for name, ext, sz, flags in self._parse_dir(data):
            full = path.rstrip("/") + "/" + name.lstrip("/")
            yield (full, ext, sz, flags)
            if flags & 2:
                if name not in ("\x00", "\x01"):
                    yield from self.walk(full, ext, sz)

    def extract(self, path, dest):
        for name, ext, sz, flags in self.walk():
            if name == path or name.lstrip("/") == path:
                if flags & 2:
                    raise RuntimeError(f"{path} is a directory")
                self.f.seek(ext * SECTOR)
                remaining = sz
                with open(dest, "wb") as out:
                    while remaining:
                        chunk = self.f.read(min(1 << 20, remaining))
                        if not chunk:
                            break
                        out.write(chunk)
                        remaining -= len(chunk)
                return sz
        raise FileNotFoundError(path)


if __name__ == "__main__":
    iso = ISO9660(sys.argv[1])
    cmd = sys.argv[2] if len(sys.argv) > 2 else "list"
    if cmd == "list":
        for name, ext, sz, flags in iso.walk():
            tag = "DIR " if flags & 2 else "FILE"
            print(f"{tag} {sz:>12} {name}")
    elif cmd == "extract":
        out = sys.argv[4] or "extracted.bin"
        got = iso.extract(sys.argv[3], out)
        print(f"extracted {got} bytes -> {out}")
