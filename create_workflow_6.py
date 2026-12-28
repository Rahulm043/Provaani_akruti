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

def create_workflow_6():
    # 1. Fetch workflow_json and workflow_configurations from definition 5
    out5_json, _ = run_ssh("""sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -t -A -c "SELECT json_build_object('workflow_json', workflow_json, 'workflow_configurations', workflow_configurations) FROM workflow_definitions WHERE id = 5;" """)
    def5_data = json.loads(out5_json)
    
    wf_json = def5_data["workflow_json"]
    wf_configs = def5_data["workflow_configurations"]
    
    # 2. Update TTS to Gemini 2.5 Flash Lite with Indian / Aoede voice
    wf_configs["model_configuration_v2_override"]["byok"]["pipeline"]["tts"] = {
        "provider": "gemini",
        "model": "gemini-2.5-flash-lite",
        "voice": "Aoede",
        "language": "en-IN",
        "api_key": [os.environ.get("GEMINI_API_KEY", "")]
    }
    
    with open("wf6_json.json", "w", encoding="utf-8") as f:
        json.dump(wf_json, f, ensure_ascii=False)
        
    with open("wf6_configs.json", "w", encoding="utf-8") as f:
        json.dump(wf_configs, f, ensure_ascii=False)
        
    subprocess.run(["scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine", "wf6_json.json", "rahul@34.131.238.156:/tmp/wf6_json.json"], check=True)
    subprocess.run(["scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine", "wf6_configs.json", "rahul@34.131.238.156:/tmp/wf6_configs.json"], check=True)
    
    sql_script = """
    sudo docker cp /tmp/wf6_json.json provaani_akruti-postgres-1:/tmp/wf6_json.json
    sudo docker cp /tmp/wf6_configs.json provaani_akruti-postgres-1:/tmp/wf6_configs.json
    sudo docker exec provaani_akruti-postgres-1 psql -U postgres -d postgres -c "
        INSERT INTO workflows (
            id, name, workflow_definition, user_id, organization_id, status,
            workflow_configurations, template_context_variables, call_disposition_codes,
            workflow_uuid, created_at
        )
        VALUES (
            6,
            'Aakruti Receptionist - Pipeline (Gemini TTS)',
            pg_read_file('/tmp/wf6_json.json')::json,
            1,
            1,
            'active'::workflow_status,
            pg_read_file('/tmp/wf6_configs.json')::json,
            '{}'::json,
            '{}'::json,
            gen_random_uuid()::text,
            NOW()
        )
        ON CONFLICT (id) DO UPDATE SET
            name = EXCLUDED.name,
            workflow_definition = EXCLUDED.workflow_definition,
            workflow_configurations = EXCLUDED.workflow_configurations;

        INSERT INTO workflow_definitions (
            id, workflow_id, workflow_json, workflow_configurations,
            is_current, status, version_number, created_at, published_at
        ) VALUES (
            6, 6, pg_read_file('/tmp/wf6_json.json')::json, pg_read_file('/tmp/wf6_configs.json')::json,
            true, 'published', 1, NOW(), NOW()
        )
        ON CONFLICT (id) DO UPDATE SET
            workflow_json = EXCLUDED.workflow_json,
            workflow_configurations = EXCLUDED.workflow_configurations,
            is_current = true,
            status = 'published',
            published_at = NOW();

        UPDATE workflows SET released_definition_id = 6 WHERE id = 6;
        SELECT id, name, released_definition_id FROM workflows WHERE id = 6;
        SELECT id, workflow_id, is_current, status FROM workflow_definitions WHERE workflow_id = 6;
    "
    """
    out, err = run_ssh(sql_script)
    print("SQL SCRIPT RESULT:\n", out)
    if err:
        print("SQL SCRIPT ERR:\n", err)

if __name__ == "__main__":
    create_workflow_6()
