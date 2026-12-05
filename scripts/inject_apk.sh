#!/usr/bin/env bash
# inject_apk.sh v2 — e2fsck then READ-WRITE debugfs: inject APK + new menu.lst
set -x
IMG=/home/mojo/samdroid/.cache/samdroid-data.img
DEV="$IMG?offset=32256"
APK=/home/mojo/samdroid/.cache/ths.apk

echo "== e2fsck force repair =="
e2fsck -fp "$DEV" 2>&1 | tail -5

echo "== ensure local/tmp =="
debugfs -w -R "mkdir /android-9.0-r2/data/local/tmp" "$DEV" 2>&1 | grep -v "^debugfs" || true

echo "== write APK =="
debugfs -w -R "write $APK /android-9.0-r2/data/local/tmp/ths.apk" "$DEV" 2>&1 | grep -v "^debugfs"

echo "== verify apk inode =="
debugfs -R "ls -l /android-9.0-r2/data/local/tmp" "$DEV" 2>/dev/null | head -8

cat > /tmp/menu.lst.new <<'MENUEOF'
default=0
timeout=3
splashimage=/grub/android-x86.xpm.gz
root (hd0,0)

title Android-x86 9.0-r2 (QEMU VESA fbdev)
	kernel /android-9.0-r2/kernel quiet nomodeset vga=789 console=ttyS0 androidboot.hardware=android_x86_64 SRC=/android-9.0-r2
	initrd /android-9.0-r2/initrd.img

title Android-x86 9.0-r2
	kernel /android-9.0-r2/kernel quiet console=ttyS0 androidboot.hardware=android_x86_64 SRC=/android-9.0-r2
	initrd /android-9.0-r2/initrd.img

title Android-x86 9.0-r2 (Debug mode)
	kernel /android-9.0-r2/kernel console=ttyS0 androidboot.hardware=android_x86_64 DEBUG=2 SRC=/android-9.0-r2
	initrd /android-9.0-r2/initrd.img

title Android-x86 9.0-r2 (Debug nomodeset)
	kernel /android-9.0-r2/kernel nomodeset console=ttyS0 androidboot.hardware=android_x86_64 DEBUG=2 SRC=/android-9.0-r2
	initrd /android-9.0-r2/initrd.img

title Android-x86 9.0-r2 (Debug video=LVDS-1:d)
	kernel /android-9.0-r2/kernel video=LVDS-1:d console=ttyS0 androidboot.hardware=android_x86_64 DEBUG=2 SRC=/android-9.0-r2
	initrd /android-9.0-r2/initrd.img
MENUEOF

echo "== backup old menu.lst =="
debugfs -R "dump /grub/menu.lst /home/mojo/samdroid/logs/menu.lst.orig" "$DEV" 2>&1 | grep -v "^debugfs"

echo "== write new menu.lst =="
debugfs -w -R "rm /grub/menu.lst" "$DEV" 2>&1 | grep -v "^debugfs"
debugfs -w -R "write /tmp/menu.lst.new /grub/menu.lst" "$DEV" 2>&1 | grep -v "^debugfs"

echo "== verify menu.lst =="
debugfs -R "cat /grub/menu.lst" "$DEV" 2>/dev/null | head -8

echo "INJECT_DONE"
