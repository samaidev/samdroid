#!/usr/bin/env python3
"""resetprop_vm.py — runtime property patcher for the Android-x86 VM.

Patches values directly inside /dev/__properties__/properties_serial
(the flat legacy property area). Every ro.* prop that a detection lib
would read is rewritten in place with a padded value (NUL-padded to the
original length, so total file size never changes).

Run as root on the Android side via the serial console.

Usage: resetprop_vm.py            (apply the Xiaomi mask)
       resetprop_vm.py --status    (dump current values of interest)
"""
import mmap
import os
import sys

AREA = "/dev/__properties__/properties_serial"

# name -> desired value
MASK = {
    b"ro.product.manufacturer": b"Xiaomi",
    b"ro.product.brand": b"Xiaomi",
    b"ro.product.model": b"MIX 2",
    b"ro.product.name": b"mix2",
    b"ro.product.device": b"chiron",
    b"ro.product.board": b"msm8998",
    b"ro.product.board.platform": b"msm8998",
    b"ro.build.fingerprint": (
        b"Xiaomi/chiron/chiron:9/PKQ1.180917.001/9.2.3.0/V10.0.1.0:user/release-keys"
    ),
    b"ro.build.tags": b"release-keys",
    b"ro.build.host": b"c5-miui-branch-bld-03",
    b"ro.build.user": b"builder",
    b"ro.build.id": b"PKQ1.180917.001",
    b"ro.build.version.incremental": b"9.2.3.0",
    b"ro.build.characteristics": b"default",
    b"ro.hardware": b"qcom",
    b"ro.boot.hardware": b"qcom",
    b"ro.kernel.qemu": b"0",
    b"ro.bootmode": b"normal",
    b"ro.boot.mode": b"normal",
    b"ro.boot.selinux": b"enforcing",
    b"ro.hardware.chipname": b"msm8998",
    b"ro.hardware.audio.primary": b"msm8998",
    b"ro.build.display.id": b"PKQ1.180917.001",
    b"ro.build.version.release": b"9",
    b"ro.secure": b"1",
    b"ro.debuggable": b"0",   # shrink from 1
    b"ro.build.type": b"user",
    b"ro.build.version.security_patch": b"2019-09-05",
    b"ro.bootimage.build.fingerprint": (
        b"Xiaomi/chiron/chiron:9/PKQ1.180917.001:user/release-keys"
    ),
    b"ro.vendor.build.fingerprint": (
        b"Xiaomi/chiron/chiron:9/PKQ1.180917.001:user/release-keys"
    ),
    b"ro.build.description": b"chiron-user 9 PKQ1.180917.001 9.2.3.0 release-keys",
}

# values that exist on android-x86 but should look Qualcomm-ish
RENAME_HW = {
    b"ro.hardware.gralloc": b"msm8998",
    b"ro.hardware.hwcomposer": b"msm8998",
    b"ro.hardware.egl": b"Adreno",
}


def find_prop_area(buf: bytes, name: bytes):
    """Return (offset, value_len) of the entry whose name field == name,
    or None. Legacy serialized format: name is NUL-terminated in a fixed
    92-byte slot, value follows immediately, NUL-terminated too.
    """
    off = 0
    while True:
        i = buf.find(b"\0" + name + b"\0", off)
        if i == -1:
            return None
        # try reading as: at i there's the NUL before name; name slot may be
        # packed variable-length in the trie-serialized area, so we scan for
        # "name\0value" adjacency instead.
        name_start = i + 1
        name_end = name_start + len(name)
        value_start = name_end + 1  # skip the NUL after name
        # value extends until next NUL, but cap at 91
        vlen = 0
        while value_start + vlen < len(buf) and buf[value_start + vlen] != 0 and vlen < 92:
            vlen += 1
        return value_start, vlen


def patch(fd, buf, mmap_obj, name, new_value):
    loc = find_prop_area(buf, name)
    if loc is None:
        return ("MISSING", name)
    value_off, vlen = loc
    if len(new_value) > vlen:
        return ("TOO_LONG", name)
    # write new value + NUL padding to original length
    payload = new_value + b"\0" * (vlen - len(new_value))
    mmap_obj[value_off:value_off + vlen] = payload
    return ("PATCHED", name)


def main():
    status_only = "--status" in sys.argv
    fd = os.open(AREA, os.O_RDWR)
    m = mmap.mmap(fd, 0)
    buf = bytes(m[:])

    if status_only:
        for name in sorted(MASK) + sorted(RENAME_HW):
            loc = find_prop_area(buf, name)
            if loc is None:
                print(name.decode(), "-> MISSING")
            else:
                off, vlen = loc
                print(name.decode(), "=", buf[off:off + vlen].decode("utf-8", "replace"))
        m.close()
        return

    ok = fail = 0
    for name, value in sorted(list(MASK.items()) + list(RENAME.items() if False else [])):
        r = patch(fd, buf, m, name, value)
        if r[0] == "PATCHED":
            ok += 1
        else:
            fail += 1
            print(" ".join(r))
    for name, value in sorted(RENAME_HW.items()):
        r = patch(fd, buf, m, name, value)
        if r[0] == "PATCHED":
            ok += 1
        else:
            fail += 1
            print(" ".join(r))

    # verify read-back
    print(f"patched={ok} failed={fail}")
    buf2 = bytes(m[:])
    for name in (b"ro.product.model", b"ro.product.manufacturer", b"ro.build.fingerprint", b"ro.kernel.qemu", b"ro.hardware"):
        loc = find_prop_area(buf2, name)
        if loc:
            off, vlen = loc
            v = buf2[off:off + vlen].decode("utf-8", "replace").rstrip("\0")
            print(name.decode(), "=>", v)
    m.flush()
    m.close()
    os.close(fd)
    print("RESETPROP_DONE")


main()
