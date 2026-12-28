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
    out, _ = run_ssh("""sudo docker exec provaani_akruti-api-1 python3 -c "
with open('/app/api/services/quota_service.py') as f:
    lines = f.readlines()
for i in [180, 360, 400, 440, 500, 540, 570, 605, 830]:
    print('--- LINE', i, '---')
    print(''.join(lines[max(0, i-10):min(len(lines), i+15)]))
" """)
    with open("quota_lines.txt", "w", encoding="utf-8") as f:
        f.write(out)
    print("Saved quota_lines.txt")
