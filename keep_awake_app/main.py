import threading

from .settings import logger, APP_NAME, load_config
from . import state
from .worker import worker_loop
from .tray import run_tray


def main():
    logger.info("Starting %s", APP_NAME)
    # load config
    state.cfg = load_config()

    # start worker thread
    t = threading.Thread(target=worker_loop, daemon=True)
    t.start()

    # start tray UI (blocking)
    try:
        run_tray()
    except KeyboardInterrupt:
        logger.info("Interrupted; exiting")
    finally:
        logger.info("Stopping worker")
        state.running = False
        t.join(timeout=3)
        logger.info("Exited")
