"""Use `now()` (via the `get_now` dependency) instead of datetime.now() directly,
so tests can fix "today" - needed for the 7-day return window."""

from collections.abc import Callable
from datetime import UTC, datetime

Now = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_now() -> Now:
    """FastAPI dependency. Override it in tests with a fixed time."""
    return utc_now
