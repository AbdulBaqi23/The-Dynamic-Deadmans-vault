import sys
import os
import subprocess
import tempfile
import threading
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QFileDialog,
    QMessageBox, QInputDialog, QLineEdit, QComboBox, QDialog, QTextEdit
)
from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap

from core.vault_controller import (
    lock_vault, unlock_vault, get_cached_files, get_cached_file_data,
    add_file_to_vault, delete_file_from_vault
)
from stealth.folder import hide, unhide
from auth.manager import authenticate, get_failed_attempts, is_self_destructed
from decoy.system import load_decoy, get_decoy_files
from config.settings import VAULT_PATH, DECOY_PATH, SESSION_TIMEOUT_MINUTES, MAX_FAILED_ATTEMPTS
from services.daemon import (
    start_background, stop_background, is_running,
    set_auto_lock_callback, get_environment_status
)
from logs.logger import log_event, log_file_op, log_error

VAULT = VAULT_PATH

# Track temp files so we can clean them up
_temp_files = []

# =============================================
# FILE TYPE ICONS
# =============================================
FILE_ICONS = {
    ".png": "\U0001f5bc\ufe0f", ".jpg": "\U0001f5bc\ufe0f",
    ".jpeg": "\U0001f5bc\ufe0f", ".gif": "\U0001f5bc\ufe0f",
    ".bmp": "\U0001f5bc\ufe0f", ".svg": "\U0001f5bc\ufe0f",
    ".webp": "\U0001f5bc\ufe0f", ".ico": "\U0001f5bc\ufe0f",
    ".pdf": "\U0001f4c4", ".doc": "\U0001f4dd", ".docx": "\U0001f4dd",
    ".odt": "\U0001f4dd", ".txt": "\U0001f4c3", ".md": "\U0001f4c3",
    ".rtf": "\U0001f4dd",
    ".xls": "\U0001f4ca", ".xlsx": "\U0001f4ca", ".csv": "\U0001f4ca",
    ".ods": "\U0001f4ca",
    ".ppt": "\U0001f4fd\ufe0f", ".pptx": "\U0001f4fd\ufe0f",
    ".py": "\U0001f40d", ".js": "\u26a1", ".html": "\U0001f310",
    ".css": "\U0001f3a8", ".java": "\u2615", ".cpp": "\u2699\ufe0f",
    ".c": "\u2699\ufe0f", ".json": "\U0001f4cb", ".xml": "\U0001f4cb",
    ".yaml": "\U0001f4cb", ".yml": "\U0001f4cb",
    ".sh": "\U0001f5a5\ufe0f", ".bat": "\U0001f5a5\ufe0f",
    ".zip": "\U0001f4e6", ".tar": "\U0001f4e6", ".gz": "\U0001f4e6",
    ".rar": "\U0001f4e6", ".7z": "\U0001f4e6",
    ".mp3": "\U0001f3b5", ".wav": "\U0001f3b5", ".flac": "\U0001f3b5",
    ".ogg": "\U0001f3b5", ".aac": "\U0001f3b5",
    ".mp4": "\U0001f3ac", ".mkv": "\U0001f3ac", ".avi": "\U0001f3ac",
    ".mov": "\U0001f3ac", ".webm": "\U0001f3ac",
    ".db": "\U0001f5c4\ufe0f", ".sqlite": "\U0001f5c4\ufe0f",
    ".sql": "\U0001f5c4\ufe0f",
    ".enc": "\U0001f510",
    ".exe": "\u26a1", ".deb": "\U0001f4e6", ".rpm": "\U0001f4e6",
    ".key": "\U0001f511", ".pem": "\U0001f511", ".crt": "\U0001f511",
}


def get_file_icon(filename):
    _, ext = os.path.splitext(filename.lower())
    return FILE_ICONS.get(ext, "\U0001f4c4")


