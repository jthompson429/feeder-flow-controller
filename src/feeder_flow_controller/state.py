"""Controller states and explicit transition tracking."""

from __future__ import annotations

import logging
from enum import Enum, auto


class ControllerState(Enum):
    BOOTING = auto()
    IDLE = auto()
    LIFTING = auto()
    HOLDING = auto()
    LOWERING = auto()
    SUCCESS = auto()
    FAULT = auto()
    SHUTDOWN = auto()


class StateTracker:
    """Keep and log the current controller state."""

    def __init__(self) -> None:
        self.current = ControllerState.BOOTING
        self.log = logging.getLogger(__name__)

    def transition(self, state: ControllerState) -> None:
        self.log.info("State: %s -> %s", self.current.name, state.name)
        self.current = state
