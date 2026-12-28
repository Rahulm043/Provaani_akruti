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
    out, err = run_ssh("""sudo docker exec provaani_akruti-api-1 python3 -c "
import inspect
import api.services.quota_service as qs
for name, obj in inspect.getmembers(qs, inspect.isfunction):
    print(name, inspect.signature(obj))
" """)
    with open("quota_funcs.txt", "w", encoding="utf-8") as f:
        f.write("OUT:\n" + (out or "") + "\nERR:\n" + (err or ""))
    print("Saved quota_funcs.txt")
