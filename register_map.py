"""Register map definitions for RBM mobile robot Modbus TCP interface."""

MAX_BIT = 72
MAX_WORD = 128

# ---------------------------------------------------------------------------
# Bit registers (coils / discrete inputs), addresses 0~71
# ---------------------------------------------------------------------------
BIT_REGISTERS = {}

# 0~15: Box digital input (RO)
for i in range(16):
    BIT_REGISTERS[i] = {
        "name": f"Box DI {i}",
        "access": "RO",
        "group": "digital_input",
    }

# 16~31: Box digital output (RW)
for i in range(16, 32):
    BIT_REGISTERS[i] = {
        "name": f"Box DO {i - 16}",
        "access": "RW",
        "group": "digital_output",
    }

# 32~39: reserved (RO)
for i in range(32, 40):
    BIT_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 40~41: Motor connection (RO)
BIT_REGISTERS[40] = {"name": "Motor1 Connection", "access": "RO", "group": "connection"}
BIT_REGISTERS[41] = {"name": "Motor2 Connection", "access": "RO", "group": "connection"}

# 42~43: Lidar connection (RO)
BIT_REGISTERS[42] = {"name": "Lidar1 Connection", "access": "RO", "group": "connection"}
BIT_REGISTERS[43] = {"name": "Lidar2 Connection", "access": "RO", "group": "connection"}

# 44~49: reserved (RO)
for i in range(44, 50):
    BIT_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 50~52: PDU state (RO)
BIT_REGISTERS[50] = {"name": "PDU state power", "access": "RO", "group": "pdu"}
BIT_REGISTERS[51] = {"name": "PDU state emo", "access": "RO", "group": "pdu"}
BIT_REGISTERS[52] = {"name": "PDU state charge", "access": "RO", "group": "pdu"}

# 53~59: reserved (RO)
for i in range(53, 60):
    BIT_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 60~61: SLAM/RRS connection (RO)
BIT_REGISTERS[60] = {"name": "SLAM connection", "access": "RO", "group": "connection"}
BIT_REGISTERS[61] = {"name": "RRS connection", "access": "RO", "group": "connection"}

# 62~71: reserved (RO)
for i in range(62, 72):
    BIT_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# ---------------------------------------------------------------------------
# Word registers (holding / input registers), addresses 0~127
# ---------------------------------------------------------------------------
WORD_REGISTERS = {}

# 0~5: pose/velocity (RO, group "pose")
WORD_REGISTERS[0] = {"name": "pose x", "access": "RO", "group": "pose", "unit": "0.01m", "signed": True}
WORD_REGISTERS[1] = {"name": "pose y", "access": "RO", "group": "pose", "unit": "0.01m", "signed": True}
WORD_REGISTERS[2] = {"name": "pose rz", "access": "RO", "group": "pose", "unit": "0.01deg", "signed": True}
WORD_REGISTERS[3] = {"name": "vel vx", "access": "RO", "group": "pose", "unit": "0.01m/s", "signed": True}
WORD_REGISTERS[4] = {"name": "vel vy", "access": "RO", "group": "pose", "unit": "0.01m/s", "signed": True}
WORD_REGISTERS[5] = {"name": "vel wz", "access": "RO", "group": "pose", "unit": "0.01deg/s", "signed": True}

# 6~7: reserved
for i in range(6, 8):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 8: motor_command (RW, group "command")
WORD_REGISTERS[8] = {"name": "motor_command", "access": "RW", "group": "command"}

# 9: reserved
WORD_REGISTERS[9] = {"name": "reserved_9", "access": "RO", "group": "reserved"}

# 10~15: motor info (RO, group "motor")
WORD_REGISTERS[10] = {"name": "Motor1 Status", "access": "RO", "group": "motor"}
WORD_REGISTERS[11] = {"name": "Motor1 Temp", "access": "RO", "group": "motor", "unit": "1degC", "signed": True}
WORD_REGISTERS[12] = {"name": "Motor1 Current", "access": "RO", "group": "motor", "unit": "0.1A", "signed": True}
WORD_REGISTERS[13] = {"name": "Motor2 Status", "access": "RO", "group": "motor"}
WORD_REGISTERS[14] = {"name": "Motor2 Temp", "access": "RO", "group": "motor", "unit": "1degC", "signed": True}
WORD_REGISTERS[15] = {"name": "Motor2 Current", "access": "RO", "group": "motor", "unit": "0.1A", "signed": True}

# 16~19: reserved
for i in range(16, 20):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 20~28: gyro/imu (RO, group "gyro")
_gyro_names = [
    "gyro ax", "gyro ay", "gyro az",
    "gyro gx", "gyro gy", "gyro gz",
    "gyro mx", "gyro my", "gyro mz",
]
for idx, i in enumerate(range(20, 29)):
    WORD_REGISTERS[i] = {
        "name": _gyro_names[idx],
        "access": "RO",
        "group": "gyro",
        "signed": True,
    }

# 29: reserved
WORD_REGISTERS[29] = {"name": "reserved_29", "access": "RO", "group": "reserved"}

