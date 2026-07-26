"""Abstract hardware contract used by the controller."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Hardware(ABC):
    """Hardware operations available to the application."""

    @abstractmethod
    def initialize(self) -> None:
        """Initialize all outputs in a safe state."""

    @abstractmethod
    def extend(self) -> None:
        """Command the actuator to extend."""

    @abstractmethod
    def retract(self) -> None:
        """Command the actuator to retract."""

    @abstractmethod
    def stop(self) -> None:
        """Disable actuator drive outputs."""

    @abstractmethod
    def shutdown(self) -> None:
        """Enter the implementation's fault-safe shutdown state."""

    @abstractmethod
    def cleanup(self) -> None:
        """Stop the actuator and release hardware resources."""