def get_file_size_str(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def _cleanup_temp_files():
    global _temp_files
    for path in _temp_files:
        try:
            if os.path.exists(path):
                size = os.path.getsize(path)
                with open(path, "wb") as f:
                    f.write(b"\x00" * size)
                os.remove(path)
        except Exception:
            pass
    _temp_files.clear()


class FileRowWidget(QWidget):
    def __init__(self, filename, file_size, open_callback, parent=None):
        super().__init__(parent)
        self.filename = filename

        layout = QHBoxLayout()
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(12)

        icon_label = QLabel(get_file_icon(filename))
        icon_label.setFont(QFont("Segoe UI Emoji", 16))
        icon_label.setFixedWidth(30)
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        name_label = QLabel(filename)
        name_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        name_label.setObjectName("fileName")
        info_layout.addWidget(name_label)

        size_label = QLabel(get_file_size_str(file_size))
        size_label.setFont(QFont("Segoe UI", 9))
        size_label.setObjectName("fileSize")
        info_layout.addWidget(size_label)

        layout.addLayout(info_layout, 1)

        self.btn_open = QPushButton("Open")
        self.btn_open.setFixedSize(80, 32)
        self.btn_open.setCursor(Qt.PointingHandCursor)
        self.btn_open.setObjectName("rowOpenBtn")
        self.btn_open.clicked.connect(lambda: open_callback(filename))
        layout.addWidget(self.btn_open, 0)

        self.setLayout(layout)


class VaultGUI(QMainWindow):
    # Signal for thread-safe auto-lock from daemon
    auto_lock_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dead-Man Vault")
        self.resize(1050, 680)
        self.setMinimumSize(800, 520)
        self.unlocked = False
        self.decoy_mode = False

        # Connect auto-lock signal
        self.auto_lock_signal.connect(self._handle_auto_lock)
        set_auto_lock_callback(lambda: self.auto_lock_signal.emit())

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # -------- SIDEBAR --------
        sidebar_widget = QWidget()
        sidebar_widget.setObjectName("sidebar")
        sidebar_widget.setFixedWidth(250)
        sidebar = QVBoxLayout()
        sidebar.setContentsMargins(20, 24, 20, 24)
        sidebar.setSpacing(10)

        title = QLabel("\U0001f6e1\ufe0f  Dead-Man\n     Vault")
        title.setFont(QFont("Segoe UI", 17, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setObjectName("appTitle")
        sidebar.addWidget(title)
        sidebar.addSpacing(6)

        self.status = QLabel("\U0001f512  LOCKED")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.status.setObjectName("statusLabel")
        sidebar.addWidget(self.status)
        sidebar.addSpacing(6)

        self.btn_unlock = QPushButton("\U0001f513  Unlock Vault")
        self.btn_unlock.setCursor(Qt.PointingHandCursor)
        self.btn_unlock.setObjectName("sidebarBtn")
        self.btn_unlock.clicked.connect(self.unlock)
        sidebar.addWidget(self.btn_unlock)

        self.btn_lock = QPushButton("\U0001f512  Lock Vault")
        self.btn_lock.setCursor(Qt.PointingHandCursor)
        self.btn_lock.setObjectName("sidebarBtn")
        self.btn_lock.clicked.connect(self.lock)
        sidebar.addWidget(self.btn_lock)
        sidebar.addSpacing(4)

        # --- Environment Monitor Section ---
        monitor_header = QLabel("\u2699\ufe0f  Environment Guard")
        monitor_header.setFont(QFont("Segoe UI", 11, QFont.Bold))
        monitor_header.setAlignment(Qt.AlignCenter)
        monitor_header.setObjectName("monitorHeader")
        sidebar.addWidget(monitor_header)

        self.btn_monitor = QPushButton("\u25b6  Start Monitor")
        self.btn_monitor.setCursor(Qt.PointingHandCursor)
        self.btn_monitor.setObjectName("monitorBtn")
        self.btn_monitor.clicked.connect(self.toggle_monitor)
        sidebar.addWidget(self.btn_monitor)

        self.monitor_status = QLabel("Monitor: Stopped")
        self.monitor_status.setAlignment(Qt.AlignCenter)
        self.monitor_status.setFont(QFont("Segoe UI", 9))
        self.monitor_status.setObjectName("monitorStatus")
        sidebar.addWidget(self.monitor_status)

        # --- Trigger Status Indicators ---
        self.wifi_indicator = QLabel("\u26aa  WiFi: —")
        self.wifi_indicator.setFont(QFont("Segoe UI", 10))
        self.wifi_indicator.setObjectName("triggerLabel")
        sidebar.addWidget(self.wifi_indicator)

        self.usb_indicator = QLabel("\u26aa  USB: —")
        self.usb_indicator.setFont(QFont("Segoe UI", 10))
        self.usb_indicator.setObjectName("triggerLabel")
        sidebar.addWidget(self.usb_indicator)

        self.bt_indicator = QLabel("\u26aa  Bluetooth: —")
        self.bt_indicator.setFont(QFont("Segoe UI", 10))
        self.bt_indicator.setObjectName("triggerLabel")
        sidebar.addWidget(self.bt_indicator)

        sidebar.addStretch()

        theme_label = QLabel("Theme")
        theme_label.setFont(QFont("Segoe UI", 10))
        theme_label.setAlignment(Qt.AlignCenter)
        sidebar.addWidget(theme_label)

        self.theme = QComboBox()
        self.theme.addItems(["Dark", "Light"])
        self.theme.currentTextChanged.connect(self.apply_theme)
        sidebar.addWidget(self.theme)

        sidebar_widget.setLayout(sidebar)

        # -------- CONTENT AREA --------
        content_widget = QWidget()
        content_widget.setObjectName("content")
        content = QVBoxLayout()
        content.setContentsMargins(24, 24, 24, 24)
        content.setSpacing(14)

        header = QHBoxLayout()
        files_title = QLabel("\U0001f4c1  Vault Files")
        files_title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        files_title.setObjectName("sectionTitle")
        header.addWidget(files_title)
        header.addStretch()

        self.file_count = QLabel("0 files")
        self.file_count.setFont(QFont("Segoe UI", 11))
        self.file_count.setObjectName("fileCount")
        header.addWidget(self.file_count)
        content.addLayout(header)

        # Info banner
        self.info_banner = QLabel(
            "\U0001f512  Vault is locked. Unlock with Google Authenticator to view files."
        )
        self.info_banner.setFont(QFont("Segoe UI", 10))
        self.info_banner.setAlignment(Qt.AlignCenter)
        self.info_banner.setObjectName("infoBanner")
        self.info_banner.setWordWrap(True)
        content.addWidget(self.info_banner)

        self.file_list = QListWidget()
        self.file_list.setObjectName("fileList")
        self.file_list.setSpacing(3)
        content.addWidget(self.file_list)

        action_row = QHBoxLayout()
        action_row.setSpacing(12)

        self.btn_add = QPushButton("\uff0b  Add File")
        self.btn_add.setCursor(Qt.PointingHandCursor)
        self.btn_add.setObjectName("actionBtn")
        self.btn_add.clicked.connect(self.add_file)
        action_row.addWidget(self.btn_add)

        self.btn_delete = QPushButton("\U0001f5d1  Delete Selected")
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.setObjectName("dangerBtn")
        self.btn_delete.clicked.connect(self.delete_file)
        action_row.addWidget(self.btn_delete)
        action_row.addStretch()
        content.addLayout(action_row)

        content_widget.setLayout(content)

        root.addWidget(sidebar_widget)
        root.addWidget(content_widget, 1)
        central.setLayout(root)

        # Timer to refresh trigger indicators
        self.env_timer = QTimer()
        self.env_timer.timeout.connect(self._refresh_env_indicators)
        self.env_timer.start(3000)  # every 3 seconds

        # Session timeout timer
        self.session_timer = QTimer()
        self.session_timer.setSingleShot(True)
        self.session_timer.timeout.connect(self._session_timeout)

        self.refresh_files()
        self.update_ui()
        self.apply_theme("Dark")

    def update_ui(self):
        is_active = self.unlocked or self.decoy_mode
        self.file_list.setEnabled(is_active)
        self.file_list.setVisible(is_active)
        self.info_banner.setVisible(not is_active)
        self.btn_add.setEnabled(self.unlocked and not self.decoy_mode)
        self.btn_delete.setEnabled(self.unlocked and not self.decoy_mode)
        if not is_active:
            self.file_list.clear()
            self.file_count.setText("0 files")

    def refresh_files(self):
        self.file_list.clear()
        if not self.unlocked:
            return
        files = get_cached_files()
        count = len(files)
        self.file_count.setText(f"{count} file{'s' if count != 1 else ''}")
        for name, size in sorted(files, key=lambda x: x[0]):
            row_widget = FileRowWidget(name, size, self.open_file_external)
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 54))
            self.file_list.addItem(item)
            self.file_list.setItemWidget(item, row_widget)

    def add_file(self):
        if not self.unlocked:
            return
        dialog = QFileDialog(self, "Select File")
        dialog.setFileMode(QFileDialog.ExistingFile)
        if dialog.exec_():
            paths = dialog.selectedFiles()
            if not paths:
                return
            path = paths[0]
            try:
                name = add_file_to_vault(path)
                if name:
                    log_file_op("ADD", name)
                    self.refresh_files()
            except Exception as e:
                log_error("add_file", str(e))
                QMessageBox.warning(self, "Error", f"Failed to add file:\n{e}")

    def delete_file(self):
        if not self.unlocked:
            return
        item = self.file_list.currentItem()
        if not item:
            return
        widget = self.file_list.itemWidget(item)
        if not widget:
            return
        filename = widget.filename
        confirm = QMessageBox.question(
            self, "Confirm Delete",
            f'Delete "{filename}"?\nThis will permanently remove the encrypted file.',
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm == QMessageBox.Yes:
            try:
                delete_file_from_vault(filename)
                log_file_op("DELETE", filename)
                self.refresh_files()
            except Exception as e:
                log_error("delete_file", str(e))
                QMessageBox.warning(self, "Error", f"Failed to delete file:\n{e}")

    def _show_decoy_files(self):
        self.file_list.clear()
        files = get_decoy_files()
        count = len(files)
        self.file_count.setText(f"{count} file{'s' if count != 1 else ''}")
        for f in files:
            filepath = os.path.join(DECOY_PATH, f)
            try:
                size = os.path.getsize(filepath)
            except Exception:
                size = 0
            row_widget = FileRowWidget(f, size, self.open_file_external)
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 54))
            self.file_list.addItem(item)
            self.file_list.setItemWidget(item, row_widget)

    def open_file_external(self, filename):
        if not self.unlocked and not self.decoy_mode:
            return
        log_file_op("OPEN", filename)

        if self.decoy_mode:
            path = os.path.abspath(os.path.join(DECOY_PATH, filename))
            self._launch_file(path)
            return

        data = get_cached_file_data(filename)
        if data is None:
            QMessageBox.warning(self, "Error", f"File not found in vault: {filename}")
            return

        try:
            _, ext = os.path.splitext(filename)
            tmp = tempfile.NamedTemporaryFile(
                prefix="vault_", suffix=ext, delete=False
            )
            tmp.write(data)
            tmp.close()
            _temp_files.append(tmp.name)
            self._launch_file(tmp.name)

            def _delayed_cleanup(path):
                import time
                time.sleep(30)
                try:
                    if os.path.exists(path):
                        size = os.path.getsize(path)
                        with open(path, "wb") as f:
                            f.write(b"\x00" * size)
                        os.remove(path)
                except Exception:
                    pass

            t = threading.Thread(target=_delayed_cleanup, args=(tmp.name,), daemon=True)
            t.start()
        except Exception as e:
            log_error("open_file", str(e))
            QMessageBox.warning(self, "Error", f"Failed to open file:\n{e}")

    def _launch_file(self, path):
        try:
            if sys.platform.startswith("linux"):
                subprocess.Popen(["xdg-open", path])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                os.startfile(path)
        except Exception as e:
            log_error("launch_file", str(e))
            QMessageBox.warning(self, "Error", f"Failed to open file:\n{e}")

    # ------ VAULT CONTROL ------
    def _start_session_timer(self):
        """Start the session timeout countdown."""
        if SESSION_TIMEOUT_MINUTES > 0:
            ms = SESSION_TIMEOUT_MINUTES * 60 * 1000
            self.session_timer.start(ms)
            log_event(f"Session timer started — {SESSION_TIMEOUT_MINUTES} min timeout")

    def _stop_session_timer(self):
        """Stop the session timeout countdown."""
        if self.session_timer.isActive():
            self.session_timer.stop()

    def _session_timeout(self):
        """Called when session timeout expires — auto-lock."""
        if self.unlocked or self.decoy_mode:
            log_event(f"Session timeout ({SESSION_TIMEOUT_MINUTES} min) — auto-locking")
            self.lock()
            self.status.setText("\u23f0  SESSION EXPIRED")

    def unlock(self):
        # Check if vault was self-destructed
        if is_self_destructed():
            QMessageBox.critical(
                self, "Vault Destroyed",
                "\U0001f4a5 This vault has been permanently destroyed\n"
                "after too many failed authentication attempts.\n\n"
                "All encrypted data and keys have been deleted."
            )
            self.status.setText("\U0001f4a5  DESTROYED")
            return

        failed = get_failed_attempts()
        remaining = MAX_FAILED_ATTEMPTS - failed

        prompt = "\U0001f512 Enter Google Authenticator code\n(or panic PIN):"
        if failed > 0:
            prompt += f"\n\n\u26a0\ufe0f {failed} failed attempt(s) — {remaining} remaining"

        code, ok = QInputDialog.getText(
            self, "Authentication Required", prompt, QLineEdit.Password,
        )
        if not ok or not code:
            return

        result = authenticate(code)

        if result == "DESTROYED":
            QMessageBox.critical(
                self, "SELF-DESTRUCT ACTIVATED",
                "\U0001f4a5 Maximum failed attempts reached!\n\n"
                "All vault data, encryption keys, and secrets\n"
                "have been PERMANENTLY DESTROYED.\n\n"
                "This action cannot be undone."
            )
            self.status.setText("\U0001f4a5  DESTROYED")
            self.btn_unlock.setEnabled(False)
            log_event("SELF-DESTRUCT — vault permanently destroyed")
            return

        if result == "REAL":
            # Require an environment trigger (WiFi OR USB OR Bluetooth) in addition to TOTP
            try:
                env = get_environment_status()
                w = env.get("wifi")
                u = env.get("usb")
                b = env.get("bluetooth")
            except Exception:
                w = u = b = None

            # Only allow unlock if at least one trigger reports explicitly True
            if not (w is True or u is True or b is True):
                # Do not unlock; inform user and log
                QMessageBox.warning(
                    self, "Environment Unsafe",
                    "Vault requires an active environment trigger in addition to the Authenticator.\n"
                    "Please ensure WiFi, USB key, or paired Bluetooth device is present and try again."
                )
                log_event("Unlock blocked: TOTP valid but no environment trigger present")
                failed = get_failed_attempts()
                remaining = MAX_FAILED_ATTEMPTS - failed
                self.status.setText(f"\u274c  FAILED ({remaining} left)")
                return

            # Environment is safe — proceed to unlock
            unhide()
            unlock_vault()
            self.unlocked = True
            self.status.setText("\U0001f7e2  UNLOCKED")
            log_event("Vault unlocked via TOTP authentication")
            self._start_session_timer()
        elif result == "DECOY":
            load_decoy()
            self.decoy_mode = True
            self.status.setText("\U0001f7e1  UNLOCKED")
            log_event("Decoy mode activated via panic PIN")
            self._show_decoy_files()
            self._start_session_timer()
            self.update_ui()
            return
        else:
            failed = get_failed_attempts()
            remaining = MAX_FAILED_ATTEMPTS - failed
            self.status.setText(f"\u274c  FAILED ({remaining} left)")
            log_event(f"Auth failed — {remaining} attempts remaining before self-destruct")
            return

        self.refresh_files()
        self.update_ui()

    def lock(self):
        self._stop_session_timer()
        if not self.decoy_mode:
            lock_vault()
            hide()
        _cleanup_temp_files()
        self.unlocked = False
        self.decoy_mode = False
        self.status.setText("\U0001f512  LOCKED")
        log_event("Vault locked — RAM wiped, temp files cleaned")
        self.update_ui()

    def _handle_auto_lock(self):
        """Called by daemon (via signal) when environment becomes unsafe or screen locked."""
        self._stop_session_timer()
        _cleanup_temp_files()
        self.unlocked = False
        self.decoy_mode = False
        self.status.setText("\U0001f534  AUTO-LOCKED")
        log_event("Vault AUTO-LOCKED by environment monitor")
        self.update_ui()

    # ------ MONITOR ------
    def toggle_monitor(self):
        if is_running():
            stop_background()
            self.btn_monitor.setText("\u25b6  Start Monitor")
            self.monitor_status.setText("Monitor: Stopped")
            self.wifi_indicator.setText("\u26aa  WiFi: —")
            self.usb_indicator.setText("\u26aa  USB: —")
            self.bt_indicator.setText("\u26aa  Bluetooth: —")
            log_event("Environment monitor stopped")
        else:
            start_background()
            self.btn_monitor.setText("\u23f9  Stop Monitor")
            self.monitor_status.setText("Monitor: Active")
            log_event("Environment monitor started (guard mode)")

    def _refresh_env_indicators(self):
        """Update the trigger status indicators in the sidebar."""
        if not is_running():
            return
        try:
            status = get_environment_status()
            w = status.get("wifi")
            u = status.get("usb")
            b = status.get("bluetooth")

            self.wifi_indicator.setText(
                f"\U0001f7e2  WiFi: Safe" if w else
                f"\U0001f534  WiFi: Unsafe" if w is False else
                "\u26aa  WiFi: —"
            )
            self.usb_indicator.setText(
                f"\U0001f7e2  USB: Connected" if u else
                f"\U0001f534  USB: Missing" if u is False else
                "\u26aa  USB: —"
            )
            self.bt_indicator.setText(
                f"\U0001f7e2  BT: Near" if b else
                f"\U0001f534  BT: Away" if b is False else
                "\u26aa  BT: —"
            )
        except Exception:
            pass

    # ------ THEMES ------
    def apply_theme(self, mode):
        if mode == "Dark":
            self.setStyleSheet(DARK_THEME)
        elif mode == "Light":
            self.setStyleSheet(LIGHT_THEME)
        else:
            self.setStyleSheet("")

    def closeEvent(self, event):
        if self.unlocked:
            lock_vault()
        _cleanup_temp_files()
        event.accept()


