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
    out, err = run_ssh("""curl -s -X POST http://localhost:8001/analyze/271 -H "Content-Type: application/json" -d '{"metadata": {"caller_number": "+917044311109", "workflow_id": 5}}'""")
    print("ANALYZE RUN 271 RESPONSE:\n", out)
    if err:
        print("ERR:", err)
