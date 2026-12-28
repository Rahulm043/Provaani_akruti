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
    print("=== Step 1: Copying updated patch files to VM ===")
    run_scp("patches/api/routes/campaign.py", "/home/rahul/Provaani_akruti/patches/api/routes/campaign.py")
    run_scp("patches/api/services/prompt_compiler.py", "/home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py")
    run_scp("patches/api/services/workflow/pipecat_engine_context_composer.py", "/home/rahul/Provaani_akruti/patches/api/services/workflow/pipecat_engine_context_composer.py")
    run_scp("patches/api/services/pipecat/run_pipeline.py", "/home/rahul/Provaani_akruti/patches/api/services/pipecat/run_pipeline.py")

    print("\n=== Step 2: Rebuilding API image and restarting container ===")
    build_cmd = (
        "cd /home/rahul/Provaani_akruti && "
        "sudo docker build --no-cache -t dograhtest-custom-api:latest -f Dockerfile.api . && "
        "sudo docker compose up -d --force-recreate --no-deps api"
    )
    run_ssh(build_cmd)

    print("\n=== Step 3: Waiting for API container to initialize ===")
    time.sleep(5)

    print("\n=== Step 4: Testing UI Settings Sync & Dynamic Context Generation in Container ===")
    test_script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client
from api.routes.campaign import CLINIC_SETTINGS_KEY
from api.services.prompt_compiler import (
    compile_unified_prompt,
    DEFAULT_CLINIC_SETTINGS,
    set_cached_clinic_settings,
    get_cached_clinic_settings,
    compute_live_clinic_state_from_settings,
)
from api.services.workflow.pipecat_engine_context_composer import _get_live_clinic_state_block

async def test():
    async with db_client.async_session() as session:
        res = await session.execute(
            text("SELECT value FROM organization_configurations WHERE organization_id = 1 AND LOWER(key) = LOWER(:key);"),
            {"key": CLINIC_SETTINGS_KEY}
        )
        row = res.first()
        raw_val = row[0] if row else None
        settings = json.loads(raw_val) if isinstance(raw_val, str) else (raw_val or DEFAULT_CLINIC_SETTINGS)
        set_cached_clinic_settings(settings)
        print("Loaded DB Clinic Settings for Org 1:")
        print("Doctor Name:", settings.get("doctor_name"))
        print("Branches:", [b.get("name") for b in settings.get("branches", [])])
        
        # Test dynamic generator with loaded settings
        print("\\n=== Live Procedural Output from Active DB Settings ===")
        print(_get_live_clinic_state_block())

asyncio.run(test())
"""
    run_ssh(f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([test_script])}")

    print("\n=== Step 5: Verifying container health ===")
    run_ssh("sudo docker ps | grep -E 'api|postgres|asterisk|analysis'")

    print("\n=== DEPLOYMENT & UI SYNC VERIFICATION COMPLETE! ===")

if __name__ == "__main__":
    main()
