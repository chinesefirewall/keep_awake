import os
import sys
import threading
import time

try:
    import pystray
    from PIL import Image, ImageDraw
except Exception:
    raise

# Lazy import tkinter in functions to avoid import at module load for environments without Tk

from .settings import APP_NAME, logger, LOCAL_APP, save_config
from . import state


def make_icon_image(mode_text: str = "OK"):
    # simple round icon with text
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((8, 8, 56, 56), fill=(0, 120, 215, 255))
    # optional: could draw text, but tiny; keep simple.
    return img


def on_toggle_enabled(icon, item):
    state.enabled = not state.enabled
    logger.info("Enabled toggled -> %s", state.enabled)
    if getattr(state, 'tray_icon', None):
        state.tray_icon.update_menu()


def set_mode_execution(icon, item):
    state.cfg["mode"] = "execution"
    save_config(state.cfg)
    logger.info("Mode set to execution")
    if getattr(state, 'tray_icon', None):
        state.tray_icon.update_menu()


def _confirm_nudge_mode(new_mode: str) -> bool:
    # Show explanatory confirmation dialog when enabling a mode that can send nudges.
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        msg = (
            "You're about to enable a mode that may gently simulate user activity (a tiny mouse move or a Shift key tap) "
            "when you've been idle for a while.\n\n"
            "This helps keep the PC awake, but it can also interfere with some apps. You can fine‑tune or turn this off in Settings.\n\n"
            f"Enable '{new_mode.title()}' mode now?"
        )
        ok = messagebox.askokcancel("Enable nudges?", msg, icon='info', default='cancel')
        root.destroy()
        return ok
    except Exception:
        logger.exception("Failed to show confirmation dialog; proceeding by default")
        return True


def set_mode_nudge(icon, item):
    if not _confirm_nudge_mode("nudge"):
        return
    state.cfg["mode"] = "nudge"
    save_config(state.cfg)
    logger.info("Mode set to nudge")
    if getattr(state, 'tray_icon', None):
        state.tray_icon.update_menu()


def set_mode_hybrid(icon, item):
    if not _confirm_nudge_mode("hybrid"):
        return
    state.cfg["mode"] = "hybrid"
    save_config(state.cfg)
    logger.info("Mode set to hybrid")
    if getattr(state, 'tray_icon', None):
        state.tray_icon.update_menu()


def do_exit(icon, item):
    logger.info("Exit requested from tray")
    state.running = False
    icon.stop()


def update_run_on_login(value: bool):
    try:
        import winreg
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            if value:
                exe = sys.executable if getattr(sys, 'frozen', False) else sys.argv[0]
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, f'"{exe}"')
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
        state.cfg['run_on_login'] = value
        save_config(state.cfg)
        logger.info("Run at login set -> %s", value)
    except Exception:
        logger.exception("Failed to update run-on-login")


def build_menu(icon):
    enabled_label = "Disable" if state.enabled else "Enable"
    return pystray.Menu(
        pystray.MenuItem(enabled_label, on_toggle_enabled),
        pystray.MenuItem("Settings...", lambda i, a: open_settings()),
        pystray.MenuItem("Mode: Execution", lambda i, a: set_mode_execution(i, a), checked=lambda item: (state.cfg or {}).get("mode") == "execution"),
        pystray.MenuItem("Mode: Nudge", lambda i, a: set_mode_nudge(i, a), checked=lambda item: (state.cfg or {}).get("mode") == "nudge"),
        pystray.MenuItem("Mode: Hybrid", lambda i, a: set_mode_hybrid(i, a), checked=lambda item: (state.cfg or {}).get("mode") == "hybrid"),
        pystray.MenuItem("Run at login", lambda i, a: update_run_on_login(not (state.cfg or {}).get("run_on_login", False)), checked=lambda item: (state.cfg or {}).get("run_on_login", False)),
        pystray.MenuItem("Open config folder", lambda i, a: os.startfile(LOCAL_APP)),
        pystray.MenuItem("Exit", do_exit)
    )


def _format_last_nudge() -> str:
    try:
        ts = getattr(state, 'last_nudge_at', None)
        if not ts:
            return "Last nudge: Never"
        from datetime import datetime
        dt = datetime.fromtimestamp(ts)
        return f"Last nudge: {dt.strftime('%Y-%m-%d %H:%M:%S')}"
    except Exception:
        return "Last nudge: Unknown"


def _update_icon_title(icon=None):
    ic = icon or getattr(state, 'tray_icon', None)
    if ic is not None:
        ic.title = f"{APP_NAME} — {_format_last_nudge()}"


def _start_title_updater(icon):
    def _loop():
        while state.running:
            try:
                _update_icon_title(icon)
            except Exception:
                pass
            time.sleep(30)
    th = threading.Thread(target=_loop, daemon=True)
    th.start()


def open_settings():
    # open Tkinter settings window in a separate thread
    def _launch():
        try:
            from .settings_ui import open_settings_window
            open_settings_window()
        except Exception:
            logger.exception("Failed to open Settings window")
    threading.Thread(target=_launch, daemon=True).start()


def run_tray():
    image = make_icon_image()
    icon = pystray.Icon(APP_NAME, image, APP_NAME, build_menu(None))

    def update_menu():
        icon.menu = build_menu(icon)

    icon.update_menu = update_menu  # monkeypatch
    state.tray_icon = icon
    _update_icon_title(icon)
    _start_title_updater(icon)
    icon.run()
