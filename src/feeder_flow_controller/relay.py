"""Safe forward/reverse relay control."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from .faults import RelayError
from .hardware import Hardware


class RelayController:
    """Ensure mutually exclusive actuator direction outputs."""

    def __init__(self, hardware: Hardware, sleep: Callable[[float], None] = time.sleep) -> None:
        self.hardware = hardware
        self.sleep = sleep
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

    def cycle_lift(self, seconds: float) -> None:
        try:
            self.forward_on()
            self.sleep(seconds)
        except Exception as exc:
            raise RelayError(f"Lift failed: {exc}") from exc
        finally:
            self.all_off()

    def cycle_lower(self, seconds: float) -> None:
        try:
            self.reverse_on()
            self.sleep(seconds)
        except Exception as exc:
            raise RelayError(f"Lower failed: {exc}") from exc
        finally:
            self.all_off()
