import os
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

APP_NAME = "PyKeepAwake"
LOCAL_APP = Path(os.getenv('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / APP_NAME
LOCAL_APP.mkdir(parents=True, exist_ok=True)
CONFIG_PATH = LOCAL_APP / "config.json"
LOG_PATH = LOCAL_APP / "pykeepawake.log"

DEFAULT_CONFIG = {
    "mode": "execution",   # execution | nudge | hybrid
    "interval_seconds": 30,
    "idle_nudge_seconds": 300,    # 5 minutes idle before nudging
    "nudge_method": "mouse",      # mouse | shift
    "random_jitter_pct": 10,      # +/- percentage
    "battery_disable_nudge_pct": 30,
    "whitelist_foreground": [],   # e.g. ["EXCEL.EXE", "WINWORD.EXE"]
    "blacklist_foreground": [],   # apps to never nudge in (e.g. full-screen)
    "run_on_login": False,
    "send_away_mode_on_ac": True
}

# logger
logger = logging.getLogger(APP_NAME)
logger.setLevel(logging.INFO)
_handler = RotatingFileHandler(LOG_PATH, maxBytes=200_000, backupCount=3, encoding='utf-8')
_formatter = logging.Formatter('%(asctime)s %(levelname)s: %(message)s')
_handler.setFormatter(_formatter)
if not any(isinstance(h, RotatingFileHandler) and getattr(h, 'baseFilename', None) == str(LOG_PATH) for h in logger.handlers):
    logger.addHandler(_handler)


def load_config():
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            merged = DEFAULT_CONFIG.copy()
            merged.update(cfg)
            return merged
        except Exception:
            logger.exception("Failed to load config; using defaults")
            return DEFAULT_CONFIG.copy()
    else:
        save_config(DEFAULT_CONFIG.copy())
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        logger.exception("Failed to save config")
