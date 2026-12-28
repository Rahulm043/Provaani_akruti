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
from api.services.pipecat.service_factory import create_tts_service
from types import SimpleNamespace
from api.services.pipecat.audio_config import AudioConfig

user_config = SimpleNamespace(
    tts=SimpleNamespace(
        provider='gemini',
        model='gemini-2.5-flash-lite',
        voice='Aoede',
        language='en-IN',
        api_key=['REDACTED_GOOGLE_API_KEY']
    )
)
audio_config = AudioConfig(transport_in_sample_rate=8000, transport_out_sample_rate=8000)

svc = create_tts_service(user_config, audio_config)
print('SUCCESSFULLY CREATED TTS SERVICE VIA SERVICE_FACTORY:', svc)
" """)
    print("RESULT:\n", out)
