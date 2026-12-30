"""Slows down password guessing. Kept in memory, so it starts again when the app restarts."""
import time

from fastapi import HTTPException

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_failures: dict[str, list[float]] = {}


def _recent(email: str) -> list[float]:
    cutoff = time.monotonic() - WINDOW_SECONDS
    return [at for at in _failures.get(email, []) if at > cutoff]


def check(key: str) -> None:
    """The key is an email for logging in, or an order for its delivery code."""
    if len(_recent(key)) >= MAX_FAILURES:
        raise HTTPException(429, "Too many wrong attempts. Please try again in 15 minutes.")


def record_failure(email: str) -> None:
    _failures[email] = [*_recent(email), time.monotonic()]


def clear(email: str) -> None:
    _failures.pop(email, None)


def reset() -> None:
    _failures.clear()
