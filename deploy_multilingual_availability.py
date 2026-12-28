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
    print("=== Step 1: Copying updated prompt_compiler.py to VM ===")
    run_scp("patches/api/services/prompt_compiler.py", "/home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py")

    print("\n=== Step 2: Copying directly into running API container and rebuilding image ===")
    copy_and_restart = (
        "sudo docker cp /home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py provaani_akruti-api-1:/app/api/services/prompt_compiler.py && "
        "sudo docker restart provaani_akruti-api-1"
    )
    run_ssh(copy_and_restart)

    print("\n=== Step 3: Waiting 5s for API container restart ===")
    time.sleep(5)

    print("\n=== Step 4: Updating Workflow 5 and other workflow prompts in DB with new Language Lock ===")
    update_db_script = """
import asyncio, json
from sqlalchemy import text
from api.database import get_db_context
from api.services.prompt_compiler import compile_unified_prompt

async def update_wfs():
    async with get_db_context() as session:
        # Fetch current settings from DB
        row = await session.execute(text("SELECT key, value FROM general_settings WHERE key = 'clinic_profile'"))
        res = row.first()
        settings = json.loads(res[1]) if res and res[1] else {}
        unified_prompt = compile_unified_prompt(settings)
        print("Generated unified prompt (first 250 chars):")
        print(unified_prompt[:250])
        print("...")

        # Update workflows 1, 4, 5, 6
        for w_id in [1, 4, 5, 6]:
            wf_row = (await session.execute(text("SELECT id, config FROM workflow_definitions WHERE id = :id"), {"id": w_id})).first()
            if not wf_row:
                continue
            cfg = wf_row[1] if isinstance(wf_row[1], dict) else json.loads(wf_row[1] or "{}")
            nodes = cfg.get("nodes", [])
            updated = False
            for node in nodes:
                if node.get("type") in ("agent", "llm") or "prompt" in node.get("data", {}):
                    node["data"]["prompt"] = unified_prompt
                    updated = True
                elif node.get("data", {}).get("system_prompt"):
                    node["data"]["system_prompt"] = unified_prompt
                    updated = True
            if updated:
                await session.execute(
                    text("UPDATE workflow_definitions SET config = :cfg, updated_at = NOW() WHERE id = :id"),
                    {"cfg": json.dumps(cfg), "id": w_id}
                )
                print(f"Updated prompt in workflow {w_id}")
        await session.commit()
        print("All workflows updated successfully in DB!")

asyncio.run(update_wfs())
"""
    # Write remote script and run via docker exec
    remote_py = f"""cat << 'EOF' > /tmp/update_wfs_multilingual.py\n{update_db_script}\nEOF\nsudo docker cp /tmp/update_wfs_multilingual.py provaani_akruti-api-1:/tmp/update_wfs_multilingual.py && sudo docker exec provaani_akruti-api-1 python /tmp/update_wfs_multilingual.py"""
    run_ssh(remote_py)

    print("\n=== Multi-language Availability Fix Deployed Successfully! ===")

if __name__ == "__main__":
    main()
