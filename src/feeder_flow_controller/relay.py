"""Safe forward/reverse relay control."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

from .faults import RelayError, ShutdownRequested
from .hardware import Hardware


class RelayController:
    """Ensure mutually exclusive actuator direction outputs."""

    def __init__(
        self,
        hardware: Hardware,
        sleep: Callable[[float], None] = time.sleep,
        stop_event: threading.Event | None = None,
    ) -> None:
        self.hardware = hardware
        self.sleep = sleep
        self.stop_event = stop_event
        self.log = logging.getLogger(__name__)

    def initialize(self) -> None:
        self.all_off()

    def forward_on(self) -> None:
        self.all_off()
        self.hardware.set_output("relay_forward", True)

    def reverse_on(self) -> None:
        self.all_off()
        self.hardware.set_output("relay_reverse", True)

    def all_off(self) -> None:
        errors = []
        for output in ("relay_forward", "relay_reverse"):
            try:
                self.hardware.set_output(output, False)
            except Exception as exc:  # attempt both safety outputs
                errors.append(exc)
        if errors:
            raise RelayError(f"Could not turn all relay outputs off: {errors[0]}")

    def _wait_for_movement(self, seconds: float) -> None:
        if self.stop_event is None:
            self.sleep(seconds)
        elif self.stop_event.wait(seconds):
            raise ShutdownRequested("Shutdown requested during actuator movement")

    def cycle_lift(self, seconds: float) -> None:
        try:
            self.forward_on()
            self._wait_for_movement(seconds)
        except ShutdownRequested:
            raise
        except Exception as exc:
            raise RelayError(f"Lift failed: {exc}") from exc
        finally:
            self.all_off()

    def cycle_lower(self, seconds: float) -> None:
        try:
            self.reverse_on()
            self._wait_for_movement(seconds)
        except ShutdownRequested:
            raise
        except Exception as exc:
            raise RelayError(f"Lower failed: {exc}") from exc
        finally:
            self.all_off()
