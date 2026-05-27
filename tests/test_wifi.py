import subprocess
import platform
import os
import sys
import re

# Add the current directory to sys.path so we can import config.settings
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import SAFE_WIFI_BSSID

def get_current_bssid():
    """Get the BSSID (MAC address) of the currently connected WiFi access point."""
    try:
        system = platform.system()

        if system == "Windows":
            print("Executing Windows netsh command...")
            output = subprocess.check_output(
                "netsh wlan show interfaces", shell=True
            ).decode(errors='ignore')
            
            for line in output.split("\n"):
                if "BSSID" in line.upper():
                    print(f"Found line with BSSID: '{line.strip()}'")
                    match = re.search(r"([0-9a-fA-F]{2}[:-]){5}([0-9a-fA-F]{2})", line)
                    if match:
                        bssid = match.group(0).replace('-', ':').upper()
                        print(f"Extracted BSSID: '{bssid}'")
                        return bssid

        elif system == "Linux":
            output = subprocess.check_output(
                ["nmcli", "-t", "-f", "active,bssid", "dev", "wifi"],
                stderr=subprocess.DEVNULL
            ).decode(errors='ignore')
            for line in output.strip().split("\n"):
                if line.startswith("yes:"):
                    bssid = line.split(":", 1)[1].strip()
                    bssid = bssid.replace("\\:", ":").upper()
                    return bssid

        elif system == "Darwin":
            output = subprocess.check_output(
                ["/System/Library/PrivateFrameworks/Apple80211.framework/"
                 "Versions/Current/Resources/airport", "-I"],
                stderr=subprocess.DEVNULL
            ).decode(errors='ignore')
            for line in output.split("\n"):
                line = line.strip()
                if "BSSID" in line.upper():
                    match = re.search(r"([0-9a-fA-F]{2}[:-]){5}([0-9a-fA-F]{2})", line)
                    if match:
                        return match.group(0).replace('-', ':').upper()

    except Exception as e:
        print(f"Exception: {e}")
        pass

    return None

if __name__ == "__main__":
    print(f"Configured SAFE_WIFI_BSSID in .env: '{SAFE_WIFI_BSSID}'")
    current = get_current_bssid()
    print(f"Current BSSID from system: '{current}'")
    
    if current is None or SAFE_WIFI_BSSID is None:
        print("Result: FAIL (One or both are None)")
    else:
        match = current.upper() == SAFE_WIFI_BSSID.upper()
        print(f"Result: {'SAFE (Matches)' if match else 'UNSAFE (Does not match)'}")