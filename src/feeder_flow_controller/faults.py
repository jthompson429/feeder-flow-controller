"""Project-specific exceptions."""


class ControllerFault(Exception):
    """Base exception for controller failures."""


class ShutdownRequested(Exception):
    """A normal shutdown interrupted the active controller cycle."""


class ConfigurationError(ControllerFault):
    """Configuration is missing or invalid."""


class HardwareInitializationError(ControllerFault):
    """Hardware could not be initialized safely."""


class HardwareSafetyError(ControllerFault):
    """A requested or observed output state was unsafe."""
