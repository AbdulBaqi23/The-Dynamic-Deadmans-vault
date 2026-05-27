import os
import threading
from core.engine import (
    encrypt_file, encrypt_bytes, decrypt_file_to_memory, secure_wipe_bytes
)
from config.settings import VAULT_PATH
from logs.logger import log_event, log_error

# =============================================
# IN-MEMORY VAULT CACHE
# =============================================
# When unlocked, decrypted file contents live ONLY in RAM.
# On disk, only .enc files ever exist.
# Structure: { "filename.txt": bytearray(plaintext_bytes), ... }
_vault_cache = {}
_cache_lock = threading.Lock()


def ensure_vault():
    os.makedirs(VAULT_PATH, exist_ok=True)


def unlock_vault():
    """
    Decrypt all .enc files into memory. The .enc files stay on disk.
    Plaintext is NEVER written to disk.
    """
    global _vault_cache
    ensure_vault()
    log_event("Vault Unlocked — decrypting files to memory")

    with _cache_lock:
        _vault_cache.clear()
        for f in os.listdir(VAULT_PATH):
            if f.endswith(".enc"):
                path = os.path.join(VAULT_PATH, f)
                try:
                    original_name, plaintext = decrypt_file_to_memory(path)
                    # Store as bytearray so we can securely wipe later
                    _vault_cache[original_name] = bytearray(plaintext)
                except Exception as e:
                    log_error("unlock_vault/decrypt", f"{f}: {e}")


def lock_vault():
    """
    Wipe all decrypted data from RAM. The .enc files on disk are untouched.
    """
    global _vault_cache
    log_event("Vault Locked — wiping decrypted data from memory")

    with _cache_lock:
        for name, data in _vault_cache.items():
            try:
                secure_wipe_bytes(data)
            except Exception:
                pass
        _vault_cache.clear()


def get_cached_files():
    """
    Return list of (filename, size) tuples for files currently in memory.
    """
    with _cache_lock:
        return [(name, len(data)) for name, data in _vault_cache.items()]


def get_cached_file_data(filename):
    """
    Return the decrypted bytes for a file from the in-memory cache.
    Returns None if not found.
    """
    with _cache_lock:
        data = _vault_cache.get(filename)
        if data is not None:
            return bytes(data)
        return None


def add_file_to_vault(source_path):
    """
    Add a new file to the vault:
    1. Read the source file
    2. Encrypt it and write .enc to disk
    3. Store plaintext in memory cache
    Returns the filename on success, None on failure.
    """
    ensure_vault()
    name = os.path.basename(source_path)

    # Handle duplicate names
    enc_name = name + ".enc"
    dest_enc = os.path.join(VAULT_PATH, enc_name)
    if os.path.exists(dest_enc):
        base, ext = os.path.splitext(name)
        i = 1
        while os.path.exists(os.path.join(VAULT_PATH, f"{base} ({i}){ext}.enc")):
            i += 1
        name = f"{base} ({i}){ext}"
        enc_name = name + ".enc"
        dest_enc = os.path.join(VAULT_PATH, enc_name)

    # Read source file
    with open(source_path, "rb") as f:
        plaintext = f.read()

    # Encrypt and write to disk
    ciphertext = encrypt_bytes(plaintext)
    with open(dest_enc, "wb") as f:
        f.write(ciphertext)

    # Store in memory cache
    with _cache_lock:
        _vault_cache[name] = bytearray(plaintext)

    return name


def delete_file_from_vault(filename):
    """
    Delete a file from both the in-memory cache and the .enc file on disk.
    """
    # Remove from memory
    with _cache_lock:
        data = _vault_cache.pop(filename, None)
        if data is not None:
            secure_wipe_bytes(data)

    # Remove .enc from disk
    enc_path = os.path.join(VAULT_PATH, filename + ".enc")
    if os.path.exists(enc_path):
        os.remove(enc_path)
        return True
    return False


def is_vault_unlocked():
    """Check if the vault cache has any data (i.e., vault is unlocked)."""
    with _cache_lock:
        return len(_vault_cache) > 0
