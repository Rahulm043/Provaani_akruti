import sys, subprocess, json
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import asyncio, json
from datetime import datetime
from sqlalchemy import text
from api.db import db_client

def parse_iso(ts_str):
    if not ts_str:
        return None
    try:
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    except:
        return None

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text("SELECT id, workflow_id, created_at, state, logs FROM workflow_runs WHERE is_completed = true ORDER BY id DESC LIMIT 5;"))
        rows = res.fetchall()
        for r in rows:
            run_id, wf_id, c_at, state, logs = r[0], r[1], r[2], r[3], r[4]
            print(f"\\n=======================================================")
            print(f"RUN {run_id} | Workflow: {wf_id} | Time: {c_at}")
            print(f"=======================================================")
            if not logs:
                print("No logs recorded.")
                continue
            l_obj = json.loads(logs) if isinstance(logs, str) else logs
            events = l_obj.get("realtime_feedback_events", [])
            
            last_user_ts = None
            turn_num = 1
            for ev in events:
                t = ev.get("type")
                p = ev.get("payload", {})
                
                if t == "rtf-user-transcription" and p.get("final"):
                    # User transcription finished
                    u_text = p.get("text", "").strip()
                    # Check if payload has timestamp or end_time, else ev timestamp
                    last_user_ts = parse_iso(p.get("end_time")) or parse_iso(p.get("timestamp")) or parse_iso(ev.get("timestamp"))
                    print(f"\\n[Turn {turn_num}] USER: \\"{u_text}\\" (TS: {last_user_ts.strftime('%H:%M:%S.%f')[:-3] if last_user_ts else 'N/A'})")
                    
                elif t == "rtf-bot-text" and last_user_ts is not None:
                    bot_text = p.get("text", "").strip()
                    bot_ts = parse_iso(p.get("timestamp")) or parse_iso(ev.get("timestamp"))
                    if bot_ts and last_user_ts:
                        diff_sec = (bot_ts - last_user_ts).total_seconds()
                        print(f"  BOT: \\"{bot_text}\\" (TS: {bot_ts.strftime('%H:%M:%S.%f')[:-3]})")
                        print(f"  --> Turn Turnaround Latency: {diff_sec:.2f} seconds ({diff_sec*1000:.0f} ms)")
                    turn_num += 1
                    last_user_ts = None

asyncio.run(main())
"""

full_cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([script])}"
]
res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
print(res.stdout)
if res.stderr:
    print("STDERR:", res.stderr)
