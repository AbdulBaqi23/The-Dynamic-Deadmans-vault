import subprocess
import platform

def list_connected_usbs():
    print("Listing connected disk drives and their serial numbers...")
    system = platform.system()

    try:
        if system == "Windows":
            print("Running on Windows...")
            # wmic is deprecated in newer Windows versions. We can use PowerShell instead.
            ps_command = "Get-CimInstance Win32_DiskDrive | Select-Object Model, SerialNumber | Format-Table -AutoSize"
            output = subprocess.check_output(
                ["powershell", "-Command", ps_command],
                stderr=subprocess.DEVNULL
            ).decode(errors='replace')
            
            print("Detected Drives (Model and Serial):")
            print(output.strip())

    except Exception as e:
        print(f"Error fetching USB details: {e}")

if __name__ == "__main__":
    list_connected_usbs()