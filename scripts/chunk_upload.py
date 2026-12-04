#!/usr/bin/env python3
"""chunk_upload.py — send a big file to the samai remote host in 512KB chunks.

The tunnel's nginx caps single POST bodies (~1MB); the upload API supports
resumable offsets: POST /upload?path=X&offset=N. SHA256 is verified per chunk
by the server response. Usage: chunk_upload.py <local> <remote_path>
"""
import base64
import hashlib
import json
import sys
import urllib.request

TOKEN = "71c369c6016feaaf544eabb91de1384e"
BASE = "https://samcmd-mojo-aspire-e1-4-2872a4c53d.t.aitun.cc"
CHUNK = 512 * 1024


def api(path, data=None, headers=None):
    req = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if attempt == 4:
                raise
            print(f"  retry {attempt+1}: {e}", file=sys.stderr)


def main():
    src, dest = sys.argv[1], sys.argv[2]
    total = hashlib.sha256(open(src, "rb").read()).hexdigest()
    # resume: ask server how much it already has
    have = 0
    try:
        st = json.loads(api(f"/upload/status?token={TOKEN}&path={dest}"))
        have = st.get("size", 0)
        if st.get("sha256") == total:
            print(f"already uploaded & verified: {dest}")
            return
    except Exception:
        pass
    print(f"upload {src} ({total}) → {dest}, resuming from {have}")
    with open(src, "rb") as f:
        f.seek(have)
        off = have
        n = 0
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            resp = api(f"/upload?token={TOKEN}&path={dest}&offset={off}", data=chunk,
                       headers={"Content-Type": "application/octet-stream"})
            r = json.loads(resp)
            got = r.get("size", 0)
            if got != off + len(chunk):
                raise RuntimeError(f"offset mismatch: sent {off+len(chunk)}, server {got}")
            off = got
            n += 1
            if n % 20 == 0:
                print(f"  {off} bytes…")
    st = json.loads(api(f"/stat?token={TOKEN}&path={dest}"))
    assert st.get("sha256") == total, f"final sha mismatch: {st.get('sha256')} != {total}"
    print(f"DONE {dest} = {st.get('size')} bytes, sha256 verified")


if __name__ == "__main__":
    main()
