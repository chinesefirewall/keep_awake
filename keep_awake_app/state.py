import threading

# Shared runtime state
cfg = None  # loaded at startup
running = True
state_lock = threading.Lock()
enabled = True
tray_icon = None
last_nudge_at = None  # epoch seconds of last actual nudge (mouse/shift), or None if never
