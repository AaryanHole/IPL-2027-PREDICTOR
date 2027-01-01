"""Quota accounting, TTL caching, circuit breaker & provider health monitoring."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class QuotaTracker:
    """Enforces daily free-tier request limits strictly so quotas are never exceeded."""

    def __init__(self, daily_limit: int) -> None:
        self.daily_limit = max(1, int(daily_limit))
        self._date = _utc_today()
        self._used = 0
        self._lock = threading.Lock()

    def _roll_day_if_needed(self) -> None:
        today = _utc_today()
        if today != self._date:
            self._date = today
            self._used = 0

    def can_consume(self, count: int = 1) -> bool:
        with self._lock:
            self._roll_day_if_needed()
            return (self._used + count) <= self.daily_limit

    def consume(self, count: int = 1) -> bool:
        with self._lock:
            self._roll_day_if_needed()
            if (self._used + count) > self.daily_limit:
                return False
            self._used += count
            return True

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            self._roll_day_if_needed()
            return {
                "date_utc": self._date,
                "used_today": self._used,
                "daily_limit": self.daily_limit,
                "remaining_today": max(0, self.daily_limit - self._used),
                "exhausted": self._used >= self.daily_limit,
            }


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float
    stored_at_iso: str


class TTLCache:
    """Simple thread-safe in-memory response cache preventing redundant API hits."""

    def __init__(self, default_ttl_seconds: float = 60.0) -> None:
        self.default_ttl_seconds = float(default_ttl_seconds)
        self._store: dict[str, _CacheEntry] = {}
        self._hits = 0
        self._misses = 0
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self._misses += 1
                return None
            if time.monotonic() >= entry.expires_at:
                del self._store[key]
                self._misses += 1
                return None
            self._hits += 1
            return entry.value

    def set(self, key: str, value: Any, ttl_seconds: float | None = None) -> None:
        ttl = self.default_ttl_seconds if ttl_seconds is None else float(ttl_seconds)
        with self._lock:
            self._store[key] = _CacheEntry(
                value=value,
                expires_at=time.monotonic() + max(0.0, ttl),
                stored_at_iso=datetime.now(timezone.utc).isoformat(),
            )

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "entries": len(self._store),
                "hits": self._hits,
                "misses": self._misses,
                "default_ttl_seconds": self.default_ttl_seconds,
            }


class CircuitBreaker:
    """Opens after consecutive external provider failures and cools down gracefully."""

    def __init__(self, failure_threshold: int = 3, recovery_seconds: float = 120.0) -> None:
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_seconds = float(recovery_seconds)
        self._consecutive_failures = 0
        self._opened_at: float | None = None
        self._last_error: str | None = None
        self._lock = threading.Lock()

    def allow_request(self) -> bool:
        with self._lock:
            if self._opened_at is None:
                return True
            if (time.monotonic() - self._opened_at) >= self.recovery_seconds:
                return True
            return False

    def record_success(self) -> None:
        with self._lock:
            self._consecutive_failures = 0
            self._opened_at = None
            self._last_error = None

    def record_failure(self, error_msg: str) -> None:
        with self._lock:
            self._consecutive_failures += 1
            self._last_error = error_msg
            if self._consecutive_failures >= self.failure_threshold:
                self._opened_at = time.monotonic()

    def state(self) -> dict[str, Any]:
        with self._lock:
            is_open = self._opened_at is not None and (
                (time.monotonic() - self._opened_at) < self.recovery_seconds
            )
            return {
                "state": "open" if is_open else "closed",
                "consecutive_failures": self._consecutive_failures,
                "failure_threshold": self.failure_threshold,
                "recovery_seconds": self.recovery_seconds,
                "last_error": self._last_error,
            }


class ProviderHealthMonitor:
    """Aggregates quota, cache, and circuit-breaker telemetry for one provider."""

    def __init__(
        self,
        provider_name: str,
        daily_quota_limit: int,
        cache_ttl_seconds: float = 60.0,
        failure_threshold: int = 3,
        recovery_seconds: float = 120.0,
    ) -> None:
        self.provider_name = provider_name
        self.quota = QuotaTracker(daily_quota_limit)
        self.cache = TTLCache(cache_ttl_seconds)
        self.breaker = CircuitBreaker(failure_threshold, recovery_seconds)
        self.last_success_at: str | None = None
        self.last_failure_at: str | None = None

    def mark_success(self) -> None:
        self.breaker.record_success()
        self.last_success_at = datetime.now(timezone.utc).isoformat()

    def mark_failure(self, error_msg: str) -> None:
        self.breaker.record_failure(error_msg)
        self.last_failure_at = datetime.now(timezone.utc).isoformat()

    def report(self, configured: bool, data_mode: str, note: str | None = None) -> dict[str, Any]:
        cb = self.breaker.state()
        q = self.quota.snapshot()
        healthy = configured and cb["state"] == "closed" and not q["exhausted"]
        return {
            "provider": self.provider_name,
            "configured": configured,
            "healthy": healthy,
            "data_mode": data_mode,
            "quota": q,
            "cache": self.cache.stats(),
            "circuit_breaker": cb,
            "last_success_at": self.last_success_at,
            "last_failure_at": self.last_failure_at,
            "note": note,
        }
