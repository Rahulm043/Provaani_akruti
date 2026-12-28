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

def analyze_run(run_id):
    out, _ = run_ssh(f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT logs, usage_info, cost_info FROM workflow_runs WHERE id = {run_id};" """)
    parts = out.split("\n")
    # psql -t -A separates columns with |
    # But since logs is json, let's query json fields directly
    out_json, _ = run_ssh(f"""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT json_build_object('logs', logs, 'usage_info', usage_info, 'cost_info', cost_info) FROM workflow_runs WHERE id = {run_id};" """)
    data = json.loads(out_json)
    
    events = data.get("logs", {}).get("realtime_feedback_events", [])
    print(f"\n==========================================")
    print(f"       ANALYSIS OF WORKFLOW RUN {run_id}")
    print(f"==========================================")
    print(f"Duration: {data.get('cost_info', {}).get('call_duration_seconds')}s")
    
    turns = {}
    for ev in events:
        t_idx = ev.get("turn", 0)
        if t_idx not in turns:
            turns[t_idx] = {"user": None, "bot": None, "ttfb": None, "latency": None, "tool_calls": []}
        
        etype = ev.get("type")
        payload = ev.get("payload", {})
        if etype == "rtf-user-transcription" and payload.get("final"):
            turns[t_idx]["user"] = payload.get("text", "")
        elif etype == "rtf-bot-text":
            turns[t_idx]["bot"] = payload.get("text", "")
        elif etype == "rtf-ttfb-metric":
            turns[t_idx]["ttfb"] = payload.get("ttfb_seconds")
        elif etype == "rtf-latency-measured":
            turns[t_idx]["latency"] = payload.get("latency_seconds")
        elif "tool" in etype.lower():
            turns[t_idx]["tool_calls"].append(ev)

    for idx in sorted(turns.keys()):
        t = turns[idx]
        print(f"\n--- Turn {idx} ---")
        if t["user"]:
            print(f"Caller: {t['user']}")
        if t["ttfb"] is not None:
            print(f"TTFB: {t['ttfb']:.3f}s | Latency: {t['latency']:.3f}s" if t['latency'] else f"TTFB: {t['ttfb']:.3f}s")
        if t["bot"]:
            print(f"Agent: {t['bot']}")
        if t["tool_calls"]:
            print(f"Tools: {t['tool_calls']}")

if __name__ == "__main__":
    import sys
    with open("comparison_output.txt", "w", encoding="utf-8") as f:
        sys.stdout = f
        analyze_run(272)
        analyze_run(270)
    print("Done. Saved to comparison_output.txt")
