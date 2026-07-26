"""YAML configuration loading and validation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .faults import ConfigurationError

PRODUCTION_CONFIG = Path("/opt/feeder-flow-controller/config.yaml")
LOCAL_CONFIG = Path("config/config.yaml")


@dataclass(frozen=True)
class AppConfig:
    name: str
    version: str


@dataclass(frozen=True)
class CycleConfig:
    interval_minutes: float
    lift_seconds: float
    hold_seconds: float
    lower_seconds: float
    startup_delay_seconds: float


@dataclass(frozen=True)
class HeartbeatConfig:
    interval_seconds: float


@dataclass(frozen=True)
class LedConfig:
    warning_pulse_seconds: float


@dataclass(frozen=True)
class GpioConfig:
    rpwm_pin: int | None
    lpwm_pin: int | None
    ren_pin: int | None
    len_pin: int | None
    warning_led_pin: int | None
    status_led_pin: int | None
    fault_led_pin: int | None


@dataclass(frozen=True)
class MotionConfig:
    direction_change_pause_seconds: float


@dataclass(frozen=True)
class LoggingConfig:
    level: str
    log_to_file: bool
    log_file: str


@dataclass(frozen=True)
class HardwareConfig:
    mode: str


@dataclass(frozen=True)
class ControllerConfig:
    app: AppConfig
    cycle: CycleConfig
    heartbeat: HeartbeatConfig
    leds: LedConfig
    gpio: GpioConfig
    motion: MotionConfig
    logging: LoggingConfig
    hardware: HardwareConfig
    source: Path


def resolve_config_path(cli_path: str | Path | None = None) -> Path:
    """Resolve CLI, environment, production, then development config paths."""
    if cli_path:
        return Path(cli_path).expanduser()
    if env_path := os.getenv("FFC_CONFIG_PATH"):
        return Path(env_path).expanduser()
    if PRODUCTION_CONFIG.is_file():
        return PRODUCTION_CONFIG
    return LOCAL_CONFIG


def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
    value = data.get(name)
    if not isinstance(value, dict):
        raise ConfigurationError(f"Missing or invalid '{name}' configuration section")
    return value


def _positive(value: Any, label: str, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{label} must be a number")
    if value < 0 or (value == 0 and not allow_zero):
        qualifier = "zero or greater" if allow_zero else "greater than zero"
        raise ConfigurationError(f"{label} must be {qualifier}")
    return float(value)


def load_config(path: str | Path | None = None) -> ControllerConfig:
    """Load and validate controller configuration."""
    source = resolve_config_path(path)
    try:
        raw = yaml.safe_load(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigurationError(f"Configuration file not found: {source}") from exc
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigurationError(f"Could not read configuration {source}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigurationError("Configuration root must be a mapping")

    try:
        app = _section(raw, "app")
        cycle = _section(raw, "cycle")
        heartbeat = _section(raw, "heartbeat")
        leds = _section(raw, "leds")
        gpio = _section(raw, "gpio")
        motion = _section(raw, "motion")
        logging_data = _section(raw, "logging")
        hardware = _section(raw, "hardware")
        mode = str(hardware["mode"]).lower()
        if mode not in {"mock", "real"}:
            raise ConfigurationError("hardware.mode must be 'mock' or 'real'")
        pins = GpioConfig(**{field: gpio.get(field) for field in GpioConfig.__dataclass_fields__})
        for name, pin in vars(pins).items():
            if pin is not None and (isinstance(pin, bool) or not isinstance(pin, int) or pin < 0):
                raise ConfigurationError(f"gpio.{name} must be a non-negative integer or null")
        if mode == "real":
            missing = [name for name, pin in vars(pins).items() if pin is None]
            if missing:
                raise ConfigurationError(
                    "Real hardware mode requires GPIO pins: " + ", ".join(missing)
                )
            assigned_pins = [pin for pin in vars(pins).values() if pin is not None]
            if len(assigned_pins) != len(set(assigned_pins)):
                raise ConfigurationError("Real hardware mode requires unique GPIO pins")
        level = str(logging_data["level"]).upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError("logging.level is invalid")
        return ControllerConfig(
            app=AppConfig(name=str(app["name"]), version=str(app["version"])),
            cycle=CycleConfig(
                interval_minutes=_positive(cycle["interval_minutes"], "cycle.interval_minutes"),
                lift_seconds=_positive(cycle["lift_seconds"], "cycle.lift_seconds"),
                hold_seconds=_positive(cycle["hold_seconds"], "cycle.hold_seconds", allow_zero=True),
                lower_seconds=_positive(cycle["lower_seconds"], "cycle.lower_seconds"),
                startup_delay_seconds=_positive(
                    cycle["startup_delay_seconds"], "cycle.startup_delay_seconds", allow_zero=True
                ),
            ),
            heartbeat=HeartbeatConfig(
                _positive(heartbeat["interval_seconds"], "heartbeat.interval_seconds")
            ),
            leds=LedConfig(_positive(leds["warning_pulse_seconds"], "leds.warning_pulse_seconds")),
            gpio=pins,
            motion=MotionConfig(
                _positive(
                    motion["direction_change_pause_seconds"],
                    "motion.direction_change_pause_seconds",
                    allow_zero=True,
                )
            ),
            logging=LoggingConfig(
                level=level,
                log_to_file=bool(logging_data["log_to_file"]),
                log_file=str(logging_data["log_file"]),
            ),
            hardware=HardwareConfig(mode),
            source=source,
        )
    except KeyError as exc:
        raise ConfigurationError(f"Missing required configuration value: {exc.args[0]}") from exc
    except TypeError as exc:
        raise ConfigurationError(f"Invalid configuration fields: {exc}") from exc
