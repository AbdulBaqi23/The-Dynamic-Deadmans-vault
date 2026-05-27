# Project Report: Dead-Man Vault System

## 1. Abstract
The **Dead-Man Vault** is a high-security, desktop-based encrypted file storage application engineered with a "dead-man's switch" philosophy. Traditional file encryption systems secure data at rest but often leave it vulnerable while unlocked if the user's physical environment is compromised (e.g., rubber-hose cryptanalysis or leaving a machine unattended). The Dead-Man Vault solves this by continuously monitoring physical and network environment triggers—such as trusted Wi-Fi networks, specific USB hardware tokens, and nearby paired Bluetooth devices. If any of these trusted conditions are broken, the vault automatically and instantaneously locks itself, effectively terminating data access without user intervention.

## 2. Problem Statement
In modern computing, data security often focuses on external digital threats (malware, hacking) while neglecting physical threats. When an authorized user unlocks an encrypted container, the data is typically exposed in plain text. If a malicious actor gains physical control of the device while the vault is open, or coerces the user into unlocking it, standard encryption provides no defense. There is a critical need for a system that can autonomously detect when the user is no longer in safe, voluntary control of their environment and respond by locking or destroying the accessible data.

## 3. Solution Overview
The Dead-Man Vault mitigates these risks by implementing an **Environment-Aware Auto-Lock mechanism** managed by a background daemon. Access to the decrypted data is conditional on the continuous presence of user-defined physical artifacts (Hardware Tokens, Bluetooth signals) and network environments (BSSID). Furthermore, the application features plausible deniability through a "Decoy Mode" and a "Self-Destruct" countermeasure against forced entry.

## 4. Key Features & Security Mechanisms

