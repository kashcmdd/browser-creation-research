#!/usr/bin/env python3
"""Write BUILD-INFO.json (provenance + file-level SBOM) into a built dist/bin.

    python e6/build_manifest.py <dist/bin> --base <firefox-base-sha>
        [--repo-commit <repo-sha>] [--source <repo-url>]

The manifest records the pinned upstream base, the fork repo commit, app
identity from application.ini, built-in add-ons, hashes of the policy and
branding prefs files, and a sha256 of every file in the distribution. It is
written inside dist/bin so the downloaded artifact is self-describing.
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

MANIFEST_NAME = "BUILD-INFO.json"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ini_fields(path):
    out = {}
    try:
        with open(path, errors="replace") as fh:
            for line in fh:
                if "=" in line:
                    k, _, v = line.strip().partition("=")
                    out[k] = v
    except OSError:
        pass
    return out


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dist")
    ap.add_argument("--base", required=True, help="pinned Firefox base commit SHA")
    ap.add_argument("--repo-commit", default=os.environ.get("GITHUB_SHA", ""))
    ap.add_argument("--source", default="https://github.com/kashcmdd/browser-creation-research")
    args = ap.parse_args()

    dist = Path(args.dist).resolve()
    out = dist / MANIFEST_NAME
    if out.exists():
        out.unlink()

    files = []
    total_bytes = 0
    for root, dirnames, filenames in os.walk(dist, followlinks=False):
        dirnames.sort()
        filenames.sort()
        for name in filenames:
            path = Path(root) / name
            if path.is_symlink():
                # Hash symlink target content when readable; record link flag.
                try:
                    target = path.resolve(strict=True)
                    if not target.is_file():
                        continue
                    size = target.stat().st_size
                    digest = sha256_file(target)
                except OSError:
                    continue
                rel = path.relative_to(dist).as_posix()
                files.append({"path": rel, "size": size, "sha256": digest, "symlink": True})
                total_bytes += size
                continue
            try:
                st = path.stat()
            except OSError:
                continue
            if not path.is_file():
                continue
            rel = path.relative_to(dist).as_posix()
            files.append({"path": rel, "size": st.st_size, "sha256": sha256_file(path)})
            total_bytes += st.st_size

    app_ini = ini_fields(dist / "application.ini")
    addons_data = read_json(
        dist / "browser/chrome/browser/content/browser/built_in_addons.json", {}
    )
    builtins = [
        {
            "addon_id": b.get("addon_id"),
            "addon_version": b.get("addon_version"),
            "res_url": b.get("res_url"),
        }
        for b in addons_data.get("builtins", [])
    ]
    assistant_manifest = read_json(
        dist / "browser/chrome/browser/builtin-addons/assistant/manifest.json", {}
    )
    policies_path = dist / "distribution/policies.json"
    brand_prefs_path = dist / "browser/defaults/preferences/firefox-branding.js"

    manifest = {
        "schema": 1,
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": {
            "repo": args.source,
            "repoCommit": args.repo_commit,
            "upstream": "https://github.com/mozilla-firefox/firefox",
            "upstreamBase": args.base,
            "buildType": "artifact (prebuilt Mozilla binaries + fork chrome/prefs patch)",
        },
        "application": {
            "name": app_ini.get("Name", ""),
            "vendor": app_ini.get("Vendor", ""),
            "id": app_ini.get("ID", ""),
            "remotingName": app_ini.get("RemotingName", ""),
            "version": app_ini.get("Version", ""),
            "buildID": app_ini.get("BuildID", ""),
            "note": "Artifact builds keep Mozilla's prebuilt app shell; "
            "Services.appinfo still reports Firefox/Mozilla, exe name Firefox.exe.",
        },
        "assistant": {
            "id": assistant_manifest.get("browser_specific_settings", {}).get("gecko", {}).get("id", ""),
            "version": assistant_manifest.get("version", ""),
            "builtinAddons": builtins,
        },
        "configDigests": {
            "distribution/policies.json": sha256_file(policies_path)
            if policies_path.is_file()
            else None,
            "browser/defaults/preferences/firefox-branding.js": sha256_file(brand_prefs_path)
            if brand_prefs_path.is_file()
            else None,
        },
        "inventory": {
            "fileCount": len(files),
            "totalBytes": total_bytes,
            "sha256Algorithm": "SHA-256",
            "files": files,
        },
    }
    out.write_text(json.dumps(manifest, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    print(
        f"BUILD-INFO.json: version={manifest['application']['version']} "
        f"base={args.base[:12]} repo={args.repo_commit[:12] or 'local'} "
        f"files={len(files)} bytes={total_bytes} "
        f"assistant={manifest['assistant']['id']}@{manifest['assistant']['version']} "
        f"builtins={len(builtins)}"
    )
    print("build_manifest OK")


if __name__ == "__main__":
    main()
