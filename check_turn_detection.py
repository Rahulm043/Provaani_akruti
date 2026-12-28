import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
import os, inspect

def search_files():
    for root, dirs, files in os.walk('/app/api/services/pipecat'):
        for f in files:
            if f.endswith('.py'):
                path = os.path.join(root, f)
                with open(path, 'r', errors='ignore') as fp:
                    content = fp.read()
                    if any(k in content for k in ['VAD', 'turn', 'stt_uses_external_turns', 'SileroVAD', 'WebRTCVAD']):
                        print(f'=== {path} ===')
                        for i, line in enumerate(content.splitlines()):
                            if any(k in line for k in ['VAD', 'turn', 'vad', 'silero', 'webrtc', 'strategy']):
                                print(f'{i+1}: {line}')

search_files()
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
