import time
from typing import Any, Callable, Optional, Tuple


class TTLCache:
    def __init__(self, ttl_seconds: int = 60):
        self.ttl = ttl_seconds
        self.value: Optional[Tuple[float, Any]] = None

    def get(self) -> Any:
        if self.value is None:
            return None
        ts, val = self.value
        if time.time() - ts > self.ttl:
            self.value = None
            return None
        return val

    def set(self, val: Any) -> None:
        self.value = (time.time(), val)

    def get_or_set(self, fn: Callable[[], Any]) -> Any:
        cached = self.get()
        if cached is not None:
            return cached
        val = fn()
        self.set(val)
        return val

    def clear(self) -> None:
        """Clear the cache by resetting the stored value."""
        self.value = None

