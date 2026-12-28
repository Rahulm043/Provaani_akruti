import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text("SELECT id, name, workflow_definition FROM workflows WHERE id IN (2, 3) ORDER BY id;"))
        rows = res.fetchall()
        for row in rows:
            wf_id, name, wf_def = row[0], row[1], row[2]
            data = json.loads(wf_def) if isinstance(wf_def, str) else wf_def
            print(f"=== WORKFLOW {wf_id}: {name} ===")
            for node in data.get("nodes", []):
                prompt = node.get("data", {}).get("prompt", "")
                print(f"  Node {node.get('id')} ({node.get('type')}): length={len(prompt)}")
                print("  Prompt:")
                print("--------------------------------------------------")
                print(prompt)
                print("--------------------------------------------------")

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
