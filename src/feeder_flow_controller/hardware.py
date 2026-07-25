"""Hardware boundary with a development-safe mock implementation."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from .config import ControllerConfig
from .faults import HardwareInitializationError


class Hardware(ABC):
    """Minimal digital output interface."""

    @abstractmethod
    def initialize(self) -> None:
        pass

    @abstractmethod
    def set_output(self, name: str, enabled: bool) -> None:
        pass

    @abstractmethod
    def cleanup(self) -> None:
        pass


class MockHardware(Hardware):
    """In-memory hardware used for development and tests."""

    def __init__(self) -> None:
        self.outputs: dict[str, bool] = {}
        self.initialized = False
        self.log = logging.getLogger(__name__)

    def initialize(self) -> None:
        self.initialized = True
        self.log.info("Mock GPIO initialized")

    def set_output(self, name: str, enabled: bool) -> None:
        if not self.initialized:
            raise HardwareInitializationError("GPIO has not been initialized")
        self.outputs[name] = enabled
        self.log.info("Mock output %s: %s", name, "ON" if enabled else "OFF")

    def cleanup(self) -> None:
        for name in tuple(self.outputs):
            self.outputs[name] = False
        self.initialized = False
        self.log.info("Mock GPIO cleaned up")


class RealHardware(Hardware):
    """Reserved boundary for a future Raspberry Pi GPIO implementation."""

    def initialize(self) -> None:
        raise HardwareInitializationError(
            "Real GPIO support is not implemented in version 1; use hardware.mode: mock"
        )

    def set_output(self, name: str, enabled: bool) -> None:
        raise HardwareInitializationError("Real GPIO support is not implemented")

    def cleanup(self) -> None:
        pass


def create_hardware(config: ControllerConfig) -> Hardware:
    """Create hardware without importing Pi-only libraries in mock mode."""
    return MockHardware() if config.hardware.mode == "mock" else RealHardware()
