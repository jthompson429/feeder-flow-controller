"""Project-specific exceptions."""


class ControllerFault(Exception):
    """Base exception for controller failures."""


class ConfigurationError(ControllerFault):
    """Configuration is missing or invalid."""


class HardwareInitializationError(ControllerFault):
    """Hardware could not be initialized safely."""


class RelayError(ControllerFault):
    """A relay operation failed."""
