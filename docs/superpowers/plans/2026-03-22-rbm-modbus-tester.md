# RBM Modbus Tester Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a web-based Modbus TCP tester for 주원로보틱스 RBM mobile robot with real-time monitoring, command control, manual R/W, scenario automation, and communication logging.

**Architecture:** Python FastAPI backend serves a single-page web UI. The backend polls the robot's Modbus registers at 500ms intervals via pymodbus, pushes data to the browser over WebSocket, and exposes REST endpoints for commands and manual register access. All Modbus access is serialized with an asyncio Lock.

**Tech Stack:** Python 3, FastAPI, uvicorn, pymodbus, HTML/CSS/JS (vanilla)

**Spec:** `docs/superpowers/specs/2026-03-22-rbm-modbus-tester-design.md`

**Reference:** `~/ws/app_modbus_rrs/ModbusServerAddressMap.h` — C++ Modbus server source for register structure and data types

---

## File Structure

```
modbus_tester/
├── main.py              # FastAPI app, REST endpoints, WebSocket, background poller
├── modbus_client.py     # pymodbus async wrapper (connect, disconnect, read, write with Lock)
├── register_map.py      # Register definitions: address, name, type, R/W, unit, group
├── scenario_runner.py   # Scenario step execution engine
├── static/
│   ├── index.html       # Single page: connection bar + 5 tabs
│   ├── style.css        # Layout and styling
│   └── app.js           # WebSocket, REST calls, UI logic, scenario editor
├── requirements.txt     # fastapi, uvicorn, pymodbus, websockets
└── tests/
    ├── test_register_map.py
    ├── test_modbus_client.py
    └── test_scenario_runner.py
```

---

### Task 1: Project Setup & Register Map

**Files:**
- Create: `requirements.txt`
- Create: `register_map.py`
- Create: `tests/test_register_map.py`

- [ ] **Step 1: Create requirements.txt**

```
fastapi>=0.104.0
uvicorn>=0.24.0
pymodbus>=3.6.0
websockets>=12.0
pytest>=7.0.0
pytest-asyncio>=0.23.0
```

- [ ] **Step 2: Initialize git repo, create .gitignore, install dependencies**

```bash
cd /home/rainbow/ws/modbus_tester
git init
cat > .gitignore << 'EOF'
__pycache__/
*.pyc
.pytest_cache/
venv/
*.egg-info/
EOF
pip install -r requirements.txt
```

- [ ] **Step 2.5: Create tests/__init__.py**

Run: `mkdir -p tests && touch tests/__init__.py`

- [ ] **Step 3: Write the register map test**

```python
# tests/test_register_map.py
from register_map import BIT_REGISTERS, WORD_REGISTERS, get_monitoring_groups

def test_bit_registers_has_motor_connection():
    motor1 = BIT_REGISTERS[40]
    assert motor1["name"] == "Motor1 Connection"
    assert motor1["access"] == "RO"

def test_word_registers_has_pose_x():
    pose_x = WORD_REGISTERS[0]
    assert pose_x["name"] == "pose x"
    assert pose_x["unit"] == "0.01m"
    assert pose_x["access"] == "RO"
    assert pose_x["group"] == "pose"

def test_word_registers_has_move_command():
    cmd = WORD_REGISTERS[50]
    assert cmd["access"] == "RW"

def test_monitoring_groups():
    groups = get_monitoring_groups()
    assert "pose" in groups
    assert "motor" in groups
    assert "battery" in groups
    assert "status" in groups
```

