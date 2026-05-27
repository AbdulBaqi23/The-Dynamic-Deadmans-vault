import os
from dotenv import load_dotenv

load_dotenv()

print("Environment Variables Loaded:")
print("SAFE_WIFI_BSSID =", os.getenv("SAFE_WIFI_BSSID"))
print("USB_SERIAL =", os.getenv("USB_SERIAL"))
print("BLUETOOTH_MAC =", os.getenv("BLUETOOTH_MAC"))