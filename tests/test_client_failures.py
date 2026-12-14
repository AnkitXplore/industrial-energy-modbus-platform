import logging
import socket

import pytest

from meterlink.client import DeviceConfig, MeterClient
from meterlink.poller import PollingService
from pymodbus.exceptions import ModbusException


def unused_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.mark.asyncio
async def test_client_reports_connection_failure() -> None:
    client = MeterClient(DeviceConfig(port=unused_tcp_port(), timeout=0.2, retries=0))

    with pytest.raises(ConnectionError):
        await client.poll()

    assert client.stats.failed_polls == 1
    assert client.stats.status == "OFFLINE"
    assert "127.0.0.1" in client.stats.last_exception
    assert "Unit ID 1" in client.stats.last_exception


@pytest.mark.asyncio
async def test_polling_loop_logs_connection_failures(monkeypatch, caplog) -> None:
    service = PollingService(DeviceConfig(poll_interval=0.25))
    service.running = True

    async def fail_poll() -> None:
        service.running = False
        raise ModbusException("simulator is offline")

    monkeypatch.setattr(service, "poll_once", fail_poll)
    with caplog.at_level(logging.WARNING, logger="meterlink.poller"):
        await service._loop()

    assert "Modbus poll failed" in caplog.text
    assert "simulator is offline" in caplog.text


@pytest.mark.asyncio
async def test_poll_counts_register_decode_failures(monkeypatch) -> None:
    class MalformedResponse:
        registers = [1]

        def isError(self) -> bool:
            return False

    class ConnectedClient:
        connected = True

        async def read_holding_registers(self, *args, **kwargs) -> MalformedResponse:
            return MalformedResponse()

        def close(self) -> None:
            self.connected = False

    client = MeterClient(DeviceConfig())
    monkeypatch.setattr(client, "client", ConnectedClient())

    with pytest.raises(ValueError, match="Expected"):
        await client.poll()

    assert client.stats.decode_errors == 1
    assert client.stats.failed_polls == 1