- [ ] **Step 4: Run test to verify it fails**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/test_register_map.py -v`
Expected: FAIL — module not found

- [ ] **Step 5: Implement register_map.py**

Define all registers from the spec. Each register is a dict with keys: `name`, `access` ("RO"/"RW"), `group`, `unit` (optional), `signed` (bool, optional). Use the address as the dict key.

Bit registers (72 total, address 0~71):
- 0~15: Box digital input (RO)
- 16~31: Box digital output (RW)
- 32~39: reserved (RO)
- 40~41: Motor connection (RO)
- 42~43: Lidar connection (RO)
- 44~49: reserved (RO)
- 50: PDU power (RO)
- 51: PDU emo (RO)
- 52: PDU charge (RO)
- 53~59: reserved (RO)
- 60: SLAMNAV connection (RO)
- 61: RRS connection (RO)
- 62~71: reserved (RO)

Word registers (128 total, address 0~127):
- See spec and `ModbusServerAddressMap.h` for full mapping
- Include unit conversion info from modbus.cpp source:
  - pose: 0.01m, signed
  - velocity: 0.01m/s (vx,vy), 0.01deg/s (wz), signed
  - motor temp: 1 degC, motor current: 0.1A, signed
  - battery: 0.1V, 0.1A, 0.1W, 0.1Wh, signed
  - pose detail: LSB+MSB → signed 32-bit, 1mm

`get_monitoring_groups()` returns a dict grouping read-only registers by group name for the monitoring tab.

Also define constants:
```python
MAX_BIT = 72
MAX_WORD = 128
```

Note on bit access levels (from source code):
- Bit 52 (PDU charge): RO in source (despite spec saying RW)
- Bit 60 (SLAM connection): RO in source
- Bit 61 (RRS connection): RO in source
- Follow the source code's access levels since that is the actual robot implementation.

- [ ] **Step 6: Run test to verify it passes**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/test_register_map.py -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add .gitignore requirements.txt register_map.py tests/
git commit -m "feat: add project setup and register map definitions"
```

---

### Task 2: Modbus Client Wrapper

**Files:**
- Create: `modbus_client.py`
- Create: `tests/test_modbus_client.py`

- [ ] **Step 1: Write the modbus client test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /home/rainbow/ws/modbus_tester && pip install pytest-asyncio -q && python -m pytest tests/test_modbus_client.py -v`
Expected: FAIL

- [ ] **Step 3: Implement modbus_client.py**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/test_modbus_client.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modbus_client.py tests/test_modbus_client.py
git commit -m "feat: add async modbus TCP client wrapper with lock serialization"
```

---

### Task 3: FastAPI Server — Connection & Manual R/W Endpoints

**Files:**
- Create: `main.py`

- [ ] **Step 1: Implement main.py with connection and R/W endpoints**

```python
# main.py
import asyncio
import json
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from modbus_client import ModbusClient
from register_map import BIT_REGISTERS, WORD_REGISTERS, get_monitoring_groups, MAX_BIT, MAX_WORD

app = FastAPI()
modbus = ModbusClient()
log_entries = []
ws_clients = set()

class ConnectRequest(BaseModel):
    ip: str
    port: int = 502
    unit_id: int = 1

class ReadRequest(BaseModel):
    type: str  # "bit" or "word"
    address: int
    count: int = 1

class WriteRequest(BaseModel):
    type: str  # "bit" or "word"
    address: int
    value: int

def add_log(direction: str, reg_type: str, address: int, value, success: bool = True):
    entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
        "direction": direction,
        "type": reg_type,
        "address": address,
        "value": value,
        "success": success
    }
    log_entries.append(entry)
    if len(log_entries) > 1000:
        log_entries.pop(0)

@app.post("/api/connect")
async def connect(req: ConnectRequest):
    result = await modbus.connect(req.ip, req.port, req.unit_id)
    if result:
        asyncio.create_task(polling_loop())
    return {"connected": result}

@app.post("/api/disconnect")
async def disconnect():
    await modbus.disconnect()
    return {"connected": False}

@app.get("/api/status")
async def status():
    return {"connected": modbus.is_connected()}

@app.post("/api/read")
async def read_register(req: ReadRequest):
    if req.type == "bit":
        result = await modbus.read_coils(req.address, req.count)
        values = [int(b) for b in result] if result else None
    else:
        result = await modbus.read_holding_registers(req.address, req.count)
        values = list(result) if result else None
    success = values is not None
    add_log("RX", req.type, req.address, values, success)
    return {"success": success, "values": values}

@app.post("/api/write")
async def write_register(req: WriteRequest):
    if req.type == "bit":
        result = await modbus.write_coil(req.address, bool(req.value))
    else:
        result = await modbus.write_register(req.address, req.value)
    add_log("TX", req.type, req.address, req.value, result)
    return {"success": result}

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    ws_clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_clients.discard(ws)

async def polling_loop():
    while modbus.is_connected():
        data = {"bits": {}, "words": {}, "connected": True, "logs": log_entries[-50:]}
        # Read bits 0~71
        bits = await modbus.read_coils(0, MAX_BIT)
        if bits:
            for i, b in enumerate(bits):
                data["bits"][str(i)] = int(b)
        # Read words 0~47
        words1 = await modbus.read_holding_registers(0, 48)
        if words1:
            for i, w in enumerate(words1):
                data["words"][str(i)] = w
        # Read words 70~78
        words2 = await modbus.read_holding_registers(70, 9)
        if words2:
            for i, w in enumerate(words2):
                data["words"][str(70 + i)] = w
        # Read words 100~103
        words3 = await modbus.read_holding_registers(100, 4)
        if words3:
            for i, w in enumerate(words3):
                data["words"][str(100 + i)] = w

        dead = set()
        for ws in ws_clients:
            try:
                await ws.send_json(data)
            except Exception:
                dead.add(ws)
        ws_clients -= dead

        await asyncio.sleep(0.5)

# Static files — mount AFTER API routes
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
```

