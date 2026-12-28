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
    # Fetch real transcript from postgres for 271
    out, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT logs FROM workflow_runs WHERE id = 271;" """)
    logs_data = json.loads(out)
    
    # Format dialogue
    dialogue = []
    for entry in logs_data.get("realtime_feedback_events", []):
        t = entry.get("type")
        payload = entry.get("payload", {})
        if t == "rtf-bot-text":
            txt = payload.get("text", "").strip()
            if txt:
                dialogue.append(f"Agent: {txt}")
        elif t == "rtf-user-transcription" and payload.get("final"):
            txt = payload.get("text", "").strip()
            if txt:
                dialogue.append(f"Caller: {txt}")
    
    transcript_text = "\n".join(dialogue)
    print("Transcript lines:", len(dialogue))
    
    payload = {
        "transcript": transcript_text,
        "metadata": {
            "workflow_id": 5,
            "caller_number": "+917044311109"
        }
    }
    
    with open("reanalyze_payload.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
        
    subprocess.run(["scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine", "reanalyze_payload.json", "rahul@34.131.238.156:/tmp/reanalyze_payload.json"], check=True)
    res_out, res_err = run_ssh("""curl -s -X POST http://localhost:8001/analyze/271 -H "Content-Type: application/json" -d @/tmp/reanalyze_payload.json""")
    print("ANALYZE RESPONSE:", res_out)
