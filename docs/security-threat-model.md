# Deep Space Research — Security Threat Model

**Author:** Prabhu Sadasivam  
**Classification:** Public  
**Last Updated:** 2026-12-23 — sections 1 to 12 (the curated archive) moved to the archive's private repository under ADR-009

## Table of Contents

1–12. The curated archive (Romakon) — private; see below
13. [Web Portal Threat Model (deep_space_portal)](#13-web-portal-threat-model-deep_space_portal)

## 1–12. The curated archive (Romakon)

The threat model for the curated archive (its storage, ingest, backups, secrets, supply chain and incident response) lives in the archive's private repository, as [ADR-009](./romakon-adr.md) requires. Its public surface is covered in section 13: the portal reads it only through the `romakon.py` interface, which returns aggregates, and ADR-008 forbids downloads, row-level endpoints and rankings of caller-supplied values.

## 13. Web Portal Threat Model (deep_space_portal)

*Added 2026-04-20 after portal separation (DSR-042, ref PSadasivam/deep-space-portal#1).*

The portal is a **public-facing Flask web application** deployed on AWS EC2, serving 13 HTML pages and 9 API endpoints at `https://prabhusadasivam.com`. The GitHub repository `PSadasivam/deep-space-portal` is also public.

### 13.1 Portal Architecture

```
                         Internet
                            │
                     ┌──────┴──────┐
                     │   Certbot   │  HTTPS termination (Let's Encrypt)
                     │   + Nginx   │  Reverse proxy, security headers
                     │   :443/:80  │  HTTP→HTTPS redirect
                     └──────┬──────┘
                            │ proxy_pass http://127.0.0.1:8000
                     ┌──────┴──────┐
                     │  Gunicorn   │  WSGI server, 2 workers
                     │  :8000      │  Bound to 127.0.0.1 only
                     └──────┬──────┘
                            │
                     ┌──────┴──────┐
                     │   app.py    │  Flask app
                     │  (portal)   │
                     └──┬─────┬────┘
                        │     │
              sys.path  │     │  HTTPS
              import    │     │
         ┌──────┴───┐  │  ┌──┴──────────┐
         │ voyager1- │  │  │ NASA APIs   │
         │ analysis  │  │  │ (external)  │
         │ (sibling) │  │  └─────────────┘
         └───────────┘  │
                        │  File system
                 ┌──────┴──────┐
                 │   Images/   │
                 │   (static)  │
                 └─────────────┘
```

### 13.2 Portal Trust Boundaries

| Boundary | From → To | Protocol | Authentication |
|----------|-----------|----------|----------------|
| **TB-P1: Internet → Nginx** | Browser → EC2 | HTTPS (TLS 1.2+) | None (public site) |
| **TB-P2: Nginx → Gunicorn** | Reverse proxy → WSGI | HTTP (loopback) | Loopback only |
| **TB-P3: Flask → Science modules** | `app.py` → `voyager1-analysis/` | `sys.path` import | File system permissions |
| **TB-P4: Flask → NASA APIs** | `app.py` → `api.nasa.gov` | HTTPS | NASA API key (query param) |
| **TB-P4b: Flask → CelesTrak API** | `app.py` → `celestrak.org` | HTTPS | None (public, no auth) |
| **TB-P5: Flask → File system** | `/images/<path:filename>` → `Images/` | `send_from_directory` | Flask path checks |

### 13.3 Portal Threat Analysis (STRIDE)

#### Spoofing

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WS-1 | Attacker impersonates the site (domain hijacking, DNS poisoning) | Low | High | Mitigated: HTTPS via Certbot; DNSSEC recommended |
| WS-2 | Cross-origin request triggering API endpoints (CSRF) | Medium | Medium | **Open**: No CSRF protection; GET-based APIs can be triggered via `<img>` tags |

#### Tampering

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WT-1 | CDN resource poisoning (KaTeX JS/CSS from jsdelivr) | Low | **High** | **Open**: No Subresource Integrity (SRI) hashes on CDN scripts |
| WT-2 | Man-in-the-middle between portal and NASA APIs | Very Low | Medium | Mitigated: HTTPS for all NASA API calls |
| WT-3 | Science module shadowing via `sys.path.insert(0, ...)` | Low | **High** | **Open**: Sibling dir at position 0 can shadow stdlib modules |
| WT-4 | Deployment script overwrites Certbot SSL config | Medium | High | Mitigated: Deploy script now preserves existing Certbot configs |

#### Repudiation

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WR-1 | No access logging for API requests | Medium | Medium | Partial: Gunicorn logs to systemd journal; no structured app-level audit log |

#### Information Disclosure

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WI-1 | Werkzeug debugger exposed if `app.py` run directly | Low (prod uses Gunicorn) | **Critical** | **Open**: `debug=True` in `app.run()` enables interactive Python shell |
| WI-2 | Error messages leak file paths and library versions | Medium | Low | **Open**: API error responses include raw `str(e)` |
| WI-3 | `.git/` directory accessible via HTTP | Low | Medium | Mitigated: Nginx `location ~ /\. { deny all; }` |
| WI-4 | Public GitHub repo exposes source code and infrastructure details | N/A | Low | Accepted: Intentionally public; no secrets in code |
| WI-5 | NASA API key logged in server access logs (query parameter) | Medium | Low | Accepted: `DEMO_KEY` is public; custom key should use env var |

#### Denial of Service

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WD-1 | API endpoint abuse (expensive matplotlib/NASA computations) | **High** | **High** | **Fixed** (commit 279b57f): `flask-limiter` 10/min on all API routes |
| WD-2 | Large request body flooding | Low | Medium | Partial: Nginx default `client_max_body_size` 1MB; no explicit limit set |
| WD-3 | Slowloris / connection exhaustion | Medium | Medium | Partial: Gunicorn has worker timeout; no Nginx `limit_conn` |

#### Elevation of Privilege

| ID | Threat | Likelihood | Impact | Status |
|----|--------|:----------:|:------:|--------|
| WE-1 | Path traversal via `/images/<path:filename>` | Low | **High** | **Fixed** (commit 279b57f): rejects `..` and leading `/`; base dir uses `.resolve()` |
| WE-2 | Gunicorn runs as `ec2-user` without systemd sandboxing | Medium | High | **Open**: No `ProtectSystem`, `NoNewPrivileges`, `PrivateTmp` directives |
| WE-3 | EC2 compromise via web app pivots to S3 credentials | Low | **Critical** | Mitigated: S3 credentials should be scoped IAM (see §8.2 Risk E-1) |

### 13.4 Portal Controls in Place

| Control | Implementation | Protects Against |
|---------|----------------|------------------|
| **HTTPS (TLS)** | Let's Encrypt via Certbot, auto-renewal | Man-in-the-middle (WT-2, WS-1) |
| **HTTP→HTTPS redirect** | Certbot-managed Nginx config | Cleartext interception |
| **X-Frame-Options: DENY** | Nginx header | Clickjacking |
| **X-Content-Type-Options: nosniff** | Nginx header | MIME-type sniffing attacks |
| **Referrer-Policy** | `strict-origin-when-cross-origin` | Referrer leakage |
| **Dotfile blocking** | Nginx `location ~ /\. { deny all; }` | `.git/`, `.env` exposure (WI-3) |
| **Gunicorn loopback binding** | `--bind 127.0.0.1:8000` | Direct Gunicorn access from internet |
| **SSH restricted** | Security group limits port 22 to operator IP | Unauthorized SSH access |
| **No credentials in code** | All secrets via env vars or `~/.aws/` | Credential leakage (WI-4) |
| **`.gitignore`** | Excludes `.env`, `*.pem`, `*.db`, `venv/` | Secrets committed to public repo |
| **No pickle/eval/exec** | Not used anywhere in portal code | Deserialization attacks |
| **No forms / no user input storage** | Read-only display of NASA data | Stored XSS, SQL injection |
| **NASA API escaping** | `esc()` helper in `space-intelligence.html` | XSS from upstream API data |

### 13.5 Portal Vulnerability Summary & Remediation Plan

| # | Severity | Finding | Remediation | Priority |
|---|:--------:|---------|-------------|:--------:|
| 1 | **Critical** | `debug=True` + `host='0.0.0.0'` in `app.run()` | ~~Guard with env var~~ **Fixed** (commit 279b57f): `debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'`; `host` removed | **P0 ✅** |
| 2 | **Critical** | Path traversal risk in `/images/<path:filename>` | ~~Validate filename~~ **Fixed** (commit 279b57f): rejects `..` and leading `/`; base dir uses `.resolve()` | **P0 ✅** |
| 3 | **High** | No `SECRET_KEY` configured | ~~Set via env var~~ **Fixed** (commit 279b57f): `app.secret_key = os.environ.get('SECRET_KEY', os.urandom(32).hex())` | **P1 ✅** |
| 4 | **High** | No CSRF protection | ~~Add flask-wtf~~ **Mitigated** (commit 279b57f): `secret_key` set; no HTML forms exist — flask-wtf deferred | **P1 ✅** |
| 5 | **High** | No rate limiting on expensive API endpoints | ~~Add flask-limiter~~ **Fixed** (commit 279b57f): `flask-limiter` with `10/minute` on all 7 `/api/*` routes | **P1 ✅** |
| 6 | **High** | CDN scripts without SRI integrity hashes | ~~Add integrity hashes~~ **Fixed** (commit 279b57f): `integrity="sha384-..."` + `crossorigin="anonymous"` on all 3 KaTeX resources | **P1 ✅** |
| 7 | **Medium** | `innerHTML` with unescaped API data in templates | Extend `esc()` pattern to all templates; prefer `textContent` | P2 |
| 8 | **Medium** | `sys.path.insert(0, ...)` module shadowing | Change to `sys.path.append()` or use `pip install -e` | P2 |
| 9 | **Medium** | Missing CSP, HSTS, Permissions-Policy headers | Add `Content-Security-Policy`, `Strict-Transport-Security`, `Permissions-Policy` in Nginx | P2 |
| 10 | **Medium** | No Nginx rate limiting (`limit_req_zone`) | Add rate limiting to Nginx for `/api/` locations | P2 |
| 11 | **Medium** | All 11 Python dependencies unpinned | Run `pip freeze > requirements.txt`; enable Dependabot | P2 |
| 12 | **Low** | Error messages leak internal paths/versions | Return generic error messages; log full details server-side | P3 |
| 13 | **Low** | Systemd service lacks hardening directives | Add `ProtectSystem=strict`, `NoNewPrivileges=true`, `PrivateTmp=true` | P3 |
| 14 | **Low** | NASA `DEMO_KEY` fallback logged in query params | Use header-based auth or suppress key from access logs | P3 |

### 13.6 Portal Incident Response

#### Web Application Compromise

```
1. IMMEDIATELY: sudo systemctl stop deep_space_portal
2. Preserve evidence: sudo journalctl -u deep_space_portal > /tmp/portal_incident.log
3. Check for unauthorized modifications:
   cd ~/deep-space-portal && git status && git diff
4. Check for unauthorized processes:
   ps aux | grep -E 'python|gunicorn|nc|curl|wget'
5. Rotate any credentials:
   - Flask SECRET_KEY
   - NASA API key
   - SSH key if EC2 compromise suspected
6. Redeploy from known-good state:
   git checkout main && git pull origin main
   sudo systemctl start deep_space_portal
7. Review Nginx access logs:
   sudo cat /var/log/nginx/access.log | grep -E '4[0-9]{2}|5[0-9]{2}'
```

#### SSL Certificate Compromise

```
1. Revoke certificate: sudo certbot revoke --cert-name prabhusadasivam.com
2. Delete and re-issue: sudo certbot delete --cert-name prabhusadasivam.com
3. Re-obtain: sudo certbot --nginx -d prabhusadasivam.com -d www.prabhusadasivam.com
4. Verify: sudo certbot certificates
```

### 13.7 Public Repository Checklist (deep-space-portal)

- [x] **No credentials in source code** — verified across all `.py`, `.html`, `.sh` files
- [x] **No SSH keys or PEM files** — excluded via `.gitignore`
- [x] **No `.env` files committed** — excluded via `.gitignore`
- [x] **No IP addresses in tracked files** — EC2 IP not in source
- [x] **No database files committed** — excluded via `.gitignore`
- [x] **Dotfiles blocked by Nginx** — `.git/`, `.env` return 404
- [x] **HTTPS enforced** — Certbot with HTTP→HTTPS redirect
- [x] **Gunicorn bound to loopback** — `127.0.0.1:8000`, not `0.0.0.0`
- [x] **`debug=True` removed from production code** — *fixed in commit 279b57f*
- [x] **Path traversal hardened** — *fixed in commit 279b57f*
- [x] **Rate limiting configured** — *fixed in commit 279b57f (flask-limiter 10/min)*
- [ ] **Dependencies pinned** — *pending remediation (P2)*
- [ ] **CSP header added** — *pending remediation (P2)*
- [x] **SRI hashes on CDN resources** — *fixed in commit 279b57f*
- [x] **GitHub secret scanning enabled** — *enabled with push protection on all 3 repos*
- [x] **Dependabot alerts enabled** — *enabled on all 3 repos*

### 13.8 Orbital Density Intelligence — Threat Addendum

*Added 2026-04-24 for Phase 2: Satellite & Orbital Density page.*

#### New Assets

| Asset | Description | Risk if Compromised |
|-------|-------------|---------------------|
| `orbital-density.html` | Client-side template with Chart.js visualizations | XSS if upstream data injected unsafely |
| `/api/orbital-density` | JSON API returning satellite catalog aggregations | DoS via expensive CelesTrak fetch |
| CelesTrak GP API (external) | Upstream satellite catalog data | Data poisoning, availability loss |
| Chart.js CDN (external) | Client-side charting library | Script injection if CDN compromised |

#### Threat Analysis

| ID | Category | Threat | Likelihood | Impact | Mitigation |
|----|----------|--------|:----------:|:------:|------------|
| WOD-1 | Tampering | CelesTrak returns malicious satellite names containing `<script>` | Very Low | High | `esc()` helper escapes all dynamic content before DOM insertion |
| WOD-2 | Tampering | Chart.js CDN compromised, serves malicious JS | Very Low | Critical | SRI integrity hash on `<script>` tag; `crossorigin="anonymous"` |
| WOD-3 | DoS | Repeated `/api/orbital-density` requests trigger upstream CelesTrak flood | Medium | Medium | `flask-limiter` 10/min; 15-min in-memory cache absorbs bursts |
| WOD-4 | Info Disclosure | API error reveals internal file paths or CelesTrak URL | Low | Low | Generic error message returned; details logged server-side only |
| WOD-5 | SSRF | Attacker manipulates CelesTrak URL construction | N/A | N/A | URL is hardcoded constant — no user input in URL construction |
| WOD-6 | Availability | CelesTrak API unavailable | Medium | Medium | Stale-cache fallback returns last-known-good data; page shows "unavailable" message |

#### Controls Applied

| Control | Status |
|---------|--------|
| Rate limiting (`@limiter.limit('10/minute')`) on `/api/orbital-density` | ✅ Applied |
| SRI integrity hash on Chart.js CDN script | ✅ Applied |
| `esc()` output escaping on all dynamic DOM content | ✅ Applied |
| Hardcoded upstream URL (no user-controlled parameters) | ✅ Applied |
| In-memory cache with stale fallback (15-min TTL) | ✅ Applied |
| Generic error responses (no stack traces to client) | ✅ Applied |
| No new secrets introduced (CelesTrak requires no API key) | ✅ Verified |

### 13.9 Live Orbit 3D — Threat Addendum

*Added for Phase 3: Live Orbit 3D visualization page.*

#### New Assets

| Asset | Description | Risk if Compromised |
|-------|-------------|---------------------|
| `live-orbit.html` | Three.js 3D scene with NASA Earth textures, satellite points, NEO arcs, scene narrator | XSS via satellite/NEO names; CDN/texture supply-chain compromise |
| `/api/live-orbit-data` | JSON API returning sampled positions (≤5,000), NEO list, narrative, stats | DoS via expensive CelesTrak fetch + per-request Keplerian propagation |
| Three.js 0.160.0 CDN (jsdelivr) | Client-side 3D engine loaded via importmap | Script injection if CDN compromised |
| `threejs.org/examples/textures/planets/*` | NASA-derived Blue Marble Earth textures (CC0) | Texture replacement if upstream compromised |
| Server-side Keplerian propagator (`_propagate_satellite`) | Two-body position computation per satellite | CPU exhaustion if catalog grows unbounded |
| Templated scene narrator (`_generate_scene_narrative`) | Server-rendered paragraph from current data | Narrative injection if upstream names unescaped |

#### Threat Analysis

| ID | Category | Threat | Likelihood | Impact | Mitigation |
|----|----------|--------|:----------:|:------:|------------|
| WLO-1 | Tampering | Malicious satellite or NEO name containing HTML/JS injected into DOM via narrator or HUD | Very Low | High | `esc()` escapes all dynamic strings before insertion; narrator built server-side from sanitized fields only |
| WLO-2 | Tampering | jsdelivr CDN compromise serves malicious `three.module.js` | Very Low | Critical | Pinned exact version `three@0.160.0`; importmap reduces loader complexity. **Tradeoff documented:** SRI not used because module-graph SRI is not yet broadly supported with importmaps; risk accepted given vendor reputation and version pinning |
| WLO-3 | Tampering | `threejs.org` texture host serves modified imagery | Very Low | Low | Textures are decorative only (no security boundary); failure mode is visual artifact, not RCE |
| WLO-4 | DoS | Burst of `/api/live-orbit-data` requests forces repeated propagation of full catalog (~12k satellites × Newton-Raphson) | Medium | Medium | `flask-limiter` 10/min; reuses 15-min CelesTrak cache; downsampled to ≤5,000 points before serialization |
| WLO-5 | DoS | Client requests with no rendering budget (low-end device) crash tab | Low | Low | Hard cap of 5,000 rendered points; `prefers-reduced-motion` disables animation; pixel ratio capped at 2 |
| WLO-6 | Info Disclosure | Propagation error reveals stack trace or TLE field internals | Low | Low | Try/except wraps each satellite; route returns generic `{error}` JSON; details logged server-side only |
| WLO-7 | SSRF | Attacker manipulates upstream URL via crafted parameters | N/A | N/A | All upstream URLs are hardcoded constants; no user input flows into URL construction |
| WLO-8 | Availability | CelesTrak / NEO / SWPC unavailable simultaneously | Medium | Low | Each fetch wrapped in try/except; partial responses still render scene; client shows "live data unavailable" narrator fallback |
| WLO-9 | Numerical | Kepler solver fails to converge (e.g., e≥1 hyperbolic) | Low | Low | Iteration capped at 30; bad satellites silently skipped from output array |
| WLO-10 | Tampering | Compromised narrator template injects unsafe content | Very Low | Medium | Narrator is pure Python f-strings over numeric stats and pre-escaped name fields; no eval, no template engine |

#### Controls Applied

| Control | Status |
|---------|--------|
| Rate limiting (`@limiter.limit('10/minute')`) on `/api/live-orbit-data` | ✅ Applied |
| Three.js version pinned (`three@0.160.0` via importmap) | ✅ Applied |
| `esc()` output escaping on all dynamic DOM content | ✅ Applied |
| Position cap (≤5,000 rendered points) — DoS protection | ✅ Applied |
| Reuses existing CelesTrak cache (no duplicate upstream load) | ✅ Applied |
| Generic error responses (no stack traces to client) | ✅ Applied |
| `prefers-reduced-motion` respected (accessibility + perf) | ✅ Applied |
| Pixel-ratio capped (`Math.min(devicePixelRatio, 2)`) | ✅ Applied |
| Per-satellite try/except in propagation loop | ✅ Applied |
| Newton-Raphson iteration cap (30) | ✅ Applied |
| Narrator built server-side, no LLM call (no prompt-injection surface) | ✅ Applied |
| No new secrets introduced (all upstream APIs are public, key-free) | ✅ Verified |

#### Residual Risk

- **SRI tradeoff (WLO-2):** Importmap-based ES module loading does not yet have broad SRI support. Risk is mitigated by version pinning and vendor reputation but is not zero. Acceptable for a personal portal serving non-sensitive public data.
- **Texture host availability (WLO-3):** `threejs.org` examples host is not under our control. If unavailable, scene renders without textures (unlit gray sphere); page remains functional.

### 13.10 Security Assessment — 2026-10-29 (Andromeda Page + "Black October")

*Triggered by the `/andromeda` release (issue #21) and the October 2026 "Black October" disclosure wave. Read-only assessment: no code or server changes were made.*

#### Scope and Method

| Area | How it was checked |
|------|--------------------|
| Production host (EC2, Amazon Linux 2023) | SSH, read-only: installed runtimes, package versions, pending advisories against the latest release, listening sockets, `sshd -T`, nginx config (`nginx -T`) |
| Live site | HTTPS response headers; one benign malformed request to an API to observe error handling |
| Portal code | Review of `app.py` request handling, rate limiter, error responses; all `innerHTML` sinks and `|safe` filters in templates; CDN scripts and SRI |
| Python environments | Package inventory of every local `.venv` and the production venv |
| New components | `/andromeda` page, `Images/andromeda_futures*.png`, public `andromeda-research` repository |

#### "Black October" (October 2026) Exposure

Sources: [Wikipedia: Black October (information security)](https://en.wikipedia.org/wiki/Black_October_(information_security)); [SecuCenter incident summary](https://www.secucenter.com/blog/black-october-2026-biggest-cyberattacks-list/).

| Incident | Affects | Our exposure | Evidence |
|----------|---------|--------------|----------|
| PHP2Shell (CVE-2026-109618, CVE-2026-109619) | PHP runtime | **Not exposed** | No PHP binaries or RPMs on the server; no `.php` files in any repository |
| Node.js / Brotli "Node2Shell" (CVE-2026-111497) | Node.js, Brotli decoder users | **Not exposed** | No Node.js on the server or in repositories; no `brotli` package in any Python environment, so `requests` does not decode Brotli |
| LiteLLM 1.107.0 PyPI poisoning | Python environments | **Not exposed** | LiteLLM absent from all local venvs, global Python, and the production venv |
| GitLab RCE (CVE-2026-110264) | Self-managed GitLab | **Not exposed** | Code hosted on GitHub; no GitLab instance |
| eMudhra intermediate CA key compromise | TLS clients trusting system or `certifi` bundles | **Exposed (low likelihood)** | Production `certifi` 2026.2.25 and OS `ca-certificates` predate the 2026-10-17 disclosure; see WA-4 |
| EDK II PXE pre-boot RCE (CVE-2026-97631) | Systems that network-boot | **Not applicable** | EC2 boots from EBS, not PXE; AWS manages host firmware |
| Oracle EBS, Railway, Zeabur, OVHcloud CLI, WordPress plugins, ConnectWise | Specific products | **Not exposed** | None used |

#### New Findings

| ID | Severity | Finding | Evidence | Remediation | Priority |
|----|:--------:|---------|----------|-------------|:--------:|
| WA-1 | **High** | Production OS ~6 months behind on security patches | Amazon Linux 2023 is locked to release `2023.11.20260413`; `dnf updateinfo` reports 0 pending only for that release. Against the latest release `2023.12.20261028`: **395 advisories** (1 Critical, 248 Important, 137 Medium, 9 Low), including nginx 1.28.3 → 1.30.x (6 Important), OpenSSL 3.5.5 (4 Important), OpenSSH (Important), `sudo`, kernel, glibc, system `python3`, and `ca-certificates` (2 Medium, October). The single Critical advisory, ALAS2023-2026-3150, covers CVE-2023-45803 in the system Python's `urllib3`; the portal venv already has urllib3 2.6.3. | Take an EBS snapshot, then `sudo dnf upgrade --releasever=latest` and reboot; verify the site. Add a recurring patch cadence (e.g. monthly release upgrade, or `dnf-automatic` with release tracking). | **P0** |
| WA-2 | **Medium** | Rate limiter keys every request to the proxy's address | Gunicorn listens on `127.0.0.1:8000` behind nginx, and `Limiter(get_remote_address)` runs without `ProxyFix`, so all visitors share one `10/minute` bucket. One client can exhaust the API budget for everyone (denial of service), and per-client limiting is not achieved. | Wrap the app with `werkzeug.middleware.proxy_fix.ProxyFix(app.wsgi_app, x_for=1, x_proto=1)`; nginx already sends `X-Forwarded-For`. Add a test asserting distinct client IPs get distinct buckets. | **P1** |
| WA-3 | **Medium** | No HSTS or Content-Security-Policy on the live site | Live headers include `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, but not `Strict-Transport-Security` or `Content-Security-Policy` (re-confirms §13.5 #9). | Add HSTS first (low risk). Then a CSP allowing `self`, `cdn.jsdelivr.net`, `threejs.org` images, and the NASA/CelesTrak API hosts used client-side; start in `Content-Security-Policy-Report-Only`. | **P1** |
| WA-4 | **Low** | CA bundles predate the eMudhra revocation | Production venv `certifi` 2026.2.25; local venvs 2025.8.3–2026.4.22; OS `ca-certificates` has October advisories. PyPI published `certifi` 2026.10.18, 2026.10.19 and 2026.10.23 immediately after the disclosure. Impact: outbound HTTPS to NASA/NOAA/CelesTrak could in principle trust a fraudulent certificate issued under a compromised intermediate. | `pip install -U certifi` in the production and local venvs (≥ 2026.10.23); the OS bundle is updated by WA-1. | **P1** |
| WA-5 | **Low** | `/api/plasma` frequency parameters are not clamped, and errors echo exception text | `freq_min`/`freq_max` are passed straight to the analysis; `?freq_min=-5&freq_max=0` returned HTTP 200 with the raw Python exception message (re-confirms §13.5 #12). `hours`/`days` parameters are clamped correctly. | Clamp to a valid range (e.g. 1–100,000 Hz with `freq_min < freq_max`); return a generic error and log details server-side for all five `{'error': str(e)}` handlers. | P2 |
| WA-6 | **Low** | Unescaped `innerHTML` on `/trajectory` timeline | `e.name`, `e.date`, `e.distance` interpolated without `esc()`. Values are server-side constants (mission milestones), not external data, so it is not currently exploitable. | Use `esc()` for consistency (§13.5 #7). | P3 |
| WA-7 | **Low** | Portal dependencies unpinned | `requirements.txt` has no versions (re-confirms §13.5 #11); `docs/software-architecture.md` states the web app pins exact versions. | Pin with `pip freeze`, include `certifi>=2026.10.23`; enable Dependabot on the public repositories. | P2 |

#### Re-Verified Controls (Working)

| Control | Result |
|---------|--------|
| Exposed services | Only nginx (80/443) and sshd (22); Gunicorn bound to `127.0.0.1:8000` |
| SSH hardening | `passwordauthentication no`, `kbdinteractiveauthentication no`, `permitrootlogin without-password`, key-only; 0 failed logins in the last 24 hours |
| TLS | `ssl_protocols TLSv1.2 TLSv1.3`; AEAD cipher suites only; certificate auto-renewal verified 2026-10-27 |
| Security headers | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` |
| External data escaping | `space-intelligence`, `orbital-density`, and `live-orbit` escape all API-sourced strings with `esc()` |
| SRI | KaTeX (3 resources) and Chart.js 4.4.7 carry `integrity` hashes; Three.js importmap remains the accepted exception (WLO-2) |
| Image route | Path traversal guard intact; new Andromeda figures served from `Images/` only |
| Debug mode | Off in production (`FLASK_DEBUG` unset); Gunicorn serves the app |

#### New Components

| Component | Assessment |
|-----------|------------|
| `/andromeda` page | Static template; no request parameters, no API, no external data. The lightbox reads only a fixed, server-rendered `href`. No new attack surface beyond a page route. |
| Andromeda figures | Static PNGs generated offline from committed runs; served through the existing guarded image route. |
| `andromeda-research` (public, GPL-3.0) | No network service. Pre-publication scan found no secrets, keys, or credentials; `.venv` and run arrays are excluded; `np.load` uses the default `allow_pickle=False`. Upstream model pinned as a submodule at a fixed commit. |

#### Residual and Informational

- **fail2ban absent:** acceptable while SSH is key-only and restricted by the security group; revisit if port 22 is ever opened more widely.
- **System Python 3.9 on the host:** used only by OS tools; the portal runs in its own venv. Covered by WA-1.
- **Development workstation venvs** (`3I-Atlas-Research`, `voyager1_project`) carry older `certifi`/`requests`; low risk, update with WA-4.

#### Remediation Order

1. **WA-1 (P0):** EBS snapshot → Amazon Linux release upgrade → reboot → smoke-test all routes. Requires a short maintenance window.
2. **WA-2, WA-4 (P1):** `ProxyFix` + per-client limiter test; `certifi` upgrade in all venvs. Code change plus one deploy.
3. **WA-3 (P1):** HSTS now; CSP in report-only mode, then enforce.
4. **WA-5, WA-7 (P2), WA-6 (P3):** input clamping, generic errors, pinned requirements, `esc()` on the trajectory timeline.

#### Remediation Status — 2026-11-01

| ID | Status | Evidence |
|----|--------|----------|
| WA-1 | **Remediated** | EBS snapshot `snap-0850373be3d544821` taken first. `dnf upgrade --releasever=latest` moved the host to Amazon Linux `2023.12.20261102`, kernel 6.18.56; rebooted. `dnf updateinfo` against the latest release: **0** pending advisories. nginx 1.30.6, OpenSSL 3.5.8, openssh-server 9.9p1-16, sudo 1.9.15p5. SSH hardening, `certbot-renew.timer`, and all 17 public routes re-verified (HTTP 200). Recurring patch cadence still to be scheduled. |
| WA-2 | **Remediated** | `ProxyFix(x_for=1, x_proto=1)` in `app.py` (commit `7ee5527`); `tests/test_rate_limit.py` asserts separate buckets per visitor and that prepended `X-Forwarded-For` entries cannot reset a limit. Live check: `/api/status` returns 429 after the limit for a single client. Note: `memory://` storage is per Gunicorn worker, so the effective limit is up to 10/minute per worker. |
| WA-3 – WA-7 | Open | Unchanged; see Remediation Order. |