- [ ] **Step 2: Verify server starts**

Run: `cd /home/rainbow/ws/modbus_tester && mkdir -p static && echo '<h1>test</h1>' > static/index.html && timeout 3 python main.py || true`
Expected: Server starts on port 8080 (exits after 3s timeout)

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: add FastAPI server with connection, R/W endpoints, WebSocket polling"
```

---

### Task 4: Scenario Runner

**Files:**
- Create: `scenario_runner.py`
- Create: `tests/test_scenario_runner.py`

- [ ] **Step 1: Write scenario runner tests**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/test_scenario_runner.py -v`
Expected: FAIL

- [ ] **Step 3: Implement scenario_runner.py**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/test_scenario_runner.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scenario_runner.py tests/test_scenario_runner.py
git commit -m "feat: add scenario runner with wait, write, read_check, move, dock, localization steps"
```

---

### Task 5: Integrate Scenario Runner into main.py

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Add scenario imports and endpoints to main.py**

Insert the following BEFORE `app.mount("/static", ...)` line in main.py:

```python
from scenario_runner import ScenarioRunner

scenario = ScenarioRunner(modbus)

class ScenarioRequest(BaseModel):
    steps: list

@app.post("/api/scenario/run")
async def scenario_run(req: ScenarioRequest):
    if scenario.state == "running":
        return {"error": "scenario already running"}
    asyncio.create_task(scenario.run(req.steps))
    return {"started": True}

@app.post("/api/scenario/pause")
async def scenario_pause():
    scenario.pause()
    return {"state": scenario.state}

@app.post("/api/scenario/resume")
async def scenario_resume():
    scenario.resume()
    return {"state": scenario.state}

@app.post("/api/scenario/stop")
async def scenario_stop():
    scenario.stop()
    return {"state": scenario.state}

@app.get("/api/scenario/status")
async def scenario_status():
    return scenario.get_status()
```

- [ ] **Step 2: Commit**

```bash
git add main.py
git commit -m "feat: integrate scenario runner endpoints into FastAPI server"
```

---

### Task 6: Frontend — Complete Web UI

This task creates all three frontend files (HTML, CSS, JS) together since they are tightly coupled.

**Files:**
- Create: `static/index.html`
- Create: `static/style.css`
- Create: `static/app.js`

- [ ] **Step 1: Create static/index.html**

Key requirements for HTML structure:
- `<link>` to `style.css`, `<script>` to `app.js` (defer)
- Connection bar (`#connection-bar`): inputs for IP (`#input-ip`, default "192.168.0.1"), Port (`#input-port`, default "502"), Unit ID (`#input-unit-id`, default "1"), Connect button (`#btn-connect`), Disconnect button (`#btn-disconnect`), status dot (`#status-dot`)
- Tab bar (`#tab-bar`): 5 buttons with `data-tab` attributes: "monitoring", "command", "manual-rw", "scenario", "log"
- Tab content divs (`#tab-monitoring`, `#tab-command`, etc.) — only active one visible

**Monitoring tab** — 4 cards in a grid:
- Pose & Velocity card: table with `<td>` elements having IDs: `val-pose-x`, `val-pose-y`, `val-pose-rz`, `val-vel-vx`, `val-vel-vy`, `val-vel-wz`, `val-pose-x-detail`, `val-pose-y-detail`
- Motor card: `val-motor1-conn`, `val-motor2-conn`, `val-motor1-status`, `val-motor1-temp`, `val-motor1-current`, `val-motor2-status`, `val-motor2-temp`, `val-motor2-current`
- Battery card: `val-bat-in`, `val-bat-out`, `val-bat-current`, `val-power`, `val-total-power`
- Status card: `val-pdu-power`, `val-pdu-emo`, `val-pdu-charge`, `val-slam-conn`, `val-rrs-conn`, `val-lidar1-conn`, `val-lidar2-conn`, `val-slam-loc`, `val-inlier-ratio`, `val-inlier-error`, `val-mapping-ratio`, `val-mapping-error`, `val-auto-state`, `val-charge-state`, `val-dock-state`

