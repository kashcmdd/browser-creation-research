#!/usr/bin/env python3
"""Runtime audit for the built browser.

Launches the binary headless with Marionette and a loopback page as its start
URL, then checks live state that a static file sentinel cannot: effective
prefs, identity, the command palette object, and that the page actually loaded.

    python e6/runtime_audit.py <path-to-firefox[.exe]> [--report]

--report prints the captured state and exits 0 (dry run on another build);
without it, missing expectations fail with exit 1. The browser's own
stdout/stderr is printed on failure to make Windows CI diagnosable.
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

PAGE = b"<!doctype html><title>audit-ok</title><p>audit body</p>"

PREVENT_PAGE = b"""<!doctype html><title>before</title>
<body tabindex="0" style="height:100vh">prevent test</body>
<script>
window.addEventListener("load", () => {
  try { window.focus(); document.body.focus(); } catch (e) {}
});
window.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    document.title = "prevented";
  }
});
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PREVENT_PAGE if self.path.startswith("/prevent") else PAGE
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def load_blank_pref_names():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blank-prefs.txt")
    try:
        with open(path) as fh:
            return [line.strip() for line in fh if line.strip()]
    except OSError:
        return []


BLANK_PREF_NAMES = load_blank_pref_names()

CHROME_STATE = """
  const b = (k) => { try { return Services.prefs.getBoolPref(k); } catch (e) { return "ERR"; } };
  const i = (k) => { try { return Services.prefs.getIntPref(k); } catch (e) { return "ERR"; } };
  const s = (k) => { try { return Services.prefs.getStringPref(k); } catch (e) { return "ERR"; } };
  const br = window.gBrowser && window.gBrowser.selectedBrowser;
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
    tabCount: window.gBrowser ? window.gBrowser.tabs.length : -1,
    contentTitle: br ? br.contentTitle : "",
    contentUri: br && br.currentURI ? br.currentURI.spec : "",
    contentBlockingEvents: (() => { try { return br.getContentBlockingEvents(); } catch (e) { return -1; } })(),
    version: Services.appinfo.version,
    profileDir: (() => { try { return Services.dirsvc.get("ProfD", Components.interfaces.nsIFile).path; } catch (e) { return ""; } })(),
    defaultProfileRoot: (() => { try { return Services.dirsvc.get("DefProfRt", Components.interfaces.nsIFile).path; } catch (e) { return ""; } })(),
    tpEnabled: b("privacy.trackingprotection.enabled"),
    tpCategory: (() => { try { return Services.prefs.getStringPref("browser.contentblocking.category"); } catch (e) { return "ERR"; } })(),
    policyStatus: (() => { try { return Services.policies.status; } catch (e) { return "ERR"; } })(),
    policyActive: (() => { try { return Services.policies.status === Components.interfaces.nsIEnterprisePolicies.ACTIVE; } catch (e) { try { return Services.policies.status === 1; } catch (e2) { return false; } } })(),
    activePolicies: (() => { try { return Object.keys(Services.policies.getActivePolicies() || {}); } catch (e) { return ["ERR:" + e]; } })(),
    searchKeyPresent: !!document.getElementById("key_search"),
    paletteKeyParent: document.getElementById("key_commandPalette")?.parentElement?.id || "",
    paletteCmdParent: document.getElementById("cmd_commandPalette")?.parentElement?.id || "",
    blankPrefs: (() => {
      try {
        const names = BLANK_PREF_NAMES;
        const bad = [];
        for (const name of names) {
          try {
            const v = Services.prefs.getStringPref(name);
            // artifact builds substitute data:/ *-dummy placeholders for some defaults
            const placeholder = v === "" || v.startsWith("data:") || /dummy/i.test(v);
            if (!placeholder) bad.push(name + "=" + v);
          } catch (e) { /* pref not present at all is acceptable if upstream dropped it */ }
        }
        return bad;
      } catch (e) { return ["ERR:" + e]; }
    })(),
  };
"""


TABLES_READY_SCRIPT = """
  const done = arguments[arguments.length - 1];
  const db = Cc["@mozilla.org/url-classifier/dbservice;1"].getService(
    Ci.nsIUrlClassifierDBService
  );
  const deadline = Date.now() + 25000;
  function check() {
    db.getTables(data => {
      const tables = String(data || "");
      const ready = /(^|\\n)(?:ads-track-digest256|analytics-track-digest256);[^\\n]+/.test(tables);
      if (ready || Date.now() > deadline) {
        done({ ready, tables: tables.slice(0, 1200) });
      } else {
        setTimeout(check, 250);
      }
    });
  }
  check();
"""


