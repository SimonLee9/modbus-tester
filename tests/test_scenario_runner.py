# tests/test_scenario_runner.py
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from scenario_runner import ScenarioRunner

@pytest.mark.asyncio
async def test_wait_step():
    modbus = MagicMock()
    runner = ScenarioRunner(modbus)
    steps = [{"type": "wait", "seconds": 0.1}]
    await runner.run(steps)
    assert runner.results[0]["status"] == "pass"

@pytest.mark.asyncio
async def test_write_step():
    modbus = MagicMock()
    modbus.write_register = AsyncMock(return_value=True)
    runner = ScenarioRunner(modbus)
    steps = [{"type": "write", "register": "word", "address": 50, "value": 3}]
    await runner.run(steps)
    modbus.write_register.assert_called_once_with(50, 3)
    assert runner.results[0]["status"] == "pass"

@pytest.mark.asyncio
async def test_read_check_pass():
    modbus = MagicMock()
    modbus.read_holding_registers = AsyncMock(return_value=[2])
    runner = ScenarioRunner(modbus)
    steps = [{"type": "read_check", "register": "word", "address": 40, "operator": "==", "expected": 2}]
    await runner.run(steps)
    assert runner.results[0]["status"] == "pass"

@pytest.mark.asyncio
async def test_read_check_fail():
    modbus = MagicMock()
    modbus.read_holding_registers = AsyncMock(return_value=[1])
    runner = ScenarioRunner(modbus)
    steps = [{"type": "read_check", "register": "word", "address": 40, "operator": "==", "expected": 2}]
    await runner.run(steps)
    assert runner.results[0]["status"] == "fail"

@pytest.mark.asyncio
async def test_wait_until_timeout():
    modbus = MagicMock()
    modbus.read_holding_registers = AsyncMock(return_value=[1])
    runner = ScenarioRunner(modbus)
    steps = [{"type": "wait_until", "register": "word", "address": 45, "operator": "==", "expected": 0, "timeout": 0.3}]
    await runner.run(steps)
    assert runner.results[0]["status"] == "fail"

@pytest.mark.asyncio
async def test_stop_cancels():
    modbus = MagicMock()
    runner = ScenarioRunner(modbus)
    steps = [{"type": "wait", "seconds": 10}]
    task = asyncio.create_task(runner.run(steps))
    await asyncio.sleep(0.1)
    runner.stop()
    await task
    assert runner.state == "stopped"

@pytest.mark.asyncio
async def test_move_step():
    modbus = MagicMock()
    modbus.write_register = AsyncMock(return_value=True)
    runner = ScenarioRunner(modbus)
    steps = [{"type": "move", "command": 3, "goal_id": 5}]
    await runner.run(steps)
    # goal_id written first, then command
    calls = modbus.write_register.call_args_list
    assert calls[0].args == (60, 5)   # goal_id → Word 60
    assert calls[1].args == (50, 3)   # command → Word 50
