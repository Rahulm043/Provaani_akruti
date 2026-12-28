import subprocess

script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        # Check latest runs
        res = await session.execute(text("SELECT id, workflow_id, created_at, completed_at, duration_seconds, logs FROM workflow_runs ORDER BY id DESC LIMIT 5;"))
        rows = res.fetchall()
        for r in rows:
            run_id, wf_id, c_at, comp_at, dur, logs = r[0], r[1], r[2], r[3], r[4], r[5]
            print(f"\\n=== RUN {run_id} (WF {wf_id}) | Duration: {dur}s ===")
            if logs:
                logs_data = json.loads(logs) if isinstance(logs, str) else logs
                events = logs_data.get("realtime_feedback_events", [])
                print(f"Total events: {len(events)}")
                # Inspect timestamps and event types
                for ev in events[:15]:
                    print(f"  {ev.get('timestamp')} | {ev.get('type')} | {str(ev.get('payload', {}))[:80]}")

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
