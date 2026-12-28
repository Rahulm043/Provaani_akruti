import subprocess

def deploy_patch():
    # Copy run_pipeline.py to VM
    subprocess.run([
        "scp", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        r"c:\Users\rahul\Desktop\Provaani_akruti\patches\api\services\pipecat\run_pipeline.py",
        "rahul@34.131.238.156:/tmp/run_pipeline.py"
    ], check=True)
    
    # Copy inside container
    cmd = [
        "ssh", "-i", r"C:\Users\rahul\.ssh\google_compute_engine",
        "rahul@34.131.238.156",
        "sudo docker cp /tmp/run_pipeline.py provaani_akruti-api-1:/app/api/services/pipecat/run_pipeline.py"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("PATCH DEPLOY RESULT:", res.stdout, res.stderr)

if __name__ == "__main__":
    deploy_patch()
