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
from pipecat.services.google.tts import GeminiTTSService, GeminiTTSSettings
import os

key = os.environ.get('Google_ai_studio') or os.environ.get('GEMINI_API_KEY', '')
settings = GeminiTTSSettings(
    model='gemini-2.5-flash-lite',
    voice='Aoede',
    language='en-IN'
)
try:
    svc = GeminiTTSService(api_key=key, settings=settings)
    print('GeminiTTSService created successfully:', svc)
except Exception as e:
    print('GeminiTTSService creation error:', e)
" """)
    print("TEST GEMINI TTS SERVICE:\n", out)
