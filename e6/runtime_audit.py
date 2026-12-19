#!/usr/bin/env python3
"""Runtime audit for the built browser.

Launches the binary headless with Marionette, then checks live state that a
static file sentinel cannot: effective prefs, identity, the command palette
object, and that a page actually loads.

    python e6/runtime_audit.py <path-to-firefox[.exe]> [--report]

--report prints the captured state and exits 0 (for a dry run on another
build); without it, missing expectations fail with exit 1.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from marionette_driver.marionette import Marionette

APP_ID = "{7c9c2f6e-3d0a-4a1e-9e6f-2b7f5d4a1c11}"
PORT = int(os.environ.get("MARIONETTE_PORT", "2828"))


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: runtime_audit.py <browser> [--report]")
    binary = sys.argv[1]
    report_only = "--report" in sys.argv[2:]

    profile = tempfile.mkdtemp(prefix="canon-audit-")
    env = {**os.environ}
    env.pop("MOZ_HEADLESS", None)
    env["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"
    if os.environ.get("AUDIT_SANDBOX_OFF"):
        env["MOZ_DISABLE_CONTENT_SANDBOX"] = "1"

    args = [binary, "--marionette", "--headless", "--profile", profile]
    proc = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    client = None
    try:
        for _ in range(120):
            if proc.poll() is not None:
                raise SystemExit(f"browser exited early rc={proc.returncode}")
            try:
                client = Marionette(host="127.0.0.1", port=PORT)
                client.start_session()
                break
            except Exception:
                time.sleep(1)
        if client is None:
            raise SystemExit("could not connect to Marionette")

        # Page load check in content context. WebDriver refuses/hangs on
        # data: navigation, so serve a tiny page on loopback.
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b"<!doctype html><title>audit-ok</title><p>audit body</p>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            page_url = f"http://127.0.0.1:{server.server_address[1]}/"
            client.navigate(page_url)
            title = client.execute_script("return document.title")
        finally:
            server.shutdown()

        # Live state in chrome context.
        client.set_context("chrome")
        state = client.execute_script("""
          const b = (k) => { try { return Services.prefs.getBoolPref(k); } catch (e) { return "ERR"; } };
          const i = (k) => { try { return Services.prefs.getIntPref(k); } catch (e) { return "ERR"; } };
          const s = (k) => { try { return Services.prefs.getStringPref(k); } catch (e) { return "ERR"; } };
          return {
            appID: Services.appinfo.ID,
            appName: Services.appinfo.name,
            vendor: Services.appinfo.vendor,
            verticalTabs: b("sidebar.verticalTabs"),
            rfp: b("privacy.resistFingerprinting"),
            letterboxing: b("privacy.resistFingerprinting.letterboxing"),
            trrMode: i("network.trr.mode"),
            trrUri: s("network.trr.uri"),
            mlChat: b("browser.ml.chat.enabled"),
            smartwindow: b("browser.smartwindow.enabled"),
            updateAuto: b("app.update.auto"),
            cookieBehavior: i("network.cookie.cookieBehavior"),
            paletteObject: typeof window.gCommandPalette !== "undefined",
            paletteOverlay: !!document.getElementById("command-palette-overlay"),
          };
        """)
        state["pageTitle"] = title

        print(json.dumps(state, indent=2, sort_keys=True))

        if report_only:
            return

        failures = []
        expect = [
            (state.get("appID") == APP_ID, f"appID is {state.get('appID')} not {APP_ID}"),
            (state.get("verticalTabs") is True, "sidebar.verticalTabs is not true"),
            (state.get("rfp") is True, "privacy.resistFingerprinting is not true"),
            (state.get("letterboxing") is True, "letterboxing is not true"),
            (state.get("trrMode") == 2, "network.trr.mode is not 2 (TRR first, fallback)"),
            ("dns.mullvad.net" in str(state.get("trrUri")), "DoH uri is not Mullvad"),
            (state.get("mlChat") is False, "browser.ml.chat.enabled is not false"),
            (state.get("smartwindow") is False, "browser.smartwindow.enabled is not false"),
            (state.get("updateAuto") is False, "app.update.auto is not false"),
            (state.get("cookieBehavior") == 5, "cookieBehavior is not 5 (TCP)"),
            (state.get("paletteObject") is True, "gCommandPalette missing in the live window"),
            (state.get("paletteOverlay") is True, "palette overlay missing in the live window"),
            (title == "audit-ok", f"page title is {title!r}"),
        ]
        for ok, message in expect:
            if not ok:
                failures.append(message)

        if failures:
            print("RUNTIME AUDIT FAILED:", file=sys.stderr)
            for message in failures:
                print(f"  - {message}", file=sys.stderr)
            raise SystemExit(1)
        print("RUNTIME AUDIT OK")
    finally:
        if client is not None:
            try:
                client.delete_session()
            except Exception:
                pass
        try:
            proc.terminate()
            proc.wait(timeout=15)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
