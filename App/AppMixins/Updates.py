import contextlib
import os
import re
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk
import shutil
import subprocess
from urllib.parse import unquote, urlparse
from Config import (
    DOWNLOADLAST_URL,
    TEMP_DIR
)
from VersionManager import (
    check_for_update,
    get_update_page_url,
)
from Platform import IS_WINDOWS, detached_process_kwargs, linux_package_format
from i18n import t
from ScrollingButton import ScrollingButton


class UpdatesMixin:

    def check_version_mismatch(self):

        info = check_for_update()

        local_display = info["local_display_version"]
        remote_display = info["remote_display_version"]
        remote_numeric = info["remote_version"]
        remote_type = info["remote_type"]

        if self.debug:
            self.log(f"Info version:\nLocal version: {local_display}\nRemote version: {remote_display}", "debug")
            return

        self.log("Checking for updates...", "info")

        if remote_numeric.startswith("Error"):
            self.log(f"Unable to check for updates: {remote_numeric}", "error")
            self.root.after(0, self._remove_update_toolbar_entry)
            self.root.after(0, self._hide_update_button)
            return

        if info["update_available"]:
            self.log(f"Update available: {local_display} -> {remote_display} ({DOWNLOADLAST_URL})", "info")
            self._update_download_url = info.get("download_url", "")
            self.root.after(
                0,
                lambda: self._add_update_toolbar_entry(remote_display, remote_type),
            )
        else:
            self.log(f"Launcher up to date ({local_display})", "info")
            self.root.after(0, self._remove_update_toolbar_entry)
            self.root.after(0, self._hide_update_button)

    def _hide_update_button(self):
        with contextlib.suppress(Exception):
            self.update_btn.pack_forget()

    def _add_update_toolbar_entry(self, remote_version, remote_type):
        self._set_notification(
            "update",
            t("toolbar.notification.update"),
            lambda: self._show_update_popup(remote_version, remote_type),
        )

        if self._ui_ready:
            self._show_update_popup(remote_version, remote_type)
        else:
            self._pending_update_version = (remote_version, remote_type)

    def _show_update_popup(self, remote_version, remote_type):

        update_popup_messages = {
            "release": t("update.popup_message.release"),
            "hotfix": t("update.popup_message.hotfix"),
            "beta": t("update.popup_message.beta"),
        }
        update_popup_message_default = t("update.popup_message.default")

        message_template = update_popup_messages.get(remote_type.lower(), update_popup_message_default)
        message = message_template.format(a=remote_version)

        popup = tk.Toplevel(self.root)
        popup.title(t("update.update_info.title"))
        popup.iconphoto(False, self.large_icon, self.small_icon)
        popup.resizable(False, False)
        popup.transient(self.root)

        tk.Label(
            popup,
            text=message,
            justify="center"
        ).pack(pady=(15, 10), padx=15)

        btn_frame = tk.Frame(popup)
        btn_frame.pack(pady=(0, 15), anchor="s", side="bottom")

        def on_yes():
            self._start_auto_update(remote_version)
            popup.destroy()

        def on_no():
            popup.destroy()

        ScrollingButton(btn_frame, text=t("update.update_info.button.yes"), width=25, command=on_yes).pack(side="right", padx=(5, 25))
        ScrollingButton(btn_frame, text=t("update.update_info.button.no"), width=15, command=on_no).pack(side="right", padx=(25, 5))

        popup.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (popup.winfo_width() // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

    def _remove_update_toolbar_entry(self):
        self._clear_notification("update")

    def _start_auto_update(self, remote_display):
        if self._updating:
            return
        url = self._update_download_url
        if not url:
            webbrowser.open(get_update_page_url())
            return
        if self._minecraft_running():
            messagebox.showwarning(t("update.update_info.title"), t("update.update_info.minecraft_running"))
            return

        self._updating = True
        self._cancel_update.clear()
        self._hide_all_windows()
        self._build_update_window(remote_display)
        threading.Thread(target=self._download_installer, args=(url,), daemon=True).start()

    def _build_update_window(self, remote_display):
        win = tk.Toplevel(self.root)
        win.title(t("update.update_window.title"))
        win.iconphoto(False, self.large_icon, self.small_icon)
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self._cancel_auto_update)

        tk.Label(win, text=t("update.update_window.label.detail").format(a=remote_display)).pack(pady=(15, 5), padx=20)
        self._update_bar = ttk.Progressbar(win, length=300, mode="determinate", maximum=100)
        self._update_bar.pack(padx=20)
        self._update_status = tk.Label(win, text=t("update.update_window.label.starting"))
        self._update_status.pack(pady=5)
        ScrollingButton(win, text=t("update.update_window.button.cancel"), width=12, command=self._cancel_auto_update).pack(pady=(5, 15))

        win.update_idletasks()
        x = (win.winfo_screenwidth() - win.winfo_width()) // 2
        y = (win.winfo_screenheight() - win.winfo_height()) // 2
        win.geometry(f"+{x}+{y}")
        self._update_win = win

    def _download_installer(self, url):
        try:
            with self._http.get(url, stream=True, timeout=15) as r:
                r.raise_for_status()
                total = int(r.headers.get("Content-Length", 0))
                name = None
                cd = r.headers.get("Content-Disposition", "")
                match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', cd, re.IGNORECASE)
                if match:
                    name = unquote(match.group(1)).strip()
                if not name:
                    name = Path(unquote(urlparse(r.url).path)).name
                name = Path(name).name
                allowed_suffixes = (".exe",) if IS_WINDOWS else (".deb", ".rpm")
                if Path(name).suffix.lower() not in allowed_suffixes:
                    name = "MiniCube-Setup" + (".exe" if IS_WINDOWS else f".{linux_package_format()}")
                TEMP_DIR.mkdir(parents=True, exist_ok=True)
                dest = TEMP_DIR / name
                done, last_ui = 0, 0.0
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=64 * 1024):
                        if self._cancel_update.is_set():
                            shutil.rmtree(TEMP_DIR, ignore_errors=True)
                            return
                        f.write(chunk)
                        done += len(chunk)
                        now = time.monotonic()
                        if now - last_ui > 0.1:
                            last_ui = now
                            self.root.after(0, self._set_update_progress, done, total)
            self.root.after(0, self._finish_auto_update, dest)
        except Exception as e:
            shutil.rmtree(TEMP_DIR, ignore_errors=True)
            if not self._cancel_update.is_set():
                self.root.after(0, self._on_update_failed, str(e))

    def _set_update_progress(self, done, total):
        if not (self._update_win and self._update_win.winfo_exists()):
            return
        mb = done / 1048576
        if total:
            pct = done * 100 / total
            self._update_bar["value"] = pct
            self._update_status.config(text=f"{mb:.1f} / {total / 1048576:.1f} MB ({pct:.0f}%)")
        else:
            self._update_status.config(text=f"{mb:.1f} MB")

    def _close_update_window(self):
        with contextlib.suppress(Exception):
            if self._update_win:
                self._update_win.destroy()
        self._update_win = None

    def _cancel_auto_update(self):
        self._cancel_update.set()
        self._close_update_window()
        self._updating = False
        self._restore_all_windows()
        self.update_progress(t("progress_label.update_cancel"))

    def _on_update_failed(self, error):
        self._close_update_window()
        self._updating = False
        self._restore_all_windows()
        self.log(f"Update download failed: {error}", "error")
        if messagebox.askyesno(
            t("update.update_failed.title"),
            t("update.update_failed.detail").format(a=error),
        ):
            webbrowser.open(get_update_page_url())

    def _finish_auto_update(self, installer: Path):
        self._update_status.config(text=t("update.update_window.label.launching"))
        self._update_win.update_idletasks()
        self.log(f"Launching installer: {installer}", "info")

        self._shutdown_app()

        try:
            if IS_WINDOWS:
                import ctypes
                rc = ctypes.windll.shell32.ShellExecuteW(
                    None, "open", str(installer), "--update", str(installer.parent), 1
                )
                launched = rc > 32
            else:
                updater = Path("/usr/bin/minicube-update")
                command = [str(updater)] if updater.is_file() else ["xdg-open"]
                subprocess.Popen(
                    [*command, str(installer)],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    **detached_process_kwargs(),
                )
                launched = True
        except Exception:
            launched = False
        if not launched:
            webbrowser.open(get_update_page_url())

        os._exit(0)