# =============================================
# STYLESHEETS
# =============================================

DARK_THEME = """
* { font-family: 'Segoe UI', 'Ubuntu', Arial, sans-serif; }
QMainWindow { background: #0f172a; }
#sidebar { background: #1e293b; border-right: 1px solid #334155; }
#appTitle { color: #38bdf8; }
#statusLabel { color: #94a3b8; padding: 10px; background: #0f172a; border-radius: 10px; }
#sidebarBtn { background: #334155; color: #e2e8f0; padding: 12px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#sidebarBtn:hover { background: #475569; }
#monitorHeader { color: #64748b; padding-top: 4px; }
#monitorBtn { background: #1d4ed8; color: white; padding: 10px; border: none; border-radius: 10px; font-size: 12px; font-weight: 600; }
#monitorBtn:hover { background: #2563eb; }
#monitorStatus { color: #64748b; font-size: 10px; }
#triggerLabel { color: #94a3b8; padding: 2px 8px; }
QComboBox { background: #334155; color: #e2e8f0; padding: 8px; border-radius: 8px; border: 1px solid #475569; }
QComboBox::drop-down { border: none; }
#content { background: #0f172a; }
#sectionTitle { color: #f1f5f9; }
#fileCount { color: #64748b; }
#infoBanner { color: #64748b; padding: 40px 20px; background: #1e293b; border-radius: 12px; border: 1px dashed #334155; }
#fileList { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 6px; color: #e2e8f0; }
#fileList::item { background: #0f172a; border-radius: 8px; margin: 2px 0px; }
#fileList::item:selected { background: #1e3a5f; border: 1px solid #38bdf8; }
#fileList::item:hover { background: #1a2744; }
QLabel { color: #cbd5e1; }
#fileName { color: #f1f5f9; }
#fileSize { color: #64748b; }
#rowOpenBtn { background: #0ea5e9; color: white; border: none; border-radius: 8px; font-size: 11px; font-weight: 600; padding: 6px 14px; }
#rowOpenBtn:hover { background: #38bdf8; }
#actionBtn { background: #22c55e; color: white; padding: 10px 22px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#actionBtn:hover { background: #16a34a; }
#actionBtn:disabled { background: #1e293b; color: #475569; }
#dangerBtn { background: #ef4444; color: white; padding: 10px 22px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#dangerBtn:hover { background: #dc2626; }
#dangerBtn:disabled { background: #1e293b; color: #475569; }
QDialog { background: #1e293b; color: #e2e8f0; }
QDialog QLabel { color: #e2e8f0; }
QDialog QPushButton { background: #334155; color: #e2e8f0; padding: 10px; border: none; border-radius: 8px; font-weight: 600; }
QDialog QPushButton:hover { background: #475569; }
QDialog QLineEdit { background: #0f172a; color: #38bdf8; border: 1px solid #334155; border-radius: 6px; padding: 8px; }
"""

