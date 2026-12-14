import math

import pytest

from meterlink.client import DeviceConfig
from meterlink.config import load_device_config, validate_device_config


def test_valid_device_config_passes_validation() -> None:
    assert validate_device_config(DeviceConfig()) == []


def test_invalid_device_config_returns_actionable_errors() -> None:
    config = DeviceConfig(device_name="", port=70000, unit_id=300, poll_interval=0.1, ct_primary_rating=5, ct_secondary_rating=5)
    errors = validate_device_config(config)

    assert "Meter name is required" in errors
    assert "Modbus TCP port must be between 1 and 65535" in errors
    assert "Unit ID must be between 1 and 247" in errors
    assert "Polling interval must be at least 0.25 seconds" in errors
    assert "CT primary rating must be greater than CT secondary rating" in errors


def test_invalid_device_config_rejects_blank_host_negative_retries_and_non_finite_values() -> None:
    config = DeviceConfig(
        host=" ",
        retries=-1,
        timeout=math.nan,
        nominal_voltage=math.inf,
        ct_primary_rating=0,
        ct_secondary_rating=-1,
        pt_ratio=math.nan,
    )

    errors = validate_device_config(config)

    assert "Modbus host or IP address is required" in errors
    assert "Retries cannot be negative" in errors
    assert "Timeout must be finite and positive" in errors
    assert "Nominal voltage must be finite and positive" in errors
    assert "CT primary and secondary ratings must be positive" in errors
    assert "PT ratio must be finite and positive" in errors


def test_missing_device_config_reports_the_path(tmp_path) -> None:
    missing_path = tmp_path / "missing.yaml"

    with pytest.raises(FileNotFoundError, match="Device configuration file not found"):
        load_device_config(missing_path)


def test_invalid_environment_value_names_the_setting(monkeypatch) -> None:
    monkeypatch.setenv("METERLINK_MODBUS_PORT", "not-a-port")

    with pytest.raises(ValueError, match="Invalid 'port' value"):
        load_device_config()
