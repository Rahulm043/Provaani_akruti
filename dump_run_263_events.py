import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text('SELECT logs FROM workflow_runs WHERE id = 263;'))
        r = res.first()
        l_obj = json.loads(r[0]) if isinstance(r[0], str) else r[0]
        events = l_obj.get('realtime_feedback_events', [])
        for i, ev in enumerate(events):
            t = ev.get('type')
            ts = ev.get('timestamp')
            p = ev.get('payload')
            print(f'[{i:02d}] {ts} | {t} | {json.dumps(p, ensure_ascii=False)}')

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
