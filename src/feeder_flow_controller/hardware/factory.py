"""Hardware implementation selection."""

from __future__ import annotations

from ..config import ControllerConfig
from .base import Hardware
from .mock import MockHardware


def create_hardware(config: ControllerConfig) -> Hardware:
    """Return the configured hardware without Pi imports in mock mode."""
    if config.hardware.mode == "mock":
        return MockHardware(
            direction_change_pause_seconds=config.motion.direction_change_pause_seconds,
            warning_pulse_seconds=config.leds.warning_pulse_seconds,
        )

    from .bts7960 import BTS7960Hardware

    return BTS7960Hardware(
        gpio=config.gpio,
        direction_change_pause_seconds=config.motion.direction_change_pause_seconds,
        warning_pulse_seconds=config.leds.warning_pulse_seconds,
    )
