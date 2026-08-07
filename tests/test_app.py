from dataclasses import replace
from pathlib import Path

from feeder_flow_controller.app import ControllerApp
from feeder_flow_controller.config import load_config
from feeder_flow_controller.hardware.base import Hardware
from feeder_flow_controller.state import ControllerState


class RecordingHardware(Hardware):
    def __init__(self) -> None:
        self.operations: list[str] = []

    def initialize(self) -> None:
        self.operations.append("initialize")

    def extend(self) -> None:
        self.operations.append("extend")

    def retract(self) -> None:
        self.operations.append("retract")

    def stop(self) -> None:
        self.operations.append("stop")

    def shutdown(self) -> None:
        self.operations.append("shutdown")

    def cleanup(self) -> None:
        self.operations.append("cleanup")


def test_cycle_retracts_to_lift_then_extends_to_dormant() -> None:
    config = load_config(Path("config/config.yaml"))
    config = replace(
        config,
        cycle=replace(config.cycle, lift_seconds=0, hold_seconds=0, lower_seconds=0),
    )
    hardware = RecordingHardware()
    app = ControllerApp()
    app.config = config
    app.hardware = hardware

    app.run_cycle()

    assert hardware.operations == ["retract", "stop", "extend", "stop", "stop"]
    assert app.state.current is ControllerState.IDLE
