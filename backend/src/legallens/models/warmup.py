"""Load the search models at sign-in in the desktop app (DT-4.6), so the first question doesn't wait for them."""

import logging
import threading
import time

from legallens.config import Settings
from legallens.models.embedder import get_embedder
from legallens.models.reranker import get_reranker

log = logging.getLogger("legallens.warmup")

_running = threading.Lock()


def _load(settings: Settings) -> None:
    started = time.monotonic()
    try:
        # One small call each: the first one on the Mac's GPU is slow too, not only reading the files.
        get_embedder(settings).embed(["warm up"])
        get_reranker(settings).score("warm up", ["warm up"])
        log.info("search_models_loaded", extra={"duration_ms": round((time.monotonic() - started) * 1000)})
    except Exception as exc:  # the first question tries again and says what is wrong
        log.warning("search_models_not_loaded", extra={"error_type": type(exc).__name__})
    finally:
        _running.release()


def start(settings: Settings) -> None:
    """Returns at once. Only the desktop app does this: it has one lawyer, who is about to use the models."""
    if settings.app_mode != "desktop" or settings.embedder != "bge-m3" or not _running.acquire(blocking=False):
        return
    threading.Thread(target=_load, args=(settings,), name="legallens-warmup", daemon=True).start()
