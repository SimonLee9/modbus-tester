# RBM Modbus Tester — Design Spec

## Overview

주원로보틱스 RBM (모바일 로봇) 을 Modbus TCP로 제어하고 모니터링하는 웹 기반 테스트 도구.
Windows 전용 kimons 프로그램 대신 Linux/Mac/Windows 어디서든 브라우저로 사용 가능.

## Architecture

```
브라우저 (HTML/JS)
    ↕ WebSocket (실시간 모니터링 데이터)
    ↕ REST API (명령, 수동 R/W)
FastAPI 서버 (Python, port 8080)
    ↕ pymodbus (unit_id=1)
RBM 로봇 (Modbus TCP Server)
```

- FastAPI 서버가 백그라운드에서 주기적으로 (500ms) Modbus 레지스터를 폴링
- 폴링은 배치 읽기로 최적화: Bit 0~67 (1회), Word 0~47 (1회), Word 70~78 (1회), Word 100~103 (1회) — 총 4회 Modbus 트랜잭션/사이클
- 읽은 값을 WebSocket으로 브라우저에 푸시
- 명령/수동 R/W는 REST API로 처리
- Modbus 접근은 asyncio Lock으로 직렬화 (폴링과 수동 R/W 충돌 방지)
- Modbus 타임아웃: 3초
- Unit ID, 폴링 주기 등은 연결 바에서 설정 가능

## Tech Stack

- **Backend:** Python, FastAPI, uvicorn, pymodbus
- **Frontend:** HTML, CSS, JavaScript (프레임워크 없이 vanilla JS)
- **Communication:** WebSocket (모니터링), REST (명령/R/W)

## File Structure

```
modbus_tester/
├── main.py              # FastAPI 서버 + WebSocket + Modbus 폴링
├── modbus_client.py     # pymodbus 래퍼 (연결, 읽기, 쓰기)
├── register_map.py      # RBM(2) 레지스터 정의
├── static/
│   ├── index.html       # 단일 페이지 UI
│   ├── style.css        # 스타일
│   └── app.js           # WebSocket + UI + API 호출
└── requirements.txt     # 의존성
```

## UI Layout

단일 페이지, 상단에서 하단으로:

### 1. 연결 바
- IP 주소 입력 (기본값: 192.168.0.1)
- Port 입력 (기본값: 502)
- Unit ID 입력 (기본값: 1)
- Connect / Disconnect 버튼
- 연결 상태 표시 (연결됨/끊김)

### 2. 탭 구성

5개 탭으로 구분:

#### 탭 1: 모니터링
4개 카드로 구분:

**Pose & Velocity**
| 항목 | 주소 | 비고 |
|------|------|------|
| pose x | Word 0 | |
| pose y | Word 1 | |
| pose rz | Word 2 | |
| vel vx | Word 3 | |
| vel vy | Word 4 | |
| vel wz | Word 5 | |
| pose x detail | Word 100~101 | LSB/MSB |
| pose y detail | Word 102~103 | LSB/MSB |

**Motor**
| 항목 | 주소 | 비고 |
|------|------|------|
| Motor1 Connection | Bit 40 | |
| Motor2 Connection | Bit 41 | |
| Motor1 Status | Word 10 | |
| Motor1 Temp | Word 11 | |
| Motor1 Current | Word 12 | |
| Motor2 Status | Word 13 | |
| Motor2 Temp | Word 14 | |
| Motor2 Current | Word 15 | |

**Battery**
| 항목 | 주소 | 비고 |
|------|------|------|
| bat in | Word 30 | |
| bat out | Word 31 | |
| bat current | Word 32 | |
| power | Word 33 | |
| total power | Word 34 | |

**Status**
| 항목 | 주소 | 비고 |
|------|------|------|
| PDU power | Bit 50 | |
| PDU emo | Bit 51 | |
| PDU charge | Bit 52 | |
| Connection SLAMNAV | Bit 60 | |
| Connection TASK | Bit 61 | |
| Lidar1 Connection | Bit 42 | |
| Lidar2 Connection | Bit 43 | |
| SLAM localization | Word 40 | none:0, busy:1, good:2 |
| inlier_ratio | Word 41 | |
| inlier_error | Word 42 | |
| mapping_ratio | Word 43 | |
| mapping_error | Word 44 | |
| auto state | Word 45 | stop:0, move:1, pause:2, error:3, notready:4, vir:5 |
| charge state | Word 46 | none:0, ready:1, bat_on:2, charging:3, finish:4, fail:5 |
| dock state | Word 47 | undock:0, dock:1 |

