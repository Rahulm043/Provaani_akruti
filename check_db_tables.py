import subprocess

script = """
import asyncio
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';"))
        print("Tables:", [r[0] for r in res.fetchall()])
        
        # Check workflow_runs count
        res_count = await session.execute(text("SELECT count(*) FROM workflow_runs;"))
        print("workflow_runs count:", res_count.scalar())

        # Check latest runs
        res_latest = await session.execute(text("SELECT id, workflow_id, created_at, duration_seconds FROM workflow_runs ORDER BY id DESC LIMIT 10;"))
        for row in res_latest.fetchall():
            print(f"Run ID: {row[0]}, WF: {row[1]}, Created: {row[2]}, Duration: {row[3]}")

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
