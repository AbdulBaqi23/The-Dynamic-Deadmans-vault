import os
from dotenv import load_dotenv

load_dotenv()

# =============================================
# AUTHENTICATION
# =============================================
PANIC_PASSWORD = os.getenv("PANIC_PASSWORD", "0000")

# Master password for encrypting the key file (PBKDF2 derived)
# Set this on first run — it protects the encryption key at rest
MASTER_PASSWORD = os.getenv("MASTER_PASSWORD", "deadman_vault_2026")

# =============================================
# SELF-DESTRUCT
# =============================================
# After this many failed auth attempts, vault self-destructs
MAX_FAILED_ATTEMPTS = int(os.getenv("MAX_FAILED_ATTEMPTS", "50"))

# =============================================
# SESSION TIMEOUT
# =============================================
# Auto-lock after this many minutes of being unlocked (0 = disabled)
SESSION_TIMEOUT_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", "60"))

# =============================================
# WIFI TRIGGER
# =============================================
SAFE_WIFI_BSSID = os.getenv("SAFE_WIFI_BSSID", "70:08:94:BE:9C:6B")

# =============================================
# USB TRIGGER (Dead-Man's Switch)
# =============================================
USB_SERIAL = os.getenv("USB_SERIAL", "CHANGE_ME")

# =============================================
# BLUETOOTH TRIGGER
# =============================================
BLUETOOTH_MAC = os.getenv("BLUETOOTH_MAC", "F9:C4:A3:44:20:C7")
BLUETOOTH_RSSI_THRESHOLD = int(os.getenv("BLUETOOTH_RSSI_THRESHOLD", "-75"))

# =============================================
# MONITOR DAEMON
# =============================================
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "5"))

# =============================================
# PATHS
# =============================================
VAULT_PATH = os.getenv("VAULT_PATH", "data/vault")
DECOY_PATH = os.getenv("DECOY_PATH", "data/decoy")
