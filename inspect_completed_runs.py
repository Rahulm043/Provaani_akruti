import sys
import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json, sys
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text("SELECT id, workflow_id, created_at, state, usage_info, logs FROM workflow_runs WHERE is_completed = true ORDER BY id DESC LIMIT 4;"))
        rows = res.fetchall()
        for r in rows:
            run_id, wf_id, c_at, state, usage, logs = r[0], r[1], r[2], r[3], r[4], r[5]
            print(f"\\n=== RUN {run_id} | WF {wf_id} | State: {state} | Created: {c_at} ===")
            print("Usage info:", usage)
            if logs:
                l_obj = json.loads(logs) if isinstance(logs, str) else logs
                evs = l_obj.get("realtime_feedback_events", [])
                print(f"Total feedback events: {len(evs)}")
                for ev in evs:
                    t = ev.get("type")
                    ts = ev.get("timestamp")
                    p = ev.get("payload", {})
                    if "user" in t or "bot" in t or "llm" in t:
                        p_str = json.dumps(p, ensure_ascii=False)[:100]
                        print(f"  [{ts}] {t} -> {p_str}")

asyncio.run(main())
"""

full_cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([script])}"
]
res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
print(res.stdout)
if res.stderr:
    print("STDERR:", res.stderr)
