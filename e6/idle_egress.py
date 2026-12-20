#!/usr/bin/env python3
"""Traffic-capture audit for a fresh headless profile.

Starts a loopback logging proxy, launches the browser with a throwaway profile
whose only overridden prefs point HTTP/HTTPS at that proxy, proves the capture
works with one deliberate navigation to a .invalid host, then idles for
--idle seconds (default 35, enough to cover Firefox's 30s startup timers) and
fails if any unsolicited connection is made to a host outside --allow.

The privacy baseline (P1) expects an idle fresh profile to make no unsolicited
network calls. The only allowed host is the configured DoH endpoint (TRR), and
only if the browser chooses to make one.

    python e6/idle_egress.py <path-to-firefox[.exe]> [--idle 35] [--allow host,...]
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

from marionette_driver.marionette import Marionette

PORT = int(os.environ.get("MARIONETTE_PORT", "2828"))
PROBE_URL = "https://egress-probe.invalid/"
PROBE_HOST = "egress-probe.invalid"
DEFAULT_ALLOW = ["dns.mullvad.net"]

records = []
records_lock = threading.Lock()


class LoggingProxy:
    """Minimal HTTP proxy that logs CONNECT hosts and absolute-URI requests
    without terminating TLS, then closes the connection."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.closed = False

    def serve_forever(self):
        while not self.closed:
            try:
                conn, _addr = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        try:
            conn.settimeout(3)
            data = b""
            while b"\r\n\r\n" not in data and len(data) < 16384:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
            line = data.split(b"\r\n", 1)[0].decode("latin1", "replace")
            parts = line.split()
            if len(parts) >= 2:
                method, target = parts[0], parts[1]
                if method == "CONNECT":
                    host = target.rsplit(":", 1)[0]
                else:
                    parsed = urlsplit(target)
                    host = parsed.hostname or target
                with records_lock:
                    records.append(
                        {
                            "t": round(time.time(), 2),
                            "method": method,
                            "host": host,
                            "target": target[:200],
                        }
                    )
            if line.startswith("CONNECT"):
                conn.sendall(
                    b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n"
                    b"Connection: close\r\n\r\n"
                )
            else:
                conn.sendall(
                    b"HTTP/1.1 204 No Content\r\nContent-Length: 0\r\n"
                    b"Connection: close\r\n\r\n"
                )
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def close(self):
        self.closed = True
        try:
            self.sock.close()
        except OSError:
            pass


def snapshot():
    with records_lock:
        return list(records)


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: idle_egress.py <browser> [--idle N] [--allow host,...]")
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("--idle", type=float, default=35.0)
    ap.add_argument("--allow", default=",".join(DEFAULT_ALLOW))
    args = ap.parse_args()

    binary = args.binary
    allow = {h.strip().lower() for h in args.allow.split(",") if h.strip()}

    proxy = LoggingProxy()
    threading.Thread(target=proxy.serve_forever, daemon=True).start()

    profile = tempfile.mkdtemp(prefix="canon-egress-")
    with open(os.path.join(profile, "user.js"), "w", encoding="utf-8") as fh:
        fh.write(
            "user_pref(\"network.proxy.type\", 1);\n"
            "user_pref(\"network.proxy.http\", \"127.0.0.1\");\n"
            f"user_pref(\"network.proxy.http_port\", {proxy.port});\n"
            "user_pref(\"network.proxy.ssl\", \"127.0.0.1\");\n"
            f"user_pref(\"network.proxy.ssl_port\", {proxy.port});\n"
            "user_pref(\"network.proxy.allow_hijacking_localhost\", true);\n"
            "user_pref(\"network.proxy.no_proxies_on\", \"\");\n"
            # Marionette shadows the server URL default with a dummy data: URL;
            # restore prod so the bundled tracking-list dump is exercised. The
            # DisableRemoteSettings policy keeps Remote Settings sync offline.
            "user_pref(\"services.settings.server\", "
            "\"https://firefox.settings.services.mozilla.com/v2\");\n"
        )

    env = {**os.environ}
    env.pop("MOZ_HEADLESS", None)
    env["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"
    if os.environ.get("AUDIT_SANDBOX_OFF"):
        env["MOZ_DISABLE_CONTENT_SANDBOX"] = "1"

    log_path = os.path.join(tempfile.gettempdir(), f"canon-egress-browser-{os.getpid()}.log")
    log_fh = open(log_path, "w", errors="replace")
    proc = subprocess.Popen(
        [binary, "--no-remote", "--marionette", "--headless", "--profile", profile, "about:blank"],
        env=env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
    )

    client = None
    probe_ok = False
    idle_records = []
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

        # Prove the proxy is actually capturing this browser's egress. Use a
        # bounded XMLHttpRequest from the chrome context rather than a page
        # navigation, so a slow/failed probe load cannot block for minutes.
        try:
            client.set_context("chrome")
            client.execute_async_script(
                """
                const done = arguments[arguments.length - 1];
                let finished = false;
                const finish = why => {
                  if (!finished) { finished = true; done(why); }
                };
                try {
                  const xhr = new XMLHttpRequest();
                  xhr.open("GET", arguments[0], true);
                  xhr.timeout = 3000;
                  xhr.onloadend = () => finish("loadend");
                  xhr.onerror = () => finish("error");
                  xhr.ontimeout = () => finish("timeout");
                  xhr.send();
                } catch (e) { finish("exception"); }
                setTimeout(() => finish("timer"), 4000);
                """,
                script_args=[PROBE_URL],
                script_timeout=8000,
            )
        except Exception:
            pass
        deadline = time.time() + 15
        while time.time() < deadline:
            if any(r["host"].lower() == PROBE_HOST for r in snapshot()):
                probe_ok = True
                break
            time.sleep(0.25)

        with records_lock:
            records.clear()

        idle_start = time.time()
        while time.time() - idle_start < args.idle:
            time.sleep(0.5)
        idle_records = snapshot()
        for rec in idle_records:
            rec["t"] = round(rec["t"] - idle_start, 1)

        unexpected = [r for r in idle_records if r["host"].lower() not in allow]
        summary = {
            "probeCaptured": probe_ok,
            "idleSeconds": args.idle,
            "allow": sorted(allow),
            "connections": idle_records,
            "unexpected": unexpected,
        }
        print(json.dumps(summary, indent=2, sort_keys=True))

        failures = []
        if not probe_ok:
            failures.append("proxy capture probe was not observed (egress capture not active)")
        if unexpected:
            failures.append(
                "unexpected idle egress: "
                + ", ".join(f"{r['host']} ({r['method']})" for r in unexpected)
            )
        if failures:
            print("IDLE EGRESS AUDIT FAILED:", file=sys.stderr)
            for message in failures:
                print(f"  - {message}", file=sys.stderr)
            raise SystemExit(1)
        print("IDLE EGRESS AUDIT OK")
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
        proxy.close()
        log_fh.close()
        if "--verbose-log" in sys.argv:
            try:
                with open(log_path, errors="replace") as fh:
                    print("--- browser log tail ---", file=sys.stderr)
                    print("".join(fh.readlines()[-25:]), file=sys.stderr)
            except OSError:
                pass
        shutil.rmtree(profile, ignore_errors=True)
        try:
            os.remove(log_path)
        except OSError:
            pass


if __name__ == "__main__":
    main()
