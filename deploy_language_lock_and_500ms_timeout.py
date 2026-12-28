import sys, subprocess, json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

def run_ssh(cmd_str):
    full_cmd = [
        "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        "-o", "StrictHostKeyChecking=no",
        "rahul@34.131.238.156",
        cmd_str
    ]
    return subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")

def run_scp(local_path, remote_path):
    full_cmd = [
        "scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        "-o", "StrictHostKeyChecking=no",
        local_path,
        f"rahul@34.131.238.156:{remote_path}"
    ]
    return subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")

def main():
    print("=== Deploying Language Lock & 500ms VAD Silence Window ===")
    
    # 1. SCP prompt_compiler.py to VM and copy into container
    print("--> 1. Syncing updated prompt_compiler.py to VM & API container...")
    local_pc = "patches/api/services/prompt_compiler.py"
    run_scp(local_pc, "/tmp/prompt_compiler.py")
    res = run_ssh("sudo docker cp /tmp/prompt_compiler.py provaani_akruti-api-1:/app/api/services/prompt_compiler.py")
    print(res.stdout)
    if res.stderr: print("CP stderr:", res.stderr)
    
    # 2. Check schema and update database for WF 1 and WF 4
    db_update_script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client
from api.services.prompt_compiler import compile_unified_prompt

async def main():
    compiled_prompt = compile_unified_prompt()
    print("Compiled Prompt Preview:")
    print(compiled_prompt[:300])
    
    async with db_client.async_session() as session:
        for wf_id in [1, 4]:
            # Update workflows
            res = await session.execute(text("SELECT id, workflow_configurations, workflow_definition FROM workflows WHERE id = :id;"), {"id": wf_id})
            r = res.first()
            if r:
                cfg = json.loads(r[1]) if isinstance(r[1], str) else r[1]
                cfg['user_turn_stop_timeout'] = 0.5
                
                wf_def = json.loads(r[2]) if isinstance(r[2], str) else r[2]
                for node in wf_def.get("nodes", []):
                    if "data" in node and "prompt" in node["data"]:
                        node["data"]["prompt"] = compiled_prompt
                
                await session.execute(
                    text("UPDATE workflows SET workflow_configurations = :cfg, workflow_definition = :wdef WHERE id = :id;"),
                    {"cfg": json.dumps(cfg), "wdef": json.dumps(wf_def), "id": wf_id}
                )
                print(f"[OK] Updated workflows ID {wf_id} with user_turn_stop_timeout=0.5 and Language Lock Prompt")
            
            # Update workflow_definitions
            res_def = await session.execute(text("SELECT id, workflow_configurations, workflow_json FROM workflow_definitions WHERE workflow_id = :id;"), {"id": wf_id})
            for d in res_def.fetchall():
                d_id = d[0]
                d_cfg = json.loads(d[1]) if isinstance(d[1], str) else d[1]
                d_cfg['user_turn_stop_timeout'] = 0.5
                
                d_wf_json = json.loads(d[2]) if isinstance(d[2], str) else d[2]
                for node in d_wf_json.get("nodes", []):
                    if "data" in node and "prompt" in node["data"]:
                        node["data"]["prompt"] = compiled_prompt
                    elif "prompt" in node:
                        node["prompt"] = compiled_prompt
                
                await session.execute(
                    text("UPDATE workflow_definitions SET workflow_configurations = :cfg, workflow_json = :wjson WHERE id = :id;"),
                    {"cfg": json.dumps(d_cfg), "wjson": json.dumps(d_wf_json), "id": d_id}
                )
                print(f"[OK] Updated workflow_definitions ID {d_id} (workflow_id={wf_id})")
        
        await session.commit()
        print("[SUCCESS] All database records successfully committed!")

asyncio.run(main())
"""
    tmp_db_path = Path("scratch_deploy_lang_lock.py")
    tmp_db_path.write_text(db_update_script, encoding="utf-8")
    run_scp(str(tmp_db_path), "/tmp/deploy_lang_lock.py")
    res = run_ssh("sudo docker cp /tmp/deploy_lang_lock.py provaani_akruti-api-1:/app/deploy_lang_lock.py && sudo docker exec provaani_akruti-api-1 python /app/deploy_lang_lock.py")
    print(res.stdout)
    if res.stderr: print("DB update stderr:", res.stderr)
    if tmp_db_path.exists():
        tmp_db_path.unlink()
        
    # 3. Reload API container
    print("--> 3. Restarting API container...")
    res = run_ssh("cd /home/rahul/Provaani_akruti && sudo docker compose restart api")
    print(res.stdout)
    print("\n[DEPLOYMENT COMPLETE] Language lock prompt and 500ms VAD silence window are live!")

if __name__ == "__main__":
    main()
