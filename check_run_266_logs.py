import subprocess

full_cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    "sudo docker logs provaani_akruti-api-1 2>&1 | grep -C 20 'run_id=266'"
]
res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
print(res.stdout)
if not res.stdout.strip():
    # Try searching for just 266
    full_cmd[-1] = "sudo docker logs provaani_akruti-api-1 2>&1 | grep -C 20 '266'"
    res2 = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", encoding="utf-8")
    print(res2.stdout)
