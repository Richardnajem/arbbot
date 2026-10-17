"""Centralized error reporting (file + in-memory ring buffer).

This is used for two things:
- Keep a small, always-available list of recent errors to show in the UI
- Capture uncaught exceptions in threads/Qt callbacks
"""

from __future__ import annotations

import logging
import sys
import threading
import traceback
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Deque, List, Optional


@dataclass(frozen=True)
class ErrorEvent:
    ts: str
    level: str
    logger: str
    message: str


_lock = threading.Lock()
_recent: Deque[ErrorEvent] = deque(maxlen=400)


class RecentErrorsHandler(logging.Handler):
    """Logging handler that stores ERROR+ entries in memory."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if record.levelno < logging.ERROR:
                return
            msg = record.getMessage()
            evt = ErrorEvent(
                ts=datetime.now().isoformat(timespec="seconds"),
                level=record.levelname,
                logger=record.name,
                message=msg,
            )
            with _lock:
                _recent.append(evt)
        except Exception:
            # never throw from logging
            pass


def get_recent_errors(limit: int = 200) -> List[ErrorEvent]:
    with _lock:
        items = list(_recent)
    return items[-limit:]


def install_global_exception_hooks(logger_name: str = "arbbot") -> None:
    """Capture uncaught exceptions into logging and the recent buffer."""
    log = logging.getLogger(logger_name)

    def _excepthook(exc_type, exc, tb):
        try:
            log.error("Uncaught exception:\n%s", "".join(traceback.format_exception(exc_type, exc, tb)))
        except Exception:
            pass

    sys.excepthook = _excepthook

    # Python 3.8+: thread excepthook
    if hasattr(threading, "excepthook"):

        def _thread_hook(args):
            try:
                log.error(
                    "Uncaught thread exception (%s):\n%s",
                    getattr(args, "thread", None),
                    "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
                )
            except Exception:
                pass

        threading.excepthook = _thread_hook  # type: ignore[attr-defined]

