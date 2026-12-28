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
        res = await session.execute(text('SELECT id, workflow_id, is_completed, created_at, state, logs FROM workflow_runs WHERE id = 266;'))
        r = res.first()
        if r:
            print(f'RUN {r[0]} | WF {r[1]} | is_completed={r[2]} | created={r[3]} | state={r[4]}')
            print('logs:', r[5])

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
