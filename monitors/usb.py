import subprocess
import platform
import os
from config.settings import USB_SERIAL


def is_usb_connected():
    """Check if the trusted USB token is connected by its hardware serial number."""
    if not USB_SERIAL or USB_SERIAL == "CHANGE_ME":
        # Not configured — fail closed (unsafe) to prevent false sense of security
        return False

    try:
        system = platform.system()

        if system == "Linux":
            # Check /dev/disk/by-id/ for serial number match
            by_id = "/dev/disk/by-id"
            if os.path.exists(by_id):
                for entry in os.listdir(by_id):
                    if USB_SERIAL in entry:
                        return True

            # Also check lsblk serial output
            try:
                output = subprocess.check_output(
                    ["lsblk", "-o", "SERIAL", "-n", "-d"],
                    stderr=subprocess.DEVNULL
                ).decode(errors='ignore')
                for line in output.strip().split("\n"):
                    if line.strip() and USB_SERIAL.upper() in line.strip().upper():
                        return True
            except Exception:
                pass

        elif system == "Windows":
            # Using PowerShell as WMIC is deprecated on newer Windows versions
            try:
                ps_command = "Get-CimInstance Win32_DiskDrive | Select-Object -ExpandProperty SerialNumber"
                output = subprocess.check_output(
                    ["powershell", "-Command", ps_command],
                    stderr=subprocess.DEVNULL
                ).decode(errors='ignore')
                for line in output.strip().split("\n"):
                    if USB_SERIAL.upper() in line.strip().upper():
                        return True
            except Exception:
                pass

        elif system == "Darwin":
            try:
                output = subprocess.check_output(
                    ["system_profiler", "SPUSBDataType"],
                    stderr=subprocess.DEVNULL
                ).decode(errors='ignore')
                if USB_SERIAL in output:
                    return True
            except Exception:
                pass

    except Exception:
        pass

    return False
