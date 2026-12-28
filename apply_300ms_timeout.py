import sys, subprocess, json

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

def main():
    print("=== Setting VAD Silence Window to 300ms (0.3s) ===")
    
    db_script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        for wf_id in [1, 4]:
            # 1. Update workflows
            res = await session.execute(text("SELECT id, workflow_configurations FROM workflows WHERE id = :id;"), {"id": wf_id})
            r = res.first()
            if r:
                cfg = json.loads(r[1]) if isinstance(r[1], str) else r[1]
                cfg['user_turn_stop_timeout'] = 0.3
                await session.execute(
                    text("UPDATE workflows SET workflow_configurations = :cfg WHERE id = :id;"),
                    {"cfg": json.dumps(cfg), "id": wf_id}
                )
                print(f"[OK] Updated workflows ID {wf_id} with user_turn_stop_timeout = 0.3s (300ms)")
            
            # 2. Update workflow_definitions
            res_def = await session.execute(text("SELECT id, workflow_configurations FROM workflow_definitions WHERE workflow_id = :id;"), {"id": wf_id})
            for d in res_def.fetchall():
                d_id = d[0]
                d_cfg = json.loads(d[1]) if isinstance(d[1], str) else d[1]
                d_cfg['user_turn_stop_timeout'] = 0.3
                await session.execute(
                    text("UPDATE workflow_definitions SET workflow_configurations = :cfg WHERE id = :id;"),
                    {"cfg": json.dumps(d_cfg), "id": d_id}
                )
                print(f"[OK] Updated workflow_definitions ID {d_id} with user_turn_stop_timeout = 0.3s (300ms)")
        
        await session.commit()
        print("[SUCCESS] Database successfully committed with 300ms silence timeout!")

asyncio.run(main())
"""
    res = run_ssh(f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([db_script])}")
    print(res.stdout)
    if res.stderr:
        print("STDERR:", res.stderr)
        
    print("--> Restarting API container...")
    res = run_ssh("cd /home/rahul/Provaani_akruti && sudo docker compose restart api")
    print(res.stdout)
    print("\n[ACTIVE] 300ms Silence Window is now LIVE!")

if __name__ == "__main__":
    main()
