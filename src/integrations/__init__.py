"""External API integrations (thin clients).

These clients are intentionally lightweight:
- Use `src.utils.http.safe_request` (timeouts + retries).
- Read API keys from `src.utils.settings_store.get_key`.
- Return `None`/empty on failure (providers handle gracefully).
"""

