import os
import shutil
import pyotp
import qrcode
from config.settings import PANIC_PASSWORD, MAX_FAILED_ATTEMPTS, VAULT_PATH
from logs.logger import log_auth, log_event, log_error

TOTP_SECRET_FILE = "data/totp_secret.key"
FAILED_ATTEMPTS_FILE = "data/.failed_attempts"


def _get_or_create_secret():
    """Load existing TOTP secret or generate a new one."""
    os.makedirs("data", exist_ok=True)
    if os.path.exists(TOTP_SECRET_FILE):
        with open(TOTP_SECRET_FILE, "r") as f:
            return f.read().strip()
    else:
        secret = pyotp.random_base32()
        with open(TOTP_SECRET_FILE, "w") as f:
            f.write(secret)
        return secret


# Initialize TOTP
TOTP_SECRET = _get_or_create_secret()
totp = pyotp.TOTP(TOTP_SECRET)


def _get_failed_attempts():
    """Read the current failed attempt count from disk."""
    try:
        if os.path.exists(FAILED_ATTEMPTS_FILE):
            with open(FAILED_ATTEMPTS_FILE, "r") as f:
                return int(f.read().strip())
    except Exception:
        pass
    return 0


def _set_failed_attempts(count):
    """Write the failed attempt count to disk."""
    try:
        os.makedirs("data", exist_ok=True)
        with open(FAILED_ATTEMPTS_FILE, "w") as f:
            f.write(str(count))
    except Exception:
        pass


def _reset_failed_attempts():
    """Reset failed attempts on successful auth."""
    _set_failed_attempts(0)


def _self_destruct():
    """
    SELF-DESTRUCT: Permanently delete all vault data.
    This is triggered after MAX_FAILED_ATTEMPTS consecutive failures.
    """
    log_event(f"SELF-DESTRUCT triggered after {MAX_FAILED_ATTEMPTS} failed attempts!")

    # Delete encrypted vault files
    if os.path.exists(VAULT_PATH):
        try:
            shutil.rmtree(VAULT_PATH)
            log_event("SELF-DESTRUCT: Vault directory destroyed")
        except Exception as e:
            log_error("self_destruct", f"Failed to delete vault: {e}")

    # Delete the encryption key (data is now unrecoverable)
    for f in ["data/key.key", "data/key.salt"]:
        try:
            if os.path.exists(f):
                # Overwrite with random data before deleting
                size = os.path.getsize(f)
                with open(f, "wb") as fh:
                    fh.write(os.urandom(size))
                os.remove(f)
        except Exception:
            pass

    # Delete TOTP secret
    try:
        if os.path.exists(TOTP_SECRET_FILE):
            os.remove(TOTP_SECRET_FILE)
    except Exception:
        pass

    # Reset counter
    _set_failed_attempts(0)

    log_event("SELF-DESTRUCT complete — all vault data permanently destroyed")


def is_self_destructed():
    """Check if self-destruct has been triggered (key file missing)."""
    return not os.path.exists("data/key.key")


def get_failed_attempts():
    """Public getter for failed attempt count."""
    return _get_failed_attempts()


def authenticate(code):
    """
    Authenticate using TOTP (Google Authenticator) or panic PIN.
    Returns: "REAL", "DECOY", "FAIL", or "DESTROYED"
    """
    # Check if already self-destructed
    if is_self_destructed():
        return "DESTROYED"

    # Check self-destruct threshold
    attempts = _get_failed_attempts()
    if attempts >= MAX_FAILED_ATTEMPTS:
        _self_destruct()
        return "DESTROYED"

    # Check panic/decoy PIN first
    if code == PANIC_PASSWORD:
        _reset_failed_attempts()
        log_auth("DECOY", True)
        return "DECOY"

    # Verify TOTP code
    if totp.verify(code, valid_window=1):
        _reset_failed_attempts()
        log_auth("TOTP", True)
        return "REAL"

    # Failed attempt
    attempts += 1
    _set_failed_attempts(attempts)
    remaining = MAX_FAILED_ATTEMPTS - attempts
    log_auth("TOTP", False)
    log_event(f"Failed auth attempt #{attempts} — {remaining} remaining before self-destruct")

    # Check if this failure triggers self-destruct
    if attempts >= MAX_FAILED_ATTEMPTS:
        _self_destruct()
        return "DESTROYED"

    return "FAIL"


def get_totp_uri():
    return totp.provisioning_uri(name="vault@deadman", issuer_name="Dead-Man Vault")


def generate_qr_code(path="data/totp_qr.png"):
    uri = get_totp_uri()
    img = qrcode.make(uri)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return path


def get_current_code():
    return totp.now()
