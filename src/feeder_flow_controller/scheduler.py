"""Testable monotonic cycle and heartbeat timing."""

from __future__ import annotations

import time
from collections.abc import Callable


class Scheduler:
    """Track independent cycle and heartbeat deadlines."""

    def __init__(
        self,
        interval_minutes: float,
        startup_delay_seconds: float,
        heartbeat_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.interval_seconds = interval_minutes * 60
        self.startup_delay_seconds = startup_delay_seconds
        self.heartbeat_seconds = heartbeat_seconds
        self.clock = clock
        self.next_cycle_at = 0.0
        self.next_heartbeat_at = 0.0

    def start(self) -> None:
        now = self.clock()
        # Startup delay is a quiet period; the first cycle remains one full
        # interval away so reboot never causes an immediate actuator cycle.
        self.next_cycle_at = now + self.startup_delay_seconds + self.interval_seconds
        self.next_heartbeat_at = now + self.heartbeat_seconds

    def cycle_due(self) -> bool:
        return self.clock() >= self.next_cycle_at

    def heartbeat_due(self) -> bool:
        return self.clock() >= self.next_heartbeat_at

    def mark_cycle_complete(self) -> None:
        self.next_cycle_at = self.clock() + self.interval_seconds

    def mark_heartbeat(self) -> None:
        self.next_heartbeat_at = self.clock() + self.heartbeat_seconds
