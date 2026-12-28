#!/usr/bin/env bash
set -euo pipefail
cd /home/ubuntu/Provaani_akruti
cp Dockerfile.api.bak Dockerfile.api
docker exec -i provaani_akruti-postgres-1 psql -U postgres -c "TRUNCATE TABLE workflow_definitions;"
docker exec -i provaani_akruti-postgres-1 psql -U postgres < /home/ubuntu/Provaani_akruti/wf_backup.sql
docker compose build api && docker compose up -d api
echo "Rolled back set_language!"
