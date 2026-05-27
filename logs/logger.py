import logging
import os
from datetime import datetime

os.makedirs("logs", exist_ok=True)

# Main vault logger
logger = logging.getLogger("vault")
logger.setLevel(logging.DEBUG)

# File handler — detailed log
file_handler = logging.FileHandler("logs/vault.log")
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(logging.Formatter(
    "%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
))
logger.addHandler(file_handler)

# Console handler — info and above
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter(
    "%(asctime)s | %(message)s",
    datefmt="%H:%M:%S"
))
logger.addHandler(console_handler)


def log_event(msg):
    """General vault event."""
    logger.info(msg)


def log_auth(pin_type, success):
    """Log authentication attempts."""
    if pin_type == "REAL" and success:
        logger.info("AUTH | Real PIN entered — vault unlocked")
    elif pin_type == "DECOY":
        logger.warning("AUTH | Panic/Decoy PIN entered — decoy loaded")
    elif pin_type == "TOTP" and success:
        logger.info("AUTH | TOTP verified — vault unlocked")
    elif pin_type == "TOTP" and not success:
        logger.warning("AUTH | TOTP verification failed")
    else:
        logger.warning("AUTH | Failed authentication attempt")


def log_trigger(trigger_name, old_state, new_state):
    """Log environmental trigger state changes."""
    logger.info(f"TRIGGER | {trigger_name}: {old_state} → {new_state}")


def log_file_op(operation, filename):
    """Log file operations (add, delete, open)."""
    logger.info(f"FILE | {operation}: {filename}")


def log_error(context, error):
    """Log errors with context."""
    logger.error(f"ERROR | {context}: {error}")


def log_daemon(msg):
    """Log daemon/monitor events."""
    logger.info(f"DAEMON | {msg}")