#### 탭 2: 명령

**Move Command**
- Command 선택: goal(3), byName(5) — Jog(1), target(2)도 Excel에 정의되어 있으나 현재 goal만 작동됨
- goal id 입력 (Word 60)
- 실행 순서: 파라미터(Word 60 등) 먼저 쓰기 → 그 다음 command(Word 50) 쓰기
- pause(1) / resume(2) / stop(3) 버튼 → Word 65
- 결과 표시: Word 70(command type), 71(result: accept=1/reject=2), 72~75(x/y/z/rz), 76(goal id), 77(preset), 78(method)

**Dock**
- dock(1) / undock(2) / stop(3) 버튼 → Word 66

**Localization**
- command 선택: init(1), start(2), stop(3), semiauto(4)
- x, y, rz 입력 → Word 91, 92, 93
- 실행 순서: 파라미터(Word 91~93) 먼저 쓰기 → 그 다음 command(Word 90) 쓰기

**Motor Init**
- init 버튼 → Word 8에 1 쓰기

**Safety Flag**
- clear(1) / set(2) 버튼 → Word 96

**Safety Lidar** (소스코드에서 확인)
- State: ON(1) / OFF(0) → Word 97
- Field Zone: zone index 입력 → Word 98

#### 탭 3: 수동 R/W

- 레지스터 종류 선택: Bit (Coil) / Word (Holding Register)
- 주소 입력
- 값 입력 (쓰기 시)
- Read / Write 버튼
- 결과 표시

#### 탭 4: 시나리오

**시나리오 에디터**
- 스텝 추가: 드롭다운으로 종류 선택 + 파라미터 입력 + 추가 버튼
- 스텝 목록: 순서 변경 (위/아래 화살표), 삭제 가능
- 저장 / 불러오기 버튼 (브라우저에서 파일 다운로드/업로드 — 클라이언트 사이드)

**스텝 종류:**
- **Write** — 레지스터 종류 (Bit/Word) + 주소 + 값
- **Read & Check** — 레지스터 종류 + 주소 + 기대값 + 비교 연산 (==, !=, >, <)
- **Wait** — 대기 시간 (초)
- **Wait Until** — 레지스터 종류 + 주소 + 기대값 + 비교 연산 + 타임아웃(초)
- **Move Command** — command 종류 + goal id
- **Dock** — dock / undock / stop
- **Localization** — command + x, y, rz

**실행 컨트롤:**
- 실행 / 일시정지 / 중지 버튼
- 진행 표시: 현재 스텝 하이라이트, 각 스텝 결과 (성공/실패/대기중)

**저장 형식 (JSON):**
```json
{
  "name": "시나리오 이름",
  "steps": [
    {"type": "localization", "command": 1, "x": 100, "y": 200, "rz": 0},
    {"type": "wait", "seconds": 3},
    {"type": "read_check", "register": "word", "address": 40, "operator": "==", "expected": 2},
    {"type": "move", "command": 3, "goal_id": 5},
    {"type": "wait_until", "register": "word", "address": 45, "operator": "==", "expected": 0, "timeout": 60}
  ]
}
```

#### 탭 5: 로그

- 통신 이력 실시간 표시
- 각 항목: 타임스탬프 + 방향 (TX/RX) + 레지스터 종류 + 주소 + 값
- 자동 스크롤 (토글 가능)
- 로그 지우기 버튼

## Modbus Register Map (RBM (2))

### Bit Address (Coils)

**Read-only:**
- 0~15: Box digital input
- 40~41: Motor1/2 Connection
- 42~43: Lidar1/2 Connection
- 50: PDU state power
- 51: PDU state emo

**Read/Write:**
- 16~31: Box digital output
- 52: PDU state charge
- 60: Connection Check SLAMNAV
- 61: Connection Check TASK

### Word Address (Holding Registers)

