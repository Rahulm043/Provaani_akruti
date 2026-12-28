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
    out, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "SELECT id, name, released_definition_id FROM workflows ORDER BY id;" """)
    print("ALL WORKFLOWS:\n", out)
    
    out2, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "SELECT id, workflow_id, workflow_configurations, is_current, status FROM workflow_definitions ORDER BY id;" """)
    print("ALL WORKFLOW DEFINITIONS:\n", out2)