**Command tab** — grouped sections:
- Move: `<select id="move-cmd">` with options goal(3)/byName(5), `<input id="move-goal-id">`, `<button id="btn-move-exec">`, pause/resume/stop buttons (`#btn-move-pause`, `#btn-move-resume`, `#btn-move-stop`), result display `#move-result`
- Dock: buttons `#btn-dock`, `#btn-undock`, `#btn-dock-stop`
- Localization: `<select id="loc-cmd">` with init(1)/start(2)/stop(3)/semiauto(4), inputs `#loc-x`, `#loc-y`, `#loc-rz`, `<button id="btn-loc-exec">`
- Motor Init: `<button id="btn-motor-init">`
- Safety Flag: buttons `#btn-safety-clear`, `#btn-safety-set`
- Safety Lidar: buttons `#btn-lidar-on`, `#btn-lidar-off`, input `#lidar-zone`, `<button id="btn-lidar-zone">`

**Manual R/W tab**:
- `<select id="rw-type">` (bit/word), `<input id="rw-address">`, `<input id="rw-value">`, `<button id="btn-read">`, `<button id="btn-write">`, result `#rw-result`

**Scenario tab**:
- Step editor: `<select id="step-type">` (wait/write/read_check/wait_until/move/dock/localization), dynamic parameter area `#step-params`, `<button id="btn-add-step">`
- Step list: `<div id="step-list">` — each step rendered as a row with index, description, up/down/delete buttons
- File controls: `<button id="btn-save-scenario">`, `<input type="file" id="load-scenario">`, `<button id="btn-load-scenario">`
- Run controls: `<button id="btn-scenario-run">`, `<button id="btn-scenario-pause">`, `<button id="btn-scenario-resume">`, `<button id="btn-scenario-stop">`
- Scenario name: `<input id="scenario-name">`

**Log tab**:
- `<table id="log-table">` with thead (Time, Dir, Type, Addr, Value, OK), `<tbody id="log-body">`
- `<button id="btn-log-clear">`, `<label><input type="checkbox" id="log-autoscroll" checked> Auto-scroll</label>`

- [ ] **Step 2: Create static/style.css**

Key CSS rules:

```css
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; }

/* Connection bar */
#connection-bar { display: flex; align-items: center; gap: 10px; padding: 10px 20px; background: #2c3e50; color: white; position: sticky; top: 0; z-index: 100; }
#connection-bar input { width: 140px; padding: 6px 10px; border: 1px solid #555; border-radius: 4px; background: #34495e; color: white; }
#connection-bar input#input-port,
#connection-bar input#input-unit-id { width: 70px; }
#status-dot { width: 12px; height: 12px; border-radius: 50%; background: #e74c3c; display: inline-block; }
#status-dot.connected { background: #2ecc71; }

/* Buttons */
button { padding: 6px 14px; border: none; border-radius: 4px; cursor: pointer; font-size: 13px; }
.btn-connect { background: #27ae60; color: white; }
.btn-disconnect { background: #e74c3c; color: white; }
.btn-primary { background: #3498db; color: white; }
.btn-warning { background: #e67e22; color: white; }
.btn-danger { background: #e74c3c; color: white; }
.btn-success { background: #27ae60; color: white; }
.btn-small { padding: 3px 8px; font-size: 12px; }

/* Tabs */
#tab-bar { display: flex; background: #ecf0f1; border-bottom: 2px solid #bdc3c7; }
#tab-bar button { background: none; padding: 10px 20px; border-bottom: 2px solid transparent; margin-bottom: -2px; }
#tab-bar button.active { border-bottom-color: #3498db; color: #3498db; font-weight: bold; }
.tab-content { display: none; padding: 20px; }
.tab-content.active { display: block; }

/* Cards */
.card-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 16px; }
.card h3 { margin-bottom: 10px; font-size: 15px; color: #2c3e50; border-bottom: 1px solid #eee; padding-bottom: 6px; }
.card table { width: 100%; }
.card td { padding: 4px 8px; font-size: 13px; }
.card tr:nth-child(even) { background: #f9f9f9; }
.card td:last-child { text-align: right; font-family: monospace; font-weight: bold; }

/* Command groups */
.cmd-group { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 16px; margin-bottom: 12px; }
.cmd-group h3 { margin-bottom: 10px; font-size: 15px; }
.cmd-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.cmd-row label { width: 100px; font-size: 13px; }
.cmd-row input, .cmd-row select { padding: 5px 8px; border: 1px solid #ccc; border-radius: 4px; }

/* Manual R/W */
#rw-result { margin-top: 10px; padding: 10px; background: #ecf0f1; border-radius: 4px; font-family: monospace; min-height: 40px; }

/* Scenario */
.step-item { display: flex; align-items: center; gap: 8px; padding: 8px; border: 1px solid #ddd; border-radius: 4px; margin-bottom: 4px; background: white; }
.step-item.running { background: #fff3cd; border-color: #ffc107; }
.step-item.pass { background: #d4edda; border-color: #28a745; }
.step-item.fail { background: #f8d7da; border-color: #dc3545; }
.step-item .step-desc { flex: 1; font-size: 13px; }
.step-item .step-num { font-weight: bold; width: 30px; }

/* Log */
#log-table { width: 100%; border-collapse: collapse; font-family: monospace; font-size: 12px; }
#log-table th { background: #2c3e50; color: white; padding: 6px; text-align: left; position: sticky; top: 0; }
#log-table td { padding: 4px 6px; border-bottom: 1px solid #eee; }
#log-table tr:nth-child(even) { background: #f9f9f9; }
.log-container { max-height: 500px; overflow-y: auto; }
.log-fail { color: #e74c3c; }

@media (max-width: 768px) { .card-grid { grid-template-columns: 1fr; } }
```

