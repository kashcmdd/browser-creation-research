#!/usr/bin/env python3
"""Pref-name linter: every pref("name", ...) in the fork prefs file must be
consumed somewhere in the built distribution (default pref files, JS modules
and static pref tables in the engine binary, jar/zip archives, etc.).

    python e6/pref_lint.py <dist/bin> <fork prefs file>

The fork prefs file itself is excluded from the scan so a dead pref cannot
pass by matching its own registration. Fails (exit 1) on names consumed
nowhere, which means the pref is a no-op.
"""

import os
import re
import sys
import zipfile
from pathlib import Path

MAX_FILE = 400 * 1024 * 1024  # cap single file reads (engine binaries are large)
TEXT_EXTS = (
    ".js", ".mjs", ".jsm", ".json", ".ftl", ".xhtml", ".html", ".yaml",
    ".toml", ".idl", ".mn", ".manifest", ".properties", ".ini", ".xpi",
)
SELF_BASENAME = "firefox-branding.js"


def iter_files(root):
    """Yield (path, real_stat_key) following symlinks without rescanning targets."""
    seen = set()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for name in filenames:
            path = Path(dirpath) / name
            try:
                real = path.resolve(strict=True)
                st = real.stat()
            except OSError:
                continue
            if not os.path.isfile(real):
                continue
            key = (st.st_dev, st.st_ino)
            if key in seen:
                continue
            seen.add(key)
            yield path, real, st.st_size


def scan_bytes(data, pattern, found):
    for m in pattern.finditer(data):
        found.add(m.group(0).decode())


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: pref_lint.py <dist/bin> <prefs file>")
    root = Path(sys.argv[1]).resolve()
    prefs_file = Path(sys.argv[2]).resolve()

    names = sorted(set(re.findall(r'^pref\("([^"]+)"', prefs_file.read_text(), re.M)))
    if not names:
        raise SystemExit(f"no prefs parsed from {prefs_file}")
    # Longest names first so a pref that is a prefix of another cannot shadow it,
    # and require token boundaries so a longer pref name is not a false match.
    by_length = sorted(names, key=len, reverse=True)
    alternation = b"|".join(re.escape(n.encode()) for n in by_length)
    pattern = re.compile(
        rb"(?<![A-Za-z0-9_.-])(?:" + alternation + rb")(?![A-Za-z0-9_.-])"
    )

    found = set()
    scanned = 0
    for path, real, size in iter_files(root):
        if path.name == SELF_BASENAME or real == prefs_file:
            continue
        if size == 0 or size > MAX_FILE:
            continue
        try:
            if zipfile.is_zipfile(real):
                try:
                    with zipfile.ZipFile(real) as zf:
                        for info in zf.infolist():
                            if info.is_dir() or info.file_size > 32 * 1024 * 1024:
                                continue
                            if not info.filename.endswith(TEXT_EXTS):
                                continue
                            scan_bytes(zf.read(info), pattern, found)
                except Exception:
                    pass
            else:
                scan_bytes(real.read_bytes(), pattern, found)
        except OSError:
            continue
        scanned += 1
        if len(found) == len(names):
            break

    missing = [n for n in names if n not in found]
    print(f"pref_lint: {len(names)} prefs, {len(found)} consumed, {len(missing)} missing; scanned {scanned} files")
    if missing:
        print("MISSING (pref set but never consumed; dead/no-op):", file=sys.stderr)
        for n in missing:
            print("  -", n, file=sys.stderr)
        raise SystemExit(1)
    print("pref_lint OK")


if __name__ == "__main__":
    main()
