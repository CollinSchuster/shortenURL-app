"""Where short links are kept: in memory for local work, in Redis when several copies run."""

from typing import Protocol

import redis


class Store(Protocol):
    def add(self, code: str, url: str) -> bool:
        """Save a link. Returns False, changing nothing, if the code is already used."""

    def get(self, code: str) -> str | None: ...

    def is_healthy(self) -> bool: ...


class MemoryStore:
    def __init__(self) -> None:
        self._links: dict[str, str] = {}

    def add(self, code: str, url: str) -> bool:
        if code in self._links:
            return False
        self._links[code] = url
        return True

    def get(self, code: str) -> str | None:
        return self._links.get(code)

    def is_healthy(self) -> bool:
        return True


class RedisStore:
    """Expects a client created with decode_responses=True."""

    def __init__(self, client: redis.Redis) -> None:
        self._client = client

    def add(self, code: str, url: str) -> bool:
        return bool(self._client.set(f"link:{code}", url, nx=True))

    def get(self, code: str) -> str | None:
        return self._client.get(f"link:{code}")

    def is_healthy(self) -> bool:
        try:
            return bool(self._client.ping())
        except redis.RedisError:
            return False
