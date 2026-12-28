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
    out5, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_configurations FROM workflow_definitions WHERE id = 5;" """)
    out6, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_configurations FROM workflow_definitions WHERE id = 6;" """)
    
    print("CONFIG 5:\n", json.dumps(json.loads(out5), indent=2))
    print("\nCONFIG 6:\n", json.dumps(json.loads(out6), indent=2))
