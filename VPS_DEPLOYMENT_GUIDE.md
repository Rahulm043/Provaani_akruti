# Provaani Akruti — Repeatable VPS Deployment Guide

This guide documents the complete, production-verified deployment of the **Provaani Akruti Voice AI** stack on a fresh **Ubuntu 24.04 LTS** VPS using **Docker Compose**, **Asterisk 24+ (SIP/ARI)**, and **Plivo Zentrunk**.

> **Reference Deployment:** `157.20.190.247` (Ubuntu 24.04.3 LTS, 2 vCPU, 3.8 GiB RAM, 96 GB disk)  
> **Last Verified:** December 27, 2026

---

## 1. Server Requirements & OS

- **OS:** **Ubuntu 24.04 LTS (64-bit)** (or Debian 12/13).
- **Minimum Specs:** 2 vCPU, 4 GB RAM, 40+ GB SSD, 1 Dedicated Public IPv4.
- **Recommended Specs (for 6+ concurrent calls):** 4 vCPU, 8 GB RAM.
- **Required Open Ports (Cloud Firewall / UFW):**
  - `22/tcp` (or custom SSH port, e.g. `6600/tcp`)
  - `80/tcp`, `443/tcp` (Custom UI Nginx)
  - `3010/tcp` (Dograh Admin UI)
  - `3011/tcp` (Custom Calling Dashboard)
  - `8000/tcp` (Dograh API & ARI WebSocket)
  - `5060/udp`, `5060/tcp` (Asterisk PJSIP from Plivo Zentrunk)
  - `10000-20000/udp` (Asterisk RTP media)

---

## 2. Install Docker & Prerequisites

```bash
sudo apt-get update -qq
sudo apt-get install -y -qq ca-certificates curl git openssl

sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update -qq
sudo apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

If `ufw` is active:
```bash
sudo ufw allow 80/tcp 443/tcp 3010/tcp 3011/tcp 8000/tcp 5060/udp 5060/tcp
sudo ufw allow 10000:20000/udp
```

---

## 3. SSL Certificate & Environment Setup

`custom-ui/nginx-spa.conf` listens on both port `80` and `443` and expects `/etc/letsencrypt/live/akruti.provaani.xyz/{fullchain.pem,privkey.pem}`. Create a self-signed placeholder if DNS/Certbot isn't configured yet:

```bash
sudo mkdir -p /etc/letsencrypt/live/akruti.provaani.xyz
sudo openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/letsencrypt/live/akruti.provaani.xyz/privkey.pem \
  -out /etc/letsencrypt/live/akruti.provaani.xyz/fullchain.pem \
  -subj "/CN=akruti.provaani.xyz"
```

In `.env` (copied to the VPS app directory, e.g. `/home/ubuntu/Provaani_akruti/.env`), update all IP references to the new VPS IP:
```ini
ENVIRONMENT=production
ENABLE_SIGNUP=false
FASTAPI_WORKERS=1

