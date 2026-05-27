import subprocess

try:
    print("Executing raw Windows netsh command...")
    output = subprocess.check_output(
        "netsh wlan show interfaces", shell=True
    ).decode(errors='replace')
    
    print("\n--- RAW OUTPUT START ---")
    print(output)
    print("--- RAW OUTPUT END ---\n")
except Exception as e:
    print(f"Error: {e}")