import subprocess

script = """
import asyncio, json
from sqlalchemy import text
from api.db import db_client

async def replicate():
    async with db_client.async_session() as session:
        # 1. Fetch Workflow 1
        res_wf1 = await session.execute(text("SELECT name, workflow_definition, workflow_configurations, organization_id FROM workflows WHERE id = 1;"))
        wf1 = res_wf1.first()
        if not wf1:
            print("ERROR: Workflow 1 not found!")
            return

        name1, def1, cfg1, org1 = wf1[0], wf1[1], wf1[2], wf1[3]
        print(f"Fetched Workflow 1: name='{name1}', org={org1}")
        
        # 2. Fetch Workflow Definition 1
        res_def1 = await session.execute(text("SELECT workflow_json, workflow_configurations FROM workflow_definitions WHERE workflow_id = 1 ORDER BY id DESC LIMIT 1;"))
        wd1 = res_def1.first()
        wd1_json = wd1[0] if wd1 else def1
        wd1_cfg = wd1[1] if wd1 else cfg1

        new_name = "Akruti - Workflow 4 (Experiment Replica of WF1)"

        # 3. Update/Insert Workflow 4 in workflows table
        res_wf4 = await session.execute(text("SELECT id FROM workflows WHERE id = 4;"))
        if res_wf4.first():
            await session.execute(
                text(\"\"\"
                    UPDATE workflows
                    SET name = :name,
                        workflow_definition = :def,
                        workflow_configurations = :cfg,
                        organization_id = :org,
                        status = 'active'
                    WHERE id = 4;
                \"\"\"),
                {
                    "name": new_name,
                    "def": json.dumps(def1) if isinstance(def1, dict) else def1,
                    "cfg": json.dumps(cfg1) if isinstance(cfg1, dict) else cfg1,
                    "org": org1,
                }
            )
            print("Updated Workflow 4 in workflows table.")
        else:
            await session.execute(
                text(\"\"\"
                    INSERT INTO workflows (id, name, workflow_definition, workflow_configurations, organization_id, status)
                    VALUES (4, :name, :def, :cfg, :org, 'active');
                \"\"\"),
                {
                    "name": new_name,
                    "def": json.dumps(def1) if isinstance(def1, dict) else def1,
                    "cfg": json.dumps(cfg1) if isinstance(cfg1, dict) else cfg1,
                    "org": org1,
                }
            )
            print("Inserted Workflow 4 into workflows table.")

        # 4. Check/Update workflow_definitions for workflow_id = 4
        res_def4 = await session.execute(text("SELECT id FROM workflow_definitions WHERE workflow_id = 4;"))
        def4_rows = res_def4.fetchall()

        if def4_rows:
            await session.execute(
                text(\"\"\"
                    UPDATE workflow_definitions
                    SET workflow_json = :json,
                        workflow_configurations = :cfg,
                        status = 'published',
                        is_current = true
                    WHERE workflow_id = 4;
                \"\"\"),
                {
                    "json": json.dumps(wd1_json) if isinstance(wd1_json, dict) else wd1_json,
                    "cfg": json.dumps(wd1_cfg) if isinstance(wd1_cfg, dict) else wd1_cfg,
                }
            )
            print(f"Updated workflow_definitions for workflow_id 4.")
        else:
            await session.execute(
                text(\"\"\"
                    INSERT INTO workflow_definitions (workflow_id, workflow_json, workflow_configurations, status, is_current)
                    VALUES (4, :json, :cfg, 'published', true);
                \"\"\"),
                {
                    "json": json.dumps(wd1_json) if isinstance(wd1_json, dict) else wd1_json,
                    "cfg": json.dumps(wd1_cfg) if isinstance(wd1_cfg, dict) else wd1_cfg,
                }
            )
            print("Inserted definition for workflow_id 4.")

        # 5. Link released_definition_id on workflow 4
        res_latest_def4 = await session.execute(text("SELECT id FROM workflow_definitions WHERE workflow_id = 4 ORDER BY id DESC LIMIT 1;"))
        latest_def4_id = res_latest_def4.scalar()
        if latest_def4_id:
            await session.execute(
                text("UPDATE workflows SET released_definition_id = :def_id WHERE id = 4;"),
                {"def_id": latest_def4_id}
            )
            print(f"Set released_definition_id = {latest_def4_id} on Workflow 4.")

        await session.commit()
        print("\\n=== VERIFICATION ===")
        res_check = await session.execute(text("SELECT id, name, status, released_definition_id FROM workflows WHERE id IN (1, 4) ORDER BY id;"))
        for r in res_check.fetchall():
            print(f"Workflow {r[0]}: Name='{r[1]}', Status='{r[2]}', ReleasedDefId={r[3]}")

asyncio.run(replicate())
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
