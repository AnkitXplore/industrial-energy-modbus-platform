from fastapi.testclient import TestClient
from pymodbus.exceptions import ModbusException

from meterlink.client import DeviceConfig
from meterlink.electrical import EnergyModel
from meterlink.poller import PollingService
import web.main as main
from web.main import app


def test_openapi_schema_loads_without_starting_lifespan() -> None:
    client = TestClient(app)
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Industrial Energy Modbus Platform"
    assert response.json()["info"]["description"] == "Industrial IoT Monitoring & Analytics System"


def test_communication_test_returns_actionable_service_unavailable(monkeypatch) -> None:
    class OfflineService:
        async def poll_once(self) -> dict:
            raise ModbusException("simulator is offline")

    monkeypatch.setattr(main, "poller", OfflineService())
    response = TestClient(app).post("/api/meters/1/test")

    assert response.status_code == 503
    assert "simulator is offline" in response.json()["detail"]


def test_invalid_configuration_response_explains_that_nothing_was_saved() -> None:
    response = TestClient(app).post(
        "/configuration",
        data={
            "device_name": "Demo meter",
            "host": " ",
            "port": "15020",
            "unit_id": "1",
            "poll_interval": "1.0",
            "timeout": "1.5",
            "nominal_voltage": "600",
            "ct_primary_rating": "1200",
            "ct_secondary_rating": "5",
            "pt_ratio": "1",
        },
    )

    assert response.status_code == 200
    assert response.json()["saved"] is False
    assert "was not saved" in response.json()["message"]
    assert "Modbus host or IP address is required" in response.json()["errors"]


def test_dashboard_displays_system_health_and_latest_readings(monkeypatch) -> None:
    service = PollingService(DeviceConfig())
    service.client.stats.status = "ONLINE"
    service.client.stats.last_successful_communication = "2026-12-14 08:00:00"
    service.latest_values = EnergyModel().snapshot()
    active_alarm = {
        "timestamp": "2026-12-14T08:00:00Z",
        "name": "High Voltage",
        "severity": "WARNING",
        "measurement": "voltage_avg",
        "threshold": 635.0,
        "current_value": 640.0,
        "status": "ACTIVE",
    }
    service.latest_alarms = [active_alarm]
    monkeypatch.setattr(main, "poller", service)
    monkeypatch.setattr(main, "recent_readings", lambda limit: [])
    monkeypatch.setattr(main, "alarm_history", lambda: [active_alarm])

    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert "System health" in response.text
    assert "2026-12-14 08:00:00" in response.text
    assert "127.0.0.1" in response.text
    assert "Unit ID" in response.text
    assert "Live meter readings" in response.text
    assert "1 active alarm" in response.text
    assert "High Voltage" in response.text
