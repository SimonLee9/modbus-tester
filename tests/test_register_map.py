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
