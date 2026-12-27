#!/usr/bin/env python3
"""Reassemble index.html from dist/ parts (GitHub push size limit split)."""
import glob, hashlib, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parts = sorted(glob.glob(os.path.join(root, "dist", "index.html.part*")))
if not parts:
    sys.exit("no dist/index.html.part* files found")
data = b"".join(open(p, "rb").read() for p in parts)
out = os.path.join(root, "index.html")
open(out, "wb").write(data)
print(f"index.html {len(data)} bytes sha256 {hashlib.sha256(data).hexdigest()}")
