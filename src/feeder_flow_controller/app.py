"""Main Feeder Flow Controller lifecycle."""

from __future__ import annotations

import logging
import signal
import threading
from pathlib import Path

from .config import ControllerConfig, load_config
from .faults import ShutdownRequested
from .hardware import Hardware, create_hardware
from .leds import LedController
from .logging_setup import configure_logging
from .relay import RelayController
from .scheduler import Scheduler
from .state import ControllerState, StateTracker


class ControllerApp:
    """Wire controller components and enforce safe lifecycle behavior."""

    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = config_path
        self.config: ControllerConfig | None = None
        self.hardware: Hardware | None = None
        self.relay: RelayController | None = None
        self.leds: LedController | None = None
        self.scheduler: Scheduler | None = None
        self.state = StateTracker()
        self.log = logging.getLogger("feeder_flow_controller.app")
        self.stop_event = threading.Event()

    def initialize(self) -> None:
        self.config = load_config(self.config_path)
        self.log = configure_logging(self.config.logging)
        self.log.info("Bridge Controller v%s", self.config.app.version)
        self.log.info("Configuration Loaded")
        self.log.info("Logging Initialized")
        self.hardware = create_hardware(self.config)
        self.hardware.initialize()
        self.log.info("GPIO Initialized")
        self.relay = RelayController(self.hardware, stop_event=self.stop_event)
        self.relay.initialize()
        self.log.info("Relay Initialized")
        self.leds = LedController(self.hardware, self.config.leds.warning_pulse_seconds)
        self.leds.initialize()
        self.log.info("LED Initialized")
        self.scheduler = Scheduler(
            self.config.cycle.interval_minutes,
            self.config.cycle.startup_delay_seconds,
            self.config.heartbeat.interval_seconds,
        )
        self.scheduler.start()
        self.log.info("Scheduler Started")
        self.log.info("Heartbeat Started")
        self.leds.set_fault(False)
        self.leds.set_healthy(True)
        self.state.transition(ControllerState.IDLE)
        self.log.info("Ready")

    def run_cycle(self) -> None:
        assert self.config and self.relay and self.leds
        self.log.info("Cycle Started")
        self.leds.start_warning_pulse()
        self.log.info("Warning LEDs Enabled")
        try:
            self.state.transition(ControllerState.LIFTING)
            self.log.info("Lift Started")
            self.relay.cycle_lift(self.config.cycle.lift_seconds)
            self.log.info("Lift Complete")
            self.state.transition(ControllerState.HOLDING)
            self.log.info("Holding")
            if self.stop_event.wait(self.config.cycle.hold_seconds):
                raise ShutdownRequested("Shutdown requested during actuator hold")
            self.state.transition(ControllerState.LOWERING)
            self.log.info("Lower Started")
            self.relay.cycle_lower(self.config.cycle.lower_seconds)
            self.log.info("Lower Complete")
        finally:
            self.relay.all_off()
            self.leds.stop_warning_pulse()
            self.log.info("Warning LEDs Disabled")
        self.state.transition(ControllerState.SUCCESS)
        self.log.info("Cycle Successful")
        self.state.transition(ControllerState.IDLE)

    def run(self) -> None:
        assert self.scheduler
        while not self.stop_event.wait(0.25):
            if self.scheduler.heartbeat_due():
                self.log.info("Heartbeat")
                self.scheduler.mark_heartbeat()
            if self.scheduler.cycle_due():
                self.run_cycle()
                self.scheduler.mark_cycle_complete()

    def request_stop(self, signum: int, _frame: object) -> None:
        self.log.info("Shutdown requested by signal %s", signum)
        self.stop_event.set()

    def fail_safe(self) -> None:
        self.state.transition(ControllerState.FAULT)
        if self.relay:
            try:
                self.relay.all_off()
            except Exception:
                self.log.exception("Failed to stop relay outputs")
        if self.leds:
            try:
                self.leds.show_fault()
            except Exception:
                self.log.exception("Failed to show fault LED")

    def shutdown(self) -> None:
        self.state.transition(ControllerState.SHUTDOWN)
        if self.relay:
            try:
                self.relay.all_off()
            except Exception:
                self.log.exception("Relay cleanup failed")
        if self.leds:
            try:
                self.leds.all_off()
            except Exception:
                self.log.exception("LED cleanup failed")
        if self.hardware:
            try:
                self.hardware.cleanup()
            except Exception:
                self.log.exception("GPIO cleanup failed")
        self.log.info("Shutdown Complete")


def run_controller(
    config_path: str | Path | None = None, *, cycle_now: bool = False, once: bool = False
) -> int:
    """Run the controller and return a process exit code."""
    app = ControllerApp(config_path)
    try:
        app.initialize()
        signal.signal(signal.SIGTERM, app.request_stop)
        signal.signal(signal.SIGINT, app.request_stop)
        if cycle_now:
            app.run_cycle()
        elif once:
            assert app.config
            if app.stop_event.wait(app.config.cycle.startup_delay_seconds):
                return 0
            app.run_cycle()
        else:
            app.run()
        return 0
    except ShutdownRequested:
        logging.getLogger("feeder_flow_controller.app").info("Cycle interrupted for shutdown")
        return 0
    except Exception:
        logging.getLogger("feeder_flow_controller.app").exception("Controller fault")
        app.fail_safe()
        return 1
    finally:
        app.shutdown()
