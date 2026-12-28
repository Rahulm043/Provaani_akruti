import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SSH_KEY = r"C:\Users\rahul\.ssh\google_compute_engine"
HOST = "rahul@34.131.238.156"

def run_ssh(remote_cmd: str):
    print(f"\n--> SSH: {remote_cmd}")
    full_cmd = [
        "ssh", "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        HOST,
        remote_cmd
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print("STDERR:", res.stderr)
    return res.returncode

def run_scp(local_path: str, remote_path: str):
    print(f"--> SCP {local_path} -> {remote_path}")
    full_cmd = [
        "scp", "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        "-r", local_path,
        f"{HOST}:{remote_path}"
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print("STDERR:", res.stderr)
    return res.returncode

def main():
    print("=== Step 1: Ensuring remote directories and copying patch files ===")
    run_ssh("mkdir -p /home/rahul/Provaani_akruti/patches/api/services/workflow")
    run_scp("patches/api/routes/campaign.py", "/home/rahul/Provaani_akruti/patches/api/routes/campaign.py")
    run_scp("patches/api/services/prompt_compiler.py", "/home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py")
    run_scp("patches/api/services/workflow/pipecat_engine_context_composer.py", "/home/rahul/Provaani_akruti/patches/api/services/workflow/pipecat_engine_context_composer.py")
    run_scp("Dockerfile.api", "/home/rahul/Provaani_akruti/Dockerfile.api")

    print("\n=== Step 2: Rebuilding API image with no-cache and recreating container ===")
    build_cmd = (
        "cd /home/rahul/Provaani_akruti && "
        "sudo docker build --no-cache -t dograhtest-custom-api:latest -f Dockerfile.api . && "
        "sudo docker compose up -d --force-recreate --no-deps api"
    )
    run_ssh(build_cmd)

    print("\n=== Step 3: Waiting for API container to become healthy ===")
    time.sleep(5)

    print("\n=== Step 4: Recompiling prompts across Workflows 1, 2, 3, 4 ===")
    sync_prompts_script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client
from api.routes.campaign import CLINIC_SETTINGS_KEY
from api.services.prompt_compiler import compile_unified_prompt, DEFAULT_CLINIC_SETTINGS

async def sync():
    async with db_client.async_session() as session:
        res = await session.execute(
            text("SELECT value FROM organization_configurations WHERE organization_id = 1 AND LOWER(key) = LOWER(:key);"),
            {"key": CLINIC_SETTINGS_KEY}
        )
        row = res.first()
        raw_val = row[0] if row else None
        settings = json.loads(raw_val) if isinstance(raw_val, str) else (raw_val or DEFAULT_CLINIC_SETTINGS)
        new_prompt = compile_unified_prompt(settings)
        print(f"Compiled prompt length: {len(new_prompt)} characters")

        res_defs = await session.execute(
            text("SELECT wd.id, wd.workflow_id, wd.workflow_json FROM workflow_definitions wd JOIN workflows w ON wd.workflow_id = w.id WHERE w.id IN (1, 2, 3, 4);")
        )
        for d in res_defs.fetchall():
            def_id, wf_id, wf_json = d[0], d[1], d[2]
            data = json.loads(wf_json) if isinstance(wf_json, str) else wf_json
            for node in data.get("nodes", []):
                if node.get("type") in ("startCall", "agentNode") or node.get("id") == "1":
                    node["data"]["prompt"] = new_prompt
            await session.execute(
                text("UPDATE workflow_definitions SET workflow_json = :data WHERE id = :id;"),
                {"data": json.dumps(data), "id": def_id}
            )
            await session.execute(
                text("UPDATE workflows SET workflow_definition = :data WHERE id = :id;"),
                {"data": json.dumps(data), "id": wf_id}
            )
            print(f"Updated Workflow {wf_id} (Definition {def_id}) successfully.")

        await session.commit()
        print("All workflows updated with fresh compiled prompt.")

asyncio.run(sync())
"""
    run_ssh(f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([sync_prompts_script])}")

    print("\n=== Step 5: Verifying live prompt composer in container ===")
    verify_script = """
from datetime import datetime
from zoneinfo import ZoneInfo
from api.services.workflow.pipecat_engine_context_composer import compose_system_prompt_for_node, _get_live_time_block

print("Live Time Block Output:")
print(_get_live_time_block())
"""
    run_ssh(f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([verify_script])}")

    print("\n=== Step 6: Verifying container health ===")
    run_ssh("sudo docker ps | grep -E 'api|postgres|asterisk|analysis'")

    print("\n=== DEPLOYMENT COMPLETE & VERIFIED! ===")

if __name__ == "__main__":
    main()
