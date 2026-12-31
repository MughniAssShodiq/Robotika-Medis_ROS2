/* ==========================================================================
   EndoTeleop-ROS2 Documentation Interactivity & Live Browser Simulator
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  initProgressAndScrollSpy();
  initMobileSidebar();
  initCopyButtons();
  initCodeTabs();
  initLightbox();
  initTroubleshootingFilter();
  initQuickSearch();
  initEndoscopySimulator();
});

/* 1. Dark / Light Theme Toggle */
function initTheme() {
  const btn = document.getElementById('themeToggle');
  const saved = localStorage.getItem('endo-docs-theme');
  if (saved) document.documentElement.setAttribute('data-theme', saved);

  const updateLabel = () => {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    btn.textContent = isDark ? '☀ Light' : '☾ Dark';
  };
  updateLabel();

  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('endo-docs-theme', next);
    updateLabel();
  });
}

/* 2. Reading Progress Bar & Scroll-Spy */
function initProgressAndScrollSpy() {
  const bar = document.getElementById('progressBar');
  const sections = Array.from(document.querySelectorAll('.doc-section'));
  const navLinks = Array.from(document.querySelectorAll('.nav-link'));

  const onScroll = () => {
    const scrollTop = window.scrollY;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    bar.style.width = docHeight > 0 ? `${(scrollTop / docHeight) * 100}%` : '0%';

    let currentId = sections[0]?.id || '';
    for (const sec of sections) {
      if (sec.getBoundingClientRect().top <= 130) {
        currentId = sec.id;
      }
    }
    navLinks.forEach((link) => {
      link.classList.toggle('active', link.getAttribute('href') === `#${currentId}`);
    });
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/* 3. Mobile Sidebar Toggle */
function initMobileSidebar() {
  const toggle = document.getElementById('menuToggle');
  const sidebar = document.getElementById('sidebar');
  if (!toggle || !sidebar) return;

  toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
  sidebar.querySelectorAll('.nav-link').forEach((link) => {
    link.addEventListener('click', () => sidebar.classList.remove('open'));
  });
}

/* 4. Copy Code Buttons */
function initCopyButtons() {
  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const pre = btn.closest('.code-block').querySelector('pre');
      if (!pre) return;
      try {
        await navigator.clipboard.writeText(pre.innerText);
        const orig = btn.textContent;
        btn.textContent = '✓ Tersalin!';
        setTimeout(() => (btn.textContent = orig), 1600);
      } catch {
        btn.textContent = 'Gagal salin';
      }
    });
  });
}

/* 5. Code File Tabs */
function initCodeTabs() {
  document.querySelectorAll('.tabs').forEach((tabBar) => {
    const buttons = tabBar.querySelectorAll('.tab-btn');
    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const targetId = btn.dataset.tab;
        const container = tabBar.parentElement;
        buttons.forEach((b) => b.classList.remove('active'));
        container.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
        btn.classList.add('active');
        const targetPanel = container.querySelector(`#${targetId}`);
        if (targetPanel) targetPanel.classList.add('active');
      });
    });
  });
}

/* 6. Image Lightbox Zoom */
function initLightbox() {
  const lightbox = document.getElementById('lightbox');
  const lightboxImg = document.getElementById('lightboxImg');
  if (!lightbox || !lightboxImg) return;

  document.querySelectorAll('.zoomable').forEach((img) => {
    img.addEventListener('click', () => {
      lightboxImg.src = img.src;
      lightboxImg.alt = img.alt;
      lightbox.classList.add('open');
    });
  });

  lightbox.addEventListener('click', () => lightbox.classList.remove('open'));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') lightbox.classList.remove('open');
  });
}

/* 7. Troubleshooting Category Filter */
function initTroubleshootingFilter() {
  const pills = document.querySelectorAll('.filter-pill');
  const cards = document.querySelectorAll('.trouble-card');
  pills.forEach((pill) => {
    pill.addEventListener('click', () => {
      const cat = pill.dataset.filter;
      pills.forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      cards.forEach((card) => {
        const match = cat === 'all' || card.dataset.category === cat;
        card.style.display = match ? '' : 'none';
      });
    });
  });
}

/* 8. Quick Search Across Sections & Troubleshooting */
function initQuickSearch() {
  const input = document.getElementById('quickSearch');
  if (!input) return;

  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    const searchable = document.querySelectorAll('.doc-section');
    searchable.forEach((sec) => {
      if (!q) {
        sec.classList.remove('hidden-by-search');
        return;
      }
      const match = sec.innerText.toLowerCase().includes(q);
      sec.classList.toggle('hidden-by-search', !match);
    });
  });
}

