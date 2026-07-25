"""Human-readable logging configuration."""

from __future__ import annotations

import logging
from pathlib import Path

from .config import LoggingConfig


def configure_logging(config: LoggingConfig) -> logging.Logger:
    """Configure root handlers once and return the application logger."""
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(config.level)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)
    if config.log_to_file:
        path = Path(config.log_file)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(path)
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
        except PermissionError:
            logging.getLogger(__name__).warning(
                "Cannot write log file %s; continuing with console logging", path
            )
    return logging.getLogger("feeder_flow_controller.app")