LIGHT_THEME = """
* { font-family: 'Segoe UI', 'Ubuntu', Arial, sans-serif; }
QMainWindow { background: #f8fafc; }
#sidebar { background: #e2e8f0; border-right: 1px solid #cbd5e1; }
#appTitle { color: #0284c7; }
#statusLabel { color: #475569; padding: 10px; background: #f1f5f9; border-radius: 10px; }
#sidebarBtn { background: #cbd5e1; color: #1e293b; padding: 12px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#sidebarBtn:hover { background: #94a3b8; }
#monitorHeader { color: #64748b; padding-top: 4px; }
#monitorBtn { background: #3b82f6; color: white; padding: 10px; border: none; border-radius: 10px; font-size: 12px; font-weight: 600; }
#monitorBtn:hover { background: #2563eb; }
#monitorStatus { color: #64748b; font-size: 10px; }
#triggerLabel { color: #475569; padding: 2px 8px; }
QComboBox { background: #f1f5f9; color: #1e293b; padding: 8px; border-radius: 8px; border: 1px solid #cbd5e1; }
#content { background: #f8fafc; }
#sectionTitle { color: #0f172a; }
#fileCount { color: #64748b; }
#infoBanner { color: #94a3b8; padding: 40px 20px; background: #f1f5f9; border-radius: 12px; border: 1px dashed #cbd5e1; }
#fileList { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 6px; color: #1e293b; }
#fileList::item { background: #f8fafc; border-radius: 8px; margin: 2px 0px; }
#fileList::item:selected { background: #dbeafe; border: 1px solid #3b82f6; }
#fileList::item:hover { background: #eff6ff; }
QLabel { color: #334155; }
#fileName { color: #0f172a; }
#fileSize { color: #94a3b8; }
#rowOpenBtn { background: #3b82f6; color: white; border: none; border-radius: 8px; font-size: 11px; font-weight: 600; padding: 6px 14px; }
#rowOpenBtn:hover { background: #2563eb; }
#actionBtn { background: #22c55e; color: white; padding: 10px 22px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#actionBtn:hover { background: #16a34a; }
#actionBtn:disabled { background: #e2e8f0; color: #94a3b8; }
#dangerBtn { background: #ef4444; color: white; padding: 10px 22px; border: none; border-radius: 10px; font-size: 13px; font-weight: 600; }
#dangerBtn:hover { background: #dc2626; }
#dangerBtn:disabled { background: #e2e8f0; color: #94a3b8; }
QDialog { background: #f8fafc; color: #1e293b; }
QDialog QPushButton { background: #e2e8f0; color: #1e293b; padding: 10px; border: none; border-radius: 8px; font-weight: 600; }
QDialog QPushButton:hover { background: #cbd5e1; }
QDialog QLineEdit { background: white; color: #0284c7; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; }
"""


def start_gui():
    app = QApplication(sys.argv)
    window = VaultGUI()
    window.show()
    sys.exit(app.exec_())
