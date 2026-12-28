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
    out4, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_json FROM workflow_definitions WHERE workflow_id = 4 AND is_current = true;" """)
    data4 = json.loads(out4)
    prompt4 = data4["nodes"][0]["data"]["prompt"]
    
    out5, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_json FROM workflow_definitions WHERE workflow_id = 5 AND is_current = true;" """)
    data5 = json.loads(out5)
    prompt5 = data5["nodes"][0]["data"]["prompt"]
    
    with open("wf4_prompt.txt", "w", encoding="utf-8") as f:
        f.write(prompt4)
        
    with open("wf5_prompt.txt", "w", encoding="utf-8") as f:
        f.write(prompt5)
        
    print("Saved wf4_prompt.txt and wf5_prompt.txt")
