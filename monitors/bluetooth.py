import asyncio
from config.settings import BLUETOOTH_MAC, BLUETOOTH_RSSI_THRESHOLD

try:
    from bleak import BleakScanner
    BLEAK_AVAILABLE = True
except ImportError:
    BLEAK_AVAILABLE = False

# Placeholder values that mean "not configured"
_UNCONFIGURED = {"FF:FF:FF:FF:FF:FF", "AA:BB:CC:DD:EE:FF", "CHANGE_ME", ""}


async def _scan_for_device():
    """
    Scan for the trusted Bluetooth device by MAC address.
    Returns (found: bool, rssi: int or None).
    """
    devices = await BleakScanner.discover(timeout=4, return_adv=True)

    for addr, (device, adv_data) in devices.items():
        if addr.upper() == BLUETOOTH_MAC.upper():
            rssi = adv_data.rssi if adv_data else None
            return True, rssi

    return False, None


def is_device_near():
    """
    Check if the trusted Bluetooth device is nearby AND within
    the RSSI signal strength threshold.

    RSSI values are negative dBm — closer to 0 = stronger signal.
    Typical values:
      -30 to -50 dBm = very close (same room)
      -50 to -70 dBm = nearby (adjacent room)
      -70 to -90 dBm = far away
      below -90 dBm  = barely detectable

    The threshold is the minimum acceptable RSSI.
    e.g. threshold = -75 means the device must have RSSI >= -75
    """
    if not BLEAK_AVAILABLE:
        # If bleak is not installed, fail closed (unsafe)
        return False

    if not BLUETOOTH_MAC or BLUETOOTH_MAC.upper() in _UNCONFIGURED:
        # Not configured — fail closed (unsafe)
        return True

    try:
        found, rssi = asyncio.run(_scan_for_device())

        if not found:
            return False

        # If RSSI is available, check against threshold
        if rssi is not None and BLUETOOTH_RSSI_THRESHOLD is not None:
            return rssi >= BLUETOOTH_RSSI_THRESHOLD

        # Device found but no RSSI data — consider it near
        return True

    except Exception:
        return False
