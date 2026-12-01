# GIW 2026 Track 1 — Infrastructure, Colab GPU Bridge & Discord Runbook

> **Read-Only Planning Artifact:** This runbook was verified against the local reference files (`bridge.py`, `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`, `ORIGINAL_REQUEST.md`, and `PROJECT.md`). **No live changes were made to `Jarvis-Cloud`, `RemoteDesktop-VM`, Discord, or Google Drive** during creation. Execute phases strictly in order (`Phase 1` → `Phase 6`), starting with read-only inspection so you never overwrite unknown live state.

---

## Hard `Jarvis-Cloud` Guardrails Banner (Read Before Running Anything)

`Jarvis-Cloud` is a severely memory-constrained control-plane VM. Violating any rule below can crash the VM or lock out `hermes-gateway`:

| Guardrail | Mandatory Rule | Why |
|---|---|---|
| **Hardware Envelope** | **`1 vCPU / 887 MiB RAM / 6 GiB swap`** | Physical RAM is under 1 GiB; swap is what keeps the gateway alive. |
| **Swap Protection** | **NEVER run `swapoff`** (or `swapoff -a`) | Disabling the 6 GiB swap triggers immediate kernel OOM kills of `hermes-gateway` / SSH. |
| **Prohibited Workloads** | **NO heavy builds** (Flutter, Android Gradle, QGIS, Docker image builds, `pip` C-extension compiles), **NO Chromium/browsers**, **NO parallel `hermes` CLI invocations** | Any single heavy process saturates 1 vCPU and 887 MiB RAM. |
| **Log Inspection Limit** | **NO unbounded `journalctl` scans** — always pass `-n <N>` or `--since` (e.g., `journalctl -n 50 --no-pager`) | Unbounded `journalctl` reads consume hundreds of MiB of RAM/I/O. |
| **Hermes Ownership** | Preserve **`UID 10000:10000`** on `/home/azureuser/.hermes/` across every backup, edit, restore, and new file | `hermes-gateway` runs as UID/GID `10000` inside its container; `root` or `azureuser` (`1000`) ownership breaks writes. |
| **s6 Profile Supervisors** | Keep **`gateway-planner`**, **`gateway-teacher`**, and **`gateway-trainer`** **STOPPED** | Only `hermes-gateway` should run; extra supervisors blow past the 887 MiB RAM budget. |
| **Workstation VM** | Keep **`RemoteDesktop-VM` DEALLOCATED** whenever not actively needed | Avoids idle Azure compute burn; only boot on demand for heavy GUI/QGIS 3D/build tasks. |

---

## Verified Local Facts vs. Unknown Live Server State

Never treat an **UNKNOWN** live value as verified. Run **Phase 1** read-only commands on `Jarvis-Cloud` first to resolve every item in the right-hand column before running any mutating command in Phases 2–5.

