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

def fix_wf6_config():
    out6_json, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT workflow_configurations FROM workflow_definitions WHERE id = 6;" """)
    wf_configs = json.loads(out6_json)
    
    # Set provider to "google" with model "gemini-3.8-flash-lite"
    wf_configs["model_configuration_v2_override"]["byok"]["pipeline"]["tts"] = {
        "provider": "google",
        "model": "gemini-3.8-flash-lite",
        "voice": "Aoede",
        "language": "en-IN",
        "api_key": ["REDACTED_GOOGLE_API_KEY"]
    }
    
    with open("wf6_configs_fixed.json", "w", encoding="utf-8") as f:
        json.dump(wf_configs, f, ensure_ascii=False)
        
    subprocess.run(["scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine", "wf6_configs_fixed.json", "rahul@34.131.238.156:/tmp/wf6_configs_fixed.json"], check=True)
    
    sql = """
        sudo docker cp /tmp/wf6_configs_fixed.json provaani_akruti-postgres-1:/tmp/wf6_configs_fixed.json
        sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "
            UPDATE workflows SET workflow_configurations = pg_read_file('/tmp/wf6_configs_fixed.json')::json WHERE id = 6;
            UPDATE workflow_definitions SET workflow_configurations = pg_read_file('/tmp/wf6_configs_fixed.json')::json WHERE id = 6;
        "
    """
    out, err = run_ssh(sql)
    print("FIX RESULT:\n", out)
    if err:
        print("ERR:\n", err)

if __name__ == "__main__":
    fix_wf6_config()
