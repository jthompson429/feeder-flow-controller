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
