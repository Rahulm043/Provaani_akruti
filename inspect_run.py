import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

run_id = sys.argv[1] if len(sys.argv) > 1 else "264"

script_template = """
import asyncio, json
from datetime import datetime
from sqlalchemy import text
from api.db import db_client

def parse_iso(ts_str):
    if not ts_str: return None
    try: return datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
    except: return None

async def main():
    async with db_client.async_session() as session:
        res = await session.execute(text('SELECT id, workflow_id, created_at, logs FROM workflow_runs WHERE id = __RUN_ID__;'))
        r = res.first()
        if not r:
            print('Run __RUN_ID__ not found!')
            return
        print('=============================================')
        print('RUN', r[0], 'Workflow:', r[1], 'Created:', r[2])
        print('=============================================')
        l_obj = json.loads(r[3]) if isinstance(r[3], str) else r[3]
        events = l_obj.get('realtime_feedback_events', [])
        
        last_user_ts = None
        turn_num = 1
        for ev in events:
            t = ev.get('type')
            p = ev.get('payload', {})
            if t == 'rtf-ttfb-metric':
                proc = p.get('processor')
                ttfb = p.get('ttfb_seconds', 0)
                mdl = p.get('model')
                print('  [TTFB]', proc, ':', round(ttfb, 3), 's, model:', mdl)
            elif t == 'rtf-latency-measured':
                lat = p.get('latency_seconds', 0)
                print('  [MEASURED LATENCY]', round(lat, 3), 's')
            elif t == 'rtf-pipeline-error':
                print('  [PIPELINE ERROR]', p)
            elif t == 'rtf-user-transcription' and p.get('final'):
                u_text = p.get('text', '').strip()
                last_user_ts = parse_iso(p.get('end_time')) or parse_iso(p.get('timestamp')) or parse_iso(ev.get('timestamp'))
                ts_str = last_user_ts.strftime('%H:%M:%S.%f')[:-3] if last_user_ts else 'N/A'
                print('\\n[Turn ' + str(turn_num) + '] USER: "' + u_text + '" (TS: ' + ts_str + ')')
            elif t == 'rtf-bot-text' and last_user_ts is not None:
                bot_text = p.get('text', '').strip()
                bot_ts = parse_iso(p.get('timestamp')) or parse_iso(ev.get('timestamp'))
                if bot_ts and last_user_ts:
                    diff_sec = (bot_ts - last_user_ts).total_seconds()
                    ts_b_str = bot_ts.strftime('%H:%M:%S.%f')[:-3]
                    print('  BOT: "' + bot_text + '" (TS: ' + ts_b_str + ')')
                    print('  --> Turn Latency: ' + str(round(diff_sec, 2)) + 's (' + str(round(diff_sec*1000)) + ' ms)')
                turn_num += 1
                last_user_ts = None

asyncio.run(main())
"""

script = script_template.replace("__RUN_ID__", str(run_id))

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
