"""Latency and hit-rate observability decorator for Cadastre."""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.cadastre import Cadastre
from real_estate_data_de.cadastre.parcel import Parcel


class Clock(Protocol):
    """Monotonic timestamp source in seconds."""

    def now(self) -> float: ...


@final
class MonotonicClock:
    """System monotonic clock for latency measurements."""

    def now(self) -> float:
        """Return current monotonic timestamp in seconds."""
        return time.monotonic()


@final
class FakeClock:
    """Deterministic clock returning configured timestamps for offline tests."""

    def __init__(self, ticks: Sequence[float]) -> None:
        self._ticks = ticks
        self._index = 0

    def now(self) -> float:
        """Return next configured timestamp or fail fast when exhausted."""
        if self._index >= len(self._ticks):
            raise RuntimeError("FakeClock exhausted all configured ticks")
        value = self._ticks[self._index]
        self._index += 1
        return value


class CadastreMetrics(Protocol):
    """Records and reports Cadastre latency and hit-rate statistics."""

    def record(self, duration_ms: float, hit: bool) -> None: ...

    def total_calls(self) -> int: ...

    def hit_rate(self) -> float: ...

    def average_ms(self) -> float: ...


@final
class MemoryMetrics:
    """In-memory metrics sink tracking call count, hit rate, and average latency."""

    def __init__(self) -> None:
        self._calls: int = 0
        self._hits: int = 0
        self._total_ms: float = 0.0

    def record(self, duration_ms: float, hit: bool) -> None:
        """Record a single Cadastre lookup duration and hit outcome."""
        self._calls += 1
        self._total_ms += max(0.0, duration_ms)
        if hit:
            self._hits += 1

    def total_calls(self) -> int:
        """Return total number of recorded lookups."""
        return self._calls

    def hit_rate(self) -> float:
        """Return ratio of known parcel hits in [0.0, 1.0]."""
        if self._calls == 0:
            return 0.0
        return self._hits / self._calls

    def average_ms(self) -> float:
        """Return average lookup latency in milliseconds."""
        if self._calls == 0:
            return 0.0
        return self._total_ms / self._calls


@final
class TimedCadastre:
    """Decorator measuring lookup latency and hit rate for any Cadastre."""

    def __init__(self, origin: Cadastre, metrics: CadastreMetrics, clock: Clock) -> None:
        self._origin = origin
        self._metrics = metrics
        self._clock = clock

    def at(self, address: Address) -> Parcel:
        """Delegate lookup to origin and record elapsed milliseconds and hit status."""
        started = self._clock.now()
        parcel = self._origin.at(address)
        elapsed_ms = (self._clock.now() - started) * 1000.0
        self._metrics.record(elapsed_ms, parcel.known())
        return parcel
