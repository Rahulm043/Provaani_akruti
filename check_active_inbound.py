import subprocess

cmd = [
    "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
    "-o", "StrictHostKeyChecking=no",
    "rahul@34.131.238.156",
    "sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c 'SELECT address, inbound_workflow_id FROM telephony_phone_numbers;'"
]
res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
print(res.stdout)