- [ ] **Step 3: Create static/app.js**

Complete JavaScript implementation:

```javascript
// === State ===
let ws = null;
let scenarioSteps = [];
let scenarioPolling = null;

// === Helpers ===
function $(id) { return document.getElementById(id); }
function toSigned16(v) { return v > 32767 ? v - 65536 : v; }
function toSigned32(lsb, msb) {
    let val = (msb << 16) | lsb;
    if (val > 0x7FFFFFFF) val -= 0x100000000;
    return val;
}

async function api(method, url, body = null) {
    const opts = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(url, opts);
    return res.json();
}

async function writeWord(address, value) {
    return api('POST', '/api/write', { type: 'word', address, value });
}

// === Connection ===
$('btn-connect').onclick = async () => {
    const ip = $('input-ip').value;
    const port = parseInt($('input-port').value);
    const unit_id = parseInt($('input-unit-id').value);
    const res = await api('POST', '/api/connect', { ip, port, unit_id });
    if (res.connected) {
        $('status-dot').classList.add('connected');
        connectWebSocket();
    } else {
        alert('Connection failed');
    }
};

$('btn-disconnect').onclick = async () => {
    await api('POST', '/api/disconnect');
    $('status-dot').classList.remove('connected');
    if (ws) { ws.close(); ws = null; }
};

function connectWebSocket() {
    const wsUrl = `ws://${location.host}/ws`;
    ws = new WebSocket(wsUrl);
    ws.onmessage = (e) => {
        const data = JSON.parse(e.data);
        updateMonitoring(data);
        updateLogs(data.logs || []);
    };
    ws.onclose = () => {
        $('status-dot').classList.remove('connected');
    };
}

// === Tab Switching ===
document.querySelectorAll('#tab-bar button').forEach(btn => {
    btn.onclick = () => {
        document.querySelectorAll('#tab-bar button').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        btn.classList.add('active');
        $('tab-' + btn.dataset.tab).classList.add('active');
    };
});

// === Monitoring ===
const STATE_MAPS = {
    auto: { 0: 'stop', 1: 'move', 2: 'pause', 3: 'error', 4: 'notready', 5: 'vir' },
    charge: { 0: 'none', 1: 'ready', 2: 'bat_on', 3: 'charging', 4: 'finish', 5: 'fail' },
    dock: { 0: 'undock', 1: 'dock' },
    loc: { 0: 'none', 1: 'busy', 2: 'good' }
};

