"""Status LED control."""

from __future__ import annotations

import logging
import threading

from .hardware import Hardware


class LedController:
    """Control healthy, fault, and pulsing warning indicators."""

    def __init__(self, hardware: Hardware, pulse_seconds: float) -> None:
        self.hardware = hardware
        self.pulse_seconds = pulse_seconds
        self.log = logging.getLogger(__name__)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def initialize(self) -> None:
        self.all_off()

    def set_healthy(self, enabled: bool) -> None:
        self.hardware.set_output("led_green", enabled)

    def set_fault(self, enabled: bool) -> None:
        self.hardware.set_output("led_red", enabled)

    def start_warning_pulse(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._pulse, name="ffc-warning-led", daemon=True)
        self._thread.start()

    def _pulse(self) -> None:
        enabled = False
        while not self._stop.is_set():
            enabled = not enabled
            try:
                self.hardware.set_output("led_warning", enabled)
            except Exception:
                self.log.exception("Warning LED pulse failed")
                return
            self._stop.wait(self.pulse_seconds)
        try:
            self.hardware.set_output("led_warning", False)
        except Exception:
            self.log.exception("Could not turn warning LED off")

    def stop_warning_pulse(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self.pulse_seconds + 1)
        self.hardware.set_output("led_warning", False)

    def show_fault(self) -> None:
        self.stop_warning_pulse()
        self.set_healthy(False)
        self.set_fault(True)

    def all_off(self) -> None:
        self._stop.set()
        for output in ("led_green", "led_red", "led_warning"):
            self.hardware.set_output(output, False)
