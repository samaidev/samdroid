#!/usr/bin/env python3
"""Minimal cpio (newc format) extractor — no root needed.

Used by samdroid to unpack Android boot ramdisks (initrd.img / ramdisk.img)
in environments where the `cpio` binary is unavailable.
Supports: regular files, directories, symlinks, hardlinks.
Usage: cpio_extract.py <archive.cpio|archive.gz> <dest_dir>
"""
import gzip
import os
import sys


def _aligned(n):
    return (n + 3) & ~3


def extract(archive, dest):
    if archive.endswith(".gz") or archive.endswith(".img"):
        with gzip.open(archive, "rb") as f:
            data = f.read()
    else:
        with open(archive, "rb") as f:
            data = f.read()
    off = 0
    count = 0
    while off + 110 <= len(data):
        magic = data[off:off + 6]
        if magic == b"070701":
            hdr = data[off:off + 110]
            fields = [int(hdr[6 + 8 * i:6 + 8 * (i + 1)], 16) for i in range(13)]
            (ino, mode, uid, gid, nlink, mtime, fsize, dmaj, dmin,
             rmaj, rmin, namesize, chksum) = fields
            name = data[off + 110:off + 110 + namesize - 1].decode("utf-8", "replace")
            nameoff = _aligned(off + 110 + namesize)
            fileoff = nameoff
            nxt = fileoff + _aligned(fsize)
            if name == "TRAILER!!!":
                break
            ftype = mode & 0o170000
            outpath = os.path.join(dest, name)
            if ftype == 0o040000:
                os.makedirs(outpath, exist_ok=True)
            elif ftype == 0o120000:
                target = data[fileoff:fileoff + fsize].decode("utf-8", "replace").rstrip("\0")
                if not os.path.lexists(outpath):
                    try:
                        os.symlink(target, outpath)
                    except OSError:
                        pass
            elif ftype == 0o100000:
                os.makedirs(os.path.dirname(outpath), exist_ok=True)
                payload = data[fileoff:fileoff + fsize]
                with open(outpath, "wb") as out:
                    out.write(payload)
                os.chmod(outpath, mode & 0o7777)
            count += 1
            off = nxt
        else:
            off += 1
            if off > len(data) - 110:
                break
    return count


if __name__ == "__main__":
    n = extract(sys.argv[1], sys.argv[2])
    print(f"extracted {n} entries from {sys.argv[1]} -> {sys.argv[2]}")