function updateMonitoring(data) {
    const b = data.bits || {};
    const w = data.words || {};

    // Pose & Velocity (0.01m, 0.01deg, signed)
    if (w['0'] !== undefined) $('val-pose-x').textContent = (toSigned16(w['0']) / 100).toFixed(2) + ' m';
    if (w['1'] !== undefined) $('val-pose-y').textContent = (toSigned16(w['1']) / 100).toFixed(2) + ' m';
    if (w['2'] !== undefined) $('val-pose-rz').textContent = (toSigned16(w['2']) / 100).toFixed(2) + ' deg';
    if (w['3'] !== undefined) $('val-vel-vx').textContent = (toSigned16(w['3']) / 100).toFixed(2) + ' m/s';
    if (w['4'] !== undefined) $('val-vel-vy').textContent = (toSigned16(w['4']) / 100).toFixed(2) + ' m/s';
    if (w['5'] !== undefined) $('val-vel-wz').textContent = (toSigned16(w['5']) / 100).toFixed(2) + ' deg/s';

    // Pose detail (32-bit signed, 1mm)
    if (w['100'] !== undefined && w['101'] !== undefined) {
        $('val-pose-x-detail').textContent = toSigned32(w['100'], w['101']) + ' mm';
    }
    if (w['102'] !== undefined && w['103'] !== undefined) {
        $('val-pose-y-detail').textContent = toSigned32(w['102'], w['103']) + ' mm';
    }

    // Motor
    const bitText = (v) => v ? 'ON' : 'OFF';
    if (b['40'] !== undefined) $('val-motor1-conn').textContent = bitText(b['40']);
    if (b['41'] !== undefined) $('val-motor2-conn').textContent = bitText(b['41']);
    if (w['10'] !== undefined) $('val-motor1-status').textContent = w['10'];
    if (w['11'] !== undefined) $('val-motor1-temp').textContent = toSigned16(w['11']) + ' C';
    if (w['12'] !== undefined) $('val-motor1-current').textContent = (toSigned16(w['12']) / 10).toFixed(1) + ' A';
    if (w['13'] !== undefined) $('val-motor2-status').textContent = w['13'];
    if (w['14'] !== undefined) $('val-motor2-temp').textContent = toSigned16(w['14']) + ' C';
    if (w['15'] !== undefined) $('val-motor2-current').textContent = (toSigned16(w['15']) / 10).toFixed(1) + ' A';

    // Battery (0.1V, 0.1A, 0.1W, 0.1Wh, signed)
    if (w['30'] !== undefined) $('val-bat-in').textContent = (toSigned16(w['30']) / 10).toFixed(1) + ' V';
    if (w['31'] !== undefined) $('val-bat-out').textContent = (toSigned16(w['31']) / 10).toFixed(1) + ' V';
    if (w['32'] !== undefined) $('val-bat-current').textContent = (toSigned16(w['32']) / 10).toFixed(1) + ' A';
    if (w['33'] !== undefined) $('val-power').textContent = (toSigned16(w['33']) / 10).toFixed(1) + ' W';
    if (w['34'] !== undefined) $('val-total-power').textContent = (toSigned16(w['34']) / 10).toFixed(1) + ' Wh';

    // Status bits
    if (b['50'] !== undefined) $('val-pdu-power').textContent = bitText(b['50']);
    if (b['51'] !== undefined) $('val-pdu-emo').textContent = bitText(b['51']);
    if (b['52'] !== undefined) $('val-pdu-charge').textContent = bitText(b['52']);
    if (b['60'] !== undefined) $('val-slam-conn').textContent = bitText(b['60']);
    if (b['61'] !== undefined) $('val-rrs-conn').textContent = bitText(b['61']);
    if (b['42'] !== undefined) $('val-lidar1-conn').textContent = bitText(b['42']);
    if (b['43'] !== undefined) $('val-lidar2-conn').textContent = bitText(b['43']);

    // Status words
    if (w['40'] !== undefined) $('val-slam-loc').textContent = STATE_MAPS.loc[w['40']] || w['40'];
    if (w['41'] !== undefined) $('val-inlier-ratio').textContent = w['41'];
    if (w['42'] !== undefined) $('val-inlier-error').textContent = w['42'];
    if (w['43'] !== undefined) $('val-mapping-ratio').textContent = w['43'];
    if (w['44'] !== undefined) $('val-mapping-error').textContent = w['44'];
    if (w['45'] !== undefined) $('val-auto-state').textContent = STATE_MAPS.auto[w['45']] || w['45'];
    if (w['46'] !== undefined) $('val-charge-state').textContent = STATE_MAPS.charge[w['46']] || w['46'];
    if (w['47'] !== undefined) $('val-dock-state').textContent = STATE_MAPS.dock[w['47']] || w['47'];

    // Move result
    if (w['70'] !== undefined) {
        const resultText = w['71'] === 1 ? 'accept' : w['71'] === 2 ? 'reject' : '-';
        $('move-result').textContent = `cmd:${w['70']} result:${resultText} goal:${w['76'] || '-'} x:${w['72'] || '-'} y:${w['73'] || '-'} rz:${w['75'] || '-'}`;
    }
}

