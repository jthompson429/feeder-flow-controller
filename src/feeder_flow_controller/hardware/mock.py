"""Development-safe in-memory hardware implementation."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

from ..faults import HardwareInitializationError, HardwareSafetyError
from .base import Hardware

OUTPUT_NAMES = ("rpwm", "lpwm", "ren", "len", "warning_led", "status_led", "fault_led")


class MockHardware(Hardware):
    """Log and record intended hardware behavior without GPIO imports."""

    def __init__(
        self,
        direction_change_pause_seconds: float = 1.0,
        warning_pulse_seconds: float = 0.5,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.direction_change_pause_seconds = direction_change_pause_seconds
        self.warning_pulse_seconds = warning_pulse_seconds
        self.sleep = sleep
        self.outputs: dict[str, bool] = {name: False for name in OUTPUT_NAMES}
        self.initialized = False
        self._last_direction: str | None = None
        self._warning_stop = threading.Event()
        self._warning_thread: threading.Thread | None = None
        self.log = logging.getLogger(__name__)

    def initialize(self) -> None:
        self.outputs.update({name: False for name in OUTPUT_NAMES})
        self.initialized = True
        self._set_output("status_led", True)
        self.log.info("Mock hardware initialized")

    def _require_initialized(self) -> None:
        if not self.initialized:
            raise HardwareInitializationError("Hardware has not been initialized")

    def _set_output(self, name: str, enabled: bool) -> None:
        self.outputs[name] = enabled
        self.log.info("Mock output %s: %s", name, "ON" if enabled else "OFF")

    def _set_pwm(self, rpwm: bool, lpwm: bool) -> None:
        if rpwm and lpwm:
            self.stop()
            self.log.critical("Unsafe PWM request rejected: RPWM and LPWM cannot both be HIGH")
            raise HardwareSafetyError("RPWM and LPWM cannot both be HIGH")
        self._set_output("rpwm", rpwm)
        self._set_output("lpwm", lpwm)

    def _prepare_direction(self, direction: str) -> None:
        if self._last_direction and self._last_direction != direction:
            self.stop()
            self.sleep(self.direction_change_pause_seconds)

    def extend(self) -> None:
        self._require_initialized()
        self._prepare_direction("extend")
        self._start_warning_pulse()
        self._set_pwm(False, False)
        self._set_output("ren", True)
        self._set_output("len", True)
        self._set_pwm(True, False)
        self._last_direction = "extend"
        self.log.info("Mock actuator extend")

    def retract(self) -> None:
        self._require_initialized()
        self._prepare_direction("retract")
        self._start_warning_pulse()
        self._set_pwm(False, False)
        self._set_output("ren", True)
        self._set_output("len", True)
        self._set_pwm(False, True)
        self._last_direction = "retract"
        self.log.info("Mock actuator retract")

    def stop(self) -> None:
        self._set_pwm(False, False)
        self._set_output("ren", False)
        self._set_output("len", False)
        if self._last_direction == "retract":
            self._stop_warning_pulse()
        self.log.info("Mock actuator stopped")

    def shutdown(self) -> None:
        self.stop()
        self._stop_warning_pulse()
        self._set_output("status_led", False)
        self._set_output("fault_led", True)
        self.log.info("Mock hardware fault shutdown")

    def cleanup(self) -> None:
        self.stop()
        self._stop_warning_pulse()
        for name in OUTPUT_NAMES:
            self._set_output(name, False)
        self.initialized = False
        self.log.info("Mock hardware cleaned up")

    def _start_warning_pulse(self) -> None:
        if self._warning_thread and self._warning_thread.is_alive():
            return
        self._warning_stop.clear()
        self._warning_thread = threading.Thread(
            target=self._pulse_warning, name="ffc-mock-warning-led", daemon=True
        )
        self._warning_thread.start()

    def _pulse_warning(self) -> None:
        enabled = False
        while not self._warning_stop.is_set():
            enabled = not enabled
            self._set_output("warning_led", enabled)
            self._warning_stop.wait(self.warning_pulse_seconds)
        self._set_output("warning_led", False)

    def _stop_warning_pulse(self) -> None:
        self._warning_stop.set()
        if self._warning_thread and self._warning_thread is not threading.current_thread():
            self._warning_thread.join(timeout=self.warning_pulse_seconds + 1)
        self._set_output("warning_led", False)
