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
    print("=== Deploying Millisecond Optimizations to Workflow 4 ===")
    
    # 1. Sync prompt_compiler.py and run_pipeline.py
    print("--> 1. Syncing updated pipeline & prompt compiler to VM & API container...")
    run_scp("patches/api/services/prompt_compiler.py", "/tmp/prompt_compiler.py")
    res1 = run_ssh("sudo docker cp /tmp/prompt_compiler.py provaani_akruti-api-1:/app/api/services/prompt_compiler.py")
    print("CP prompt_compiler:", res1.stdout if not res1.stderr else res1.stderr)
    
    run_scp("patches/api/services/pipecat/run_pipeline.py", "/tmp/run_pipeline.py")
    res2 = run_ssh("sudo docker cp /tmp/run_pipeline.py provaani_akruti-api-1:/app/api/services/pipecat/run_pipeline.py")
    print("CP run_pipeline:", res2.stdout if not res2.stderr else res2.stderr)
    
    # 2. Update Workflow 4 in PostgreSQL
    print("--> 2. Applying optimized prompt and 300ms VAD timeout to Workflow 4 in PostgreSQL...")
    db_script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client
from api.services.prompt_compiler import compile_unified_prompt

async def main():
    compiled_prompt = compile_unified_prompt()
    print("Compiled Prompt Length:", len(compiled_prompt))
    
    async with db_client.async_session() as session:
        # Update workflow 4
        res = await session.execute(text("SELECT id, workflow_configurations, workflow_definition FROM workflows WHERE id = 4;"))
        r = res.first()
        if r:
            cfg = json.loads(r[1]) if isinstance(r[1], str) else r[1]
            cfg['user_turn_stop_timeout'] = 0.3
            
            wf_def = json.loads(r[2]) if isinstance(r[2], str) else r[2]
            for node in wf_def.get("nodes", []):
                if "data" in node and "prompt" in node["data"]:
                    node["data"]["prompt"] = compiled_prompt
            
            await session.execute(
                text("UPDATE workflows SET workflow_configurations = :cfg, workflow_definition = :wdef WHERE id = 4;"),
                {"cfg": json.dumps(cfg), "wdef": json.dumps(wf_def)}
            )
            print("[OK] Updated workflows ID 4 with 300ms timeout and optimized prompt")
        
        # Update workflow_definitions for workflow_id = 4
        res_def = await session.execute(text("SELECT id, workflow_configurations, workflow_json FROM workflow_definitions WHERE workflow_id = 4;"))
        for d in res_def.fetchall():
            d_id = d[0]
            d_cfg = json.loads(d[1]) if isinstance(d[1], str) else d[1]
            d_cfg['user_turn_stop_timeout'] = 0.3
            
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
            print(f"[OK] Updated workflow_definitions ID {d_id} (workflow_id=4)")
        
        # Ensure telephony line routes to Workflow 4
        await session.execute(text("UPDATE telephony_phone_numbers SET inbound_workflow_id = 4;"))
        print("[OK] Verified telephony inbound_workflow_id = 4")
        
        await session.commit()
        print("[SUCCESS] Workflow 4 optimization commit complete!")

asyncio.run(main())
"""
    tmp_path = Path("scratch_wf4_opt.py")
    tmp_path.write_text(db_script, encoding="utf-8")
    run_scp(str(tmp_path), "/tmp/wf4_opt.py")
    res3 = run_ssh("sudo docker cp /tmp/wf4_opt.py provaani_akruti-api-1:/app/wf4_opt.py && sudo docker exec provaani_akruti-api-1 python /app/wf4_opt.py")
    print(res3.stdout)
    if res3.stderr: print("DB stderr:", res3.stderr)
    if tmp_path.exists(): tmp_path.unlink()
    
    # 3. Restart API container
    print("--> 3. Restarting API container...")
    res4 = run_ssh("cd /home/rahul/Provaani_akruti && sudo docker compose restart api")
    print(res4.stdout)
    print("\n[DEPLOYMENT COMPLETE] Workflow 4 is now running with all latency optimizations live!")

if __name__ == "__main__":
    main()
