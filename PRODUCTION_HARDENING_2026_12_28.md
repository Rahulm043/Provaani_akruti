# Production Hardening & Disaster Recovery — 2026-12-28

VPS: `157.20.190.247` (SSH port `6600`, user `ubuntu`, 2 vCPUs, 3.8 GiB RAM)  
Domain: `https://akruti.provaani.xyz/`  
GitHub Backup Branch: `https://github.com/Rahulm043/Provaani_akruti/tree/Rahmonk`

> **Note:** No API keys, passwords, or `.env` values are stored in this document or in GitHub.

---

## 1. Asterisk SIP Lockdown & Persistent Firewall
- **Problem found:** Asterisk had `[plivo_identify] match = 0.0.0.0/0` with no firewall, resulting in active SIP toll-fraud scanning (`StasisStart` spam entering `ari_manager.py`).
- **Fix applied:**
  - Updated `/etc/asterisk/pjsip.conf` (backup at `/etc/asterisk/pjsip.conf.bak`) to match **only** Plivo's 13 official Zentrunk CIDR blocks:
    - Mumbai: `204.89.151.64/26`, `204.89.151.128/25`
    - Singapore: `52.220.63.176/28`, `204.89.149.64/27`, `204.89.149.128/27`
    - North California: `13.52.9.0/25`, `216.120.187.128/26`
    - Virginia: `18.214.109.128/25`, `18.215.142.0/26`, `204.89.148.128/26`
    - Frankfurt: `3.120.121.128/26`
    - Sydney: `13.238.202.192/26`
    - São Paulo: `18.228.70.64/26`
  - Reloaded PJSIP (`docker exec asterisk asterisk -rx "pjsip reload"`).
  - Configured `iptables` chain `PROVAANI_FW` (attached to `INPUT`) allowing loopback, established/related, Docker bridges (`docker0`, `br-+`), SSH (`6600`), HTTP (`80`), HTTPS (`443`), ICMP, and Plivo-only SIP (`5060` UDP/TCP) + RTP (`10000:30000` UDP). All other unsolicited inbound traffic is dropped.
  - Configured `DOCKER-USER` chain to drop direct external access to internal ports `8000`, `3010`, and `3011` while keeping Docker bridge traffic intact.
  - Persisted rules across reboots via `/etc/iptables.rules` and `provaani-firewall.service`.
  - **Result:** Bogus SIP `StasisStart` events dropped to `0`.

---

## 2. HTTPS Enforcement & Endpoint Authentication
- **Nginx (`custom-ui/nginx-spa.conf`):**
  - Port `80`: serves `/.well-known/acme-challenge/` for Certbot renewals and returns `301` redirect to `https://$host$request_uri` for everything else.
  - Port `443`: added internal `location = /_auth_check` (proxies to `http://api:8000/api/v1/campaign/clinic-settings`) and enforced `auth_request /_auth_check;` on both `/voice-audio/` and `/analysis/`.
- **Frontend (`custom-ui`):**
  - Updated `src/components/RecordingPlayer.jsx` to fetch `/voice-audio/recordings/{runId}.wav` using `Authorization: Bearer <token>` into an in-memory Blob URL (with `URL.revokeObjectURL` cleanup).
  - Updated `src/pages/Dashboard.jsx` and `src/pages/CampaignDetail.jsx` to pass `Authorization: Bearer <token>` when fetching `/voice-audio/transcripts/{runId}.txt`.
- **Backend (`clinic_routes.py`):**
  - Protected `POST /api/v1/campaign/appointments/book` with `Depends(get_user)` and `user.selected_organization_id`.
- **Verified live:**
  - `https://akruti.provaani.xyz/api/v1/health` → `200`
  - `http://akruti.provaani.xyz/` → `301`
  - Unauthenticated `POST /appointments/book`, `GET /voice-audio/recordings/13.wav`, `GET /analysis/13` → `401`
  - Direct external `http://157.20.190.247:8000/api/v1/health` → blocked (`000`)

---

## 3. Voice Agent Consistency, Image Pinning & Telemetry
- **Baseline:** 2-node unified workflow (`Node 1: Akruti Receptionist` with `end_call` + `transfer_call`, `Node 2: End Call`), `user_turn_stop_timeout: 0.8`.
- **Voice (`harleen` everywhere):**
  - Updated published Workflow `1` (`workflow_definitions` id `1`) `tts.voice` to `"harleen"`.
  - Updated `warmup_daemon.py` (`"voice_id": "harleen"`) and `apply_language_lock_and_temp.py` (`"voice": "harleen"`).
  - `custom_tools_lang.py` only updates `language` on `set_language` so `harleen` stays consistent across Hindi, Bengali, and English.
- **Prompt consistency (`prompt_compiler_live.py`):**
  - Removed the contradictory bookish Bengali word `উপলব্ধ` (lines `210`, `216`, `244`, `517`).
  - Updated the `set_language` instruction to accurately state TTS-only switching (matching `ENABLE_DYNAMIC_STT_SWITCH=false` in `.env`).
  - Enforced feminine Riya persona, active-language natural number pronunciation (removed `number_pronunciation_language="en"`), and brief goodbye + immediate `end_call`.
- **Supply-chain & privacy:**
  - Pinned `Dockerfile.api` base image to `dograhai/dograh-api@sha256:415d3423b1c7bc0b6e825ba5a88e12f407cbbba894db993c1f206213b1686bf3`.
  - Disabled external PostHog telemetry (`ENABLE_TELEMETRY=false` in `.env` and default `false` in `docker-compose.yaml`).
  - Removed duplicate `logging:` block in `docker-compose.yaml`.