/* 9. Interactive Live Browser Simulator (Mirrors safety_controller.py logic) */
function initEndoscopySimulator() {
  const canvas = document.getElementById('endoCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  const SAFE_MIN = 1.5;
  const SAFE_MAX = 9.5;
  const WARN_MARGIN = 0.7;
  const WORLD = 11.0;

  const MODES = {
    MICRO: { label: 'Micro-Precision (0.4x)', lin: 0.4, ang: 0.45, color: '#2ecc71' },
    STANDARD: { label: 'Standard (1.0x)', lin: 1.0, ang: 1.0, color: '#38bdf8' },
    RAPID: { label: 'Rapid Reposition (1.8x)', lin: 1.8, ang: 1.6, color: '#c084fc' },
  };

  let keyboardEnabled = true;

  let state = {
    x: 5.5,
    y: 5.5,
    theta: 0,
    mode: 'STANDARD',
    estop: false,
    status: 'SAFE',
    message: 'Siap menerima perintah teleoperasi (Keyboard / Tombol).',
    seq: 0,
    lastPubJson: '(menunggu input keyboard...)',
    lastSubTwist: 'Twist(linear.x=0.00, angular.z=0.00)',
    trail: [{ x: 5.5, y: 5.5, color: '#38bdf8' }],
  };

  const toCanvas = (wx, wy) => ({
    cx: (wx / WORLD) * canvas.width,
    cy: canvas.height - (wy / WORLD) * canvas.height,
  });

  const wallDist = (x, y) => Math.min(x - SAFE_MIN, SAFE_MAX - x, y - SAFE_MIN, SAFE_MAX - y);

  function flashButton(key) {
    const btn = document.querySelector(`[data-key="${key}"]`);
    if (!btn) return;
    btn.classList.add('key-pressed');
    setTimeout(() => btn.classList.remove('key-pressed'), 150);
  }

  function applyCommand(linBase, angBase, action = 'MOVE') {
    state.seq += 1;
    const dist = wallDist(state.x, state.y);

    // Simulasi payload yang dipublikasikan oleh Node Publisher (/surgeon_console_node)
    state.lastPubJson = JSON.stringify({
      linear_x: linBase,
      angular_z: angBase,
      mode: state.mode,
      estop: state.estop,
      action,
      seq: state.seq,
    });

    if (state.estop) {
      state.status = 'ESTOP_ACTIVE';
      state.message = 'EMERGENCY STOP AKTIF — Aktuator dikunci!';
      state.lastSubTwist = 'Twist(linear.x=0.00, angular.z=0.00) [BLOCKED: E-STOP]';
      render();
      return;
    }

    const cfg = MODES[state.mode];
    let lin = linBase * cfg.lin;
    const ang = angBase * cfg.ang;
    const dt = 0.25;

    const predX = state.x + lin * Math.cos(state.theta) * dt;
    const predY = state.y + lin * Math.sin(state.theta) * dt;
    const predDist = wallDist(predX, predY);

    let trailColor = cfg.color;

    if (predDist < 0 && predDist < dist) {
      lin = 0;
      state.status = 'BOUNDARY_CLAMPED';
      state.message = 'VIRTUAL FIXTURE AKTIF: Gerak ke dinding organ diblokir!';
      trailColor = '#ef4444';
    } else if (dist < WARN_MARGIN) {
      lin *= 0.5;
      state.status = 'WARNING';
      state.message = `PERINGATAN: Mendekati dinding organ (${dist.toFixed(2)} unit). Redaman 50%.`;
      trailColor = '#facc15';
    } else {
      state.status = 'SAFE';
      state.message = `Zona operasi aman (${cfg.label}).`;
    }

    state.theta += ang * dt;
    state.x += lin * Math.cos(state.theta) * dt;
    state.y += lin * Math.sin(state.theta) * dt;
    state.trail.push({ x: state.x, y: state.y, color: trailColor });
    if (state.trail.length > 260) state.trail.shift();

    // Simulasi output dari Node Subscriber (/endo_actuator_node) ke /turtle1/cmd_vel
    state.lastSubTwist = `Twist(linear.x=${lin.toFixed(2)}, angular.z=${ang.toFixed(2)}) [${state.status}]`;

    render();
  }

  function setMode(modeName) {
    state.mode = modeName;
    state.seq += 1;
    document.querySelectorAll('[data-sim-mode]').forEach((b) => {
      b.classList.toggle('active-mode', b.dataset.simMode === modeName);
    });
    state.message = `Mode diubah ke ${MODES[state.mode].label}.`;
    state.lastPubJson = JSON.stringify({
      linear_x: 0, angular_z: 0, mode: state.mode, estop: state.estop, action: 'STOP', seq: state.seq,
    });
    state.lastSubTwist = `Service /turtle1/set_pen -> warna ${state.mode}`;
    render();
  }

  function toggleEstop() {
    state.estop = !state.estop;
    state.seq += 1;
    state.status = state.estop ? 'ESTOP_ACTIVE' : 'SAFE';
    state.message = state.estop
      ? 'EMERGENCY STOP AKTIF — Semua aktuator dikunci!'
      : 'E-Stop dilepas. Sistem siap.';
    state.lastPubJson = JSON.stringify({
      linear_x: 0, angular_z: 0, mode: state.mode, estop: state.estop, action: 'STOP', seq: state.seq,
    });
    state.lastSubTwist = state.estop
      ? 'Twist(linear.x=0.00, angular.z=0.00) [E-STOP LOCKED]'
      : 'Twist(linear.x=0.00, angular.z=0.00) [READY]';
    const estopBtn = document.getElementById('simEstop');
    if (estopBtn) estopBtn.textContent = state.estop ? '🔓 Lepas [SPACE]' : '🛑 E-Stop [SPACE]';
    render();
  }

  function clearTrail() {
    state.seq += 1;
    state.trail = [{ x: state.x, y: state.y, color: MODES[state.mode].color }];
    state.message = 'Jejak lintasan endoskopi dibersihkan (Clear Trail).';
    state.lastPubJson = JSON.stringify({
      linear_x: 0, angular_z: 0, mode: state.mode, estop: state.estop, action: 'CLEAR_TRAIL', seq: state.seq,
    });
    state.lastSubTwist = 'Service /clear dipanggil oleh /endo_actuator_node';
    render();
  }

  function resetPose() {
    state.seq += 1;
    state.x = 5.5;
    state.y = 5.5;
    state.theta = 0;
    state.estop = false;
    state.status = 'SAFE';
    state.message = 'Posisi endoskopi direset ke pusat rongga.';
    state.trail = [{ x: 5.5, y: 5.5, color: MODES[state.mode].color }];
    state.lastPubJson = JSON.stringify({
      linear_x: 0, angular_z: 0, mode: state.mode, estop: false, action: 'RESET_POSE', seq: state.seq,
    });
    state.lastSubTwist = 'Service /turtle1/teleport_absolute(x=5.54, y=5.54, theta=0.0)';
    const estopBtn = document.getElementById('simEstop');
    if (estopBtn) estopBtn.textContent = '🛑 E-Stop [SPACE]';
    render();
  }

  function render() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Organ Cavity Background
    ctx.fillStyle = '#12263a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Subtle Grid
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.12)';
    ctx.lineWidth = 1;
    for (let i = 1; i < 11; i++) {
      const p = (i / WORLD) * canvas.width;
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, canvas.height); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(canvas.width, p); ctx.stroke();
    }

    // Virtual Fixture Safe Zone Border (1.5..9.5)
    const tl = toCanvas(SAFE_MIN, SAFE_MAX);
    const br = toCanvas(SAFE_MAX, SAFE_MIN);
    ctx.strokeStyle = state.status === 'BOUNDARY_CLAMPED' ? '#ef4444' : '#14b8a6';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([8, 5]);
    ctx.strokeRect(tl.cx, tl.cy, br.cx - tl.cx, br.cy - tl.cy);
    ctx.setLineDash([]);

    // Warning Inner Border
    const wtl = toCanvas(SAFE_MIN + WARN_MARGIN, SAFE_MAX - WARN_MARGIN);
    const wbr = toCanvas(SAFE_MAX - WARN_MARGIN, SAFE_MIN + WARN_MARGIN);
    ctx.strokeStyle = 'rgba(250, 204, 21, 0.35)';
    ctx.lineWidth = 1.2;
    ctx.strokeRect(wtl.cx, wtl.cy, wbr.cx - wtl.cx, wbr.cy - wtl.cy);

    // Label Virtual Fixture
    ctx.fillStyle = '#5eead4';
    ctx.font = '11px JetBrains Mono, monospace';
    ctx.fillText('VIRTUAL FIXTURE SAFE ZONE [1.5 - 9.5]', tl.cx + 8, tl.cy + 16);

    // Trail
    for (let i = 1; i < state.trail.length; i++) {
      const p0 = toCanvas(state.trail[i - 1].x, state.trail[i - 1].y);
      const p1 = toCanvas(state.trail[i].x, state.trail[i].y);
      ctx.strokeStyle = state.trail[i].color;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(p0.cx, p0.cy);
      ctx.lineTo(p1.cx, p1.cy);
      ctx.stroke();
    }

    // Endoscope Tip Marker
    const pos = toCanvas(state.x, state.y);
    ctx.save();
    ctx.translate(pos.cx, pos.cy);
    ctx.rotate(-state.theta);
    ctx.fillStyle = state.estop ? '#ef4444' : '#f8fafc';
    ctx.beginPath();
    ctx.moveTo(14, 0);
    ctx.lineTo(-10, -8);
    ctx.lineTo(-6, 0);
    ctx.lineTo(-10, 8);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Update Telemetry Panel
    const tel = document.getElementById('simTelemetry');
    const dist = wallDist(state.x, state.y);
    const deg = ((state.theta * 180) / Math.PI).toFixed(1);
    tel.innerHTML = `
      <span class="sim-status-badge status-${state.status}">${state.status}</span><br>
      Topik   : /endo_teleop/command → /turtle1/cmd_vel<br>
      Posisi  : X = ${state.x.toFixed(2)} | Y = ${state.y.toFixed(2)} | θ = ${deg}°<br>
      Dinding : ${dist.toFixed(2)} unit dari Virtual Fixture<br>
      Mode    : ${MODES[state.mode].label} | Seq #${state.seq}<br>
      Info    : ${state.message}
    `;

    // Update Live Pub/Sub Log
    const logEl = document.getElementById('simPubSubLog');
    if (logEl) {
      logEl.innerHTML = `
        <div class="log-title">📡 Simulasi Aliran Pesan ROS 2 (Publisher ↔ Subscriber)</div>
        <div class="log-line pub-line">[PUB] /surgeon_console_node → /endo_teleop/command : ${state.lastPubJson}</div>
        <div class="log-line sub-line">[SUB] /endo_actuator_node → /turtle1/cmd_vel : ${state.lastSubTwist}</div>
      `;
    }
  }

  // Wire UI buttons
  document.querySelectorAll('[data-sim-move]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const [lin, ang] = btn.dataset.simMove.split(',').map(Number);
      applyCommand(lin, ang);
    });
  });

  document.querySelectorAll('[data-sim-mode]').forEach((btn) => {
    btn.addEventListener('click', () => setMode(btn.dataset.simMode));
  });

  document.getElementById('simEstop')?.addEventListener('click', toggleEstop);
  document.getElementById('simClear')?.addEventListener('click', clearTrail);
  document.getElementById('simReset')?.addEventListener('click', resetPose);

  // Toggle Keyboard Control
  const toggleKbdBtn = document.getElementById('toggleKbdBtn');
  const kbdBadge = document.getElementById('kbdBadge');
  toggleKbdBtn?.addEventListener('click', () => {
    keyboardEnabled = !keyboardEnabled;
    if (kbdBadge) {
      kbdBadge.textContent = keyboardEnabled
        ? '⌨️ Kontrol Keyboard: AKTIF'
        : '⌨️ Kontrol Keyboard: NONAKTIF';
      kbdBadge.className = keyboardEnabled ? 'badge badge-teal' : 'badge badge-warn';
    }
    toggleKbdBtn.textContent = keyboardEnabled ? 'Nonaktifkan Keyboard' : 'Aktifkan Keyboard';
  });

  // Direct Physical Keyboard Listener (Mirrors surgeon_console_node.py)
  const KEY_MOVES = {
    w: [1.5, 0],
    s: [-1.5, 0],
    a: [0, 1.5],
    d: [0, -1.5],
    q: [1.0, 1.0],
    e: [1.0, -1.0],
    z: [-1.0, 1.0],
    c: [-1.0, -1.0],
  };

  document.addEventListener('keydown', (e) => {
    if (!keyboardEnabled) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    const tag = document.activeElement?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

    const k = e.key.toLowerCase();

    if (k in KEY_MOVES) {
      e.preventDefault();
      flashButton(k);
      const [lin, ang] = KEY_MOVES[k];
      applyCommand(lin, ang);
    } else if (e.key === '1') {
      flashButton('1');
      setMode('MICRO');
    } else if (e.key === '2') {
      flashButton('2');
      setMode('STANDARD');
    } else if (e.key === '3') {
      flashButton('3');
      setMode('RAPID');
    } else if (e.key === ' ') {
      e.preventDefault();
      flashButton(' ');
      toggleEstop();
    } else if (k === 'k') {
      flashButton('k');
      clearTrail();
    } else if (k === 'r') {
      flashButton('r');
      resetPose();
    }
  });

  render();
}
