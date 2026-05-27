import subprocess
import platform

def get_current_bssid():
    try:
        system = platform.system()
        if system == "Windows":
            print("Running on Windows...")
            # Run command to check interface details
            output = subprocess.check_output("netsh wlan show interfaces", shell=True).decode(errors='replace')
            
            for line in output.split("\n"):
                line = line.strip()
                if line.startswith("BSSID"):
                    # Extract everything after the first colon and clean it
                    return line.split(":", 1)[1].strip().upper()
                    
            print("Output of netsh command (Check for 'BSSID'):")
            print(output)
            return "BSSID not found in output."
            
        elif system == "Linux":
            print("Running on Linux...")
            output = subprocess.check_output(
                ["nmcli", "-t", "-f", "active,bssid", "dev", "wifi"],
                stderr=subprocess.DEVNULL
            ).decode(errors='replace')
            for line in output.strip().split("\n"):
                if line.startswith("yes:"):
                    bssid = line.split(":", 1)[1].strip()
                    bssid = bssid.replace("\\:", ":").upper()
                    return bssid
                    
        elif system == "Darwin":
            print("Running on macOS...")
            output = subprocess.check_output(
                ["system_profiler", "SPAirPortDataType"],
                stderr=subprocess.DEVNULL
            ).decode(errors='replace')
            for line in output.split("\n"):
                line = line.strip()
                if line.startswith("BSSID:"):
                    return line.split(":", 1)[1].strip().upper()
    except Exception as e:
        return f"Error: {str(e)}"
    
    return "Not on a known OS."

if __name__ == "__main__":
    bssid = get_current_bssid()
    print(f"\nCurrent WiFi BSSID: {bssid}")