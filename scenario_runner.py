# scenario_runner.py
import asyncio
import operator

OPS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
}

class ScenarioRunner:
    def __init__(self, modbus_client):
        self.modbus = modbus_client
        self.results = []
        self.current_step = -1
        self.state = "idle"  # idle, running, paused, stopped
        self._pause_event = asyncio.Event()
        self._pause_event.set()
        self._stop_flag = False

    async def run(self, steps: list):
        self.results = []
        self.state = "running"
        self._stop_flag = False
        self._pause_event.set()

        for i, step in enumerate(steps):
            if self._stop_flag:
                self.state = "stopped"
                return
            await self._pause_event.wait()
            self.current_step = i
            result = await self._execute_step(step)
            if self._stop_flag:
                self.state = "stopped"
                return
            self.results.append(result)

        if not self._stop_flag:
            self.state = "completed"

    async def _execute_step(self, step: dict) -> dict:
        step_type = step["type"]
        try:
            if step_type == "wait":
                await self._wait(step["seconds"])
                return {"status": "pass", "step": step}
            elif step_type == "write":
                ok = await self._write(step)
                return {"status": "pass" if ok else "fail", "step": step}
            elif step_type == "read_check":
                ok = await self._read_check(step)
                return {"status": "pass" if ok else "fail", "step": step}
            elif step_type == "wait_until":
                ok = await self._wait_until(step)
                return {"status": "pass" if ok else "fail", "step": step}
            elif step_type == "move":
                ok = await self._move(step)
                return {"status": "pass" if ok else "fail", "step": step}
            elif step_type == "dock":
                ok = await self.modbus.write_register(66, step["command"])
                return {"status": "pass" if ok else "fail", "step": step}
            elif step_type == "localization":
                ok = await self._localization(step)
                return {"status": "pass" if ok else "fail", "step": step}
            else:
                return {"status": "fail", "step": step, "error": f"unknown type: {step_type}"}
        except Exception as e:
            return {"status": "fail", "step": step, "error": str(e)}

    async def _wait(self, seconds: float):
        end = asyncio.get_event_loop().time() + seconds
        while asyncio.get_event_loop().time() < end:
            if self._stop_flag:
                return
            await asyncio.sleep(min(0.05, max(0, end - asyncio.get_event_loop().time())))

    async def _write(self, step: dict) -> bool:
        if step["register"] == "bit":
            return await self.modbus.write_coil(step["address"], bool(step["value"]))
        else:
            return await self.modbus.write_register(step["address"], step["value"])

    async def _read_check(self, step: dict) -> bool:
        if step["register"] == "bit":
            result = await self.modbus.read_coils(step["address"], 1)
            value = int(result[0]) if result else None
        else:
            result = await self.modbus.read_holding_registers(step["address"], 1)
            value = result[0] if result else None
        if value is None:
            return False
        op_func = OPS.get(step["operator"], operator.eq)
        return op_func(value, step["expected"])

    async def _wait_until(self, step: dict) -> bool:
        timeout = step.get("timeout", 30)
        end = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < end:
            if self._stop_flag:
                return False
            ok = await self._read_check(step)
            if ok:
                return True
            await asyncio.sleep(0.2)
        return False

    async def _move(self, step: dict) -> bool:
        # Write parameters first, then command
        goal_id = step.get("goal_id", 0)
        ok1 = await self.modbus.write_register(60, goal_id)
        ok2 = await self.modbus.write_register(50, step["command"])
        return ok1 and ok2

    async def _localization(self, step: dict) -> bool:
        x = step.get("x", 0)
        y = step.get("y", 0)
        rz = step.get("rz", 0)
        ok1 = await self.modbus.write_register(91, x)
        ok2 = await self.modbus.write_register(92, y)
        ok3 = await self.modbus.write_register(93, rz)
        ok4 = await self.modbus.write_register(90, step["command"])
        return ok1 and ok2 and ok3 and ok4

    def pause(self):
        self.state = "paused"
        self._pause_event.clear()

    def resume(self):
        self.state = "running"
        self._pause_event.set()

    def stop(self):
        self._stop_flag = True
        self._pause_event.set()  # unblock if paused

    def get_status(self) -> dict:
        return {
            "state": self.state,
            "current_step": self.current_step,
            "results": self.results
        }
