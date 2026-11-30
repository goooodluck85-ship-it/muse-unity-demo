#!/usr/bin/env python3
"""Chunked Base64 file transfer via text-only channels (e.g. GitHub connector).

Splits a binary file into raw chunks (default 384 KiB), Base64-encodes each
chunk into its own text file, and writes a manifest with SHA-256 hashes for
every chunk and for the whole file. Decoding verifies each chunk, reports
missing/corrupt chunks by index (so only those need re-fetching), and only
writes the restored file when the whole-file hash matches.

Pure Python 3 standard library. No environment-specific code: the same
script can be run by any agent or human (Muse, Codex, Claude Code, ...).

Usage:
  b64transfer.py encode <file> <outdir> [--chunk-bytes 393216]
  b64transfer.py verify <dir> [--only 2,5]
  b64transfer.py decode <dir> <outfile>
Exit codes: 0 = ok, 2 = verification failed (bad chunks listed on stdout
as JSON), 1 = usage/IO error.
"""

import argparse
import base64
import hashlib
import json
import os
import sys

DEFAULT_CHUNK_BYTES = 384 * 1024  # 393216, within the 256-500 KB brief
MANIFEST_NAME = "manifest.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cmd_encode(args) -> int:
    src = args.file
    outdir = args.outdir
    os.makedirs(outdir, exist_ok=True)
    raw = open(src, "rb").read()
    name = os.path.basename(src)
    chunks = []
    for i in range(0, max(len(raw), 1), args.chunk_bytes):
        part = raw[i:i + args.chunk_bytes]
        if not part and len(raw) > 0:
            break
        idx = len(chunks)
        fname = f"{name}.part{idx:03d}.b64"
        b64 = base64.b64encode(part).decode("ascii")
        with open(os.path.join(outdir, fname), "w") as fh:
            fh.write(b64)
        chunks.append({
            "index": idx,
            "file": fname,
            "raw_bytes": len(part),
            "raw_sha256": sha256(part),
            "b64_bytes": len(b64),
        })
    manifest = {
        "format": "b64transfer/1",
        "file_name": name,
        "extension": os.path.splitext(name)[1].lower(),
        "total_bytes": len(raw),
        "sha256": sha256(raw),
        "chunk_bytes": args.chunk_bytes,
        "chunk_count": len(chunks),
        "chunks": chunks,
    }
    with open(os.path.join(outdir, MANIFEST_NAME), "w") as fh:
        json.dump(manifest, fh, indent=1)
    print(json.dumps({"encoded": name, "chunks": len(chunks),
                      "total_bytes": len(raw), "sha256": manifest["sha256"]}))
    return 0


def load_manifest(dirpath):
    with open(os.path.join(dirpath, MANIFEST_NAME)) as fh:
        return json.load(fh)


def check_chunks(dirpath, manifest, only=None):
    """Return (ok_indices, bad) where bad = [{index, reason}]."""
    ok, bad = [], []
    for ch in manifest["chunks"]:
        idx = ch["index"]
        if only is not None and idx not in only:
            continue
        path = os.path.join(dirpath, ch["file"])
        if not os.path.exists(path):
            bad.append({"index": idx, "reason": "missing"})
            continue
        try:
            part = base64.b64decode(open(path).read().strip(), validate=True)
        except Exception:
            bad.append({"index": idx, "reason": "invalid_base64"})
            continue
        if len(part) != ch["raw_bytes"] or sha256(part) != ch["raw_sha256"]:
            bad.append({"index": idx, "reason": "hash_mismatch"})
            continue
        ok.append(idx)
    return ok, bad


def cmd_verify(args) -> int:
    manifest = load_manifest(args.dir)
    only = None
    if args.only:
        only = {int(x) for x in args.only.split(",") if x.strip() != ""}
    ok, bad = check_chunks(args.dir, manifest, only)
    print(json.dumps({"ok_chunks": ok, "bad_chunks": bad,
                      "chunk_count": manifest["chunk_count"]}))
    return 0 if not bad else 2


def cmd_decode(args) -> int:
    manifest = load_manifest(args.dir)
    ok, bad = check_chunks(args.dir, manifest)
    if bad:
        print(json.dumps({"restored": None, "bad_chunks": bad}))
        return 2
    parts = []
    for ch in manifest["chunks"]:
        parts.append(base64.b64decode(
            open(os.path.join(args.dir, ch["file"])).read().strip()))
    raw = b"".join(parts)
    if len(raw) != manifest["total_bytes"] or sha256(raw) != manifest["sha256"]:
        print(json.dumps({"restored": None,
                          "bad_chunks": [{"index": -1, "reason": "whole_file_hash_mismatch"}]}))
        return 2
    with open(args.outfile, "wb") as fh:
        fh.write(raw)
    print(json.dumps({"restored": args.outfile, "bytes": len(raw),
                      "sha256": sha256(raw), "match": True}))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Chunked Base64 transfer helper")
    sub = p.add_subparsers(dest="cmd", required=True)
    pe = sub.add_parser("encode")
    pe.add_argument("file")
    pe.add_argument("outdir")
    pe.add_argument("--chunk-bytes", type=int, default=DEFAULT_CHUNK_BYTES)
    pe.set_defaults(fn=cmd_encode)
    pv = sub.add_parser("verify")
    pv.add_argument("dir")
    pv.add_argument("--only", default=None,
                    help="comma-separated chunk indices to check only")
    pv.set_defaults(fn=cmd_verify)
    pd = sub.add_parser("decode")
    pd.add_argument("dir")
    pd.add_argument("outfile")
    pd.set_defaults(fn=cmd_decode)
    args = p.parse_args()
    try:
        return args.fn(args)
    except FileNotFoundError as e:
        print(json.dumps({"error": f"not found: {e.filename}"}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