### 4.1. Hardware & Environment Triggers (The Dead-Man's Switch)
A background daemon continuously polls the system state. The vault remains unlocked *only* if the following pre-configured conditions are met:
*   **Trusted Wi-Fi (Network Geofencing):** Monitors the Base Service Set Identifier (BSSID/MAC Address) of the connected Wi-Fi access point. Disconnection triggers a lock.
*   **USB Hardware Token:** Monitors the system for a specific, pre-registered USB drive serial number. Removing the drive triggers a lock.
*   **Bluetooth Proximity (RSSI):** Scans for a trusted Bluetooth device (e.g., the user's smartphone) by MAC address. If the device goes out of range or the signal strength (RSSI) drops below a configurable threshold, it triggers a lock.
*   **System Screen State:** Instantly locks the vault if the operating system is locked by the user or times out.

### 4.2. Plausible Deniability (Panic Mode)
If coerced into opening the vault, the user can input a pre-configured **Panic Password**. Instead of the real data, the system seamlessly mounts a "Decoy Vault" containing innocuous, fake files, effectively deceiving the attacker while keeping the genuine data encrypted and hidden.

### 4.3. Anti-Brute-Force & Self-Destruct
To defend against offline dictionary or brute-force attacks, the vault maintains an authentication failure counter. If the number of consecutive failed attempts exceeds the configured limit (e.g., 50 attempts), the system triggers a **Self-Destruct Protocol**, permanently wiping the encryption keys and purging the vault data from the disk.

### 4.4. Stealth & Secure Data Handling
*   **Stealth Mode:** The physical encrypted container file is hidden from standard OS file explorers, reducing the likelihood of casual discovery.
*   **Secure Decryption:** Files are never permanently decrypted to the disk. Upon opening, files are extracted to a volatile temporary location and securely overwritten/wiped immediately after the application is closed or the vault locks.

## 5. System Architecture & Logical Flow Diagram

The following diagram illustrates the logical flow of the application, including user authentication, hardware daemon monitoring, and emergency protocols.

```text
+---------------------------+
|                           |
|  USER OPENS APPLICATION   |
|                           |
+-------------+-------------+
              |
              v
+-------------+-------------+
|                           |
|   USER ENTERS PASSWORD    |
|                           |
+-------------+-------------+
              |
              v
    +---------+---------+
    |                   |
    |  PASSWORD MATCH?  |
    |                   |
    +----+----+----+----+
         |    |    |
 +-------+    |    +-------+
 |            |            |
 | Master     | Panic      | Wrong 
 | Password   | Password   | Password
 v            v            v
+--------+   +--------+   +-------------------+
| Unlock |   | Unlock |   | Increment Failure |
| Main   |   | Decoy  |   | Counter           |
| Vault  |   | Vault  |   +---------+---------+
+---+----+   +----+---+             |
    |             |                 v
    v             |       +---------+---------+
+--------+        |       | Counter > Maximum |
| Main   |        |       | Allowed Failures? |
| Vault  |        |       +----+---------+----+
| Active |        |            |         |
+---+----+        |           Yes        No
    |             |            |         |
    v             v            v         v
+--------+   +--------+   +--------+ +--------+
| Start  |   | Attacker | | INITIATE | | Return |
| Monitor|   | Sees     | | SELF-    | | To     |
| Daemon |   | Fake     | | DESTRUCT | | Lock   |
+---+----+   | Files    | +----+---+ | Screen |
    |        +--------+        |     +--------+
    v             |            v
+--------+        |       +--------+
| Daemon |        |       | Secure |
| Polling|        |       | Wipe   |
| Loop   |        |       | Data & |
| (5 sec)|        |       | Keys   |
+---+----+        |       +----+---+
    |             |            |
    v             v            v
+---+-----------------+   +--------+
| CHECK 1: Wi-Fi      |   | SYSTEM |
| Matches .env BSSID? |   | DISABLED|
+---+------------+----+   +--------+
    |            |
   Yes           No
    |            |
    v            |
+---+-----------------+  |
| CHECK 2: USB        |  |
| Serial Matches?     |  |
+---+------------+----+  |
    |            |       |
   Yes           No      |
    |            |       |
    v            |       |
+---+-----------------+  |
| CHECK 3: Bluetooth  |  |
| MAC & RSSI Match?   |  |
+---+------------+----+  |
    |            |       |
   Yes           No      |
    |            |       |
    v            |       |
+---+----+       |       |
| Wait 5 |       |       |
| Seconds|       |       |
| & Loop |       |       |
+---+----+       |       |
    |            v       v
    |        +---+-------+---+
    +------> | TRIGGER LOCK  |
             | PROTOCOL      |
             +-------+-------+
                     |
                     v
             +-------+-------+
             | Purge Keys    |
             | From RAM      |
             +-------+-------+
                     |
                     v
             +-------+-------+
             | Secure Wipe   |
             | Temp Files    |
             +-------+-------+
                     |
                     v
             +-------+-------+
             | Return to     |
             | Lock Screen   |
             +---------------+
```

### 5.1. Component Architecture Overview
*   **GUI Client:** Responsible for the `User Enters Password` and `Authentication Branching` states.
*   **Monitoring Daemon:** Responsible for the `Daemon Polling Loop`. It acts entirely independently of the GUI once started, continuously chaining through the hardware checks (`CheckWiFi` -> `CheckUSB` -> `CheckBT`). If any check fails, it bypasses the rest and goes straight to `Trigger Lock Protocol`.

## 6. Configuration & Testing Tools

The system relies on specific hardware identifiers. We provide utility scripts to seamlessly extract these IDs for configuration in the `.env` file:
1.  `python get_wifi_bssid.py` - Retrieves the precise BSSID of the active network to set `SAFE_WIFI_BSSID`.
2.  `python get_usb_serial.py` - Queries the OS for connected disk drives to isolate the trusted `USB_SERIAL`.
3.  `python test_bluetooth.py` - Scans the local airspace for Bluetooth devices, calculates RSSI metrics, and tests proximity thresholds for configuring `BLUETOOTH_MAC` and `BLUETOOTH_RSSI_THRESHOLD`.

## 7. Technology Stack
*   **Language:** Python 3.9+
*   **UI Framework:** PyQt5
*   **Cryptography:** `cryptography` library (AES-256, PBKDF2)
*   **Hardware Interfacing:** `bleak` (Bluetooth Low Energy), `subprocess` (OS-level network/USB queries: `netsh`, `nmcli`, PowerShell).
*   **Build System:** `PyInstaller` (Generates standalone executables).

## 8. Setup & Execution

### 8.1. Installation
```bash
# Clone the repository and install dependencies
pip install -r requirements.txt
```

### 8.2. Running the Application
```bash
# Launch the full graphical interface
python main.py

# Launch the system in headless/daemon-only mode
python main.py daemon
```

## 9. Future Enhancements
*   Integration with biometric hardware (fingerprint/Windows Hello).
*   Cloud synchronization of encrypted data with peer-to-peer key distribution.
*   More granular RSSI spatial awareness using multiple Bluetooth beacons.