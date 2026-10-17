"""HTTP helpers: timeouts, retries, rate limiting."""

import logging
import time
import threading
from typing import TypeVar

import requests

T = TypeVar("T")
_logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10
MAX_RETRIES = 3
RETRY_BACKOFF = 0.75  # base seconds, exponential backoff

_rl_lock = threading.Lock()
_rl_events: dict[str, list[float]] = {}


def _rate_limit_note(host: str, now: float, max_per_minute: int = 120) -> None:
    """Best-effort rate limit monitor (warn-only)."""
    with _rl_lock:
        events = _rl_events.setdefault(host, [])
        # keep last 60s
        cutoff = now - 60.0
        while events and events[0] < cutoff:
            events.pop(0)
        events.append(now)
        if len(events) > max_per_minute:
            _logger.warning("Rate-limit monitor: %s is at %d req/min (threshold %d)", host, len(events), max_per_minute)


def safe_request(
    method: str,
    url: str,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = MAX_RETRIES,
    **kwargs,
) -> requests.Response | None:
    """
    Perform HTTP request with timeout and retries, handling transient
    connection resets (e.g. remote host forcibly closing the connection).

    Returns None on failure instead of raising so callers can degrade
    gracefully.
    """
    last_err: Exception | None = None
    session = requests.Session()
    # Avoid logging full URLs with query strings (may contain secrets).
    from urllib.parse import urlparse

    parsed = urlparse(url)
    safe_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    try:
        for attempt in range(retries):
            try:
                _rate_limit_note(parsed.netloc or "unknown", time.time())
                r = session.request(method, url, timeout=timeout, **kwargs)
                return r
            except (
                requests.exceptions.Timeout,
                requests.exceptions.ConnectionError,
                requests.exceptions.RequestException,
            ) as e:
                last_err = e
                # Forcibly closed connections (e.g. WinError 10054) are common on public APIs;
                # log at debug for early attempts and only warn on final failure.
                level = logging.DEBUG if attempt < retries - 1 else logging.WARNING
                _logger.log(
                    level,
                    "HTTP %s %s failed on attempt %d/%d: %s",
                    method,
                    safe_url,
                    attempt + 1,
                    retries,
                    e,
                )

                if attempt < retries - 1:
                    sleep_for = RETRY_BACKOFF * (2**attempt)
                    time.sleep(sleep_for)
        if last_err is not None:
            # Downgrade noisy connection-reset warnings (e.g., WinError 10054)
            msg = str(last_err)
            if "10054" in msg:
                _logger.info("Request failed after %d retries (remote host closed connection): %s", retries, last_err)
            else:
                _logger.warning("Request failed after %d retries: %s", retries, last_err)
        return None
    finally:
        session.close()
