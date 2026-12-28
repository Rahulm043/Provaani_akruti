import subprocess
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SSH_KEY = r"C:\Users\rahul\.ssh\google_compute_engine"
HOST = "rahul@34.131.238.156"

with open("current_prompt.txt", "r", encoding="utf-8") as f:
    PROMPT_TEXT = f.read().strip()

def run_ssh(cmd):
    full_cmd = [
        "ssh", "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        HOST,
        cmd
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    return res.stdout, res.stderr

def update_workflow(wf_id: int):
    print(f"Updating workflow {wf_id}...")
    out, err = run_ssh(f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_json FROM workflow_definitions WHERE id = {wf_id};" """)
    if not out.strip() or "ERROR" in out:
        print(f"Workflow {wf_id} not found or error:", out, err)
        return
    try:
        data = json.loads(out.strip())
    except Exception as e:
        print(f"Failed to parse workflow {wf_id} JSON:", e)
        return

    nodes = data.get("nodes", [])
    updated = False
    for node in nodes:
        node_data = node.get("data", {})
        if "prompt" in node_data:
            node_data["prompt"] = PROMPT_TEXT
            updated = True
        elif "system_prompt" in node_data:
            node_data["system_prompt"] = PROMPT_TEXT
            updated = True

    if updated:
        local_tmp = f"wf{wf_id}_multilingual.json"
        with open(local_tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        
        subprocess.run(["scp", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=no", local_tmp, f"{HOST}:/tmp/{local_tmp}"], check=True)
        cmd = f"""sudo docker cp /tmp/{local_tmp} provaani_akruti-postgres-1:/tmp/{local_tmp} && sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "UPDATE workflow_definitions SET workflow_json = pg_read_file('/tmp/{local_tmp}')::json WHERE id = {wf_id};" """
        res_out, res_err = run_ssh(cmd)
        print(f"Workflow {wf_id} DB update result:", res_out)

def main():
    for wf_id in [1, 4, 5, 6]:
        update_workflow(wf_id)
    print("All workflow prompts updated successfully!")

if __name__ == "__main__":
    main()
