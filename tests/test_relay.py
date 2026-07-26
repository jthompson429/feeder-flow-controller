import threading

import pytest

from feeder_flow_controller.faults import ShutdownRequested
from feeder_flow_controller.hardware import MockHardware
from feeder_flow_controller.relay import RelayController


def test_mock_relay_never_leaves_outputs_energized() -> None:
    hardware = MockHardware()
    hardware.initialize()
    relay = RelayController(hardware, sleep=lambda _: None)
    relay.initialize()
    relay.cycle_lift(1)
    assert hardware.outputs["relay_forward"] is False
    assert hardware.outputs["relay_reverse"] is False
    relay.cycle_lower(1)
    assert not any(hardware.outputs[name] for name in ("relay_forward", "relay_reverse"))


def test_direction_change_turns_other_output_off() -> None:
    hardware = MockHardware()
    hardware.initialize()
    relay = RelayController(hardware)
    relay.forward_on()
    relay.reverse_on()
    assert hardware.outputs["relay_forward"] is False
    assert hardware.outputs["relay_reverse"] is True


def test_shutdown_interrupts_movement_and_turns_outputs_off() -> None:
    hardware = MockHardware()
    hardware.initialize()
    stop_event = threading.Event()
    stop_event.set()
    relay = RelayController(hardware, stop_event=stop_event)

    with pytest.raises(ShutdownRequested):
        relay.cycle_lift(35)

    assert hardware.outputs["relay_forward"] is False
    assert hardware.outputs["relay_reverse"] is False