PUBLIC_HOST=<NEW_VPS_IP>
PUBLIC_BASE_URL=http://<NEW_VPS_IP>:8000
BACKEND_API_ENDPOINT=http://<NEW_VPS_IP>:8000
MINIO_PUBLIC_ENDPOINT=http://<NEW_VPS_IP>
```

---

## 4. Key Learnings & Gotchas (Important!)

### A. MinIO Docker Image Deprecation
- Official `minio/minio:latest` on Docker Hub returns `pull access denied`.
- `cgr.dev/chainguard/minio:latest` is distroless (no `curl`, breaks `docker-compose.yaml` healthcheck).
- **Fix:** Pull `pgsty/minio:latest` and tag it as `minio/minio:latest`:
  ```bash
  docker pull pgsty/minio:latest
  docker tag pgsty/minio:latest minio/minio:latest
  ```

### B. Upstream `dograhai/dograh-api:latest` (`1.55.0`) Compatibility
- Older full-file overrides in `patches/api/*` (e.g., `registry.py`, `run_pipeline.py`) have import/schema drift against `dograhai/dograh-api:latest` (`1.55.0`).
- **Fix:** Keep the upstream `dograhai/dograh-api:latest` core files and only layer targeted, minimal patches in `Dockerfile.api`:
  - `service_factory_num_en.py`: Adds `number_pronunciation_language="en"` to `SmallestTTSSettings`.
  - `custom_tools_lang.py`: Adds the built-in `set_language` tool (`"en"`, `"hi"`, `"bn"`) with non-blocking background `STTUpdateSettingsFrame` + immediate `TTSUpdateSettingsFrame`.

### C. Asterisk 24+ Required for `chan_websocket` (Not Ubuntu `apt` 20.6)
- Ubuntu 24.04's `apt install asterisk` installs **Asterisk 20.6.0**, which lacks `chan_websocket.so` and `res_websocket_client.so`. Calling `POST /channels/externalMedia` with `external_host=dograh_ws` fails with `400: external_host must be <host>:<port>`.
- **Fix:** Run **`andrius/asterisk:latest` (Asterisk 24.0.0+)** with `--network host` and mount `/etc/asterisk/*.conf`:
  ```bash
  docker pull andrius/asterisk:latest
  docker run -d --name asterisk --restart unless-stopped --network host \
    -v /etc/asterisk/pjsip.conf:/etc/asterisk/pjsip.conf:ro \
    -v /etc/asterisk/ari.conf:/etc/asterisk/ari.conf:ro \
    -v /etc/asterisk/extensions.conf:/etc/asterisk/extensions.conf:ro \
    -v /etc/asterisk/http.conf:/etc/asterisk/http.conf:ro \
    -v /etc/asterisk/rtp.conf:/etc/asterisk/rtp.conf:ro \
    -v /etc/asterisk/websocket_client.conf:/etc/asterisk/websocket_client.conf:ro \
    andrius/asterisk:latest
  ```
- In `/etc/asterisk/pjsip.conf`, set `external_media_address` and `external_signaling_address` to `<NEW_VPS_IP>`.
- In `/etc/asterisk/websocket_client.conf`, set `uri = ws://127.0.0.1:8000/api/v1/telephony/ws/ari`.
- Verify modules:
  ```bash
  docker exec asterisk asterisk -rx "module show like websocket"
  # Must show chan_websocket.so and res_websocket_client.so Running
  ```

### D. Dograh `1.55.0` Model Configuration (v3 Catalog)
- Dograh `1.55.0` **retired** `workflow_definitions.workflow_configurations["model_configuration_v2_override"]` and `/api/v1/organizations/model-configurations/v2`.
- Without a v3 catalog default, calls fail with `Quota exceeded` / `invalid_model_configuration`.
- **Fix:** Configure providers via `/api/v1/model-connections/`:
  1. `POST /api/v1/model-connections/provider-connections` (OpenRouter / Cerebras + Smallest AI)
  2. `POST /api/v1/model-connections/model-configurations` (`version: 3`, `mode: "pipeline"`)
  3. `PUT /api/v1/model-connections/default`

### E. Dynamic ARI Stasis App Name
- Dograh `1.55.0` generates a unique Stasis app name per ARI telephony config (e.g., `dograh_3c4e0c1cd37e`).
- Check the registered app name via `docker exec asterisk asterisk -rx "ari show apps"` and match it in `/etc/asterisk/extensions.conf` (`same => n,Stasis(<APP_NAME>)`).

### F. Smallest AI Bengali TTS & Non-Blocking Language Switch
- Set `voice: "harleen"`, `model: "lightning_v3.1_pro"`, `language: "bn"` (or `"auto"` initially), and `number_pronunciation_language="en"`.
- In the prompt, instruct the LLM to use natural spoken Bengali in Bangla script (`বাংলা লিপি`) and **ASCII digits** (`9`, `7`, `20`, `53` — never `৯`, `৭`, `২০`).
- To avoid blocking the LLM turn during `SmallestSTTService` WebSocket reconnects, `set_language` queues `TTSUpdateSettingsFrame` + calls `result_callback` immediately, and runs `STTUpdateSettingsFrame` in `asyncio.create_task(...)`.

---

## 5. Build, Bootstrap & Verify

1. **Build & Start Docker Stack:**
   ```bash
   cd /home/ubuntu/Provaani_akruti
   docker compose build
   docker compose up -d
   ```
2. **Create First Admin User:**
   Temporarily set `ENABLE_SIGNUP=true` in `.env`, run `docker compose up -d api`, sign up via `POST /api/v1/auth/signup`, then set `ENABLE_SIGNUP=false` and recreate `api`.
3. **Configure Telephony (ARI + Plivo Zentrunk):**
   - `POST /api/v1/organizations/telephony-configs` with `provider: "ari"`, `ari_endpoint: "http://172.18.0.1:8088"`, `app_name: "dograh_app"`, `app_password: "<ARI_PASS>"`, `ws_client_name: "dograh_ws"`.
   - Link inbound number (`+918031825997` and `918031825997`) to that ARI config ID and Workflow `1`.
   - In **Plivo Console -> SIP Trunks**, update Primary URI to `<NEW_VPS_IP>:5060`.
4. **Verify Health:**
   ```bash
   curl -s http://localhost:8000/api/v1/health
   # {"status":"ok","version":"1.55.0",...}
   ```
5. **Rollback Script:**
   Keep `Dockerfile.api.bak` and `wf_backup.sql` so `/home/ubuntu/Provaani_akruti/rollback_set_language.sh` can revert custom patches in one command.
