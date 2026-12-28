import sys, subprocess, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

script = """
with open('/app/api/services/pipecat/run_pipeline.py', 'r') as f:
    lines = f.readlines()

print('=== LINES 970 - 1045 ===')
for i in range(970, min(1050, len(lines))):
    print(f'{i+1}: {lines[i]}', end='')

print('\\n=== LINES 260 - 290 ===')
for i in range(260, min(295, len(lines))):
    print(f'{i+1}: {lines[i]}', end='')
"""

full_cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    f"sudo docker exec provaani_akruti-api-1 python3 -c {subprocess.list2cmdline([script])}"
]
res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
print(res.stdout)
