import time
import threading
from monitors.wifi import is_safe_wifi
from monitors.usb import is_usb_connected
from monitors.bluetooth import is_device_near
from monitors.screen import is_screen_locked
from core.vault_controller import lock_vault, is_vault_unlocked
from stealth.folder import hide
from config.settings import CHECK_INTERVAL
from logs.logger import log_daemon, log_trigger

_daemon_thread = None
_daemon_running = False

# Track previous states for logging transitions
_prev_wifi = None
_prev_usb = None
_prev_bt = None
_prev_screen = None

# Callback to notify GUI when auto-lock happens
_on_auto_lock = None


def set_auto_lock_callback(callback):
    global _on_auto_lock
    _on_auto_lock = callback


def _fire_auto_lock():
    """Lock vault and notify GUI."""
    lock_vault()
    hide()
    if _on_auto_lock:
        try:
            _on_auto_lock()
        except Exception:
            pass


def _monitor_loop():
    global _prev_wifi, _prev_usb, _prev_bt, _prev_screen

    log_daemon("Monitor loop started (guard mode — auto-lock only)")

    while _daemon_running:
        try:
            wifi_ok = is_safe_wifi()
            usb_ok = is_usb_connected()
            bt_ok = is_device_near()
            screen_locked = is_screen_locked()

            # Log state transitions
            if _prev_wifi is not None and wifi_ok != _prev_wifi:
                log_trigger("WiFi BSSID", "safe" if _prev_wifi else "unsafe",
                            "safe" if wifi_ok else "unsafe")
            if _prev_usb is not None and usb_ok != _prev_usb:
                log_trigger("USB Token", "connected" if _prev_usb else "disconnected",
                            "connected" if usb_ok else "disconnected")
            if _prev_bt is not None and bt_ok != _prev_bt:
                log_trigger("Bluetooth", "near" if _prev_bt else "away",
                            "near" if bt_ok else "away")
            if _prev_screen is not None and screen_locked != _prev_screen:
                log_trigger("Screen", "locked" if _prev_screen else "unlocked",
                            "locked" if screen_locked else "unlocked")

            _prev_wifi = wifi_ok
            _prev_usb = usb_ok
            _prev_bt = bt_ok
            _prev_screen = screen_locked

            # Check if vault should be auto-locked
            if is_vault_unlocked():
                env_safe = wifi_ok and usb_ok and bt_ok

                if not env_safe:
                    log_daemon("Environment unsafe — AUTO-LOCKING vault")
                    _fire_auto_lock()

                elif screen_locked is True:
                    log_daemon("Screen locked — AUTO-LOCKING vault")
                    _fire_auto_lock()

        except Exception as e:
            log_daemon(f"Monitor error: {e}")

        time.sleep(CHECK_INTERVAL)

    log_daemon("Monitor loop stopped")


def run():
    global _daemon_running
    _daemon_running = True
    _monitor_loop()


def start_background():
    global _daemon_thread, _daemon_running
    if _daemon_thread and _daemon_thread.is_alive():
        return
    _daemon_running = True
    _daemon_thread = threading.Thread(target=_monitor_loop, daemon=True)
    _daemon_thread.start()
    log_daemon("Background monitor started (guard mode)")


def stop_background():
    global _daemon_running
    _daemon_running = False
    log_daemon("Background monitor stopping")


def is_running():
    return _daemon_thread is not None and _daemon_thread.is_alive()


def get_environment_status():
    """Get current status of all triggers."""
    results = {}
    try:
        results["wifi"] = is_safe_wifi()
    except Exception:
        results["wifi"] = None
    try:
        results["usb"] = is_usb_connected()
    except Exception:
        results["usb"] = None
    try:
        results["bluetooth"] = is_device_near()
    except Exception:
        results["bluetooth"] = None
    try:
        results["screen"] = is_screen_locked()
    except Exception:
        results["screen"] = None
    return results
