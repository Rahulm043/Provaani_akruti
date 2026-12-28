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
from api.services.quota_service import authorize_workflow_run_start

async def test():
    res5 = await authorize_workflow_run_start(workflow_id=5, organization_id=1, workflow_run_id=272)
    print('WF 5 (Run 272) AUTH RESULT:', res5)
    res6 = await authorize_workflow_run_start(workflow_id=6, organization_id=1, workflow_run_id=273)
    print('WF 6 (Run 273) AUTH RESULT:', res6)

asyncio.run(test())
" """)
    with open("quota_auth_test2.txt", "w", encoding="utf-8") as f:
        f.write("OUT:\n" + (out or "") + "\nERR:\n" + (err or ""))
    print("Saved quota_auth_test2.txt")
