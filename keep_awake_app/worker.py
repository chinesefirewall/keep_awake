import time
import random

from .settings import logger
from . import state
from .winapi import (
    ms_since_last_input,
    is_on_ac_power,
    prevent_sleep,
    get_battery_percent,
    get_foreground_process_name,
    send_mouse_jitter,
    send_shift_tap,
)


def should_nudge_due_to_policy() -> bool:
    cfg = state.cfg or {}
    # battery check
    battery = get_battery_percent()
    if battery is not None:
        thresh = cfg.get("battery_disable_nudge_pct", 30)
        if battery < thresh:
            logger.info("Battery %s%% < threshold %s%% -> skipping nudges", battery, thresh)
            return False
    # foreground app whitelist/blacklist
    fg = get_foreground_process_name()
    if fg:
        black = [x.upper() for x in (cfg.get("blacklist_foreground", []) or [])]
        white = [x.upper() for x in (cfg.get("whitelist_foreground", []) or [])]
        if black and fg in black:
            logger.info("Foreground %s is blacklisted -> skipping nudge", fg)
            return False
        if white and fg not in white:
            logger.info("Foreground %s not in whitelist -> skipping nudge", fg)
            return False
    return True


def worker_loop():
    logger.info("Worker started (mode=%s)", (state.cfg or {}).get("mode"))
    while state.running:
        try:
            cfg = state.cfg or {}
            # If disabled from tray, pause all activity (no prevent_sleep, no nudges)
            if not state.enabled:
                logger.debug("Worker paused (disabled from tray)")
                time.sleep(max(5, int(cfg.get("interval_seconds", 30))))
                continue

            # ensure we keep execution state
            on_ac = is_on_ac_power()
            prevent_sleep(on_ac)

            mode = cfg.get("mode", "execution")
            interval = max(5, int(cfg.get("interval_seconds", 30)))
            jitter_pct = float(cfg.get("random_jitter_pct", 0)) / 100.0
            jitter = (random.uniform(-jitter_pct, jitter_pct) * interval) if jitter_pct else 0.0
            sleep_interval = max(5, interval + jitter)

            if mode in ("nudge", "hybrid"):
                idle_ms = ms_since_last_input()
                idle_sec = idle_ms / 1000.0
                idle_thresh = max(10, int(cfg.get("idle_nudge_seconds", 300)))
                logger.debug("Idle seconds: %.1f (threshold %.1f)", idle_sec, idle_thresh)
                if idle_sec >= idle_thresh and should_nudge_due_to_policy():
                    method = cfg.get("nudge_method", "mouse")
                    logger.info("Idle threshold reached (%.1f s). Nudging (%s)", idle_sec, method)
                    if method == "mouse":
                        send_mouse_jitter()
                    else:
                        send_shift_tap()
                    try:
                        import time as _t
                        from . import state as _state
                        _state.last_nudge_at = _t.time()
                        # Update tooltip immediately if tray icon present
                        ic = getattr(_state, 'tray_icon', None)
                        if ic is not None:
                            try:
                                ic.title = f"PyKeepAwake — Last nudge: " + __import__('datetime').datetime.fromtimestamp(_state.last_nudge_at).strftime('%Y-%m-%d %H:%M:%S')
                            except Exception:
                                pass
                    except Exception:
                        logger.exception("Failed to record last_nudge_at")
                else:
                    logger.debug("No nudge needed now.")

            time.sleep(sleep_interval)
        except Exception:
            logger.exception("Exception in worker loop")
            time.sleep(5)
