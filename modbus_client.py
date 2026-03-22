# modbus_client.py
import asyncio
from pymodbus.client import AsyncModbusTcpClient

class ModbusClient:
    def __init__(self):
        self._client = None
        self._connected = False
        self._lock = asyncio.Lock()
        self._unit_id = 1

    def is_connected(self):
        return self._connected

    async def connect(self, host: str, port: int = 502, unit_id: int = 1) -> bool:
        self._unit_id = unit_id
        try:
            self._client = AsyncModbusTcpClient(host, port=port, timeout=3)
            connected = await self._client.connect()
            self._connected = connected
            return connected
        except Exception:
            self._connected = False
            return False

    async def disconnect(self):
        if self._client:
            self._client.close()
        self._connected = False

    async def read_coils(self, address: int, count: int = 1):
        if not self._connected:
            return None
        async with self._lock:
            try:
                result = await self._client.read_coils(address, count, slave=self._unit_id)
                if result.isError():
                    return None
                return result.bits[:count]
            except Exception:
                return None

    async def read_holding_registers(self, address: int, count: int = 1):
        if not self._connected:
            return None
        async with self._lock:
            try:
                result = await self._client.read_holding_registers(address, count, slave=self._unit_id)
                if result.isError():
                    return None
                return result.registers[:count]
            except Exception:
                return None

    async def write_coil(self, address: int, value: bool) -> bool:
        if not self._connected:
            return False
        async with self._lock:
            try:
                result = await self._client.write_coil(address, value, slave=self._unit_id)
                return not result.isError()
            except Exception:
                return False

    async def write_register(self, address: int, value: int) -> bool:
        if not self._connected:
            return False
        async with self._lock:
            try:
                result = await self._client.write_register(address, value, slave=self._unit_id)
                return not result.isError()
            except Exception:
                return False
