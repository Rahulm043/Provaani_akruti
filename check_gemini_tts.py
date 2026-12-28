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
import inspect
from pipecat.services.gemini_multimodal_live.gemini import GeminiTTSService
print('GeminiTTSService:', GeminiTTSService)
" """)
    print("GEMINI TTS SERVICE:\n", out)
