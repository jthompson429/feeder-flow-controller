from pathlib import Path

import pytest

from feeder_flow_controller.config import load_config
from feeder_flow_controller.faults import ConfigurationError


def test_load_sample_config() -> None:
    config = load_config(Path("config/config.yaml"))
    assert config.app.name == "Feeder Flow Controller"
    assert config.hardware.mode == "mock"
    assert config.cycle.interval_minutes == 30
    assert config.cycle.lift_seconds == 12
    assert config.cycle.lower_seconds == 12
    assert config.gpio.rpwm_pin == 23
    assert config.gpio.lpwm_pin == 24
    assert config.gpio.status_led_pin == 5
    assert config.motion.direction_change_pause_seconds == 1.0


def test_real_mode_requires_pins(tmp_path: Path) -> None:
    source = (
        Path("config/config.yaml")
        .read_text()
        .replace('mode: "mock"', 'mode: "real"')
        .replace("rpwm_pin: 23", "rpwm_pin: null")
    )
    path = tmp_path / "config.yaml"
    path.write_text(source)
    with pytest.raises(ConfigurationError, match="requires GPIO pins"):
        load_config(path)


def test_rejects_invalid_interval(tmp_path: Path) -> None:
    source = Path("config/config.yaml").read_text().replace("interval_minutes: 30", "interval_minutes: 0")
    path = tmp_path / "config.yaml"
    path.write_text(source)
    with pytest.raises(ConfigurationError, match="interval_minutes"):
        load_config(path)


def test_real_mode_rejects_duplicate_pins(tmp_path: Path) -> None:
    source = (
        Path("config/config.yaml")
        .read_text()
        .replace('mode: "mock"', 'mode: "real"')
        .replace("fault_led_pin: 6", "fault_led_pin: 5")
    )
    path = tmp_path / "config.yaml"
    path.write_text(source)

    with pytest.raises(ConfigurationError, match="unique GPIO pins"):
        load_config(path)
