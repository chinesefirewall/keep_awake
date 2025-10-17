# PyKeepAwake

Minimal Windows tray utility to keep your PC awake. It can safely prevent system sleep using the Windows Execution State API, and optionally send tiny, infrequent input "nudges" (mouse jitter or Shift tap) when you've been idle for a while.

Features
- Prevent sleep using SetThreadExecutionState (safe, recommended)
- Optional input nudge using SendInput (off by default)
- Idle detection via GetLastInputInfo
- Battery-aware: disable nudges under a battery threshold
- App-aware: whitelist/blacklist foreground processes
- Tray UI (pystray) with quick toggles
- Settings window (Tkinter) for easy configuration
- JSON config stored in %LOCALAPPDATA%/PyKeepAwake/config.json
- Rotating log file in %LOCALAPPDATA%/PyKeepAwake/pykeepawake.log

Requirements
- Windows 10/11
- Python 3.9+
- pip install pystray pillow

Quick start
- Clone this repo
- Install deps: pip install -r requirements.txt (or pip install pystray pillow)
- Run: python keep_awake.py

Note: keep_awake.py is a thin wrapper that delegates to the modular implementation under keep_awake_app/.

Configuration
The app creates and reads a JSON config at:
%LOCALAPPDATA%/PyKeepAwake/config.json

Settings (with defaults):
- mode: "execution" | "nudge" | "hybrid" (default: "execution")
- interval_seconds: 30 — base interval for asserting execution state
- idle_nudge_seconds: 300 — idle time before a nudge is sent in nudge/hybrid modes
- nudge_method: "mouse" | "shift" — how to nudge
- random_jitter_pct: 10 — randomize the interval by ±this percent
- battery_disable_nudge_pct: 30 — do not nudge below this battery percentage
- whitelist_foreground: [] — if non-empty, only nudge when the foreground process is in this list
- blacklist_foreground: [] — never nudge when the foreground process is in this list
- run_on_login: false — toggle from the tray to register/unregister run at login
- send_away_mode_on_ac: true — use away mode when on AC power

Tray usage
- Right-click the tray icon to open the menu
- Toggle Enable/Disable to pause/resume
- Settings... to configure options in a simple window (mode, intervals, nudge method, battery threshold, app lists)
- Switch modes: Execution, Nudge, or Hybrid (you'll be asked to confirm when enabling nudges)
- Tray tooltip shows the last time a nudge was sent
- Toggle Run at login
- Open config folder to edit config.json directly
- Exit to quit the app

Project structure
- keep_awake.py — entry wrapper (backward compatibility)
- keep_awake_app/
  - __init__.py — package marker
  - settings.py — constants, paths, logging, load/save config
  - state.py — shared runtime state (cfg, running, locks)
  - winapi.py — Windows ctypes bindings and system helpers (sleep prevention, input, power, foreground process)
  - worker.py — policy checks and background loop
  - tray.py — tray icon, menu, and run-on-login
  - main.py — orchestrates startup/shutdown

Development
- Run: python keep_awake.py
- Logs: %LOCALAPPDATA%/PyKeepAwake/pykeepawake.log
- Code style: small modules oriented around clear responsibilities
- Notes: This project uses direct Win32 APIs via ctypes; it’s Windows-only.

Packaging (optional)
You can create a single-file executable with PyInstaller after testing:
pyinstaller --onefile --name PyKeepAwake keep_awake.py

Caveats
- Use Execution mode for legitimate prevention of sleep. Do not use nudges to bypass activity monitoring.