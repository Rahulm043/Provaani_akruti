import subprocess

script = """
import asyncio
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        res_cols = await session.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'workflow_runs';"))
        print("Columns of workflow_runs:", [r[0] for r in res_cols.fetchall()])

        res_latest = await session.execute(text("SELECT id, workflow_id, created_at, completed_at, logs FROM workflow_runs ORDER BY id DESC LIMIT 3;"))
        for row in res_latest.fetchall():
            run_id, wf_id, c_at, comp_at, logs = row[0], row[1], row[2], row[3], row[4]
            print(f"\\n--- RUN {run_id} (WF {wf_id}) | Created: {c_at} | Completed: {comp_at} ---")
            if logs:
                print("Logs type:", type(logs))
                import json
                l_obj = json.loads(logs) if isinstance(logs, str) else logs
                print("Logs keys:", l_obj.keys() if isinstance(l_obj, dict) else "not dict")
                if isinstance(l_obj, dict):
                    evs = l_obj.get("realtime_feedback_events", [])
                    print(f"realtime_feedback_events count: {len(evs)}")
                    for ev in evs[:8]:
                        print(" ", ev.get("timestamp"), ev.get("type"), str(ev.get("payload"))[:60])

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
