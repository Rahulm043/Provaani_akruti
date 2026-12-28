import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

TARGET_LLM = {
    "provider": "openrouter",
    "model": "google/gemini-2.5-flash-lite",
    "base_url": "https://openrouter.ai/api/v1",
    "api_key": [os.environ.get("OPENROUTER_API_KEY", "")],
    "temperature": 0.1
}

async def main():
    async with db_client.async_session() as session:
        # Check workflow 4
        res = await session.execute(text("SELECT id, name, workflow_configurations FROM workflows WHERE id = 4;"))
        wf_row = res.first()
        if not wf_row:
            print("Workflow 4 not found!")
            return
        
        cfg = wf_row[2]
        if isinstance(cfg, str):
            cfg = json.loads(cfg)
        
        if 'model_configuration_v2_override' not in cfg:
            cfg['model_configuration_v2_override'] = {}
        if 'byok' not in cfg['model_configuration_v2_override']:
            cfg['model_configuration_v2_override']['byok'] = {}
        if 'pipeline' not in cfg['model_configuration_v2_override']['byok']:
            cfg['model_configuration_v2_override']['byok']['pipeline'] = {}
            
        cfg['model_configuration_v2_override']['byok']['pipeline']['llm'] = TARGET_LLM
        
        await session.execute(
            text("UPDATE workflows SET workflow_configurations = :cfg WHERE id = 4;"),
            {"cfg": json.dumps(cfg)}
        )
        print(f"[OK] Updated workflows ID 4 with LLM: {TARGET_LLM['model']} ({TARGET_LLM['provider']})")
        
        # Also update workflow_definitions for workflow_id = 4
        res_def = await session.execute(text("SELECT id, workflow_configurations FROM workflow_definitions WHERE workflow_id = 4;"))
        def_rows = res_def.fetchall()
        for r in def_rows:
            d_id = r[0]
            d_cfg = r[1]
            if isinstance(d_cfg, str):
                d_cfg = json.loads(d_cfg)
            if 'model_configuration_v2_override' not in d_cfg:
                d_cfg['model_configuration_v2_override'] = {}
            if 'byok' not in d_cfg['model_configuration_v2_override']:
                d_cfg['model_configuration_v2_override']['byok'] = {}
            if 'pipeline' not in d_cfg['model_configuration_v2_override']['byok']:
                d_cfg['model_configuration_v2_override']['byok']['pipeline'] = {}
            d_cfg['model_configuration_v2_override']['byok']['pipeline']['llm'] = TARGET_LLM
            
            await session.execute(
                text("UPDATE workflow_definitions SET workflow_configurations = :cfg WHERE id = :id;"),
                {"cfg": json.dumps(d_cfg), "id": d_id}
            )
            print(f"[OK] Updated workflow_definitions ID {d_id} (workflow_id=4)")
            
        await session.commit()
        print("[SUCCESS] Workflow 4 is now configured with Gemini 2.5 Flash Lite!")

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
