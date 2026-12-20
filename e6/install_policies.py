#!/usr/bin/env python3
"""Install the generic distribution policies, plus an optional local overlay.

    python e6/install_policies.py <dist/bin> [--local path]

The shipped `e6/policies.json` is machine-neutral (no tailnet hostnames/IPs).
A local overlay (JSON with the same `{"policies": {...}}` shape) may add
site-specific entries such as `HttpAllowlist`; it is never committed or
shipped. Resolution order for the overlay:
  1. --local <path>
  2. CANON_LOCAL_POLICIES environment variable
  3. e6/policies.local.json (gitignored) next to this script
Dict values are deep-merged; arrays/scalars replace the shipped value.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "policies.json"
LOCAL_DEFAULT = HERE / "policies.local.json"


def deep_merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dist")
    ap.add_argument("--local", default="")
    args = ap.parse_args()

    local_arg = args.local or os.environ.get("CANON_LOCAL_POLICIES", "")
    local_path = Path(local_arg) if local_arg else LOCAL_DEFAULT

    shipped = json.loads(BASE.read_text(encoding="utf-8"))
    if "policies" not in shipped or not isinstance(shipped["policies"], dict):
        raise SystemExit(f"invalid shipped policies file: {BASE}")
    policies = dict(shipped["policies"])
    overlay_used = None
    if local_path.is_file():
        overlay = json.loads(local_path.read_text(encoding="utf-8"))
        extra = overlay.get("policies", overlay)
        if not isinstance(extra, dict):
            raise SystemExit(f"local policy overlay has no policies object: {local_path}")
        policies = deep_merge(policies, extra)
        overlay_used = str(local_path)

    dist = Path(args.dist).resolve()
    target = dist / "distribution" / "policies.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"policies": policies}, indent=2) + "\n"
    target.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(text.encode()).hexdigest()
    print(
        f"policies: {len(policies)} policies -> {target} "
        f"sha256={digest[:16]}… overlay={overlay_used or 'none'}"
    )
    print("install_policies OK")


if __name__ == "__main__":
    main()
