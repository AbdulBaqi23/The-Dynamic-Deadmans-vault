import os
import platform
import shutil

VAULT = "data/vault"
HIDDEN_VAULT = "data/.vault"


def hide():
    """Hide the vault folder across platforms."""
    system = platform.system()

    try:
        if system == "Windows":
            # Set hidden + system attributes
            os.system(f'attrib +h +s "{VAULT}"')

        elif system == "Linux":
            # On Linux, dot-prefix makes it hidden in file managers
            if os.path.exists(VAULT) and not os.path.exists(HIDDEN_VAULT):
                os.rename(VAULT, HIDDEN_VAULT)

        elif system == "Darwin":
            # macOS: use chflags hidden
            os.system(f'chflags hidden "{VAULT}"')

    except Exception as e:
        print(f"[Stealth] Failed to hide vault: {e}")


def unhide():
    """Unhide the vault folder across platforms."""
    system = platform.system()

    try:
        if system == "Windows":
            os.system(f'attrib -h -s "{VAULT}"')

        elif system == "Linux":
            # Rename dot-prefixed folder back
            if os.path.exists(HIDDEN_VAULT) and not os.path.exists(VAULT):
                os.rename(HIDDEN_VAULT, VAULT)
            # Also ensure the vault directory exists
            os.makedirs(VAULT, exist_ok=True)

        elif system == "Darwin":
            os.system(f'chflags nohidden "{VAULT}"')

    except Exception as e:
        print(f"[Stealth] Failed to unhide vault: {e}")


def is_hidden():
    """Check if the vault is currently hidden."""
    system = platform.system()

    if system == "Linux":
        return os.path.exists(HIDDEN_VAULT) and not os.path.exists(VAULT)
    elif system == "Windows":
        try:
            import ctypes
            attrs = ctypes.windll.kernel32.GetFileAttributesW(VAULT)
            return bool(attrs & 0x2)  # FILE_ATTRIBUTE_HIDDEN
        except Exception:
            return False
    elif system == "Darwin":
        try:
            import subprocess
            result = subprocess.run(
                ["ls", "-lOd", VAULT],
                capture_output=True, text=True
            )
            return "hidden" in result.stdout
        except Exception:
            return False

    return False
