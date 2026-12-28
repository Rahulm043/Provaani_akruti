import subprocess

script = """
import asyncio
from sqlalchemy import text
from api.db import db_client

async def main():
    async with db_client.async_session() as session:
        print("=== WORKFLOWS ===")
        res = await session.execute(text("SELECT id, name, status, organization_id FROM workflows ORDER BY id;"))
        for row in res.fetchall():
            print(f"ID: {row[0]} | Name: {row[1]} | Status: {row[2]} | Org: {row[3]}")
        
        print("\\n=== ACTIVE INBOUND PHONE NUMBERS ===")
        res2 = await session.execute(text("SELECT phone_number, inbound_workflow_id, organization_id FROM telephony_phone_numbers;"))
        for row in res2.fetchall():
            print(f"Phone: +{row[0]} | Inbound Workflow ID: {row[1]} | Org: {row[2]}")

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
