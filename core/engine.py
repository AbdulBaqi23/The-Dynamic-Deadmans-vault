import os
import ctypes
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

KEY_FILE = "data/key.key"
SALT_FILE = "data/key.salt"


def _get_master_password():
    """Get master password from settings"""
    from config.settings import MASTER_PASSWORD
    return MASTER_PASSWORD.encode("utf-8")


def _derive_wrapping_key(salt):
    """Derive a Fernet key from the master password using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    derived = kdf.derive(_get_master_password())
    return base64.urlsafe_b64encode(derived)


def _load_or_create_salt():
    """Load existing salt or generate a new one."""
    os.makedirs("data", exist_ok=True)
    if os.path.exists(SALT_FILE):
        with open(SALT_FILE, "rb") as f:
            return f.read()
    else:
        salt = os.urandom(16)
        with open(SALT_FILE, "wb") as f:
            f.write(salt)
        return salt


def load_key():
    """
    Load the vault encryption key.
    The key is stored encrypted on disk using a PBKDF2-derived wrapping key.
    """
    os.makedirs("data", exist_ok=True)
    salt = _load_or_create_salt()
    wrapping_key = _derive_wrapping_key(salt)
    wrapper = Fernet(wrapping_key)

    if not os.path.exists(KEY_FILE):
        # First run: generate a new vault key and encrypt it
        vault_key = Fernet.generate_key()
        encrypted_key = wrapper.encrypt(vault_key)
        with open(KEY_FILE, "wb") as f:
            f.write(encrypted_key)
        return vault_key
    else:
        # Load and decrypt the vault key
        with open(KEY_FILE, "rb") as f:
            encrypted_key = f.read()
        try:
            vault_key = wrapper.decrypt(encrypted_key)
            return vault_key
        except Exception:
            # If decryption fails, the key file might be in old plaintext format
            # Try loading it as-is (migration from old format)
            if encrypted_key.startswith(b"gAAAAA") or len(encrypted_key) == 44:
                # Looks like a raw Fernet key — migrate to encrypted format
                new_encrypted = wrapper.encrypt(encrypted_key)
                with open(KEY_FILE, "wb") as f:
                    f.write(new_encrypted)
                return encrypted_key
            raise ValueError("Cannot decrypt key file — wrong master password?")


cipher = Fernet(load_key())


def encrypt_file(filepath):
    """Encrypt a plaintext file on disk → .enc file. Removes the original."""
    with open(filepath, "rb") as f:
        data = f.read()
    encrypted = cipher.encrypt(data)
    with open(filepath + ".enc", "wb") as f:
        f.write(encrypted)
    os.remove(filepath)


def decrypt_file_to_memory(filepath):
    """
    Decrypt a .enc file and return the plaintext bytes.
    The .enc file stays on disk — plaintext is ONLY in RAM.
    """
    with open(filepath, "rb") as f:
        data = f.read()
    decrypted = cipher.decrypt(data)
    original_name = os.path.basename(filepath)
    if original_name.endswith(".enc"):
        original_name = original_name[:-4]
    return original_name, decrypted


def encrypt_bytes(data):
    """Encrypt raw bytes and return the ciphertext."""
    return cipher.encrypt(data)


def decrypt_bytes(data):
    """Decrypt ciphertext bytes and return plaintext."""
    return cipher.decrypt(data)


def secure_wipe_bytes(data):
    """Overwrite a bytearray/bytes object in memory with zeros."""
    if isinstance(data, bytearray):
        for i in range(len(data)):
            data[i] = 0
    elif isinstance(data, bytes) and len(data) > 0:
        try:
            ctypes.memset(id(data) + bytes.__basicsize__ - 1, 0, len(data))
        except Exception:
            pass


def decrypt_file(filepath):
    """Legacy: decrypt .enc file to disk."""
    try:
        with open(filepath, "rb") as f:
            data = f.read()
        decrypted = cipher.decrypt(data)
        new_path = filepath.replace(".enc", "")
        with open(new_path, "wb") as f:
            f.write(decrypted)
        os.remove(filepath)
    except Exception:
        pass
