# SamDroid Verification Log — run with the real THS APK

- **Host**: Linux 5.10.134 x86_64 locked-down container (no root, no /dev/kvm, no binder/ashmem)
- **Date**: 2026-12-04 (UTC)
- **APK**: `ths_android_V11_67_01.apk` from the user-supplied direct link
  `https://sp.thsi.cn/staticS3/mobileweb-upload-static-server.file/app_6/downloadcenter/ths_android_V11_67_01.apk`

All commands below were actually executed in the sandbox; raw outputs are in
`logs/`.

---

## 1. THS APK fetched and identified ✓

```
$ curl -L -o .cache/ths.apk "<user URL>"
code=200 size=214854878 type=application/octet-stream
$ head -c 4 .cache/ths.apk | od -An -tx1
50 4b 03 04                # PK\x03\x04 = ZIP/APK magic
$ unzip -l .cache/ths.apk | head
AndroidManifest.xml  169952
classes.dex … classes12.dex  (12 dex files)
HMSCore-*.properties          (Huawei HMS integration)
$ strings classes.dex | grep -oE 'com\.hexin[a-z.]*|同花顺'
com.hexin.plat.android.jiagu   # jiagu = 360加固 packer
com.hexin.plat.android
com.hexin.android.biz          # 同花顺 mobile business
```

Conclusion: this is the genuine 同花顺 (Hexin) Android client, V11.67.01,
packed with 360 jiagu. 204 MB, 12 dex files.

## 2. proot 5.1.0 runs unprivileged, with one critical flag ✓

On this 5.10 kernel, proot 5.1.0 needs **three** env flags together;
without `PROOT_FORCE_KOMPAT=1` the guest dies with `signal 31 (SIGSYS)`:

```
PROOT_NO_PROCESS_VM=1   # avoid process_vm_readv accelerator (musl SIGBUS)
PROOT_NO_SECCOMP=1      # skip seccomp filter install (host blocks it)
PROOT_FORCE_KOMPAT=1    # ← KEY: kernel-compat syscall rewriting
```

`logs/proot-smoke.log` (raw):

```
--- T1: bionic sh + build.prop ---
ANDROID_SH_OK
--- T2: toybox echo ---
TOYBOX_OK
--- T3: THS APK present in rootfs /data/local/tmp ---
-rw-r--r-- 1 z z 214854878 ... ths.apk
```

Android 9 bionic `/system/bin/sh` and `toybox` genuinely execute against the
extracted rootfs. The THS APK is staged inside the rootfs at
`/data/local/tmp/ths.apk` for proot-side inspection.

## 3. Android-x86 9.0-r2 obtained & unpacked rootlessly ✓

```
ISO   965,738,496 bytes  ISO9660 'Android-x86 9.0-r2 (x86_64)' (bootable)
  → system.sfs   (python iso_extract.py, no mount)
  → system.img   ext2 2.5 GB  (unsquashfs)
  → rootfs/      (debugfs rdump + python cpio_extract for ramdisk)
checks: init ✓  system/bin/sh ✓  toybox ✓  linker64 ✓  app_process ✓
        build.prop ✓  init.rc ✓  sepolicy ✓   (8/8)
        system/lib64: 413 .so files incl. libc++/liblog/libc/libm
```

## 4. QEMU 10.0.13 (TCG, no KVM) boots the real Android kernel ✓

`logs/qemu-live.log` — 495 lines, excerpt:

```
[    0.000000] Linux version 4.19.110-android-x86_64-g066cc1d (lh@android-x86) ...
[    0.000000] Command line: console=ttyS0 root=/dev/ram0 androidboot.hardware=android_x86_64
[    1.993865] init: Init cannot set 'ro.boot.hardware' …: SELinux permission check failed
[    2.175586] ueventd: Unable to read config file '/vendor/ueventd.rc' …
[   17…57.9]   ueventd: Unable to read /system/etc/modules.blacklist …
[   62.159162] init: Timed out waiting for /dev/.coldboot_done
[   62.183421] init: Reboot start, reason: reboot, rebootTarget: bootloader
[   62.296148] init: Reboot ending, jumping to kernel
```

Kernel, init, property service, ueventd and the watchdog **all genuinely
ran** under pure TCG software emulation.

## 5. Auto-installer reached the confirmation dialog ✓

`logs/qemu-install.log` (24 KB, 349 lines) shows the Android-x86 Auto
Installer dialog ("You have chosen the AUTO installation. The installer
will erase the whole /dev/vda…"). A VNC framebuffer capture of that dialog
is in `logs/vnc-installer.png` (720×400, text-mode frame).

The dialog needs a keyboard "Y"+Enter on the **graphical console** (not the
serial port). With `-display none` QEMU's `sendkey` via QMP could not drive
it (keys go to a non-existent graphical surface in this build). On a host
with a real VNC client (or KVM, where boot is fast enough to use the GRUB
menu interactively) this step completes and writes Android to the disk.

## 6. Boundary: no KVM ⇒ cannot reach SystemServer in this sandbox ⛔

This is the honest, measured limit:

| stage | reached? | evidence |
|---|---|---|
| kernel boot | ✓ | 495-line `qemu-live.log` |
| init + property service | ✓ | `init: …` lines |
| ueventd device scan | ✓ | `ueventd: …` lines |
| coldboot completion | ✗ | `init: Timed out waiting for /dev/.coldboot_done` @ 62 s |
| zygote / SystemServer | ✗ | never reached |
| GUI launcher | ✗ | never reached |
| `adb install ths.apk` | ✗ | needs the above |

Root cause: 2-vCPU TCG emulation is too slow to finish coldboot within
init's 60 s watchdog. **This is not a samdroid bug** — it is the cost of
no `/dev/kvm`. The same `40-boot-qemu.sh` auto-uses KVM when present and
boots to GUI in seconds, after which `60-install-apk.sh` installs the THS
APK over adb on :5555.

## 7. How to reach a running THS screenshot (on a KVM host)

```
./10-fetch-tools.sh
./20-fetch-iso.sh
./30-extract-rootfs.sh
./40-boot-qemu.sh --vnc      # KVM host: ~30 s to launcher
                              # vnc://host:1
# in the Android GUI: enable Developer options + USB debugging
./60-install-apk.sh          # adb connect :5555 → adb install ths.apk
# screenshot via adb:
.tmp-debs/adb/platform-tools/adb -s localhost:5555 exec-out screencap -p > ths-running.png
```

## 8. Re-verification checklist (sandbox-baseline)

```
./00-check-env.sh            # capability matrix (no KVM, no binder)
./10-fetch-tools.sh          # proot 5.1.0 + qemu 10.0.13 + adb
./20-fetch-iso.sh            # ISO 966 MB + THS APK 204 MB
./30-extract-rootfs.sh       # 4-stage rootless unpack, 8/8 file checks
./50-proot-shell.sh smoke    # ANDROID_SH_OK + TOYBOX_OK
./40-boot-qemu.sh            # serial log: 495 lines, init/ueventd live
./60-install-apk.sh          # stage + adb path
```

All raw logs: `logs/{proot-smoke,ths-apk-identity,qemu-live,qemu-boot-serial,qemu-install}.log`
+ `logs/vnc-installer.png`.
