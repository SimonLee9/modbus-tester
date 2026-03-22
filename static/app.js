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
        $('status-text').textContent = 'Connected';
        connectWebSocket();
    } else {
        alert('Connection failed');
    }
};

$('btn-disconnect').onclick = async () => {
    await api('POST', '/api/disconnect');
    $('status-dot').classList.remove('connected');
    $('status-text').textContent = 'Disconnected';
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
        $('status-text').textContent = 'Disconnected';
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
