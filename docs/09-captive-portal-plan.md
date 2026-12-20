# 09 — Captive portal & HTTPS-only plan

**Status: open / plan only (not deployed).** The browser currently disables
captive-portal and connectivity detection and blanks the Mozilla endpoint:

```
network.captive-portal-service.enabled = false
network.connectivity-service.enabled   = false
captivedetect.canonicalURL             = ""
dom.security.https_only_mode           = true
```

TRR is mode 2 (DoH first, system fallback), so DNS can still work on a portal.
The remaining gap is UX/network edge cases:

- **Hotel/airport/cafe Wi-Fi:** the portal intercepts DNS and HTTP; HTTPS-only
  mode cannot upgrade the portal's HTTP login page, and with captive detection
  disabled Firefox does not offer the "open login page" flow. The portal has to
  be completed in another browser unless a temporary HTTP exception is added.
- **Tailnet/private HTTP:** `100.64.0.0/10` (Tailscale CGNAT) and `10.0.0.0/8`
  resources served over plain HTTP are not "local" to HTTPS-Only's normal
  loopback/RFC1918 exemption and will be upgraded/fail. All homelab services
  are already TLS-terminated by `tailscale serve`, but ad-hoc HTTP services on
  the tailnet or LAN routers are affected.
- **Why detection is off:** Firefox's default detector phones home to
  `detectportal.firefox.com` / `firefox-portal-detection.com`. Blanking it
  avoided that Mozilla call while keeping the idle-egress audit clean.

## Plan

1. **Self-hosted 204 endpoint on the homelab.**
   - Run a tiny loopback HTTP service that answers `GET /canon/captive` with
     `204 No Content`, empty body, no redirects, no cache, on a dedicated
     localhost port. It must not be proxied to Vaultwarden or any existing
     service.
   - Mount it with `tailscale serve` as an additional path on the existing
     Funnel hostname *without replacing* the `/` → `127.0.0.1:8082` handler,
     e.g. `tailscale serve --https=443 --set-path=/canon/captive
     http://127.0.0.1:<port>`, then verify `tailscale serve status` still lists
     `/` → `127.0.0.1:8082` and `curl -sI
     https://<homelab-funnel-host>/canon/captive` returns `204`.
   - Tailscale Funnel only serves HTTPS. Firefox's detector wants a plain
     **HTTP** canonical URL to observe interception, plus an HTTPS check URL to
     distinguish "portal that does not actually block traffic." Options for the
     HTTP leg: a `tailscale serve --http=80 /canon/captive` handler reachable on
     the tailnet (works when Tailscale is connected; not from a hotspot before
     login), or a public Cloudflare Tunnel route on `<homelab-domain>` that serves
     plain HTTP without forcing an HTTPS redirect. Decide which threat model
     matters (owner's travel/hotel use vs. tailnet-only) before enabling.
2. **Point Firefox at it and re-enable detection.**
   - Set `captivedetect.canonicalContent` to `""` (expects empty 200/204 body),
     `captivedetect.canonicalURL` to the chosen HTTP endpoint, and
     `captivedetect.httpsCheck.url` to the HTTPS 204 endpoint; keep
     `captivedetect.httpsCheck.enabled=true`.
   - Set `network.captive-portal-service.enabled=true` while keeping
     `network.connectivity-service.enabled=false`.
   - Update `e6/idle_egress.py`'s allowlist (only the homelab captive host if
     startup detection fires) and re-run the runtime audit + egress capture to
     prove no Mozilla portal/telemetry hosts appear.
3. **HTTPS-only on portal/private networks.**
   - Keep `dom.security.https_only_mode=true` as the default, but add a
     documented escape hatch for the portal login page (Firefox's per-site
     "Continue to HTTP Site" exception, or temporarily switch the relevant
     profile to HTTPS-First `dom.security.https_first=true` with
     `https_only_mode=false` when traveling). Prefer HTTPS-First only if the
     owner explicitly accepts fallback-with-warning over hard failure.
   - Verify whether `100.64.0.0/10` is upgraded by HTTPS-Only on this build
     (`dom.security.https_only_mode.upgrade_local` is already `false`; CGNAT is
     not RFC1918). If it is, either rely on `tailscale serve` TLS for homelab
     services or add per-site exceptions; do not blank the global pref.
   - Test on a real captive portal before calling the item fixed: connect,
     open the browser, complete login in the portal window, confirm HTTPS-Only
     resumes normal browsing afterwards.

## Local HttpAllowlist overlay

`e6/policies.json` is machine-neutral and ships no tailnet host/IP. To exempt
plain-HTTP homelab origins on your own install, create `e6/policies.local.json`
(gitignored; `e6/policies.local.example.json` shows the shape) or stage
`C:\build\policies.local.json` on a self-hosted build host.

`HttpAllowlist` values are matched as permission origins. An entry without a
port covers only the default port 80 for that host, so list non-default plain
HTTP ports explicitly (`http://100.x.y.z:8200`, not just `http://100.x.y.z`).
All `tailscale serve` homelab services are already HTTPS, so they do not need
allowlist entries.

## Acceptance

- Fresh profile idle egress still shows only the DoH endpoint (no Mozilla
  portal/telemetry hosts); if captive detection is enabled, its sole egress is
  the homelab endpoint and is documented in the allowlist.
- Portal login works without disabling HTTPS-Only globally.
- `tailscale serve status` shows the captive path added alongside, not instead
  of, the existing Funnel `/` handler.
