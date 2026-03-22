# tests/test_modbus_client.py
import pytest
import asyncio
from modbus_client import ModbusClient

@pytest.mark.asyncio
async def test_initial_state():
    client = ModbusClient()
    assert client.is_connected() == False

@pytest.mark.asyncio
async def test_connect_invalid_host():
    client = ModbusClient()
    result = await client.connect("192.168.255.255", 502, unit_id=1)
    assert result == False
    assert client.is_connected() == False

@pytest.mark.asyncio
async def test_read_without_connection():
    client = ModbusClient()
    result = await client.read_holding_registers(0, 6)
    assert result is None

@pytest.mark.asyncio
async def test_write_without_connection():
    client = ModbusClient()
    result = await client.write_register(50, 3)
    assert result == False
