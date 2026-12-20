#!/usr/bin/env python3
"""Register the Assistant extension as a built-in add-on in a built dist.

    python e6/install_builtin_addon.py <dist/bin> <extension dir>

Built-in add-ons (like formautofill and webcompat) load from
<n>/browser/chrome/browser/builtin-addons/<name>/ and are listed in the
generated built_in_addons.json, so they need no AMO signature and survive on
release builds. This edits an already-built dist tree; it is run after
`mach build` in CI and in e6/setup.sh.
"""

import json
import shutil
import sys
from pathlib import Path

NAME = "assistant"
IGNORE = shutil.ignore_patterns(
    "node_modules", "dev", "__pycache__", "package.json", "package-lock.json", "_preview-*"
)


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: install_builtin_addon.py <dist/bin> <extension dir>")
    dist = Path(sys.argv[1]).resolve()
    ext = Path(sys.argv[2]).resolve()
    if not (ext / "manifest.json").is_file():
        raise SystemExit(f"extension manifest not found under {ext}")

    builtin_dirs = [p for p in dist.glob("**/builtin-addons") if p.is_dir()]
    json_files = list(dist.glob("**/built_in_addons.json"))
    if not builtin_dirs or not json_files:
        raise SystemExit(f"no builtin-addons dir / built_in_addons.json under {dist}")

    dest = builtin_dirs[0] / NAME
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(ext, dest, ignore=IGNORE)

    manifest = json.loads((dest / "manifest.json").read_text())
    addon_id = manifest["browser_specific_settings"]["gecko"]["id"]
    version = manifest.get("version", "0.1.0")

    for jf in json_files:
        data = json.loads(jf.read_text())
        builtins = [b for b in data.get("builtins", []) if b.get("addon_id") != addon_id]
        builtins.append(
            {
                "addon_id": addon_id,
                "addon_version": version,
                "res_url": f"resource://builtin-addons/{NAME}/",
            }
        )
        data["builtins"] = builtins
        jf.write_text(json.dumps(data))
        print(f"registered {addon_id} {version} -> {dest} (listed in {jf})")


if __name__ == "__main__":
    main()
