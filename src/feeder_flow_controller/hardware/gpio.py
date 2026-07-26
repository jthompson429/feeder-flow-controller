"""GPIO Zero helpers used only by real hardware implementations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class OutputPin(Protocol):
    """Subset of GPIO Zero OutputDevice used by FFC."""

    @property
    def is_active(self) -> bool:
        """Whether the physical output is active."""

    def on(self) -> None:
        """Drive the output active."""

    def off(self) -> None:
        """Drive the output inactive."""

    def close(self) -> None:
        """Release the GPIO resource."""


OutputFactory = Callable[[int], OutputPin]


def create_output_pin(pin: int) -> OutputPin:
    """Create an active-high GPIO Zero output, initially LOW.

    Importing GPIO Zero here keeps mock mode independent of Pi GPIO packages.
    The Raspberry Pi OS environment selects the underlying pin factory.
    """
    from gpiozero import OutputDevice

    return OutputDevice(pin, active_high=True, initial_value=False)
