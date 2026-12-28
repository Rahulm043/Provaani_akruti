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
import asyncio
from api.services.quota_service import get_effective_ai_model_configuration_for_workflow
from api.services.pipecat.service_factory import create_tts_service
from api.services.pipecat.audio_config import AudioConfig
from api.db.session import async_session

async def test():
    async with async_session() as session:
        cfg = await get_effective_ai_model_configuration_for_workflow(organization_id=1, workflow_configurations={'workflow_id': 6})
        user_cfg = cfg.user_configuration
        audio_config = AudioConfig(transport_in_sample_rate=8000, transport_out_sample_rate=8000)
        svc = create_tts_service(user_cfg, audio_config)
        print('Successfully instantiated TTS service:', svc)

asyncio.run(test())
" """)
    with open("tts_builder_test.txt", "w", encoding="utf-8") as f:
        f.write("OUT:\n" + (out or "") + "\nERR:\n" + (err or ""))
    print("Saved tts_builder_test.txt")
