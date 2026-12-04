#!/usr/bin/env bash
# samcmd.sh — helper for the samai remote-terminal API.
# Usage: samcmd.sh exec 'command' [timeout_sec]
#        samcmd.sh bg 'command'            (background job, prints job id)
#        samcmd.sh job <id>                (poll background job)
#        samcmd.sh up <local> <remote_path>
#        samcmd.sh down <remote_path> <local>
#        samcmd.sh ls <dir> | stat <path> | info | health
set -euo pipefail
TOKEN='71c369c6016feaaf544eabb91de1384e'
BASE='https://samcmd-mojo-aspire-e1-4-2872a4c53d.t.aitun.cc'

b64url() { base64 -w0 "$1" | tr '+/' '-_' | tr -d '='; }
crc32_of() { python3 -c "import zlib,sys;print(format(zlib.crc32(sys.stdin.buffer.read())&0xffffffff,'08x'))" < "$1"; }

envelope() { # $1 = file containing raw command text
    local crc; crc=$(crc32_of "$1")
    printf 'samaicmdbegin\nv=1\nenc=b64url\ncrc=%s\n%s\nsamaicmdend' "$crc" "$(b64url "$1")"
}

exec_cmd() {
    local cmd="$1" timeout="${2:-600}"
    local tmp; tmp=$(mktemp)
    printf '%s' "$cmd" > "$tmp"
    local env; env=$(envelope "$tmp")
    curl -sS --retry 4 --retry-delay 2 --max-time "$((timeout + 30))" \
        -X POST "$BASE/exec?token=$TOKEN&respenc=b64url&timeout=$timeout" \
        -H 'Content-Type: text/plain' --data-binary "$env"
}

exec_bg() {
    local cmd="$1"
    local tmp; tmp=$(mktemp)
    printf '%s' "$cmd" > "$tmp"
    local env; env=$(envelope "$tmp")
    curl -sS --retry 4 --retry-delay 2 -X POST \
        "$BASE/exec?token=$TOKEN&respenc=b64url&timeout=-1&background=true" \
        -H 'Content-Type: text/plain' --data-binary "$env"
}

job() { curl -sS --retry 3 "$BASE/job/$1?token=$TOKEN"; }
ls_r() { curl -sS --retry 3 "$BASE/ls?token=$TOKEN&path=$1"; }
stat_r() { curl -sS --retry 3 "$BASE/stat?token=$TOKEN&path=$1"; }
info() { curl -sS --retry 3 "$BASE/info?token=$TOKEN"; }
health() { curl -sS --retry 3 "$BASE/health"; }

# decode helper: print stdout from an exec/job JSON response
decode() {
    python3 -c "
import json,sys,base64
raw=sys.stdin.read()
dec=json.JSONDecoder(); pos=0; docs=[]
while pos < len(raw):
    while pos < len(raw) and raw[pos] in ' \t\r\n': pos+=1
    if pos >= len(raw): break
    try:
        obj,end=dec.raw_decode(raw,pos); docs.append(obj); pos=end
    except Exception: pos+=1
d=docs[-1] if docs else {}
if 'stdout_b64' in d:
    d['stdout']=base64.urlsafe_b64decode(d['stdout_b64']+'==').decode('utf-8','replace')
if 'stderr_b64' in d:
    d['stderr']=base64.urlsafe_b64decode(d['stderr_b64']+'==').decode('utf-8','replace')
print('exit:',d.get('exit_code'),' dur:',d.get('duration_ms'),'ms')
print(d.get('stdout',''))
err=d.get('stderr','')
if err: print('[stderr]',err[:500])
"
}

up() {
    curl -sS --retry 4 --retry-delay 2 --max-time 3600 \
        -X POST "$BASE/upload?token=$TOKEN&path=$2" \
        -H 'Content-Type: application/octet-stream' \
        --data-binary "@$1"
}

down() {
    curl -sS --retry 4 --retry-delay 2 --max-time 3600 \
        "$BASE/download?token=$TOKEN&path=$1" -o "$2"
}

case "${1:-}" in
    exec) exec_cmd "$2" "${3:-600}" | decode ;;
    execraw) exec_cmd "$2" "${3:-600}" ;;
    bg) exec_bg "$2" ;;
    job) job "$2" | decode ;;
    jobraw) job "$2" ;;
    up) up "$2" "$3" ;;
    down) down "$2" "$3" ;;
    ls) ls_r "$2" ;;
    stat) stat_r "$2" ;;
    info) info ;;
    health) health ;;
    *) echo "usage: $0 {exec|execraw|bg|job|jobraw|up|down|ls|stat|info|health} …" >&2; exit 2 ;;
esac
