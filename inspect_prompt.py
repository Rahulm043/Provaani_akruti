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
    out, err = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_json FROM workflow_definitions WHERE id = 5;" """)
    data = json.loads(out)
    node = data["nodes"][0]
    prompt = node["data"]["prompt"]
    tools = node["data"]["tool_uuids"]
    print("TOOL UUIDS:", tools)
    print("PROMPT:")
    with open("current_prompt.txt", "w", encoding="utf-8") as f:
        f.write(prompt)
    print("Saved to current_prompt.txt")
