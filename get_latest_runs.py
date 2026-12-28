import subprocess
import json

def run_ssh(cmd):
    full_cmd = [
        "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        "rahul@34.131.238.156",
        cmd
    ]
    res = subprocess.run(full_cmd, capture_output=True, text=True, encoding="utf-8")
    return res.stdout, res.stderr

if __name__ == "__main__":
    out, err = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "SELECT id, workflow_id, definition_id, state, created_at FROM workflow_runs ORDER BY id DESC LIMIT 5;" """)
    print("LATEST WORKFLOW RUNS:\n", out)