**Read-only 모니터링:**
- 0~5: pose, velocity
- 10~15: motor status/temp/current
- 20~28: gyro/imu
- 30~34: battery
- 40~47: SLAM/auto/charge/dock state
- 70~78: move result
- 100~103: pose detail (LSB/MSB)

**Read/Write 명령:**
- 8: motor init
- 50~66: move command, dock
- 80~83: mapping command
- 90~93: localization command
- 96: safety flag clear
- 97: safety lidar state (0=OFF, 1=ON)
- 98: safety field zone (zone index)
- 100~127: config 영역 (pose detail, localization 파라미터, drive 파라미터, 로봇 사이즈 등)

## REST API Endpoints

- `POST /api/connect` — Modbus TCP 연결 (body: {ip, port})
- `POST /api/disconnect` — 연결 해제
- `POST /api/read` — 레지스터 읽기 (body: {type: "bit"|"word", address, count})
- `POST /api/write` — 레지스터 쓰기 (body: {type: "bit"|"word", address, value})
- `POST /api/scenario/run` — 시나리오 실행 (body: {steps: [...]})
- `POST /api/scenario/pause` — 시나리오 일시정지
- `POST /api/scenario/resume` — 시나리오 재개
- `POST /api/scenario/stop` — 시나리오 중지
- `GET /api/scenario/status` — 시나리오 실행 상태
- `WebSocket /ws` — 실시간 모니터링 데이터 스트림

## WebSocket Message Format

서버 → 클라이언트 (500ms 주기):
```json
{
  "bits": {"0": 0, "1": 1, "40": 1, "41": 0, ...},
  "words": {"0": 1234, "1": 5678, "10": 3, ...},
  "connected": true
}
```
- bits: Bit 주소를 키로, 0 또는 1 값
- words: Word 주소를 키로, 16비트 정수값 (unsigned로 전송, UI에서 signed 해석 필요 시 변환)
- 레지스터 값은 원시값(raw) 그대로 전송. 단위 변환은 UI에서 처리

## Data Types & Units (소스코드 기준)

모든 Holding Register는 16비트 unsigned short. signed 값은 `double_to_ushort` 변환 사용 (signed 해석 필요).

| 주소 | 항목 | 단위 | 변환 |
|------|------|------|------|
| Word 0 | pose x | 0.01m | raw / 100.0 = m |
| Word 1 | pose y | 0.01m | raw / 100.0 = m |
| Word 2 | pose rz | 0.01deg | raw / 100.0 = deg |
| Word 3 | vel vx | 0.01m/s | raw / 100.0 = m/s |
| Word 4 | vel vy | 0.01m/s | raw / 100.0 = m/s |
| Word 5 | vel wz | 0.01deg/s | raw / 100.0 = deg/s |
| Word 11,14 | motor temp | 1 deg C | raw 그대로 |
| Word 12,15 | motor current | 0.1A | raw / 10.0 = A |
| Word 30 | bat in | 0.1V | raw / 10.0 = V |
| Word 31 | bat out | 0.1V | raw / 10.0 = V |
| Word 32 | bat current | 0.1A | raw / 10.0 = A |
| Word 33 | power | 0.1W | raw / 10.0 = W |
| Word 34 | total power | 0.1Wh | raw / 10.0 = Wh |
| Word 100~101 | pose x detail | 1mm | LSB + (MSB << 16), signed 32비트 |
| Word 102~103 | pose y detail | 1mm | LSB + (MSB << 16), signed 32비트 |

signed 변환: 16비트 unsigned를 signed로 해석 (값 > 32767이면 값 - 65536)

## Error Handling

- Modbus 연결 실패 시 UI에 에러 메시지 표시
- 통신 타임아웃 시 재연결 시도하지 않고 사용자에게 알림
- 시나리오 실행 중 Read & Check 실패 시 해당 스텝을 Fail로 표시하고 계속 진행 (중단하지 않음)
- Wait Until 타임아웃 시 해당 스텝을 Fail로 표시하고 다음 스텝으로 진행
- 시나리오 실행 중 Write 실패 (Modbus 에러) 시 해당 스텝을 Fail로 표시하고 다음 스텝으로 진행