| Subsystem | VERIFIED (From Local Reference Files & Specs) | UNKNOWN Live State (Inspect Read-Only in Phase 1 First) |
|---|---|---|
| **`Jarvis-Cloud` Spec & Services** | `1 vCPU / 887 MiB RAM / 6 GiB swap`; `hermes-gateway` runs Telegram, Discord, and `api_server` on port `9120`; `/home/azureuser/.hermes/` is owned by `UID 10000:10000`; s6 supervisors `gateway-planner`, `gateway-teacher`, `gateway-trainer` must stay stopped. | Current `free -h`, `swapon --show`, `df -h` headroom; exact Docker container name/compose file path; exact `s6` supervision path/commands; whether `api_server:9120` binds `127.0.0.1`, `0.0.0.0`, or container-only. |
| **`jarvis-colab-bridge.service` & `bridge.py`** | `bridge.py` (`386` lines, stdlib-only) binds `BRIDGE_BIND_HOST` (`0.0.0.0`) : `BRIDGE_BIND_PORT` (`11434`) (`lines 382–385`). Comment notes `eth0` port `11434` is blocked by `iptables` and `hermes-gateway` reaches it at `http://172.18.0.1:11434/v1` (`lines 4–5, 381`). Persists state to `/home/azureuser/jarvis-colab-bridge/state.json` (`lines 24–25`, 12h TTL `43200s` at `line 68`). Native routes: `GET /`, `/health`, `/colab-bridge/status`, `/v1/models`, `/api/tags`; `POST /register`, `/colab-bridge/register`, `/disconnect`, `/colab-bridge/disconnect`, `/api/show`, `/v1/chat/completions`, `/chat/completions`. | Exact systemd unit file path (`/etc/systemd/system/jarvis-colab-bridge.service`), `ExecStart` path where `bridge.py` lives on disk, `User=`, and the **live `COLAB_BRIDGE_TOKEN`** env override (`bridge.py:28` defaults to `giu-colab-9f4b2e8a71c3d506`, whereas legacy `os-quiz2` defaulted to `giu-os-colab-2026`). |
| **`osquiz.db` Coupling** | `bridge.py:26, 37–48, 59–65` checks `/home/azureuser/os-quiz2/data/osquiz.db` (`kv_settings.colab_backend`) on `get_active_state()`; if `oq.last_ok_ts > state.last_ok_ts`, it overwrites `state.json`. | Whether `/home/azureuser/os-quiz2/data/osquiz.db` exists on `Jarvis-Cloud` and holds a recent `colab_backend` row. |
| **`https://jarvis.masarat.app` (HTTP 525)** | Currently returns Cloudflare **HTTP 525 (SSL Handshake Failed)**; intended to front `api_server` (`9120`) and host the standalone Colab registration endpoint. | Which reverse proxy/tunnel is live (`nginx` vs. `caddy` vs. `cloudflared` named tunnel); exact vhost/config path (`/etc/nginx/...`, `/etc/caddy/Caddyfile`, `/etc/cloudflared/...`); Cloudflare DNS record & SSL/TLS mode (`Full` vs. `Full (Strict)`); origin cert status; Azure NSG / `ufw` / `iptables` rules on TCP `443`. |
| **`/home/azureuser/.hermes/` & Old Hackathon Data** | Directory is `/home/azureuser/.hermes/`, owned by `UID 10000:10000`. | Exact file tree (`config.yaml`, `.env`, `SOUL.md`, `memories/`, `sessions/`, `cron/`, `skills/`, SQLite DBs), exact YAML/JSON keys for Discord allowlists/tokens and model fallback, and exact paths/sizes of old hackathon files to archive. |
| **Discord Bot** | Existing `hermes-gateway` already has a Discord bot token configured. | Bot **Application ID** (for OAuth2 invite URL), whether **MESSAGE CONTENT** / **SERVER MEMBERS** intents are enabled in Discord Developer Portal, and target GIW26 server/channel/user IDs. |
| **Colab Notebook (`Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`)** | Verified at `C:\Users\amrta\.gemini\antigravity\scratch\jarvis-colab-engine\Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` (`202` lines). Uses `cloudflared` Quick Tunnel (`lines 118–141`), **NO Google Drive mount code inside** (`lines 40–199`), currently registers to `https://osquiz.masarat.app` (`line 48`) via `/api/colab/register` (`lines 155, 177`) and `/api/colab/disconnect` (`line 195`) with `COLAB_BRIDGE_TOKEN = 'giu-colab-9f4b2e8a71c3d506'` (`line 49`). | Exact Google Drive folder path where the team stores/syncs the `.ipynb` file (and whether any old copy exists in `c:\Users\amrta\Downloads\`). *(Note: locally, `c:\Users\amrta\Downloads\` currently holds `INCS102_OS_Quiz2_Colab_Pro_*.ipynb`, not `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`.)* |

---

## Phase 1 — Read-Only Preflight Inspection (Zero Mutations)

SSH into `Jarvis-Cloud` from your local terminal and run the blocks below **read-only**. Record the outputs before changing any file.

### 1.1 Memory, Swap, Disk & Bounded System Logs
```bash
# 1. Check RAM, swap, CPU, and disk (DO NOT run swapoff!)
nproc
free -h
swapon --show
df -h / /home

# 2. Check recent system and bridge logs (ALWAYS bounded with -n)
sudo journalctl -u jarvis-colab-bridge -n 50 --no-pager
sudo journalctl -p err -n 40 --no-pager
```

### 1.2 Listening Sockets, Firewall & `jarvis-colab-bridge.service`
```bash
# 3. Inspect listening TCP/UDP ports (look for 443, 9120, 11434)
sudo ss -tulpn | grep -E ':(80|443|9120|11434)\b' || sudo ss -tulpn

# 4. Read-only firewall check (confirm 11434 blocked on eth0, 443 allowed)
sudo ufw status verbose 2>/dev/null || true
sudo iptables -S INPUT 2>/dev/null | grep -E '443|11434|172\.18' || sudo iptables -S INPUT

# 5. Inspect jarvis-colab-bridge.service unit, ExecStart, and live COLAB_BRIDGE_TOKEN
systemctl status jarvis-colab-bridge --no-pager
systemctl cat jarvis-colab-bridge --no-pager
sudo systemctl show jarvis-colab-bridge -p Environment -p EnvironmentFiles --no-pager

# 6. Inspect bridge state.json and check if legacy osquiz.db exists
ls -la /home/azureuser/jarvis-colab-bridge/
cat /home/azureuser/jarvis-colab-bridge/state.json 2>/dev/null || echo "No state.json yet"
ls -la /home/azureuser/os-quiz2/data/osquiz.db 2>/dev/null || echo "No osquiz.db found"
```
> **Token check:** If `systemctl cat` or an `EnvironmentFile` shows a `COLAB_BRIDGE_TOKEN` different from `giu-colab-9f4b2e8a71c3d506` (for example `giu-os-colab-2026`), write down the **live** value—Phase 5 must match it.

### 1.3 Reverse Proxy / Tunnel Stack Inspection (`Nginx` vs. `Caddy` vs. `cloudflared`)
```bash
# 7. Detect which web proxy / tunnel services exist and are active
for svc in nginx caddy cloudflared; do
  echo "=== $svc ==="
  which "$svc" 2>/dev/null || echo "not installed"
  systemctl is-active "$svc" 2>/dev/null || true
done

# 8. Inspect Nginx configs (if installed)
if [ -d /etc/nginx ]; then
  ls -la /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null
  grep -rn "jarvis.masarat.app\|osquiz.masarat.app\|9120\|11434" /etc/nginx/ 2>/dev/null || true
fi

# 9. Inspect Caddy configs (if installed)
if [ -d /etc/caddy ]; then
  ls -la /etc/caddy/
  cat /etc/caddy/Caddyfile 2>/dev/null || true
fi

# 10. Inspect cloudflared named tunnel configs (if installed)
if [ -d /etc/cloudflared ] || [ -d /root/.cloudflared ]; then
  sudo ls -la /etc/cloudflared /root/.cloudflared 2>/dev/null
  sudo cat /etc/cloudflared/config.yml 2>/dev/null || true
fi
```

### 1.4 Docker, `hermes-gateway`, s6 Supervisors & `/home/azureuser/.hermes/`
```bash
# 11. Check running containers and Docker bridge subnet (expect 172.18.0.1 gateway per bridge.py:5)
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker network ls
docker network inspect $(docker network ls -q --filter name=bridge -f name=hermes) 2>/dev/null | grep -E 'Name|Subnet|Gateway' || true

# 12. Check s6 supervisor status inside the Hermes container (replace <HERMES_CONTAINER> from step 11)
# Look for hermes-gateway (UP) and gateway-planner / gateway-teacher / gateway-trainer (MUST BE STOPPED/DOWN)
HERMES_CONTAINER=$(docker ps --format '{{.Names}}' | grep -i hermes | head -n1)
echo "Detected container: $HERMES_CONTAINER"
docker logs --tail 50 "$HERMES_CONTAINER" 2>&1 | tail -n 50
docker exec "$HERMES_CONTAINER" sh -c 's6-svstat /run/service/* /var/run/s6/services/* 2>/dev/null || ls -la /run/service /etc/s6* 2>/dev/null'

# 13. Inspect /home/azureuser/.hermes/ layout, sizes, and UID:GID ownership (expect 10000:10000)
ls -la /home/azureuser/.hermes/
du -sh /home/azureuser/.hermes/* 2>/dev/null | sort -h
find /home/azureuser/.hermes -maxdepth 2 -exec stat -c '%u:%g %a %n' {} +

# 14. Read-only peek at Hermes config & Discord/model settings (check exact filenames from step 13)
# NOTE: Do NOT paste bot tokens into shared Discord chats!
ls -la /home/azureuser/.hermes/config* /home/azureuser/.hermes/.env* 2>/dev/null
grep -niE 'discord|guild|channel|allow|11434|9120|fallback|deepseek' /home/azureuser/.hermes/config* 2>/dev/null || true
```
> **Discovering Discord Bot Application ID (Read-Only):** If you do not already have the bot's Application ID from the Discord Developer Portal (`https://discord.com/developers/applications`), either read it from the Developer Portal UI or extract the base64-encoded user ID prefix (the part before the first `.`) of the Discord bot token already stored inside `/home/azureuser/.hermes/`:
> ```bash
> # Run locally on Jarvis-Cloud — extracts & decodes ONLY the base64 Bot ID prefix without printing the secret token:
> sudo python3 -c "
> import base64, glob, re
> for p in sorted(glob.glob('/home/azureuser/.hermes/.env*') + glob.glob('/home/azureuser/.hermes/config*')):
>     for line in open(p, errors='ignore'):
>         m = re.search(r'([A-Za-z0-9_-]{20,})\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{6,}', line)
>         if m:
>             seg = m.group(1)
>             uid = base64.urlsafe_b64decode(seg + '=' * (-len(seg) % 4)).decode(errors='ignore')
>             if uid.isdigit() and 17 <= len(uid) <= 20:
>                 print(f'{p}: Bot App ID = {uid}')
> "
> ```

---

## Phase 2 — Reversible Backup, Old Hackathon Cleanup & GIW26 Context Load

> **Rule:** Never delete any file in `/home/azureuser/.hermes/` until the timestamped archive is created, verified, and listed. Keep `UID 10000:10000` intact at every step.

### 2.1 Take & Verify a Reversible Ownership-Preserving Backup
```bash
# 1. Confirm enough free disk space on /home (from Phase 1 du -sh)
df -h /home
du -sh /home/azureuser/.hermes

# 2. Create backup folder outside ~/.hermes/ and archive with --numeric-owner (preserves UID/GID 10000:10000)
#    If Phase 1 Step 13 showed active WAL-mode SQLite DBs (*.db-wal/*.db-shm), briefly stop ONLY hermes-gateway during tar (or snapshot DBs via `sqlite3 ... ".backup ..."` and restore 10000:10000), keeping gateway-planner/gateway-teacher/gateway-trainer stopped.
mkdir -p /home/azureuser/hermes-backups
BACKUP_FILE="/home/azureuser/hermes-backups/hermes-pre-giw26-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"
sudo tar --numeric-owner -cpzf "$BACKUP_FILE" -C /home/azureuser .hermes

# 3. Verify archive integrity and numeric ownership BEFORE touching anything
ls -lh "$BACKUP_FILE"
gzip -t "$BACKUP_FILE" && echo "GZIP OK"
tar --numeric-owner -tvzf "$BACKUP_FILE" | head -n 30
```
*(If a restore is ever needed later: stop `hermes-gateway`, move the broken dir aside, and run `sudo tar --numeric-owner -xpzf "$BACKUP_FILE" -C /home/azureuser`.)*

### 2.2 Inspect & Selectively Archive/Purge Old Hackathon Context
First inspect what directories/files inside `/home/azureuser/.hermes/` contain old hackathon state vs. core credentials/configs:
```bash
# Inspect candidate state/memory/session/workspace directories (exact names verified in Phase 1 step 13)
ls -la /home/azureuser/.hermes/memories /home/azureuser/.hermes/sessions /home/azureuser/.hermes/workspace /home/azureuser/.hermes/cron 2>/dev/null || true
find /home/azureuser/.hermes -maxdepth 2 -type f -printf '%s\t%u:%g\t%p\n' | sort -nr | head -n 40
```

**Do NOT delete:**
- Core config & secrets: `config.yaml`, `.env`, Telegram/Discord tokens, API keys, pairing/allowlist state you still need (e.g., Telegram owner ID).
- Active system skills required by Hermes itself unless intentionally pruned.

**Move old hackathon memories/sessions/workspaces out to an archive folder** (reversible, zero data loss, zero pollution of GIW26 context):
```bash
OLD_ARCHIVE="/home/azureuser/hermes-backups/old-hackathon-state-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OLD_ARCHIVE"

# Inspect and selectively move ONLY old hackathon memories/sessions/workspace files discovered above.
# Example (adjust exact subpaths to match Phase 1 step 13 output):
# sudo mv /home/azureuser/.hermes/sessions/* "$OLD_ARCHIVE/" 2>/dev/null || true
# sudo mv /home/azureuser/.hermes/memories/<old_hackathon_files> "$OLD_ARCHIVE/" 2>/dev/null || true
# sudo mv /home/azureuser/.hermes/workspace/<old_project_dir> "$OLD_ARCHIVE/" 2>/dev/null || true

# If Hermes keeps a SQLite state/sessions DB, inspect tables first rather than blindly deleting:
# sqlite3 /home/azureuser/.hermes/<db_name>.db ".tables"
```
> **Why move instead of `rm -rf`?** Moving old files to `/home/azureuser/hermes-backups/old-hackathon-state-*` clears `hermes-gateway`'s active context and RAM/disk index immediately while remaining 100% recoverable until after Dec 16 Finals.

### 2.3 Load GIW 2026 Track 1 Project Context & Enforce `UID 10000:10000`
Write the GIW26 project brief into the context/memory path you observed in Phase 1 (e.g., `/home/azureuser/.hermes/memories/GIW26_PROJECT_CONTEXT.md` or `/home/azureuser/.hermes/workspace/GIW26_PROJECT_CONTEXT.md` — confirm which path Hermes auto-loads from your Phase 1 inspection):

```bash
# Replace <HERMES_CONTEXT_FILE> with the verified memory/workspace file path from Phase 1
# Example: /home/azureuser/.hermes/memories/GIW26_PROJECT_CONTEXT.md
HERMES_CONTEXT_FILE="/home/azureuser/.hermes/memories/GIW26_PROJECT_CONTEXT.md"

sudo tee "$HERMES_CONTEXT_FILE" >/dev/null <<'EOF'
# GIW 2026 Track 1 — Active Team Context (Fresh Build)

- **Competition:** GIW 2026 (Geospatial Innovation Hackathon), **Track 1: Improving Urban Mobility in Greater Cairo** (Areas A: Multimodal Transportation + C: Smart Navigation & Accessibility).
- **Hard Deadlines:**
  - **Sprint:** Dec 1 – Dec 5, 2026 (Cut Gates: Wed Dec 2 22:00 schema/API/pipeline freeze; Thu Dec 3 20:00 demo-freeze).
  - **Qualifying Video Submission:** **Sat Dec 5, 2026** — **MAX 6:00 minutes** (target <=5:45, human-authentic narration & real footage; no slideshow-only or AI-only video).
  - **Live Finals:** **Wed Dec 16, 2026** at GUC Main Conference Hall (H Building).
- **Judging Rubric (100%):**
  1. Technical & Spatial Precision (30%)
  2. Design & Experience (25%)
  3. Business & Operational Feasibility (25%)
  4. Interdisciplinary Integration (20%)
- **Corridor Scope (Dual-Tier East Cairo Corridor):**
  - **Zone A (~6 km x 6 km, full 3D extrusion + live field GPS):** GUC <-> North/South Teseen <-> Point 90 East Nile Monorail Station.
  - **Extension B (2D strategic spine):** East Nile Monorail linking to Midar Mostakbal City and GIU New Administrative Capital (NAC).
- **Recommended Stack:** Mobile-First PWA (React/TypeScript/Vite + MapLibre GL JS 3D) + Python FastAPI + PostgreSQL/PostGIS (`ST_ClosestPoint`, `ST_ClusterDBSCAN`, Cool-Walk routing, GTFS-RT JSON) + QGIS 3D / UMEP Shadow Generator + Landsat 8/9 TIRS (100m thermal) + macro Sentinel-5P.
- **5-Person Team & Exclusive Ownership:**
  1. **CS Lead (Hermes + Antigravity):** Architecture, PostGIS DDL, OpenAPI freeze, GeoAI/Cool-Walk engine, Colab Pro GPU offload, infra/bridge.
  2. **Manual CS Dev A:** Frontend Mobile PWA + MapLibre 3D (`apps/web/`).
  3. **Manual CS Dev B:** FastAPI backend + PostGIS telemetry + GTFS-RT + Flight-Recorder Replay (`services/api/`).
  4. **BI Lead:** B2B/B2G Radar KPIs, EGP unit economics (diesel EGP 20.50/L), PDPL Law 151/2020 & clean-room compliance, Video Director (`analytics/`).
  5. **Biotech Lead (Claude AI):** 3.1 GB GlobalBuildingAtlas Zone A clip (`EPSG:32636`), UMEP shadows, Landsat TIRS, ground-truthing (`spatial/`).
- **Legal & Technical Rules:** PDPL Law 151/2020 (Arabic consent, short raw-GPS retention, hex-binned B2G); Law 87/2018 & LTRA 73/2019 (B2B SaaS + B2G analytics, NOT unlicensed ride-hailing); Law 216/2017 (zero drone footage); GBA CC BY-NC 4.0 prototype vs. clean-room commercial stack; never commit 3.1 GB raw shapefiles to Git.
EOF

# MANDATORY: Restore and verify UID 10000:10000 ownership across ALL of /home/azureuser/.hermes/
sudo chown -R 10000:10000 /home/azureuser/.hermes/
find /home/azureuser/.hermes \( ! -uid 10000 -o ! -gid 10000 \) -ls
# Expected output: empty (0 lines).
```

---

## Phase 3 — Discord Bot Onboarding & `hermes-gateway` Verification

### 3.1 Discord Developer Portal & Server Invite Checklist
1. Open **Discord Developer Portal** → select your existing `hermes-gateway` application → **Bot** tab:
   - Verify **Presence Intent** (optional) and **Server Members Intent** (if role/member allowlisting is used).
   - **Enable `MESSAGE CONTENT INTENT`** (required for the bot to read commands/messages in server channels beyond `@mentions`).
   - Copy the **Application ID** (`General Information` → `Application ID`).
2. Create the team's new **GIW 2026 Discord Server** with clean role-aligned channels (e.g., `#jarvis-ops`, `#spatial-gis`, `#backend-api`, `#frontend-pwa`, `#bi-video`, `#bot-logs`).
3. Invite the bot using the least-privilege OAuth2 URL (replace `<BOT_APP_ID>`):
   ```text
   https://discord.com/oauth2/authorize?client_id=<BOT_APP_ID>&scope=bot%20applications.commands&permissions=309237763136
   ```
   *(Permissions integer `309237763136` grants: View Channels, Send Messages, Send Messages in Threads, Create Public Threads, Embed Links, Attach Files, Read Message History, Add Reactions — no Administrator privilege required.)*
4. In Discord (**User Settings → Advanced → Enable Developer Mode**), right-click and copy:
   - **Guild (Server) ID**
   - **Channel IDs** you want Jarvis allowed to read/reply in
   - **Discord User IDs** for the 5 team members (if user-level allowlisting is used)

### 3.2 Update `/home/azureuser/.hermes/` Discord Allowlist (Preserving `10000:10000`)
Inspect the exact Discord section keys you found in Phase 1 Step 14 before editing:
```bash
# View the exact Discord config block in your Hermes config file (edit path to match Phase 1)
sudo grep -n -C 15 -i "discord" /home/azureuser/.hermes/config*
```
Update the Discord guild/channel/user allowlist in that file (using `sudo -u "#10000"` or `sudo nano` followed by `chown`), keeping Telegram config untouched:
```bash
# Edit config safely, then immediately enforce 10000:10000 ownership
sudo cp -a /home/azureuser/.hermes/config.yaml "/home/azureuser/hermes-backups/config.yaml.pre-discord.$(date -u +%Y%m%dT%H%M%SZ)"
sudo nano /home/azureuser/.hermes/config.yaml   # Add new GIW26 Guild ID / Channel IDs / User IDs per exact schema seen above
sudo chown -R 10000:10000 /home/azureuser/.hermes/
```

### 3.3 Restart ONLY `hermes-gateway` & Verify Channels + `api_server:9120`
> **Guardrail Check:** Restart **ONLY** `hermes-gateway`. Immediately confirm `gateway-planner`, `gateway-teacher`, and `gateway-trainer` remain **stopped**.

```bash
HERMES_CONTAINER=$(docker ps --format '{{.Names}}' | grep -i hermes | head -n1)

# Option A: If Hermes uses s6-svc inside the container (preferred — avoids bouncing whole container):
docker exec "$HERMES_CONTAINER" sh -c 's6-svc -r /run/service/hermes-gateway 2>/dev/null || s6-svc -r /var/run/s6/services/hermes-gateway'

# Option B: Only if s6 path differs and container restart is required:
# docker restart "$HERMES_CONTAINER"

# Wait briefly, then verify ONLY hermes-gateway is UP and the 3 profile supervisors are DOWN:
sleep 5
docker exec "$HERMES_CONTAINER" sh -c 's6-svstat /run/service/* /var/run/s6/services/* 2>/dev/null'
free -h

# Verify bounded gateway logs, Telegram + Discord connection, and api_server on port 9120:
docker logs --tail 60 "$HERMES_CONTAINER" 2>&1 | grep -iE 'telegram|discord|9120|api_server|error|ready' || docker logs --tail 50 "$HERMES_CONTAINER"
sudo ss -tulpn | grep 9120 || docker exec "$HERMES_CONTAINER" ss -tulpn 2>/dev/null | grep 9120
curl -i -sS --max-time 5 http://127.0.0.1:9120/ | head -n 20
```
**Live smoke check:**
1. Send a DM or ping in Telegram → confirm Jarvis replies.
2. `@mention` (or send a message in an allowlisted GIW26 Discord channel) → confirm Jarvis replies with awareness of the GIW 2026 Track 1 context loaded in Phase 2.

---

## Phase 4 — Fix `https://jarvis.masarat.app` (HTTP 525) & Expose Standalone Colab Bridge Endpoint

### 4.1 Systematic HTTP 525 ("SSL Handshake Failed") Diagnosis Tree
Cloudflare **HTTP 525** means Cloudflare connected to your origin on TCP `443` and the **TLS handshake failed**. Walk this decision tree using your Phase 1 outputs:

1. **Is the origin reverse proxy running and listening on `:443`?**
   - Check `sudo ss -tulpn | grep :443` and `systemctl status nginx` / `caddy`.
   - If stopped/crashed → fix config syntax (`nginx -t` / `caddy validate`) and restart proxy.
2. **Is Azure NSG or host firewall (`ufw`/`iptables`) dropping TCP `443`?**
   - Check Azure Portal → `Jarvis-Cloud` NSG inbound rules (TCP `443` allowed) and `sudo ufw status` / `sudo iptables -S INPUT`.
3. **Is Cloudflare DNS pointing to a `cloudflared` tunnel vs. `Jarvis-Cloud` public IP?**
   - Check Cloudflare Dashboard → DNS for `jarvis.masarat.app`:
     - If `CNAME` → `<tunnel-uuid>.cfargotunnel.com`, check `systemctl status cloudflared` and `/etc/cloudflared/config.yml`.
     - If `A` → `<Jarvis-Cloud-IP>` (Proxied / Orange Cloud), check **Cloudflare SSL/TLS → Overview**:
       - **`Full (Strict)`** requires a valid, unexpired Let's Encrypt cert OR a **Cloudflare Origin CA certificate** matching `jarvis.masarat.app` (`*.masarat.app`). An expired cert, self-signed cert, or cert missing `jarvis.masarat.app` SAN causes **525**.
       - **`Full`** accepts a valid TLS listener on `443` (even self-signed), **provided** the proxy actually has a `ssl_certificate` / TLS block configured for `jarvis.masarat.app` on `:443`.
4. **Does the proxy serve SNI for `jarvis.masarat.app` on `:443`?**
   - Test locally on `Jarvis-Cloud` to isolate origin TLS from Cloudflare:
     ```bash
     curl -vk --resolve jarvis.masarat.app:443:127.0.0.1 https://jarvis.masarat.app/ 2>&1 | head -n 40
     ```
   - If `curl` fails TLS handshake locally, the problem is 100% on `Jarvis-Cloud` (missing/expired cert or missing `443 ssl` vhost). If `curl` succeeds locally with a valid cert for `jarvis.masarat.app`, check Azure NSG / Cloudflare DNS IP / SSL mode.

### 4.2 CRITICAL SECURITY RULE: Whitelist ONLY `/colab-bridge/{register,disconnect,status}`

> **SECURITY MANDATE (`bridge.py` lines `124–126`, `188–236`, `263–375`, `381`):**
> - `_check_auth()` (`X-Colab-Token`) is checked **ONLY** on `POST /register`, `POST /colab-bridge/register`, `POST /disconnect`, and `POST /colab-bridge/disconnect`.
> - `POST /v1/chat/completions` and `POST /chat/completions` (`lines 263–375`) have **NO authentication** because `bridge.py:381` assumes port `11434` is blocked on `eth0` by `iptables` and reachable only from `127.0.0.1` and Docker `172.18.0.1`.
> - **NEVER proxy `/`, `/v1/*`, `/chat/*`, or `/api/*` on `jarvis.masarat.app` to `127.0.0.1:11434`!** Doing so exposes unauthenticated Colab GPU LLM inference to the entire internet.
> - Configure your public proxy to forward **ONLY** the 3 exact paths `/colab-bridge/register`, `/colab-bridge/disconnect`, and `/colab-bridge/status` to `http://127.0.0.1:11434`, and keep `/register`, `/disconnect`, `/v1/*`, `/chat/*`, `/api/*` blocked or routed elsewhere (`api_server` on `9120`).

### 4.3 Reverse Proxy Configuration Templates (Pick the One Found in Phase 1)

#### Option 1 — Nginx (`/etc/nginx/sites-available/jarvis.masarat.app`)
If Phase 1 showed `nginx` is your proxy:
1. Ensure you have a valid TLS certificate for `jarvis.masarat.app` (either existing Certbot cert in `/etc/letsencrypt/live/jarvis.masarat.app/` or a Cloudflare Origin CA cert + key placed in `/etc/ssl/cloudflare/`).
2. Write/update the vhost so `jarvis.masarat.app` serves `api_server` (`127.0.0.1:9120`) AND exposes **only** the 3 exact `/colab-bridge/*` endpoints to `127.0.0.1:11434`:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name jarvis.masarat.app;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name jarvis.masarat.app;

    # Use whichever valid cert Phase 1 revealed (Cloudflare Origin CA or Let's Encrypt):
    ssl_certificate     /etc/ssl/cloudflare/masarat.app.pem;      # <-- replace with verified Phase 1 cert path
    ssl_certificate_key /etc/ssl/cloudflare/masarat.app.key;      # <-- replace with verified Phase 1 key path
    ssl_protocols       TLSv1.2 TLSv1.3;

    # 1. Standalone Colab Bridge registration/status endpoints ONLY (exact-match `=` to 127.0.0.1:11434)
    # SECURITY: NEVER use a broad prefix proxy to :11434 or proxy /v1/*, /chat/*, /api/*, /register, /disconnect to :11434!
    location = /colab-bridge/register {
        proxy_pass http://127.0.0.1:11434/colab-bridge/register;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 35s;
    }

    location = /colab-bridge/disconnect {
        proxy_pass http://127.0.0.1:11434/colab-bridge/disconnect;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 15s;
    }

    location = /colab-bridge/status {
        proxy_pass http://127.0.0.1:11434/colab-bridge/status;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 10s;
    }

    # 2. Hermes api_server Web UI / API on port 9120 (never routes to :11434)
    location / {
        proxy_pass http://127.0.0.1:9120;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_buffering off;
        proxy_read_timeout 180s;
    }
}
```
*(If you instead configure a **dedicated** bridge-only subdomain such as `colab-bridge.masarat.app` without `api_server:9120`, add `location / { return 403; }` as the fallback instead of proxying `/` to `9120`, so `/v1/*`, `/chat/*`, `/api/*`, `/register`, and `/disconnect` are strictly blocked with HTTP `403`.)*

Validate and reload Nginx:
```bash
sudo ln -sf /etc/nginx/sites-available/jarvis.masarat.app /etc/nginx/sites-enabled/jarvis.masarat.app
sudo nginx -t && sudo systemctl reload nginx
```

#### Option 2 — Caddy (`/etc/caddy/Caddyfile`)
If Phase 1 showed `caddy` is your proxy:
```caddyfile
jarvis.masarat.app {
    # If behind Cloudflare proxy with Full (Strict), either let Caddy obtain ACME cert (if HTTP-01/DNS-01 works)
    # or point tls to your Cloudflare Origin CA cert/key:
    # tls /etc/ssl/cloudflare/masarat.app.pem /etc/ssl/cloudflare/masarat.app.key

    # Whitelist ONLY the 3 exact bridge registration/status paths to 127.0.0.1:11434
    # NEVER route /v1/*, /chat/*, /api/*, /register, or /disconnect to :11434
    @colab_bridge path /colab-bridge/register /colab-bridge/disconnect /colab-bridge/status
    handle @colab_bridge {
        reverse_proxy 127.0.0.1:11434
    }

    # All other paths go to Hermes api_server on port 9120 (or `respond 403` if using a dedicated bridge-only subdomain)
    handle {
        reverse_proxy 127.0.0.1:9120
    }
}
```
Validate and reload Caddy:
```bash
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy
```

> **If `cloudflared` named tunnel is used instead of direct Nginx/Caddy TLS:** Route `jarvis.masarat.app` in `/etc/cloudflared/config.yml` to a local Nginx/Caddy server block that enforces the exact path whitelist above (because `cloudflared` ingress alone lacks a clean deny-list for `/v1/*` if pointed straight at `:11434`).

### 4.4 Token Alignment & Neutralizing Legacy `osquiz.db` Fallback
1. **Verify `COLAB_BRIDGE_TOKEN` consistency:**
   - `bridge.py:28` defaults to `giu-colab-9f4b2e8a71c3d506` (`os-quiz2` legacy `main.py:50` defaulted to `giu-os-colab-2026`).
   - Confirm the live `COLAB_BRIDGE_TOKEN` from `jarvis-colab-bridge.service` (Phase 1 Step 5). Do not change `bridge.py`; either keep the live service token and put it in the notebook, or standardize `jarvis-colab-bridge.service`'s `Environment=` to `giu-colab-9f4b2e8a71c3d506` and run `sudo systemctl daemon-reload && sudo systemctl restart jarvis-colab-bridge`.
2. **Prevent stale `osquiz.db` resurrection (`bridge.py:26, 59–65`):**
   - `bridge.py` checks `/home/azureuser/os-quiz2/data/osquiz.db` (`kv_settings` where `key='colab_backend'`) and overwrites `state.json` if `oq.last_ok_ts > state.last_ok_ts` (within the 12h `43200s` TTL).
   - If `/home/azureuser/os-quiz2/data/osquiz.db` exists from the old project, clear or back up its `colab_backend` row (or verify `state.json` always has the newest `last_ok_ts` from `/colab-bridge/register`):
     ```bash
     # Read-only check first:
     [ -f /home/azureuser/os-quiz2/data/osquiz.db ] && sqlite3 /home/azureuser/os-quiz2/data/osquiz.db "SELECT key, value FROM kv_settings WHERE key='colab_backend';"
     ```
3. **Verify `iptables` isolates `11434` (`bridge.py:381`):**
   - Ensure port `11434` is NOT publicly reachable on `eth0` from outside `Jarvis-Cloud` (only `127.0.0.1` and Docker bridge `172.18.0.1`).

---

## Phase 5 — Update `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` (Local + Google Drive) & End-to-End Test

### 5.1 Exact Verified Patch for `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`
- **Verified local source path:** `C:\Users\amrta\.gemini\antigravity\scratch\jarvis-colab-engine\Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` (`202` lines).
- **Google Drive note:** The notebook uses **`cloudflared` quick tunnels** (`lines 91–93, 118–141`) and has **NO Google Drive mount (`google.colab.drive.mount` / `/content/drive`) code inside it**. Google Drive is used solely to store and open the `.ipynb` file in Colab. *(Also note: `c:\Users\amrta\Downloads\` currently holds legacy `INCS102_OS_Quiz2_Colab_Pro_*.ipynb` files, not `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` — sync your edited copy from `jarvis-colab-engine` or export from Colab.)*

Apply these **5 exact line edits** (plus 1 optional auto-heal improvement) to your working copy of `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`:

| Line(s) in `.ipynb` | Current (Verified) | Updated (Standalone `jarvis.masarat.app`) |
|---|---|---|
| **`line 48`** | `BRIDGE_REGISTER_URL = 'https://osquiz.masarat.app'` | `BRIDGE_REGISTER_URL = 'https://jarvis.masarat.app'` |
| **`line 49`** | `COLAB_BRIDGE_TOKEN = 'giu-colab-9f4b2e8a71c3d506'` | Match **exact live `COLAB_BRIDGE_TOKEN`** from Phase 1 Step 5 (`giu-colab-9f4b2e8a71c3d506` if unchanged) |
| **`line 155`** | `reg = notify_jarvis('/api/colab/register', {` | `reg = notify_jarvis('/colab-bridge/register', {` |
| **`line 177`** | `hb = notify_jarvis('/api/colab/register', {` | `hb = notify_jarvis('/colab-bridge/register', {` |
| **`line 195`** | `notify_jarvis('/api/colab/disconnect')` | `notify_jarvis('/colab-bridge/disconnect')` |
| **`lines 188–190` (optional bugfix)** | Calls `tunnel_url = start_tunnel()` on heartbeat failure and waits up to `30s` for next tick | Immediately call `notify_jarvis('/colab-bridge/register', {...})` right after `tunnel_url = start_tunnel()` so `state.json` updates in `<2s` |

*(Note on `PROFILE = 'swe_agent'` at `line 66`: the notebook selects `devstral:24b` while `bridge.py:97` lists `devstral-small-2:24b` in `VIRTUAL_MODELS`; this is non-breaking because `bridge.py:150` prepends `real_model`, and `PROFILE = 'auto_hackathon'` at `line 45` is the recommended default for T4/L4/A100.)*

### 5.2 Sync to Google Drive
1. Edit the notebook copy locally (or directly in Google Colab UI) with the table above and save (`Ctrl+S`).
2. Upload/replace the `.ipynb` in your team's Google Drive Colab folder (e.g., `GIW26/infra/Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`) — **do not** share raw `COLAB_BRIDGE_TOKEN` in public repos; keep the `.ipynb` in a restricted team Drive folder.
3. Open it in **Google Colab** (`Runtime → Change runtime type → L4 / T4 / A100 GPU`).

### 5.3 End-to-End Verification Checklist (Run in Order)

#### Step A — Public TLS, Path Whitelist & Auth Verification (Before Starting Colab)
Run from your **local machine**:
```bash
# 1. Confirm HTTP 525 is gone and standalone status works (expect HTTP 200, colab_online: false)
curl -i -sS https://jarvis.masarat.app/colab-bridge/status

# 2. CRITICAL SECURITY TEST: Confirm unauthenticated bridge.py routes are NOT exposed publicly
# On a dedicated bridge subdomain, expect 403/404; on jarvis.masarat.app, ensure you NEVER get bridge.py's
# `"owned_by": "colab-pro-gpu"` or `"code": "colab_offline"` JSON back!
curl -i -sS https://jarvis.masarat.app/v1/models
curl -i -sS -X POST https://jarvis.masarat.app/v1/chat/completions -H "Content-Type: application/json" -d '{}'
curl -i -sS -X POST https://jarvis.masarat.app/register -H "Content-Type: application/json" -d '{}'

# 3. Confirm wrong X-Colab-Token is rejected on /colab-bridge/register (expect HTTP 401)
curl -i -sS -X POST https://jarvis.masarat.app/colab-bridge/register \
  -H "Content-Type: application/json" \
  -H "X-Colab-Token: wrong-token" \
  -d '{"base_url":"https://example.com/v1"}'
```

#### Step B — Start Colab Pro GPU & Verify Registration + `state.json`
1. Run Cell 1 in Google Colab (`Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb`).
2. Confirm output prints:
   - `🟢 JARVIS AGENT IS NOW POWERED BY YOUR GOOGLE COLAB PRO GPU!`
   - `Tunnel : https://<random>.trycloudflare.com`
3. Verify status publicly and on `Jarvis-Cloud`:
   ```bash
   # From local machine: expect colab_online: true, active_model, gpu_name
   curl -sS https://jarvis.masarat.app/colab-bridge/status

   # On Jarvis-Cloud: inspect state.json & bounded bridge logs
   cat /home/azureuser/jarvis-colab-bridge/state.json
   sudo journalctl -u jarvis-colab-bridge -n 20 --no-pager
   ```

#### Step C — Live `hermes-gateway` Inference & `<50ms` Fallback Test
1. Send a real prompt to Jarvis in **Discord** (in your new GIW26 server) and in **Telegram**.
2. Confirm `jarvis_requests` increments in `https://jarvis.masarat.app/colab-bridge/status` and `journalctl -u jarvis-colab-bridge -n 20` logs `POST /v1/chat/completions ... 200` from `172.18.0.1` (`bridge.py:5, 109`).
3. **Stop the Colab cell** (`Interrupt execution` / `KeyboardInterrupt`) so `notify_jarvis('/colab-bridge/disconnect')` fires (`line 195`).
4. Verify `<50ms` offline failover on `Jarvis-Cloud` (`bridge.py:10–11, 265–276`):
   ```bash
   # On Jarvis-Cloud: confirm HTTP 503 with code="colab_offline" returns in <0.050s
   curl -i -s -w '\ntime_total=%{time_total}s\n' -X POST http://127.0.0.1:11434/v1/chat/completions \
     -H "Content-Type: application/json" \
     -d '{"model":"colab-gpu","messages":[{"role":"user","content":"ping"}]}'
   ```
5. Send one more message to Jarvis in **Discord** while Colab is off → confirm Jarvis replies seamlessly via its cloud fallback provider (`deepseek/deepseek-v4-flash` / Copilot per `bridge.py:11`) with zero crash or hang.

---

## Phase 6 — Compute & VM Allocation Decision Matrix

Use this matrix across the **Dec 1–5 Video Sprint** and **Dec 6–16 Finals Prep** so `Jarvis-Cloud` stays stable and Azure credits are not burned on idle VMs:

| Compute Target | Hardware / Specs | Approved Workloads | Forbidden / Never Run Here | Operating Policy |
|---|---|---|---|---|
| **`Jarvis-Cloud`** | `1 vCPU / 887 MiB RAM / 6 GiB swap` | **24/7 control plane ONLY:** `hermes-gateway` (Telegram + Discord + `api_server:9120`), `jarvis-colab-bridge.service` (`11434`), lightweight Nginx/Caddy TLS proxy. | Flutter/Android builds, QGIS, Docker image builds, Chromium, `pip` C-compiles, parallel `hermes` CLI, `swapoff`, unbounded `journalctl`, starting `gateway-planner`/`teacher`/`trainer`. | Always on; keep RAM/swap healthy. |
| **`Colab Pro GPU`** | Ephemeral `T4` (15GB), `L4` (24GB, recommended), or `A100` (40/80GB) | Ollama LLM inference for Jarvis (`qwen3-coder:30b` / `qwen3:32b` / `qwen3:14b`) via `trycloudflare.com`; optional heavy Python GeoAI/raster batch scripts (separate notebook). | Hosting 24/7 stateful DBs or storing unbacked credentials. | Start when team is actively coding/demoing; stop cell (`disconnect`) when idle to save Compute Units. |
| **`RemoteDesktop-VM`** | On-demand heavy workstation VM | Heavy **QGIS 3D** extrusion/UMEP rendering of unclipped/large layers, 60fps MP4 flythrough exports, or heavy Windows/Linux GUI builds if a team laptop struggles. | Running 24/7 idle. | **Boot strictly on demand; DEALLOCATE immediately after task completes.** |
| **Team Laptops (5 Members)** | Local dev machines (`CS Lead [Hermes+Antigravity]`, `Manual CS Dev A`, `Manual CS Dev B`, `BI Lead`, `Biotech Lead [Claude AI]`) | PWA (`React/Vite + MapLibre GL JS 3D`), `FastAPI` + `PostgreSQL/PostGIS`, clipped Zone A (`~6×6 km .gpkg`) QGIS 3D / UMEP, BI analytics/financials, video editing. | Committing the 3.1 GB raw GlobalBuildingAtlas shapefiles to Git (keep in Drive/USB `data_raw/`). | Primary build & dev environment throughout Dec 1–16. |
