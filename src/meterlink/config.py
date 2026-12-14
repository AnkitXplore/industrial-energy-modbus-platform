from __future__ import annotations

import math
import os
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

import yaml

from .client import DeviceConfig


T = TypeVar("T")


def _read_setting(
    raw: dict[str, object],
    setting: str,
    environment_variable: str,
    config_path: Path,
    parser: Callable[[object], T],
) -> T:
    if environment_variable in os.environ:
        value: object = os.environ[environment_variable]
    elif setting in raw:
        value = raw[setting]
    else:
        raise ValueError(
            f"Missing '{setting}' in {config_path} or environment variable {environment_variable}."
        )

    try:
        return parser(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Invalid '{setting}' value {value!r} in {config_path} or environment variable {environment_variable}."
        ) from exc


def _parse_text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("expected text")
    return value


def load_device_config(path: str | Path = "config/default_device.yaml") -> DeviceConfig:
    config_path = Path(path)
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Device configuration file not found: {config_path}") from exc
    except OSError as exc:
        raise OSError(f"Unable to read device configuration file {config_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in device configuration file {config_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Device configuration file {config_path} must contain a YAML mapping.")

    config = DeviceConfig(
        device_name=_read_setting(raw, "device_name", "METERLINK_DEVICE_NAME", config_path, _parse_text),
        host=_read_setting(raw, "host", "METERLINK_MODBUS_HOST", config_path, _parse_text),
        port=_read_setting(raw, "port", "METERLINK_MODBUS_PORT", config_path, int),
        unit_id=_read_setting(raw, "unit_id", "METERLINK_UNIT_ID", config_path, int),
        poll_interval=_read_setting(raw, "poll_interval", "METERLINK_POLL_INTERVAL", config_path, float),
        timeout=_read_setting(raw, "timeout", "METERLINK_TIMEOUT", config_path, float),
        retries=_read_setting(raw, "retries", "METERLINK_RETRIES", config_path, int),
        nominal_voltage=_read_setting(raw, "nominal_voltage", "METERLINK_NOMINAL_VOLTAGE", config_path, float),
        ct_primary_rating=_read_setting(raw, "ct_primary_rating", "METERLINK_CT_PRIMARY", config_path, int),
        ct_secondary_rating=_read_setting(raw, "ct_secondary_rating", "METERLINK_CT_SECONDARY", config_path, int),
        pt_ratio=_read_setting(raw, "pt_ratio", "METERLINK_PT_RATIO", config_path, float),
    )
    errors = validate_device_config(config)
    if errors:
        raise ValueError(f"Invalid device configuration in {config_path}: {'; '.join(errors)}")
    return config


def validate_device_config(config: DeviceConfig) -> list[str]:
    errors: list[str] = []
    if not config.device_name.strip():
        errors.append("Meter name is required")
    if not config.host.strip():
        errors.append("Modbus host or IP address is required")
    if not 1 <= config.port <= 65535:
        errors.append("Modbus TCP port must be between 1 and 65535")
    if not 1 <= config.unit_id <= 247:
        errors.append("Unit ID must be between 1 and 247")
    if not math.isfinite(config.poll_interval) or config.poll_interval < 0.25:
        errors.append("Polling interval must be at least 0.25 seconds")
    if not math.isfinite(config.timeout) or config.timeout <= 0:
        errors.append("Timeout must be finite and positive")
    if config.retries < 0:
        errors.append("Retries cannot be negative")
    if not math.isfinite(config.nominal_voltage) or config.nominal_voltage <= 0:
        errors.append("Nominal voltage must be finite and positive")
    if config.ct_primary_rating <= 0 or config.ct_secondary_rating <= 0:
        errors.append("CT primary and secondary ratings must be positive")
    if config.ct_primary_rating <= config.ct_secondary_rating:
        errors.append("CT primary rating must be greater than CT secondary rating")
    if not math.isfinite(config.pt_ratio) or config.pt_ratio <= 0:
        errors.append("PT ratio must be finite and positive")
    return errors
