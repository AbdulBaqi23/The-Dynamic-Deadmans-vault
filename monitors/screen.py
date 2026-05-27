import subprocess
import platform


def is_screen_locked():
    """
    Detect if the OS screen is currently locked.
    Returns True if locked, False if unlocked, None if detection failed.
    """
    system = platform.system()

    try:
        if system == "Linux":
            return _check_linux()
        elif system == "Windows":
            return _check_windows()
        elif system == "Darwin":
            return _check_macos()
    except Exception:
        pass

    return None


def _check_linux():
    """Check screen lock on Linux (GNOME, KDE, generic)."""
    # Try GNOME screensaver
    try:
        result = subprocess.run(
            ["gnome-screensaver-command", "-q"],
            capture_output=True, text=True, timeout=3
        )
        if "is active" in result.stdout.lower():
            return True
        if "is inactive" in result.stdout.lower():
            return False
    except Exception:
        pass

    # Try D-Bus (works on GNOME, Unity, etc.)
    try:
        result = subprocess.run(
            ["dbus-send", "--session", "--dest=org.gnome.ScreenSaver",
             "--type=method_call", "--print-reply",
             "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver.GetActive"],
            capture_output=True, text=True, timeout=3
        )
        if "boolean true" in result.stdout.lower():
            return True
        if "boolean false" in result.stdout.lower():
            return False
    except Exception:
        pass

    # Try loginctl (systemd)
    try:
        result = subprocess.run(
            ["loginctl", "show-session", "--property=LockedHint", "--value"],
            capture_output=True, text=True, timeout=3
        )
        output = result.stdout.strip().lower()
        if output == "yes":
            return True
        if output == "no":
            return False
    except Exception:
        pass

    return None


def _check_windows():
    """Check screen lock on Windows."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        # Check if the desktop is the input desktop (locked = different desktop)
        hdesk = user32.OpenInputDesktop(0, False, 0x0100)
        if hdesk == 0:
            return True  # Can't open input desktop = locked
        user32.CloseDesktop(hdesk)
        return False
    except Exception:
        pass

    return None


def _check_macos():
    """Check screen lock on macOS."""
    try:
        result = subprocess.run(
            ["python3", "-c",
             "import Quartz; d=Quartz.CGSessionCopyCurrentDictionary(); "
             "print(d.get('CGSSessionScreenIsLocked', 0))"],
            capture_output=True, text=True, timeout=3
        )
        if result.stdout.strip() == "1":
            return True
        return False
    except Exception:
        pass

    return None
