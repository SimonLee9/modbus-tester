# main.py
import asyncio
import json
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from modbus_client import ModbusClient
from scenario_runner import ScenarioRunner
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

# Static files — mount AFTER API routes
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
