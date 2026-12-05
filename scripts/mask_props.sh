#!/system/bin/sh
# mask_props.sh — disguise Android-x86/QEMU identity as Xiaomi MIX 2.
# Run as root via serial console. Idempotent; original saved to build.prop.orig.
BP=/system/build.prop
ORIG=/system/build.prop.orig

mount -o remount,rw /system || { echo "REMOUNT_FAIL"; exit 1; }

if [ ! -f "$ORIG" ]; then
    cp "$BP" "$ORIG" && echo "BACKED_UP"
fi

# --- mask: product identity ---
sed -i \
  -e 's/^ro.product.manufacturer=.*/ro.product.manufacturer=Xiaomi/' \
  -e 's/^ro.product.brand=.*/ro.product.brand=Xiaomi/' \
  -e 's/^ro.product.model=.*/ro.product.model=MIX 2/' \
  -e 's/^ro.product.name=.*/ro.product.name=mix2/' \
  -e 's/^ro.product.device=.*/ro.product.device=chiron/' \
  -e 's/^ro.product.board=.*/ro.product.board=msm8998/' \
  -e 's/^ro.product.cpu.abi.tags=.*/ro.product.cpu.abi.tags=release-keys/' \
  -e 's/^ro.product.board.platform=.*/ro.product.board.platform=msm8998/' \
  "$BP"
grep -q '^ro.product.manufacturer=Xiaomi' "$BP" || \
  echo 'ro.product.manufacturer=Xiaomi' >> "$BP"

# --- mask: build identity ---
sed -i \
  -e 's/^ro.build.fingerprint=.*/ro.build.fingerprint=Xiaomi\/chiron\/chiron:9\/PKQ1.180917.001\/9.2.3.0\/V10.0.1.0:user\/release-keys/' \
  -e 's/^ro.build.tags=.*/ro.build.tags=release-keys/' \
  -e 's/^ro.build.host=.*/ro.build.host=c5-miui-branch-bld-03/' \
  -e 's/^ro.build.user=.*/ro.build.user=builder/' \
  -e 's/^ro.build.id=.*/ro.build.id=PKQ1.180917.001/' \
  -e 's/^ro.build.version.incremental=.*/ro.build.version.incremental=9.2.3.0/' \
  -e 's/^ro.build.characteristics=.*/ro.build.characteristics=default/' \
  "$BP"

# --- mask: qemu / goldfish / x86 tells ---
sed -i \
  -e 's/^ro.hardware=.*/ro.hardware=qcom/' \
  -e 's/^ro.boot.hardware=.*/ro.boot.hardware=qcom/' \
  -e 's/^ro.kernel.qemu=.*/ro.kernel.qemu=0/' \
  -e 's/^ro.bootimage.build.fingerprint=.*/ro.bootimage.build.fingerprint=Xiaomi\/chiron\/chiron:9\/PKQ1.180917.001:user\/release-keys/' \
  "$BP"
grep -q '^ro.kernel.qemu=0' "$BP" || echo 'ro.kernel.qemu=0' >> "$BP"
grep -q '^ro.bootmode=normal' "$BP" || echo 'ro.bootmode=normal' >> "$BP"
# goldfish-specific props: force values that look like a real device
sed -i 's/^ro.hardware.audio.primary=.*/ro.hardware.audio.primary=msm8998/' "$BP" 2>/dev/null

sync
mount -o remount,ro /system
echo "MASK_APPLIED"

# verification dump
getprop ro.product.manufacturer
getprop ro.product.brand
getprop ro.product.model
getprop ro.build.fingerprint
getprop ro.build.tags
getprop ro.kernel.qemu
getprop ro.build.characteristics
echo "MASK_DONE"
