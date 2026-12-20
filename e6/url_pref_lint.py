#!/usr/bin/env python3
"""URL-pref linter: no unapproved shipped network URL defaults may remain.

    python e6/url_pref_lint.py <dist/bin> <path/to/modules/libpref/init/all.js>

Effective defaults are merged in pref load order:
  all.js (base source defaults compiled into the build)
  <dist>/browser/defaults/preferences/firefox.js (preprocessed channel defaults)
  <dist>/browser/defaults/preferences/firefox-branding.js (fork overrides)

Every resulting http(s)/ws(s)/ftp value must be either:
  - a static help/info link opened only by user navigation (HELP_NAMES), or
  - one of the intentional endpoints (INTENTIONAL: Mullvad DoH, and the
    production Remote Settings server URL needed to load bundled dumps while
    the DisableRemoteSettings policy blocks network sync), or
  - not a request URL (CSP source-list strings, skipped).
Everything else must be blank or the feature disabled. Exits 1 on leftovers.
"""

import re
import sys
from pathlib import Path

PREF_RE = re.compile(r'^\s*pref\("([^"]+)",\s*"([^"]*)"\);', re.M)
URL_RE = re.compile(r'https?://|wss?://|ftp://')

# Static help/info links: only followed if the user clicks them; never fetched
# by browser background code.
HELP_NAMES = {
    "app.feedback.baseURL",
    "app.normandy.shieldLearnMoreUrl",
    "app.support.baseURL",
    "browser.contentblocking.report.cookie.url",
    "browser.contentblocking.report.cryptominer.url",
    "browser.contentblocking.report.fingerprinter.url",
    "browser.contentblocking.report.lockwise.how_it_works.url",
    "browser.contentblocking.report.social.url",
    "browser.contentblocking.report.tracker.url",
    "browser.geolocation.warning.infoURL",
    "browser.lna.warning.infoURL",
    "browser.search.searchEnginesURL",
    "browser.xr.warning.infoURL",
    "devtools.performance.recording.ui-base-url",
    "toolkit.datacollection.infoURL",
}

INTENTIONAL = {
    "network.trr.uri": "https://dns.mullvad.net/dns-query",
    "network.trr.custom_uri": "https://dns.mullvad.net/dns-query",
    "services.settings.server": "https://firefox.settings.services.mozilla.com/v2",
}

# Shipped CSP source-list strings contain https://* but are not request URLs.
SKIP_NAMES = {
    "extensions.webextensions.base-content-security-policy",
    "extensions.webextensions.base-content-security-policy.v3-with-localhost",
    # ASan-reporter-only pref inside #ifdef MOZ_ASAN_REPORTER; not built in
    # release/artifact builds and never shipped.
    "asanreporter.apiurl",
}


def parse_pref_strings(path):
    out = {}
    try:
        text = Path(path).read_text(errors="replace")
    except OSError:
        return out
    for m in PREF_RE.finditer(text):
        out[m.group(1)] = m.group(2)
    return out


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: url_pref_lint.py <dist/bin> <all.js>")
    dist = Path(sys.argv[1]).resolve()
    all_js = Path(sys.argv[2]).resolve()
    if not all_js.is_file():
        raise SystemExit(f"all.js not found: {all_js}")

    prefs = {}
    prefs.update(parse_pref_strings(all_js))
    for rel in (
        "browser/defaults/preferences/firefox.js",
        "browser/defaults/preferences/firefox-branding.js",
    ):
        prefs.update(parse_pref_strings(dist / rel))

    urls = {n: v for n, v in prefs.items() if URL_RE.search(v)}
    bad = []
    intentional_seen = 0
    for name, value in sorted(urls.items()):
        if name in SKIP_NAMES:
            continue
        if name in INTENTIONAL:
            if value != INTENTIONAL[name]:
                bad.append(f"{name} must be {INTENTIONAL[name]!r}, got {value!r}")
            else:
                intentional_seen += 1
            continue
        if name in HELP_NAMES:
            continue
        bad.append(f"{name} = {value}")

    print(
        f"url_pref_lint: {len(prefs)} effective pref names, {len(urls)} URL values, "
        f"{len(HELP_NAMES & urls.keys())} help links, {intentional_seen} intentional, "
        f"{len(bad)} unapproved"
    )
    if bad:
        print("UNAPPROVED URL DEFAULTS (blank them in fork prefs or allow as help):", file=sys.stderr)
        for entry in bad:
            print("  -", entry, file=sys.stderr)
        raise SystemExit(1)
    print("url_pref_lint OK")


if __name__ == "__main__":
    main()
