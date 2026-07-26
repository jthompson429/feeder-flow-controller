from pathlib import Path

import pytest

from feeder_flow_controller.config import load_config
from feeder_flow_controller.faults import ConfigurationError


def test_load_sample_config() -> None:
    config = load_config(Path("config/config.yaml"))
    assert config.app.name == "Feeder Flow Controller"
    assert config.hardware.mode == "mock"
    assert config.cycle.interval_minutes == 30
    assert config.gpio.relay_forward_pin == 23
    assert config.gpio.relay_reverse_pin == 24


def test_real_mode_requires_pins(tmp_path: Path) -> None:
    source = (
        Path("config/config.yaml")
        .read_text()
        .replace('mode: "mock"', 'mode: "real"')
        .replace("relay_forward_pin: 23", "relay_forward_pin: null")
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