// === Commands ===
$('btn-move-exec').onclick = async () => {
    const cmd = parseInt($('move-cmd').value);
    const goalId = parseInt($('move-goal-id').value) || 0;
    await writeWord(60, goalId);
    await writeWord(50, cmd);
};
$('btn-move-pause').onclick = () => writeWord(65, 1);
$('btn-move-resume').onclick = () => writeWord(65, 2);
$('btn-move-stop').onclick = () => writeWord(65, 3);

$('btn-dock').onclick = () => writeWord(66, 1);
$('btn-undock').onclick = () => writeWord(66, 2);
$('btn-dock-stop').onclick = () => writeWord(66, 3);

$('btn-loc-exec').onclick = async () => {
    const x = parseInt($('loc-x').value) || 0;
    const y = parseInt($('loc-y').value) || 0;
    const rz = parseInt($('loc-rz').value) || 0;
    await writeWord(91, x);
    await writeWord(92, y);
    await writeWord(93, rz);
    await writeWord(90, parseInt($('loc-cmd').value));
};

$('btn-motor-init').onclick = () => writeWord(8, 1);
$('btn-safety-clear').onclick = () => writeWord(96, 1);
$('btn-safety-set').onclick = () => writeWord(96, 2);
$('btn-lidar-on').onclick = () => writeWord(97, 1);
$('btn-lidar-off').onclick = () => writeWord(97, 0);
$('btn-lidar-zone').onclick = () => writeWord(98, parseInt($('lidar-zone').value) || 0);

// === Manual R/W ===
$('btn-read').onclick = async () => {
    const type = $('rw-type').value;
    const addr = parseInt($('rw-address').value);
    const res = await api('POST', '/api/read', { type, address: addr, count: 1 });
    $('rw-result').textContent = res.success ? `Value: ${JSON.stringify(res.values)}` : 'Read failed';
};
$('btn-write').onclick = async () => {
    const type = $('rw-type').value;
    const addr = parseInt($('rw-address').value);
    const val = parseInt($('rw-value').value);
    const res = await api('POST', '/api/write', { type, address: addr, value: val });
    $('rw-result').textContent = res.success ? 'Write OK' : 'Write failed';
};

// === Scenario Editor ===
const STEP_PARAMS = {
    wait: ['seconds'],
    write: ['register', 'address', 'value'],
    read_check: ['register', 'address', 'operator', 'expected'],
    wait_until: ['register', 'address', 'operator', 'expected', 'timeout'],
    move: ['command', 'goal_id'],
    dock: ['command'],
    localization: ['command', 'x', 'y', 'rz']
};

$('step-type').onchange = () => {
    const type = $('step-type').value;
    const params = STEP_PARAMS[type] || [];
    const area = $('step-params');
    area.innerHTML = '';
    params.forEach(p => {
        const label = document.createElement('label');
        label.textContent = p + ': ';
        label.style.marginRight = '4px';
        const input = document.createElement('input');
        input.id = 'sp-' + p;
        input.style.width = '80px';
        input.style.marginRight = '10px';
        if (p === 'register') { input.value = 'word'; input.placeholder = 'bit/word'; }
        if (p === 'operator') { input.value = '=='; input.placeholder = '==,!=,>,<'; }
        area.appendChild(label);
        area.appendChild(input);
    });
};
$('step-type').dispatchEvent(new Event('change'));

$('btn-add-step').onclick = () => {
    const type = $('step-type').value;
    const step = { type };
    (STEP_PARAMS[type] || []).forEach(p => {
        const val = $('sp-' + p).value;
        step[p] = (p === 'register' || p === 'operator') ? val : (parseFloat(val) || 0);
    });
    scenarioSteps.push(step);
    renderSteps();
};

function renderSteps() {
    const list = $('step-list');
    list.innerHTML = '';
    scenarioSteps.forEach((step, i) => {
        const div = document.createElement('div');
        div.className = 'step-item';
        div.id = 'step-' + i;
        const desc = Object.entries(step).map(([k,v]) => `${k}:${v}`).join(' ');
        div.innerHTML = `
            <span class="step-num">${i + 1}</span>
            <span class="step-desc">${desc}</span>
            <button class="btn-small" onclick="moveStep(${i},-1)">Up</button>
            <button class="btn-small" onclick="moveStep(${i},1)">Down</button>
            <button class="btn-small btn-danger" onclick="deleteStep(${i})">Del</button>
        `;
        list.appendChild(div);
    });
}

