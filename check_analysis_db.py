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
    out, err = run_ssh("""sudo docker exec dograhtest-analysis python3 -c "import sqlite3, json; conn=sqlite3.connect('/data/analysis.db'); conn.row_factory=sqlite3.Row; cur=conn.cursor(); cur.execute('SELECT * FROM call_analysis'); print(json.dumps([dict(r) for r in cur.fetchall()], indent=2))" """)
    with open("analysis_records.json", "w", encoding="utf-8") as f:
        f.write(out)
    print("Saved records to analysis_records.json")
    if err:
        print("ERR:", err)
