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
    sql = """
        UPDATE telephony_phone_numbers SET inbound_workflow_id = 6;
        SELECT id, address, inbound_workflow_id, is_active FROM telephony_phone_numbers;
    """
    out, err = run_ssh(f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "{sql}" """)
    print("CURRENT ROUTING:\n", out)
    if err:
        print("ERR:\n", err)