window.moveStep = (i, dir) => {
    const j = i + dir;
    if (j < 0 || j >= scenarioSteps.length) return;
    [scenarioSteps[i], scenarioSteps[j]] = [scenarioSteps[j], scenarioSteps[i]];
    renderSteps();
};

window.deleteStep = (i) => {
    scenarioSteps.splice(i, 1);
    renderSteps();
};

$('btn-save-scenario').onclick = () => {
    const name = $('scenario-name').value || 'scenario';
    const data = { name, steps: scenarioSteps };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name + '.json';
    a.click();
};

$('btn-load-scenario').onclick = () => $('load-scenario').click();
$('load-scenario').onchange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
        const data = JSON.parse(ev.target.result);
        scenarioSteps = data.steps || [];
        $('scenario-name').value = data.name || '';
        renderSteps();
    };
    reader.readAsText(file);
};

$('btn-scenario-run').onclick = async () => {
    await api('POST', '/api/scenario/run', { steps: scenarioSteps });
    startScenarioPolling();
};
$('btn-scenario-pause').onclick = () => api('POST', '/api/scenario/pause');
$('btn-scenario-resume').onclick = () => api('POST', '/api/scenario/resume');
$('btn-scenario-stop').onclick = async () => {
    await api('POST', '/api/scenario/stop');
    stopScenarioPolling();
};

function startScenarioPolling() {
    stopScenarioPolling();
    scenarioPolling = setInterval(async () => {
        const status = await api('GET', '/api/scenario/status');
        // Update step highlights
        document.querySelectorAll('.step-item').forEach((el, i) => {
            el.className = 'step-item';
            if (i === status.current_step && status.state === 'running') el.classList.add('running');
            if (status.results[i]) el.classList.add(status.results[i].status);
        });
        if (status.state === 'completed' || status.state === 'stopped') {
            stopScenarioPolling();
        }
    }, 500);
}

function stopScenarioPolling() {
    if (scenarioPolling) { clearInterval(scenarioPolling); scenarioPolling = null; }
}

// === Log ===
let lastLogCount = 0;

function updateLogs(logs) {
    if (logs.length === lastLogCount) return;
    const tbody = $('log-body');
    const newLogs = logs.slice(lastLogCount);
    newLogs.forEach(log => {
        const tr = document.createElement('tr');
        if (!log.success) tr.className = 'log-fail';
        tr.innerHTML = `<td>${log.timestamp}</td><td>${log.direction}</td><td>${log.type}</td><td>${log.address}</td><td>${JSON.stringify(log.value)}</td><td>${log.success ? 'OK' : 'FAIL'}</td>`;
        tbody.appendChild(tr);
    });
    lastLogCount = logs.length;
    if ($('log-autoscroll').checked) {
        const container = document.querySelector('.log-container');
        container.scrollTop = container.scrollHeight;
    }
}

$('btn-log-clear').onclick = () => {
    $('log-body').innerHTML = '';
    lastLogCount = 0;
};
```

- [ ] **Step 4: Verify page loads**

Run: `cd /home/rainbow/ws/modbus_tester && timeout 3 python main.py &>/dev/null & sleep 1 && curl -s http://localhost:8080 | grep -c 'app.js'; kill %1 2>/dev/null`
Expected: 1 (script tag found)

- [ ] **Step 5: Commit**

```bash
git add static/
git commit -m "feat: add complete web UI with monitoring, commands, manual R/W, scenario, and logging"
```

---

### Task 7: Integration Test & Polish

**Files:**
- Modify: any files as needed

- [ ] **Step 1: Run all tests**

Run: `cd /home/rainbow/ws/modbus_tester && python -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 2: Start server and verify in browser**

Run: `cd /home/rainbow/ws/modbus_tester && python main.py`
Open browser at http://localhost:8080 and verify:
- Page loads with all 5 tabs
- Connection bar shows inputs and buttons
- Tabs switch correctly
- All monitoring cards render
- Command buttons present
- Manual R/W interface visible
- Scenario editor with step type dropdown and parameter inputs
- Log tab with table

- [ ] **Step 3: Fix any issues found**

- [ ] **Step 4: Final commit**

```bash
git add .gitignore requirements.txt register_map.py modbus_client.py main.py scenario_runner.py static/ tests/
git commit -m "feat: RBM Modbus Tester v1.0 - complete implementation"
```
