import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import os

for root, dirs, files in os.walk('/app/api/services'):
    for f in files:
        if f.endswith('.py'):
            path = os.path.join(root, f)
            with open(path, 'r', errors='ignore') as fp:
                lines = fp.readlines()
                for i, line in enumerate(lines):
                    if any(k in line for k in ['SileroVAD', 'WebRTCVAD', 'VADAnalyzer', 'vad_analyzer', 'VADParams', 'turn_strategy', 'TurnStrategy', 'UserTurnStrategies', 'stt_uses_external_turns']):
                        print(f'{path}:{i+1}: {line.strip()}')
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
