import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json
from api.db import db_client

async def main():
    rows = await db_client.execute_raw_query("SELECT id, workflow_id, state, gathered_context, logs FROM workflow_runs ORDER BY id DESC LIMIT 3;")
    for row in rows:
        run_id = row.get("id")
        wf_id = row.get("workflow_id")
        print(f"\\n==================== RUN {run_id} (WF {wf_id}, state: {row.get('state')}) ====================")
        logs = row.get("logs") or {}
        if isinstance(logs, str):
            logs = json.loads(logs)
        events = logs.get("realtime_feedback_events", [])
        for ev in events:
            ev_type = ev.get("type")
            payload = ev.get("payload") or {}
            turn = ev.get("turn")
            if ev_type == "rtf-bot-text":
                print(f"[Turn {turn}] BOT: {payload.get('text')}")
            elif ev_type == "rtf-user-transcription":
                print(f"[Turn {turn}] USER: {payload.get('text')}")
            elif ev_type == "rtf-tool-call":
                print(f"[Turn {turn}] TOOL: {payload}")

asyncio.run(main())
"""

full_cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([script])}"
]
res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
print("STDOUT:\n", res.stdout)
if res.stderr:
    print("STDERR:\n", res.stderr)
