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
    sql = """UPDATE tools SET description = 'End and hang up the phone call immediately. Call this whenever the user says goodbye, thank you, thanks, is done, or says thank you, bye, Bengali thank you, or Bengali bye.' WHERE name = 'end_call';"""
    out, err = run_ssh(f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "{sql}" """)
    print("TOOL DESC UPDATE:", out)
    if err:
        print("ERR:", err)