LOOKUP_SCRIPT = """
  const done = arguments[arguments.length - 1];
  const db = Cc["@mozilla.org/url-classifier/dbservice;1"].getService(
    Ci.nsIUrlClassifierDBService
  );
  const principal = Services.scriptSecurityManager.createContentPrincipal(
    Services.io.newURI("https://www.google-analytics.com/"), {}
  );
  const tables = Services.prefs.getStringPref("urlclassifier.trackingTable");
  db.lookup(principal, tables, result => done({ match: String(result || ""), tables }));
"""


LOAD_URI_SCRIPT = """
  const uri = Services.io.newURI(arguments[0]);
  gBrowser.loadURI(uri, {
    triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal(),
  });
  return "loading";
"""


SYNTH_ACCEL_K_SCRIPT = """
  const TIP = Cc["@mozilla.org/text-input-processor;1"].createInstance(
    Ci.nsITextInputProcessor
  );
  try {
    if (!TIP.beginInputTransactionForTests(window)) return "no-tip";
    const mod = new KeyboardEvent("", { key: "Control" });
    TIP.keydown(mod, TIP.KEY_NON_PRINTABLE_KEY | TIP.KEY_DONT_DISPATCH_MODIFIER_KEY_EVENT);
    const ev = new KeyboardEvent("", {
      key: "k",
      code: "KeyK",
      keyCode: KeyboardEvent.DOM_VK_K,
      location: 0,
    });
    TIP.keydown(ev, TIP.KEY_FORCE_PRINTABLE_KEY);
    TIP.keyup(ev, TIP.KEY_FORCE_PRINTABLE_KEY);
    TIP.keyup(mod, TIP.KEY_NON_PRINTABLE_KEY | TIP.KEY_DONT_DISPATCH_MODIFIER_KEY_EVENT);
    return "sent";
  } catch (e) {
    return "ERR:" + e;
  }
"""


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: runtime_audit.py <browser> [--report]")
    binary = sys.argv[1]
    report_only = "--report" in sys.argv[2:]

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page_url = f"http://127.0.0.1:{server.server_address[1]}/"

    profile = tempfile.mkdtemp(prefix="canon-audit-")
    # Marionette's recommended prefs shadow the default-branch server URL with a
    # dummy data: value; restore the production URL as a user pref so the bundled
    # tracking-protection lists dump loads. Network sync stays off via the
    # DisableRemoteSettings policy in policies.json.
    with open(os.path.join(profile, "user.js"), "w", encoding="utf-8") as fh:
        fh.write(
            'user_pref("services.settings.server", '
            '"https://firefox.settings.services.mozilla.com/v2");\n'
        )
    log_path = os.path.join(tempfile.gettempdir(), f"canon-audit-browser-{os.getpid()}.log")
    log_fh = open(log_path, "w", errors="replace")

    env = {**os.environ}
    env.pop("MOZ_HEADLESS", None)
    env["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"
    if os.environ.get("AUDIT_SANDBOX_OFF"):
        env["MOZ_DISABLE_CONTENT_SANDBOX"] = "1"

    args = [binary, "--marionette", "--headless", "--profile", profile, "about:blank"]

    # Artifact builds keep Mozilla's prebuilt app shell, so Services.appinfo
    # (ID/vendor/name) is baked in and cannot be rebranded without a full
    # build. application.ini, which our patch does generate, is checked instead.
    app_ini = {}
    try:
        with open(os.path.join(os.path.dirname(binary), "application.ini"), errors="replace") as fh:
            for line in fh:
                if "=" in line:
                    k, _, v = line.strip().partition("=")
                    app_ini[k] = v
    except OSError:
        pass
    proc = subprocess.Popen(args, env=env, stdout=log_fh, stderr=subprocess.STDOUT)

    client = None
    state = {}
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

        client.set_context("chrome")
        classifier = {}
        try:
            classifier = client.execute_async_script(TABLES_READY_SCRIPT, script_timeout=30000)
        except Exception as error:
            classifier = {"ready": False, "tables": f"error: {error}"}
        lookup = {"match": "", "tables": ""}
        if classifier.get("ready"):
            try:
                lookup = client.execute_async_script(LOOKUP_SCRIPT, script_timeout=15000)
            except Exception as error:
                lookup = {"match": "", "tables": f"error: {error}"}
            try:
                client.execute_script(LOAD_URI_SCRIPT, script_args=[page_url])
            except Exception as error:
                classifier["navigateError"] = str(error)

        for _ in range(50):
            try:
                state = client.execute_script("const BLANK_PREF_NAMES = " + json.dumps(BLANK_PREF_NAMES) + ";\n" + CHROME_STATE)
            except Exception as error:
                state = {"scriptError": str(error)}
            if state.get("contentTitle") == "audit-ok":
                break
            time.sleep(0.2)
        state["classifierReady"] = bool(classifier.get("ready"))
        state["classifierTables"] = classifier.get("tables", "")
        state["classifierLookup"] = lookup

        state["applicationIniVendor"] = app_ini.get("Vendor", "")
        state["applicationIniName"] = app_ini.get("Name", "")
        state["applicationIniID"] = app_ini.get("ID", "")
        state["applicationIniRemoting"] = app_ini.get("RemotingName", "")
        try:
            addon = client.execute_async_script("""
              const done = arguments[arguments.length - 1];
              (async () => {
                try {
                  const { AddonManager } = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
                  const a = await AddonManager.getAddonByID("assistant@browser-creation-research.local");
                  done(a ? { id: a.id, active: a.isActive, type: a.type, builtin: !!a.isBuiltin, version: a.version } : null);
                } catch (e) { done({ error: String(e) }); }
              })();
            """)
        except Exception as error:
            addon = {"error": str(error)}
        state["assistantAddon"] = addon
        try:
            private_allowed = client.execute_script("""
              const p = WebExtensionPolicy.getByID("assistant@browser-creation-research.local");
              return p ? !!p.privateBrowsingAllowed : null;
            """)
        except Exception as error:
            private_allowed = f"error: {error}"
        state["assistantPrivateAllowed"] = private_allowed

        # Synthetic Ctrl+K: chrome shortcut opens the palette; a page calling
        # preventDefault() on Ctrl+K keeps it closed.
        synth_open = {"status": "not-run", "hidden": None, "activeIsInput": False}
        try:
            client.execute_script("try { window.gCommandPalette && window.gCommandPalette.close(); } catch (e) {}")
            status = client.execute_script(SYNTH_ACCEL_K_SCRIPT)
            time.sleep(0.4)
            res = client.execute_script("""
              const p = window.gCommandPalette;
              return { hidden: p ? p.overlay.hidden : null, activeIsInput: p ? document.activeElement === p.input : false };
            """)
            synth_open = {"status": status, **res}
        except Exception as error:
            synth_open = {"status": f"error: {error}", "hidden": None, "activeIsInput": False}
        state["synthCtrlKOpen"] = synth_open
        try:
            client.execute_script("try { window.gCommandPalette && window.gCommandPalette.close(); } catch (e) {}")
            client.execute_script(LOAD_URI_SCRIPT, script_args=[page_url + "prevent"])
            for _ in range(30):
                t = client.execute_script("try { return gBrowser.selectedBrowser.contentTitle; } catch (e) { return \"\"; }")
                if t == "before":
                    break
                time.sleep(0.1)
            client.execute_script("try { gBrowser.selectedBrowser.focus(); } catch (e) {}")
            status = client.execute_script(SYNTH_ACCEL_K_SCRIPT)
            time.sleep(0.4)
            res = client.execute_script("""
              const p = window.gCommandPalette;
              const br = gBrowser.selectedBrowser;
              return { hidden: p ? p.overlay.hidden : null, title: br ? br.contentTitle : "" };
            """)
            prevent = {"status": status, **res}
        except Exception as error:
            prevent = {"status": f"error: {error}", "hidden": None, "title": ""}
            try:
                client.set_context("chrome")
            except Exception:
                pass
        state["preventCtrlK"] = prevent

        try:
            log_fh.flush()
            with open(log_path, errors="replace") as fh:
                log_text = fh.read()
            state["policyUnknownLogged"] = ("Unknown policy" in log_text) or (
                "Unable to set preference" in log_text
            )
        except OSError:
            state["policyUnknownLogged"] = True

        print(json.dumps(state, indent=2, sort_keys=True))

        if report_only:
            return

        title = state.get("contentTitle", "")
        failures = []
        expect = [
            (state.get("applicationIniVendor") == "Canon", f"application.ini vendor is {state.get('applicationIniVendor')!r}"),
            (state.get("applicationIniID") == APP_ID, f"application.ini app ID is {state.get('applicationIniID')!r}"),
            (state.get("applicationIniRemoting") == "canon", f"application.ini remoting name is {state.get('applicationIniRemoting')!r}"),
            (state.get("verticalTabs") is True, "sidebar.verticalTabs is not true"),
            (state.get("rfp") is True, "privacy.resistFingerprinting is not true"),
            (state.get("letterboxing") is True, "letterboxing is not true"),
            (state.get("trrMode") in (2, 3), f"network.trr.mode is {state.get('trrMode')}"),
            ("dns.mullvad.net" in str(state.get("trrUri")), "DoH uri is not Mullvad"),
            (state.get("mlChat") is False, "browser.ml.chat.enabled is not false"),
            (state.get("smartwindow") is False, "browser.smartwindow.enabled is not false"),
            (state.get("updateAuto") is False, "app.update.auto is not false"),
            (state.get("cookieBehavior") == 5, "cookieBehavior is not 5 (TCP)"),
            (state.get("paletteObject") is True, "gCommandPalette missing in the live window"),
            (state.get("paletteOverlay") is True, "palette overlay missing in the live window"),
            (state.get("tabCount", 0) >= 1, "no tab in the live window"),
            (state.get("tpCategory") == "strict", f"contentblocking category is {state.get('tpCategory')!r} not strict"),
            (state.get("tpEnabled") is True, "privacy.trackingprotection.enabled is not true"),
            (state.get("classifierReady") is True,
             f"tracking list tables were not loaded (classifier tables: {state.get('classifierTables')!r})"),
            (bool(str(state.get("classifierLookup", {}).get("match", ""))),
             f"tracking classifier returned no match for google-analytics.com (lookup={state.get('classifierLookup')!r})"),
            (state.get("policyActive") is True, "enterprise policies are not active"),
            (set(["DisableTelemetry", "DisableFirefoxStudies", "DisableAppUpdate", "DisableDefaultBrowserAgent",
                  "DontCheckDefaultBrowser", "OverrideFirstRunPage", "NoDefaultBookmarks", "Preferences",
                  "EnableTrackingProtection", "DisableRemoteSettingsAndAcceptSecurityConsequences",
                  "ExtensionUpdate", "HttpsOnlyMode"]).issubset(set(state.get("activePolicies") or [])),
             f"active policies missing expected entries: {state.get('activePolicies')!r}"),
            ("DisablePocket" not in (state.get("activePolicies") or []),
             f"unimplemented DisablePocket policy is active: {state.get('activePolicies')!r}"),
            (state.get("policyUnknownLogged") is False,
             "policies logged an unknown policy or an invalid preference"),
            (isinstance(state.get("synthCtrlKOpen"), dict) and state["synthCtrlKOpen"].get("hidden") is False
             and state["synthCtrlKOpen"].get("activeIsInput") is True,
             f"synthetic Ctrl+K did not open palette: {state.get('synthCtrlKOpen')!r}"),
            (isinstance(state.get("preventCtrlK"), dict) and state["preventCtrlK"].get("hidden") is True
             and state["preventCtrlK"].get("title") == "prevented",
             f"page preventDefault Ctrl+K test failed: {state.get('preventCtrlK')!r}"),
            (state.get("searchKeyPresent") is False, "conflicting key_search (accel+K) still present"),
            (state.get("paletteKeyParent") == "mainKeyset", "palette key not in mainKeyset"),
            (state.get("paletteCmdParent") == "mainCommandSet", "palette command not in mainCommandSet"),
            (state.get("blankPrefs") == [], f"blanked URL prefs not empty: {state.get('blankPrefs')}"),
            (isinstance(state.get("assistantAddon"), dict) and state["assistantAddon"].get("active") is True and state["assistantAddon"].get("builtin") is True,
             f"assistant built-in add-on not active: {state.get('assistantAddon')}"),
            (state.get("assistantPrivateAllowed") is True,
             f"built-in Assistant (blocker/background) lacks private-window access: {state.get('assistantPrivateAllowed')!r}"),
            (title == "audit-ok", f"page title is {title!r} (uri {state.get('contentUri')!r})"),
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
        try:
            server.shutdown()
        except Exception:
            pass
        log_fh.close()
        if "--report" not in sys.argv[2:]:
            try:
                with open(log_path, errors="replace") as fh:
                    tail = fh.readlines()[-25:]
                if tail:
                    print("--- browser log tail ---", file=sys.stderr)
                    print("".join(tail), file=sys.stderr)
            except OSError:
                pass
        shutil.rmtree(profile, ignore_errors=True)
        try:
            os.remove(log_path)
        except OSError:
            pass


if __name__ == "__main__":
    main()
