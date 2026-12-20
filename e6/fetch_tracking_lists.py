#!/usr/bin/env python3
"""Bundle a build-time snapshot of Firefox's tracking-protection list dump.

    python e6/fetch_tracking_lists.py <dist/bin> [--version 162.0.2]

Firefox's ETP content blocking tables come from the Remote Settings
collection `tracking-protection-lists` via the internal `moz-sbrs:://antitracking`
update URL. We keep Remote Settings network sync disabled (policy
DisableRemoteSettingsAndAcceptSecurityConsequences) and instead ship a local
dump + attachments in `browser/defaults/settings/main/` so tracking protection
works offline and the idle profile makes no Mozilla network calls.

The script selects the records whose `filter_expression` matches the built
application version, downloads each attachment, verifies its size and sha256,
and writes:
  browser/defaults/settings/main/tracking-protection-lists.json
  browser/defaults/settings/main/tracking-protection-lists/<id>.meta.json
  browser/defaults/settings/main/tracking-protection-lists/<id>
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

BUCKET = "main"
COLLECTION = "tracking-protection-lists"
SERVER = "https://firefox.settings.services.mozilla.com/v1"
METADATA_URL = f"{SERVER}/buckets/{BUCKET}/collections/{COLLECTION}"
RECORDS_URL = f"{METADATA_URL}/records?_sort=-last_modified&_limit=1000"
DEFAULT_CDN = "https://firefox-settings-attachments.cdn.mozilla.net/"


def http_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_bytes(url, timeout=60):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_version(v):
    m = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?(a|b)?(\d+)?$", v.strip())
    if not m:
        raise ValueError(f"unsupported version string: {v!r}")
    major = int(m.group(1))
    minor = int(m.group(2) or 0)
    patch = int(m.group(3) or 0)
    pre = m.group(4)
    prenum = int(m.group(5) or 0)
    return (major, minor, patch, {"a": -2, "b": -1}.get(pre, 0), prenum)


def version_compare(a, b):
    pa, pb = parse_version(a), parse_version(b)
    return (pa > pb) - (pa < pb)


FILTER_RE = re.compile(
    r'env\.version\|versionCompare\("([^"]+)"\)\s*(>=|<=|>|<|==|!=)\s*0'
)


def matches_filter(expression, version):
    if not expression:
        return True

    def repl(match):
        result = version_compare(version, match.group(1))
        op = match.group(2)
        return str(
            {
                ">=": result >= 0,
                "<=": result <= 0,
                ">": result > 0,
                "<": result < 0,
                "==": result == 0,
                "!=": result != 0,
            }[op]
        )

    translated = FILTER_RE.sub(repl, expression)
    if "env." in translated or "versionCompare" in translated:
        raise ValueError(f"unhandled filter_expression: {expression!r}")
    translated = translated.replace("&&", " and ").replace("||", " or ")
    return bool(eval(translated, {"__builtins__": {}}, {}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dist")
    ap.add_argument("--version", default="")
    ap.add_argument("--cdn", default="")
    args = ap.parse_args()

    dist = Path(args.dist).resolve()
    settings_dir = dist / "browser/defaults/settings/main"
    version = args.version
    if not version:
        ini = dist / "application.ini"
        try:
            for line in ini.read_text(errors="replace").splitlines():
                if line.startswith("Version="):
                    version = line.split("=", 1)[1].strip()
                    break
        except OSError:
            pass
    if not version:
        raise SystemExit("could not determine application version (pass --version)")
    print(f"tracking_lists: target version {version}")

    metadata = http_json(METADATA_URL)["data"]
    payload = http_json(RECORDS_URL)["data"]
    selected = [r for r in payload if matches_filter(r.get("filter_expression"), version)]
    if not selected:
        raise SystemExit("no tracking-protection records matched this version")

    names = {}
    for record in selected:
        name = record.get("Name")
        if not name:
            raise SystemExit(f"record missing Name: {record.get('id')!r}")
        if name in names:
            raise SystemExit(f"duplicate table {name} after filtering: {record.get('id')}")
        names[name] = record
        att = record.get("attachment") or {}
        for field in ("hash", "size", "location"):
            if field not in att:
                raise SystemExit(f"record {name} attachment missing {field}")

    cdn = args.cdn
    if not cdn:
        try:
            root = http_json(f"{SERVER}/")
            cdn = root.get("capabilities", {}).get("attachments", {}).get("base_url", "")
        except Exception:
            cdn = ""
    if not cdn:
        cdn = DEFAULT_CDN
    if not cdn.endswith("/"):
        cdn += "/"

    dump_dir = settings_dir / COLLECTION
    if dump_dir.exists():
        shutil.rmtree(dump_dir)
    dump_dir.mkdir(parents=True, exist_ok=True)

    dump_records = []
    total_bytes = 0
    for name in sorted(names):
        record = dict(names[name])
        record.pop("filter_expression", None)
        att = record["attachment"]
        url = cdn + att["location"].lstrip("/")
        data = http_bytes(url)
        digest = hashlib.sha256(data).hexdigest()
        if len(data) != int(att["size"]) or digest != att["hash"]:
            raise SystemExit(
                f"attachment mismatch for {name}: got size={len(data)} sha256={digest}, "
                f"expected size={att['size']} sha256={att['hash']}"
            )
        (dump_dir / record["id"]).write_bytes(data)
        (dump_dir / f"{record['id']}.meta.json").write_text(
            json.dumps(record, sort_keys=True, separators=(",", ":")),
            encoding="utf-8",
        )
        dump_records.append(record)
        total_bytes += len(data)

    timestamp = int(metadata.get("last_modified") or max(r.get("last_modified", 0) for r in dump_records))
    envelope = {"data": dump_records, "timestamp": timestamp}
    dump_path = settings_dir / f"{COLLECTION}.json"
    dump_path.write_text(json.dumps(envelope, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    dump_hash = hashlib.sha256(dump_path.read_bytes()).hexdigest()

    print(
        f"tracking_lists: {len(dump_records)} tables, {total_bytes} attachment bytes, "
        f"timestamp={timestamp}, dump_sha256={dump_hash[:16]}… -> {dump_path}"
    )
    print("fetch_tracking_lists OK")


if __name__ == "__main__":
    main()
