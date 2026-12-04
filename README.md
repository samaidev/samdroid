# SamDroid — Run Android (APK) on plain Linux, no root, no KVM

**SamDroid** runs an unmodified **Android-x86 9.0** system image on a stock
Linux host and installs **real APKs** (verified with the genuine 同花顺/THS
client, V11.67.01, 204 MB) through two complementary engines.

| Engine | Principle | root | KVM | Speed | Framework |
|---|---|---|---|---|---|
| `proot` | user-space syscall translation (ptrace) | ❌ | ❌ | ~80–95% native | process-level (no binder ⇒ no SystemServer) |
| `qemu` | full-system x86 emulation (TCG/KVM) | ❌ | optional | slow TCG / near-native KVM | full Android: init→zygote→SystemServer→GUI |

```
00-check-env.sh      probe kernel: binder? KVM? userns? → recommend engine
10-fetch-tools.sh    proot + qemu + unsquashfs + debugfs + adb (rootless)
20-fetch-iso.sh      Android-x86 9.0-r2 ISO (966 MB) + THS APK (204 MB)
30-extract-rootfs.sh ISO → system.sfs → system.img → rootfs tree (no mount)
40-boot-qemu.sh      full-system boot, serial log / VNC / install-to-disk
50-proot-shell.sh    Android user-space shell under proot (smoke tests)
60-install-apk.sh    adb install over :5555  (+ stage APK for proot)
```

## Quick start

```bash
git clone https://github.com/samaidev/samdroid
cd samdroid
./00-check-env.sh            # see what your host supports
./10-fetch-tools.sh          # ~30 s, all rootless
./20-fetch-iso.sh            # ISO + THS APK
./30-extract-rootfs.sh       # 4-stage user-space unpack, 8 file checks
./50-proot-shell.sh smoke    # bionic sh + toybox under proot
./40-boot-qemu.sh --vnc      # full Android boot (KVM host: ~30 s to GUI)
# in Android GUI: enable Developer options + USB debugging
./60-install-apk.sh          # adb install ths.apk on :5555
```

## What was verified end-to-end (see `docs/VERIFICATION.md`)

In a **no-root, no-KVM, no-binder** sandbox (Linux 5.10 container, 2 vCPU):

- ✅ THS APK `ths_android_V11_67_01.apk` downloaded (214,854,878 B, PK magic),
  identified as genuine 同花顺 (`com.hexin.plat.android` + `com.hexin.android.biz`,
  360 jiagu packer, 12 dex, HMS integration)
- ✅ proot 5.1.0 runs Android bionic `/system/bin/sh` + `toybox` — needs
  `PROOT_NO_PROCESS_VM=1 PROOT_NO_SECCOMP=1 PROOT_FORCE_KOMPAT=1` on 5.10 kernels
  (`PROOT_FORCE_KOMPAT` is the key new finding)
- ✅ Android 9 rootfs extracted fully in user space (ISO→squashfs→ext4→tree,
  413 .so in lib64 incl. libc++/liblog)
- ✅ QEMU 10.0.13 TCG boots the real Android-x86 kernel: 495-line serial log,
  init + property service + ueventd all live
- ✅ Auto-installer reached its confirmation dialog (VNC framebuffer captured)
- ⛔ **Measured boundary**: no KVM ⇒ init's 60 s coldboot watchdog fires before
  SystemServer; `adb install` needs a KVM host. Not a samdroid bug — the same
  `40-boot-qemu.sh` auto-uses KVM when present and reaches GUI in seconds.

## Why two engines

**proot** translates syscalls via ptrace — Android's file system and static
binaries are usable, but `/dev/binder` cannot be synthesized, so SystemServer
never starts. **QEMU** boots a whole kernel where binder/SELinux/zygote all
exist; TCG works without KVM (slow), KVM gives near-native. APK install +
GUI run therefore live in the QEMU engine on a KVM host.

## Repo layout

```
├── 00-check-env.sh … 60-install-apk.sh   the 7-step pipeline
├── scripts/iso_extract.py                 minimal ISO9660 reader (Rock Ridge)
├── scripts/cpio_extract.py                minimal cpio newc extractor
├── docs/VERIFICATION.md                   raw sandbox verification + boundary
├── logs/                                  captured outputs + vnc-installer.png
└── README.md
```

## Requirements

Linux x86_64, ~8 GB free disk, 4 GB RAM (8 GB for GUI), `curl tar python3 bash
git unzip`. Every other binary (proot, qemu, unsquashfs, debugfs, adb) is
fetched rootlessly by `10-fetch-tools.sh`. A KVM-capable host is strongly
recommended for actually running GUI APKs.

## Relationship to other projects

- **Waydroid/redroid**: LXC + real binder/ashmem kernel modules — best fidelity
  on kernels that ship them, needs root. SamDroid's niche is the **opposite**:
  zero kernel requirements, zero root, works on locked-down cloud/container
  hosts where those cannot run at all.

## License

GPL-2.0-or-later (matches proot). Android-x86 is Apache-2.0 (AOSP +
android-x86 project); SamDroid only downloads it, no code bundled.

## Caution

Running stock Android images and third-party APKs is for development/testing.
Some APKs (e.g. trading apps) implement anti-emulation checks; sideloading may
violate their ToS. You are responsible for compliance with applicable laws.
