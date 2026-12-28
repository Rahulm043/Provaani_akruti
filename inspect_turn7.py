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
    out, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT logs FROM workflow_runs WHERE id = 272;" """)
    data = json.loads(out)
    events = data.get("realtime_feedback_events", [])
    relevant = [ev for ev in events if ev.get("turn") in [6, 7, 8]]
    with open("turn7_events.json", "w", encoding="utf-8") as f:
        json.dump(relevant, f, indent=2, ensure_ascii=False)
    print("Done. Saved to turn7_events.json")
