import subprocess

def run_ssh(cmd):
    full_cmd = [
        "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        "rahul@34.131.238.156",
        cmd
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, encoding="utf-8")
    return res.stdout, res.stderr

if __name__ == "__main__":
    out, err = run_ssh("""sudo docker exec provaani_akruti-api-1 python3 -c "
import asyncio
from api.services.quota_service import get_effective_ai_model_configuration_for_workflow, check_quota_for_workflow_run
from api.db.session import async_session

async def test():
    async with async_session() as session:
        cfg = await get_effective_ai_model_configuration_for_workflow(session, 6, organization_id=1)
        print('Effective config for WF 6:', cfg)
        res = await check_quota_for_workflow_run(session, workflow_id=6, organization_id=1, workflow_run_id=9999)
        print('Quota check result for WF 6:', res)

asyncio.run(test())
" """)
    with open("quota_test_out.txt", "w", encoding="utf-8") as f:
        f.write("OUT:\n" + (out or "") + "\nERR:\n" + (err or ""))
    print("Saved quota_test_out.txt")
