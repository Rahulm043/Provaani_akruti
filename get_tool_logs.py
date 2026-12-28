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
    out, err = run_ssh("""sudo docker logs provaani_akruti-api-1 2>&1 | grep -E "(end_call|FunctionCall|tool_call|function_call)" | tail -n 30""")
    print("TOOL CALL LOGS:\n", out)
