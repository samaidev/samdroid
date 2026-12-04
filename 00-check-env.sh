#!/usr/bin/env bash
# 00-check-env.sh — probe what the host kernel actually supports.
set -u
GRN=$'\e[32m'; YLW=$'\e[33m'; RED=$'\e[31m'; RST=$'\e[0m'
ok(){ echo "${GRN}[✓]${RST} $1"; }; warn(){ echo "${YLW}[!]${RST} $1"; }; bad(){ echo "${RED}[✗]${RST} $1"; }
echo "samdroid environment probe — $(uname -sr) ($(uname -m))"

grep -qw binder /proc/filesystems 2>/dev/null && ok "kernel binder filesystem" || warn "no binder in /proc/filesystems — proot engine cannot start SystemServer"
{ [ -e /dev/binder ] || ls /dev/binderfs 2>/dev/null | grep -q binder; } && ok "/dev binder nodes" || warn "no /dev/binder* device nodes"
{ [ -e /dev/ashmem ] || grep -qw ashmem /proc/filesystems 2>/dev/null; } && ok "ashmem present" || warn "no ashmem"
if [ -e /dev/kvm ] && [ -w /dev/kvm ]; then ok "/dev/kvm writable — QEMU uses KVM (near-native)"; HAVE_KVM=1
else warn "no usable /dev/kvm — QEMU falls back to TCG (slow, ~60s watchdog risk)"; HAVE_KVM=0; fi
unshare -Ur /bin/true 2>/dev/null && ok "unprivileged user namespaces" || warn "unshare -Ur failed"
echo "    ptrace scope: $(cat /proc/sys/kernel/yama/ptrace_scope 2>/dev/null || echo unknown)"
for t in curl tar python3 bash git unzip; do command -v "$t" >/dev/null 2>&1 && ok "tool: $t" || bad "missing: $t"; done
echo "    disk free: $(df -h . | awk 'NR==2{print $4}') (need ~6 GB)"
echo "    memory:   $(free -h | awk '/Mem/{print $2}') (need 4 GB+)"
echo
if [ "${HAVE_KVM:-0}" = 1 ]; then echo "→ recommended: ${GRN}qemu +KVM${RST} — full Android + GUI + adb install"
else echo "→ this host has no KVM: qemu TCG reaches init/ueventd but the 60s coldboot watchdog fires before SystemServer. For full APK run, use a KVM host."
fi
