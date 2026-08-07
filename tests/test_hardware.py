import logging
from dataclasses import dataclass, field
from dataclasses import replace
from pathlib import Path

import pytest

from feeder_flow_controller.config import GpioConfig, HardwareConfig, load_config
from feeder_flow_controller.faults import HardwareSafetyError
from feeder_flow_controller.hardware import create_hardware
from feeder_flow_controller.hardware.bts7960 import BTS7960Hardware
from feeder_flow_controller.hardware.mock import MockHardware


def test_mock_motion_stops_all_bridge_outputs() -> None:
    hardware = MockHardware(sleep=lambda _: None)
    hardware.initialize()

    hardware.extend()
    assert hardware.outputs["rpwm"] is True
    assert hardware.outputs["lpwm"] is False
    hardware.stop()

    assert not any(hardware.outputs[name] for name in ("rpwm", "lpwm", "ren", "len"))

    hardware.retract()
    assert hardware.outputs["rpwm"] is False
    assert hardware.outputs["lpwm"] is True
    hardware.stop()

    assert not any(hardware.outputs[name] for name in ("rpwm", "lpwm", "ren", "len"))
    hardware.cleanup()


def test_mock_warning_finishes_after_final_extend() -> None:
    hardware = MockHardware(warning_pulse_seconds=10, sleep=lambda _: None)
    hardware.initialize()

    hardware.retract()
    hardware.stop()
    assert hardware._warning_stop.is_set() is False

    hardware.extend()
    hardware.stop()
    assert hardware._warning_stop.is_set() is True
    assert hardware.outputs["warning_led"] is False
    hardware.cleanup()


def test_factory_selects_hardware_without_controller_conditionals() -> None:
    config = load_config(Path("config/config.yaml"))
    assert isinstance(create_hardware(config), MockHardware)

    real_config = replace(config, hardware=HardwareConfig("real"))
    assert isinstance(create_hardware(real_config), BTS7960Hardware)


def test_mock_rejects_both_pwm_outputs(caplog: pytest.LogCaptureFixture) -> None:
    hardware = MockHardware()
    hardware.initialize()

    with caplog.at_level(logging.CRITICAL), pytest.raises(HardwareSafetyError):
        hardware._set_pwm(True, True)

    assert "Unsafe PWM request rejected" in caplog.text
    assert hardware.outputs["rpwm"] is False
    assert hardware.outputs["lpwm"] is False


@dataclass
class FakeOutputPin:
    pin: int
    active: bool = False
    closed: bool = False
    history: list[bool] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.active

    def on(self) -> None:
        self.active = True
        self.history.append(True)

    def off(self) -> None:
        self.active = False
        self.history.append(False)

    def close(self) -> None:
        self.closed = True


def gpio_config() -> GpioConfig:
    return GpioConfig(
        rpwm_pin=23,
        lpwm_pin=24,
        ren_pin=17,
        len_pin=27,
        warning_led_pin=22,
        status_led_pin=5,
        fault_led_pin=6,
    )


def test_bts7960_initializes_low_and_drives_safe_directions() -> None:
    pins: dict[int, FakeOutputPin] = {}
    sleeps: list[float] = []

    def factory(pin: int) -> FakeOutputPin:
        pins[pin] = FakeOutputPin(pin)
        return pins[pin]

    hardware = BTS7960Hardware(
        gpio_config(),
        direction_change_pause_seconds=1.0,
        warning_pulse_seconds=10,
        output_factory=factory,
        sleep=sleeps.append,
    )
    hardware.initialize()

    assert sleeps == [0.1]
    assert all(not pins[pin].is_active for pin in (23, 24, 17, 27, 22, 6))
    assert pins[5].is_active

    hardware.extend()
    assert pins[23].is_active
    assert not pins[24].is_active
    assert pins[17].is_active and pins[27].is_active
    hardware.stop()
    assert not any(pins[pin].is_active for pin in (23, 24, 17, 27))

    hardware.retract()
    assert sleeps == [0.1, 1.0]
    assert not pins[23].is_active
    assert pins[24].is_active
    assert pins[17].is_active and pins[27].is_active

    hardware.cleanup()
    assert all(not pin.is_active and pin.closed for pin in pins.values())


def test_bts7960_rejects_unsafe_pwm_request(caplog: pytest.LogCaptureFixture) -> None:
    pins: dict[int, FakeOutputPin] = {}
    hardware = BTS7960Hardware(
        gpio_config(),
        direction_change_pause_seconds=1.0,
        warning_pulse_seconds=10,
        output_factory=lambda pin: pins.setdefault(pin, FakeOutputPin(pin)),
        sleep=lambda _: None,
    )
    hardware.initialize()

    with caplog.at_level(logging.CRITICAL), pytest.raises(HardwareSafetyError):
        hardware._set_pwm(True, True)

    assert "Unsafe PWM request rejected" in caplog.text
    assert not any(pins[pin].is_active for pin in (23, 24, 17, 27))
    hardware.cleanup()
