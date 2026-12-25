"""Deliberate errors and slowness, to prove that a bad release is caught. Off by default."""

import random
import time
from dataclasses import dataclass

from fastapi import HTTPException


@dataclass(frozen=True)
class Faults:
    error_rate: float = 0.0  # 0 is never, 1 is every request
    latency_ms: float = 0.0

    def __post_init__(self) -> None:
        if not 0 <= self.error_rate <= 1:
            raise ValueError("error_rate must be between 0 and 1")
        if self.latency_ms < 0:
            raise ValueError("latency_ms cannot be negative")

    def inject(self) -> None:
        """Runs before each user request, but not before health checks or metrics."""
        if self.latency_ms:
            time.sleep(self.latency_ms / 1000)
        if random.random() < self.error_rate:  # noqa: S311 (not used for security)
            raise HTTPException(500, "Injected fault")
