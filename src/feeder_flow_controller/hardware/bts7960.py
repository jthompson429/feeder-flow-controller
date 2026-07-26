"""GPIO Zero implementation for the IBT-2/BTS7960 motor driver."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

from ..config import GpioConfig
from ..faults import HardwareInitializationError, HardwareSafetyError
from .base import Hardware
from .gpio import OutputFactory, OutputPin, create_output_pin

OUTPUT_NAMES = ("rpwm", "lpwm", "ren", "len", "warning_led", "status_led", "fault_led")


class BTS7960Hardware(Hardware):
    """Drive a BTS7960 H-bridge and controller status LEDs safely."""

    def __init__(
        self,
        gpio: GpioConfig,
        direction_change_pause_seconds: float,
        warning_pulse_seconds: float,
        *,
        output_factory: OutputFactory = create_output_pin,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.gpio = gpio
        self.direction_change_pause_seconds = direction_change_pause_seconds
        self.warning_pulse_seconds = warning_pulse_seconds
        self.output_factory = output_factory
        self.sleep = sleep
        self.outputs: dict[str, OutputPin] = {}
        self.initialized = False
        self._last_direction: str | None = None
        self._warning_stop = threading.Event()
        self._warning_thread: threading.Thread | None = None
        self._lock = threading.RLock()
        self.log = logging.getLogger(__name__)

    def initialize(self) -> None:
        """Create every output LOW, verify the safe state, then report healthy."""
        pin_map = {
            "rpwm": self.gpio.rpwm_pin,
            "lpwm": self.gpio.lpwm_pin,
            "ren": self.gpio.ren_pin,
            "len": self.gpio.len_pin,
            "warning_led": self.gpio.warning_led_pin,
            "status_led": self.gpio.status_led_pin,
            "fault_led": self.gpio.fault_led_pin,
        }
        try:
            for name, pin in pin_map.items():
                if pin is None:
                    raise HardwareInitializationError(f"Missing GPIO assignment for {name}")
                self.outputs[name] = self.output_factory(pin)
            self._all_outputs_low()
            unsafe = [name for name, output in self.outputs.items() if output.is_active]
            if unsafe:
                raise HardwareInitializationError(
                    "GPIO outputs did not initialize LOW: " + ", ".join(unsafe)
                )
            self.sleep(0.1)
            self.initialized = True
            self._write("status_led", True)
            self.log.info("BTS7960 hardware initialized with all drive outputs LOW")
        except Exception as exc:
            self._release_outputs()
            if isinstance(exc, HardwareInitializationError):
                raise
            raise HardwareInitializationError(f"BTS7960 initialization failed: {exc}") from exc

    def _require_initialized(self) -> None:
        if not self.initialized:
            raise HardwareInitializationError("BTS7960 hardware has not been initialized")

    def _write(self, name: str, enabled: bool) -> None:
        output = self.outputs[name]
        output.on() if enabled else output.off()

    def _all_outputs_low(self) -> None:
        for output in self.outputs.values():
            output.off()

    def _set_pwm(self, rpwm: bool, lpwm: bool) -> None:
        if rpwm and lpwm:
            self.stop()
            self.log.critical("Unsafe PWM request rejected: RPWM and LPWM cannot both be HIGH")
            raise HardwareSafetyError("RPWM and LPWM cannot both be HIGH")
        # Always disable both PWM inputs before enabling the requested direction.
        self._write("rpwm", False)
        self._write("lpwm", False)
        self._write("rpwm", rpwm)
        self._write("lpwm", lpwm)
        if self.outputs["rpwm"].is_active and self.outputs["lpwm"].is_active:
            self.stop()
            self.log.critical("Unsafe BTS7960 state detected: both PWM outputs are HIGH")
            raise HardwareSafetyError("Both BTS7960 PWM outputs are HIGH")

    def _prepare_direction(self, direction: str) -> None:
        if self._last_direction and self._last_direction != direction:
            self.stop()
            self.sleep(self.direction_change_pause_seconds)

    def extend(self) -> None:
        with self._lock:
            self._require_initialized()
            self._prepare_direction("extend")
            self._start_warning_pulse()
            self._set_pwm(False, False)
            self._write("ren", True)
            self._write("len", True)
            self._set_pwm(True, False)
            self._last_direction = "extend"
            self.log.info("BTS7960 extend enabled")

    def retract(self) -> None:
        with self._lock:
            self._require_initialized()
            self._prepare_direction("retract")
            self._start_warning_pulse()
            self._set_pwm(False, False)
            self._write("ren", True)
            self._write("len", True)
            self._set_pwm(False, True)
            self._last_direction = "retract"
            self.log.info("BTS7960 retract enabled")

    def stop(self) -> None:
        with self._lock:
            if not self.outputs:
                return
            self._write("rpwm", False)
            self._write("lpwm", False)
            self._write("ren", False)
            self._write("len", False)
            if self._last_direction == "retract":
                self._stop_warning_pulse()
            self.log.info("BTS7960 bridge stopped and disabled")

    def shutdown(self) -> None:
        with self._lock:
            self.stop()
            self._stop_warning_pulse()
            if self.outputs:
                self._write("status_led", False)
                self._write("fault_led", True)
            self.log.info("BTS7960 fault shutdown complete")

    def cleanup(self) -> None:
        with self._lock:
            try:
                self.stop()
                self._stop_warning_pulse()
                self._all_outputs_low()
            finally:
                self._release_outputs()
                self.initialized = False
            self.log.info("BTS7960 GPIO cleanup complete")

    def _start_warning_pulse(self) -> None:
        if self._warning_thread and self._warning_thread.is_alive():
            return
        self._warning_stop.clear()
        self._warning_thread = threading.Thread(
            target=self._pulse_warning, name="ffc-bts7960-warning-led", daemon=True
        )
        self._warning_thread.start()

    def _pulse_warning(self) -> None:
        enabled = False
        while not self._warning_stop.is_set():
            enabled = not enabled
            try:
                if self.outputs:
                    self._write("warning_led", enabled)
            except Exception:
                self.log.exception("Warning LED pulse failed")
                return
            self._warning_stop.wait(self.warning_pulse_seconds)
        if self.outputs:
            self._write("warning_led", False)

    def _stop_warning_pulse(self) -> None:
        self._warning_stop.set()
        thread = self._warning_thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=self.warning_pulse_seconds + 1)
        if self.outputs:
            self._write("warning_led", False)

    def _release_outputs(self) -> None:
        for output in self.outputs.values():
            try:
                output.off()
                output.close()
            except Exception:
                self.log.exception("Failed to release a GPIO output")
        self.outputs.clear()
