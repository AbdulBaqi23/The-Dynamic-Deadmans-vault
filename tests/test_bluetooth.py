import asyncio
import os
import sys

# Add the current directory to sys.path so we can import config.settings
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import BLUETOOTH_MAC, BLUETOOTH_RSSI_THRESHOLD

try:
    from bleak import BleakScanner
except ImportError:
    BleakScanner = None

async def main():
    if not BleakScanner:
        print("bleak not installed. Please run: pip install bleak")
        return
        
    print(f"Configured Safe Bluetooth MAC in .env: '{BLUETOOTH_MAC}'")
    print(f"Configured RSSI Threshold in .env: {BLUETOOTH_RSSI_THRESHOLD}")
    print("Scanning for Bluetooth devices for 5 seconds...\n")
    
    try:
        devices = await BleakScanner.discover(timeout=5, return_adv=True)
        
        safe_device_found = False
        
        for addr, (device, adv_data) in devices.items():
            name = device.name or "Unknown Device"
            rssi = adv_data.rssi if adv_data else "N/A"
            
            is_safe = (addr.upper() == BLUETOOTH_MAC.upper())
            
            if is_safe:
                safe_device_found = True
                print(f"★ [SAFE DEVICE FOUND] Device: {name}, MAC: {addr}, RSSI: {rssi}")
                
                if rssi != "N/A" and BLUETOOTH_RSSI_THRESHOLD is not None:
                    if rssi >= BLUETOOTH_RSSI_THRESHOLD:
                        print(f"  -> STATUS: VAULT UNLOCKED (Signal {rssi} is stronger/equal to threshold {BLUETOOTH_RSSI_THRESHOLD})")
                    else:
                        print(f"  -> STATUS: VAULT LOCKED (Signal {rssi} is weaker than threshold {BLUETOOTH_RSSI_THRESHOLD}. Move device closer!)")
                else:
                    print("  -> STATUS: VAULT UNLOCKED (No RSSI check available)")
            else:
                print(f"  [Other Device] Device: {name}, MAC: {addr}, RSSI: {rssi}")
                
        if not safe_device_found:
            print("\nRESULT: Safe device NOT found nearby. Vault would be locked.")
            
    except Exception as e:
        print(f"Error during scan: {e}")

if __name__ == "__main__":
    asyncio.run(main())