---

## 4. Off-Site Encrypted Backups (Cloudflare R2 + `restic`) & 30-Day Retention
- **Tooling:** Installed `restic 0.16.4` and `sqlite3` on the VPS.
- **Repository:** `s3:https://27f4c51cf1315169d7fddf7ddd360b66.r2.cloudflarestorage.com/provaanibackup` (Repo ID: `eeeb52c2ab`).
- **Credentials & encryption password:** Stored in `/root/.restic.env` (`chmod 600`) on the VPS; `RESTIC_PASSWORD` is also saved in your local `.env` (keep a copy in your password manager).
- **Automated nightly job:** `/usr/local/bin/provaani-backup.sh` triggered daily at `03:15` via `provaani-backup.timer`:
  1. Dumps PostgreSQL (`pg_dump -U postgres postgres | gzip`).
  2. Takes a consistent SQLite snapshot of `analysis-service`'s `/data/analysis.db`.
  3. Archives `/etc/asterisk` and copies `/etc/iptables.rules`.
  4. Uploads an AES-256 encrypted, deduplicated snapshot to Cloudflare R2 covering the staging dir, `/home/ubuntu/Provaani_akruti` (excluding `node_modules`, `dist`, `.git`), `/etc/asterisk`, `/etc/letsencrypt`, and `/var/lib/docker/volumes/provaani_akruti_minio-data/_data`.
  5. Applies R2 retention: **14 daily, 8 weekly, 6 monthly** snapshots (`restic forget --prune`).
  6. **Strictly after R2 succeeds**, runs `/app/cleanup_retention.py` to delete `workflow_runs` + MinIO `.wav`/`.txt` files **older than 30 days** from the VPS, plus `call_analysis` rows older than 30 days from `analysis.db`.
  7. Cleans local staging copies older than 7 days in `/var/backups/provaani/`.
  8. Pings Healthchecks.io (`HEALTHCHECK_PING_URL` in `/root/.restic.env`) on success, or `/fail` via `trap` on error.
- **First verified snapshot:** `84d3dbed` (`2026-12-28 15:59:05 UTC`, 376 files, 61.672 MiB raw → 23.988 MiB stored).
- **Persistent volume fix:** Mounted named Docker volume `analysis_data` at `/data` for `dograhtest-analysis` so container recreations never wipe `analysis.db`.

---

## 5. VPS Stability (Voice-First Priority), Healthchecks & Multi-Tenant Isolation
- **Resource hierarchy (`docker-compose.yaml` + `asterisk`):**

| Service | `mem_limit` | `cpu_shares` | `oom_score_adj` | Priority |
|---|---|---|---|---|
| `provaani_akruti-api-1` | `1800m` | `2048` | `-500` | Highest (Voice) |
| `asterisk` | `384m` | `2048` | — | Highest (SIP/RTP) |
| `provaani_akruti-postgres-1` | `512m` | `1024` | `-300` | High |
| `provaani_akruti-redis-1` | `128m` | `1024` | `-300` | High |
| `minio` | `384m` | `512` | `0` | Medium |
| `dograhtest-analysis` | `256m` | `384` | `300` | Low |
| `provaani_akruti-ui-1` | `384m` | `256` | `500` | Lowest (UI) |
| `dograhtest-custom-ui` | `128m` | `256` | `500` | Lowest (UI) |

- **Added missing Docker healthchecks:**
  - `dograhtest-custom-ui`: verifies `nginx.pid` is alive every 30s.
  - `dograhtest-analysis`: verifies TCP port `8001` is listening every 30s.
- **Multi-client / staging isolation (`clinic_routes.py`):**
  - Changed `WHERE (w.organization_id = :org_id OR :org_id IS NULL OR w.id IN (1, 2, 3, 4))` → strict **`WHERE w.organization_id = :org_id`**.
- **External monitoring:**
  - UptimeRobot configured for uptime monitoring.
  - Healthchecks.io configured for nightly backup monitoring.

---

## 6. Disaster Recovery / Restore Runbook
If the VPS is deleted or lost:
1. Provision a fresh Ubuntu VPS and clone `https://github.com/Rahulm043/Provaani_akruti.git` branch **`Rahmonk`**.
2. Install Docker, Docker Compose, `restic`, and `sqlite3`.
3. Create `/root/.restic.env` (`chmod 600`) with `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION=auto`, `RESTIC_REPOSITORY`, and `RESTIC_PASSWORD`.
4. List snapshots: `restic snapshots --compact`
5. Restore latest snapshot to `/tmp/restore`: `restic restore latest --target /tmp/restore`
6. Restore `.env`, `/etc/asterisk`, `/etc/letsencrypt`, MinIO volume data, PostgreSQL (`gunzip < postgres.sql.gz | docker exec -i provaani_akruti-postgres-1 psql -U postgres postgres`), and `analysis.db` into the `analysis_data` volume.
7. Run `docker compose up -d` and restore `/etc/iptables.rules` + `provaani-firewall.service` + `provaani-backup.timer`.

---

## Remaining Follow-Ups
- WhatsApp post-call delivery verification, placeholder env cleanup (`REPLACED_GCP_API_KEY`, `REPLACED_DOGRAH_API_KEY`, `JEV_API_KEY`), and retry queue (deferred intentionally).
- Optional future cleanup: migrate `analysis-service` SQLite DB into PostgreSQL and test a quarterly `restic restore` drill into `/tmp`.
