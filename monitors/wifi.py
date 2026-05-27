import subprocess
import platform
import re
from config.settings import SAFE_WIFI_BSSID

def get_current_bssid():
    """Get the BSSID (MAC address) of the currently connected WiFi access point."""
    try:
        system = platform.system()

        if system == "Windows":
            # Using errors='ignore' in case of non-utf8 characters
            output = subprocess.check_output(
                "netsh wlan show interfaces", shell=True
            ).decode(errors='ignore')
            
            for line in output.split("\n"):
                # Check if "BSSID" is anywhere in the line
                if "BSSID" in line.upper():
                    parts = line.split(":")
                    # A MAC address will have 6 parts separated by colons
                    # So line.split(":") on the whole line will have at least 6 parts
                    # We can use regex to extract the MAC address specifically
                    match = re.search(r"([0-9a-fA-F]{2}[:-]){5}([0-9a-fA-F]{2})", line)
                    if match:
                        return match.group(0).replace('-', ':').upper()

        elif system == "Linux":
            # nmcli gives active connection BSSID
            output = subprocess.check_output(
                ["nmcli", "-t", "-f", "active,bssid", "dev", "wifi"],
                stderr=subprocess.DEVNULL
            ).decode(errors='ignore')
            for line in output.strip().split("\n"):
                if line.startswith("yes:"):
                    bssid = line.split(":", 1)[1].strip()
                    # nmcli escapes colons, clean up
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

    except Exception:
        pass

    return None


def is_safe_wifi():
    """Check if the current WiFi BSSID matches the trusted access point."""
    current = get_current_bssid()
    if current is None or SAFE_WIFI_BSSID is None:
        return False
    return current.upper() == SAFE_WIFI_BSSID.upper()
