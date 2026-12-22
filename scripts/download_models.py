# -*- coding: utf-8 -*-
"""Download whisper-large-v3-turbo GGML weights for zASR-WhisperCPP.

Default source: ModelScope repository ``PassByYou888/whisper-large-v3-turbo-ggml``.
The model directory contains one runtime file: ``ggml-model.bin`` (GGML f16,
1,624,555,275 bytes, SHA-256 ``1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69``).

Examples:
    python scripts/download_models.py
    python scripts/download_models.py --check
    python scripts/download_models.py --check --hash
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
MODEL_ID = "whisper-large-v3-turbo-ggml"
REQUIRED_FILES = {
    "ggml-model.bin": (1_624_555_275, "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69"),
}
DEFAULT_MS_REPO = "PassByYou888/whisper-large-v3-turbo-ggml"
MODELSCOPE_BASE = "https://www.modelscope.cn/models/{repo}/resolve/{revision}/{path}"


def default_target() -> str:
    lab = os.environ.get("ASR_LAB_ROOT")
    if lab:
        return os.path.join(os.path.abspath(lab), "models", MODEL_ID)
    return os.path.join(REPO_ROOT, "data", "models", MODEL_ID)


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_dir(target: str, check_hash: bool = False):
    report = []
    missing = []
    bad = []
    total = 0
    for name, (expected_size, expected_sha) in REQUIRED_FILES.items():
        path = os.path.join(target, name)
        if not os.path.isfile(path):
            missing.append(name)
            report.append({"file": name, "bytes": 0, "expected_bytes": expected_size, "ok": False})
            continue
        size = os.path.getsize(path)
        total += size
        ok = size == expected_size
        item = {"file": name, "bytes": size, "expected_bytes": expected_size, "ok": ok}
        if check_hash and ok:
            actual_sha = _sha256(path)
            item["sha256"] = actual_sha
            ok = actual_sha == expected_sha
            item["ok"] = ok
        if not ok:
            bad.append(name)
        report.append(item)
    return not missing and not bad, report, missing, bad, total


def _download_https(url: str, dest: str, timeout: float = 90.0) -> None:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    headers = {"User-Agent": "zASR-WhisperCPP-downloader/1.0"}
    if have > 0:
        headers["Range"] = "bytes=%d-" % have
    req = urllib.request.Request(url, headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        mode = "ab" if (have > 0 and status == 206) else "wb"
        if mode == "wb":
            have = 0
        with open(part, mode) as fh:
            while True:
                chunk = resp.read(4 * 1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                have += len(chunk)
    os.replace(part, dest)
    speed = (os.path.getsize(dest) / 1048576.0) / max(time.time() - t0, 0.001)
    print("  saved %s (%.1f MB, %.1f MB/s)" % (dest, os.path.getsize(dest) / 1048576.0, speed))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Download and verify whisper-large-v3-turbo GGML weights for zASR-WhisperCPP")
    ap.add_argument("--repo", default=DEFAULT_MS_REPO, help="override ModelScope repository id")
    ap.add_argument("--revision", default="master", help="branch or tag")
    ap.add_argument("--target", default=None, help="local model directory (default: ASR_LAB_ROOT/models/whisper-large-v3-turbo-ggml)")
    ap.add_argument("--check", action="store_true", help="verify local files only; do not download")
    ap.add_argument("--hash", action="store_true", help="with --check, also verify the embedded SHA-256")
    ap.add_argument("--force", action="store_true", help="remove an existing target directory first")
    args = ap.parse_args(argv)

    target = os.path.abspath(args.target or default_target())
    if args.check:
        ok, report, missing, bad, total = verify_dir(target, check_hash=args.hash)
        print(json.dumps({"ok": ok, "target": target, "total_bytes": total, "hash_checked": bool(args.hash), "files": report, "missing": missing, "bad": bad}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    if args.force and os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target, exist_ok=True)
    ok, _r, _m, _b, _t = verify_dir(target)
    if ok and not args.force:
        print("[ok] model already complete at %s (nothing to download)" % target)
        return 0

    print("[zASR-WhisperCPP] source=modelscope repo=%s revision=%s target=%s" % (args.repo, args.revision, target))
    for name in REQUIRED_FILES:
        dest = os.path.join(target, name)
        if os.path.isfile(dest) and os.path.getsize(dest) == REQUIRED_FILES[name][0]:
            print("  skip %s (%d bytes)" % (name, os.path.getsize(dest)))
            continue
        url = MODELSCOPE_BASE.format(repo=args.repo, revision=urllib.parse.quote(args.revision), path=urllib.parse.quote(name))
        print("[download] %s" % name)
        _download_https(url, dest)

    ok, report, missing, bad, total = verify_dir(target, check_hash=True)
    print(json.dumps({"ok": ok, "target": target, "total_bytes": total, "hash_checked": True, "files": report, "missing": missing, "bad": bad}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
