import subprocess
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SSH_KEY = r"C:\Users\rahul\.ssh\google_compute_engine"
HOST = "rahul@34.131.238.156"

def run_ssh(cmd):
    print(f"\n--> SSH: {cmd[:100]}...")
    full_cmd = [
        "ssh", "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        HOST,
        cmd
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print("STDERR:", res.stderr)
    return res.returncode

def run_scp(local_path: str, remote_path: str):
    print(f"--> SCP {local_path} -> {remote_path}")
    full_cmd = [
        "scp", "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        "-r", local_path,
        f"{HOST}:{remote_path}"
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print("STDERR:", res.stderr)
    return res.returncode

def main():
    print("=== Step 1: Copying prompt_compiler.py and composer to VM ===")
    run_scp("patches/api/services/prompt_compiler.py", "/home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py")
    run_scp("patches/api/services/workflow/pipecat_engine_context_composer.py", "/home/rahul/Provaani_akruti/patches/api/services/workflow/pipecat_engine_context_composer.py")

    print("\n=== Step 2: Copying directly into running API container and restarting ===")
    copy_and_restart = (
        "sudo docker cp /home/rahul/Provaani_akruti/patches/api/services/prompt_compiler.py provaani_akruti-api-1:/app/api/services/prompt_compiler.py && "
        "sudo docker cp /home/rahul/Provaani_akruti/patches/api/services/workflow/pipecat_engine_context_composer.py provaani_akruti-api-1:/app/api/services/workflow/pipecat_engine_context_composer.py && "
        "sudo docker restart provaani_akruti-api-1"
    )
    run_ssh(copy_and_restart)

    print("\n=== Step 3: Updating database workflow definitions (1, 4, 5, 6) ===")
    with open("current_prompt.txt", "r", encoding="utf-8") as f:
        prompt_text = f.read().strip()

    for wf_id in [1, 4, 5, 6]:
        print(f"Updating workflow {wf_id}...")
        full_cmd = [
            "ssh", "-i", SSH_KEY, "-o", "StrictHostKeyChecking=no", HOST,
            f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_json FROM workflow_definitions WHERE id = {wf_id};" """
        ]
        res = subprocess.run(full_cmd, capture_output=True, text=True, encoding="utf-8")
        out = res.stdout.strip()
        if not out or "ERROR" in out:
            print(f"Workflow {wf_id} not found or error")
            continue
        try:
            data = json.loads(out)
        except Exception as e:
            print(f"Failed to parse JSON for {wf_id}:", e)
            continue

        nodes = data.get("nodes", [])
        for node in nodes:
            node_data = node.get("data", {})
            if "prompt" in node_data:
                node_data["prompt"] = prompt_text
            elif "system_prompt" in node_data:
                node_data["system_prompt"] = prompt_text

        local_tmp = f"wf{wf_id}_clean.json"
        with open(local_tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        run_scp(local_tmp, f"/tmp/{local_tmp}")
        cmd = f"""sudo docker cp /tmp/{local_tmp} provaani_akruti-postgres-1:/tmp/{local_tmp} && sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "UPDATE workflow_definitions SET workflow_json = pg_read_file('/tmp/{local_tmp}')::json WHERE id = {wf_id};" """
        run_ssh(cmd)

    print("\n=== Clean Prompt & Services Successfully Deployed! ===")

if __name__ == "__main__":
    main()