# 30~34: battery (RO, group "battery")
WORD_REGISTERS[30] = {"name": "bat in", "access": "RO", "group": "battery", "unit": "0.1V", "signed": True}
WORD_REGISTERS[31] = {"name": "bat out", "access": "RO", "group": "battery", "unit": "0.1V", "signed": True}
WORD_REGISTERS[32] = {"name": "bat current", "access": "RO", "group": "battery", "unit": "0.1A", "signed": True}
WORD_REGISTERS[33] = {"name": "power", "access": "RO", "group": "battery", "unit": "0.1W", "signed": True}
WORD_REGISTERS[34] = {"name": "total power", "access": "RO", "group": "battery", "unit": "0.1Wh", "signed": True}

# 35~39: reserved
for i in range(35, 40):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 40~47: SLAM/auto/charge/dock state (RO, group "status")
WORD_REGISTERS[40] = {"name": "SLAM localization", "access": "RO", "group": "status"}
WORD_REGISTERS[41] = {"name": "inlier_ratio", "access": "RO", "group": "status"}
WORD_REGISTERS[42] = {"name": "inlier_error", "access": "RO", "group": "status"}
WORD_REGISTERS[43] = {"name": "mapping_ratio", "access": "RO", "group": "status"}
WORD_REGISTERS[44] = {"name": "mapping_error", "access": "RO", "group": "status"}
WORD_REGISTERS[45] = {"name": "auto state", "access": "RO", "group": "status"}
WORD_REGISTERS[46] = {"name": "charge state", "access": "RO", "group": "status"}
WORD_REGISTERS[47] = {"name": "dock state", "access": "RO", "group": "status"}

# 48~49: reserved
for i in range(48, 50):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 50~61: move command (RW, group "command")
WORD_REGISTERS[50] = {"name": "control_move_command", "access": "RW", "group": "command"}
WORD_REGISTERS[51] = {"name": "jog vx", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[52] = {"name": "jog vy", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[53] = {"name": "jog wz", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[54] = {"name": "target x", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[55] = {"name": "target y", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[56] = {"name": "target z", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[57] = {"name": "target rz", "access": "RW", "group": "command", "signed": True}
WORD_REGISTERS[58] = {"name": "target preset", "access": "RW", "group": "command"}
WORD_REGISTERS[59] = {"name": "target method", "access": "RW", "group": "command"}
WORD_REGISTERS[60] = {"name": "goal id", "access": "RW", "group": "command"}
WORD_REGISTERS[61] = {"name": "goal preset", "access": "RW", "group": "command"}

# 62~64: reserved
for i in range(62, 65):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 65~66: move/dock control (RW, group "command")
WORD_REGISTERS[65] = {"name": "move control", "access": "RW", "group": "command"}
WORD_REGISTERS[66] = {"name": "dock control", "access": "RW", "group": "command"}

# 67~69: reserved
for i in range(67, 70):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 70~78: move result (RO, group "result")
_result_names = [
    "move result code", "result x", "result y", "result z", "result rz",
    "result preset", "result method", "result goal id", "result goal preset",
]
for idx, i in enumerate(range(70, 79)):
    WORD_REGISTERS[i] = {"name": _result_names[idx], "access": "RO", "group": "result"}

# 79: reserved
WORD_REGISTERS[79] = {"name": "reserved_79", "access": "RO", "group": "reserved"}

# 80~83: mapping (RW, group "command")
_mapping_names = ["mapping command", "mapping param1", "mapping param2", "mapping param3"]
for idx, i in enumerate(range(80, 84)):
    WORD_REGISTERS[i] = {"name": _mapping_names[idx], "access": "RW", "group": "command"}

# 84~89: reserved
for i in range(84, 90):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 90~93: localization (RW, group "command")
_loc_names = ["localization command", "localization param1", "localization param2", "localization param3"]
for idx, i in enumerate(range(90, 94)):
    WORD_REGISTERS[i] = {"name": _loc_names[idx], "access": "RW", "group": "command"}

# 94~95: reserved
for i in range(94, 96):
    WORD_REGISTERS[i] = {"name": f"reserved_{i}", "access": "RO", "group": "reserved"}

# 96~98: safety (RW, group "command")
WORD_REGISTERS[96] = {"name": "safety flag clear", "access": "RW", "group": "command"}
WORD_REGISTERS[97] = {"name": "safety lidar state", "access": "RW", "group": "command"}
WORD_REGISTERS[98] = {"name": "safety field zone", "access": "RW", "group": "command"}

# 99: reserved
WORD_REGISTERS[99] = {"name": "reserved_99", "access": "RO", "group": "reserved"}

# 100~103: pose detail (RW, group "pose")
WORD_REGISTERS[100] = {"name": "pose x detail LSB", "access": "RW", "group": "pose"}
WORD_REGISTERS[101] = {"name": "pose x detail MSB", "access": "RW", "group": "pose"}
WORD_REGISTERS[102] = {"name": "pose y detail LSB", "access": "RW", "group": "pose"}
WORD_REGISTERS[103] = {"name": "pose y detail MSB", "access": "RW", "group": "pose"}

# 104~127: config registers (RW, group "config")
for i in range(104, 128):
    WORD_REGISTERS[i] = {"name": f"config_{i}", "access": "RW", "group": "config"}


def get_monitoring_groups():
    """Return a dict grouping read-only word register addresses by group name.

    Only includes registers with access == "RO" and group != "reserved".
    """
    groups = {}
    for addr, reg in WORD_REGISTERS.items():
        if reg["access"] == "RO" and reg["group"] != "reserved":
            groups.setdefault(reg["group"], []).append(addr)
    # Sort addresses within each group
    for key in groups:
        groups[key].sort()
    return groups
