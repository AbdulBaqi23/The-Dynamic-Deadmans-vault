import asyncio
try:
    from bleak import BleakScanner
except ImportError:
    BleakScanner = None

async def main():
    if not BleakScanner:
        print("bleak not installed")
        return
    try:
        print("Scanning for 5 seconds...")
        # return_adv=True is needed in newer bleak versions to get RSSI
        devices = await BleakScanner.discover(timeout=5, return_adv=True)
        for addr, (device, adv_data) in devices.items():
            name = device.name or "Unknown Device"
            rssi = adv_data.rssi if adv_data else "N/A"
            print(f"Device: {name}, MAC: {addr}, RSSI: {rssi}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())