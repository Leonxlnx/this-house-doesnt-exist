// The computer in the office: {"behavior":"computer","role":"main","screens":[id, id],"keys":id,"mouse":id} on the tower, {"role":"screen","n":0|1} on the monitors, {"role":"mouse"} on the mouse.
// A click on a screen (or E on the keyboard): the person sits down to it. The pointer is free then and is the arrow on the monitors, both of them; everything typed goes into the window in front,
// and the keys, the mouse buttons and the mouse on the desk really move. Escape or a click beside the screens ends it. Without that every single key can still be pressed with a finger, and
// pushing the mouse over the desk moves the arrow. The desktop itself is office_os.js.
import * as THREE from 'three';
import { Desk, SIZE } from './office_os.js';

const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _d = new THREE.Vector3(), _q = new THREE.Quaternion(), ray = new THREE.Raycaster();
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), HZ = 1 / 30, POWER = [0.82, 0.74], STORE = 'office_pc';
/** What a key writes when a finger presses it on the board: code -> [plain, with shift]. */
const CHARS = { Space: '  ', Minus: '-_', Equal: '=+', BracketLeft: '[{', BracketRight: ']}', Backslash: '\\|', Semicolon: ';:', Quote: '\'"', Backquote: '`~', Comma: ',<', Period: '.>', Slash: '/?' }, DIGITS = ')!@#$%^&*(';
const charOf = (code, shift, caps) => { if (/^Key[A-Z]$/.test(code)) return shift !== caps ? code[3] : code[3].toLowerCase(); if (/^Digit\d$/.test(code)) return shift ? DIGITS[+code[5]] : code[5]; const p = CHARS[code]; return p ? p[shift ? 1 : 0] : null; };
const partsOf = (sys, root) => { const m = new Map(); root.traverse((n) => { const p = sys.hs(n)?.part; if (p && !m.has(p)) m.set(p, n); }); return m; };

// ---------------------------------------------------------------- monitor
const screenRole = {
  start() { this.on = true; this.level = -1; this.pic = null; const p = this.parts; this.panel = p.get('screen') ?? null; this.led = p.get('led') ?? null; this.key = null; },
  tick(dt) {
    const { sys } = this; if (!this.key && this.parts.get('power')) { const j = sys.joints?.of?.(this.parts.get('power')); if (j) { this.key = j; this.off.push(j.on('press', () => { this.on = !this.on; sys.audio?.play?.('button_down', { at: this.node, gain: 0.2, rate: 1.3 }); })); } }
    const main = this.main(), want = this.on && main?.live ? POWER[this.n] ?? 0.8 : 0; if (this.led) this.led.visible = this.on; if (!main || !this.panel) return;
    if (want && !this.pic && main.near()) { const [w, h] = SIZE[this.n]; this.pic = sys.screen?.(this.panel, w, h, (c) => main.paint(c, this.n), { hz: 0, strength: 0.15 }) ?? null; if (this.pic) { this.pic.level = this.level = 0; this.pic.redraw(); } }
    if (this.pic && this.level !== want) { const s = dt / 0.5; this.level = Math.abs(want - this.level) <= s ? want : this.level + Math.sign(want - this.level) * s; this.pic.level = this.level; }
  },
  stop() { this.pic?.stop?.(); this.pic = null; },
  use(ev) { const m = this.main(); if (!m || !this.on) { this.on = true; return true; } return m.enter(ev?.point ? { n: this.n, point: ev.point } : null); },
  words() { const m = this.main(); if (m?.mode) return ''; if (!this.on) return 'Turn on monitor'; return m?.live ? 'Use computer' : 'Turn on computer'; },
};

// ---------------------------------------------------------------- mouse: pushed over the desk it moves the arrow
const mouseRole = {
  start() { this.was = new THREE.Vector3(); this.known = false; this.joints = {}; },
  tick() {
    const { sys } = this, m = this.main(); if (!m) return; for (const k of ['left', 'right']) if (!this.joints[k] && this.parts.get(k)) { const j = sys.joints?.of?.(this.parts.get(k)); if (j) { this.joints[k] = j; this.off.push(j.on('press', () => { this.click(); if (!m.mode && m.live) m.os.down(k === 'right' ? 2 : 0, sys.time); }), j.on('release', () => { if (!m.mode && m.live) m.os.up(); })); } }
    if (!this.wheel && this.parts.get('wheel')) { const j = sys.joints?.of?.(this.parts.get('wheel')); if (j) { this.wheel = j; let at = j.value; this.off.push(j.on('change', () => { const d = ((j.value - at + 540) % 360) - 180; if (Math.abs(d) >= 15) { at = j.value; if (!m.mode && m.live) m.os.wheel(Math.sign(d)); } })); } }
    this.node.getWorldPosition(_v); if (!this.known) { this.was.copy(_v); this.known = true; return; } _d.subVectors(_v, this.was); const l = Math.hypot(_d.x, _d.z); if (l < 2e-4) return; this.was.copy(_v); if (m.mode || !m.live || l > 0.08 || Math.abs(_d.y) > 0.004 || sys.grab?.held === this.node) return;
    this.node.getWorldQuaternion(_q).invert(); _d.applyQuaternion(_q); m.nudge(_d.x * 9000, _d.z * 9000);                                        // 1200 dots per inch would be 47000: slower, a hand on a real mouse is finer than a push
  },
  click() { this.sys.audio?.play?.('mouse_click', { at: this.node, gain: 0.35 }); },
  use() { return false; },                                    // picked up like any other thing
  words() { return this.main()?.mode ? '' : null; },
};

// ---------------------------------------------------------------- tower: the computer itself
const mainRole = {
  start() {
    const { sys, hs } = this; this.live = true; this.boot = 0; this.mode = null; this.w = 0; this.spin = 1; this.voice = null; this.last = -1; this.minute = -1; this.fov = 0; this.shift = this.caps = false; this.saveAt = 0; this.back = [null, null]; this.ids = { screens: hs.screens ?? [], keys: hs.keys ?? null, mouse: hs.mouse ?? null };
    let data = {}; try { data = JSON.parse(JSON.stringify(sys.state?.get?.(STORE, {}) ?? {})); } catch { /* nothing kept */ } this.os = new Desk({ data, save: () => { this.saveAt = sys.time + 2; } }); this.key = null;
  },
  near() { return this.node.getWorldPosition(_v).distanceTo(this.sys.camera.position) < 14; },
  screens() { if (!this.mons?.length || this.mons.some((m) => m.dead)) this.mons = (this.sys.byBehavior?.('computer') ?? []).filter((c) => c.role === 'screen' && (!this.ids.screens.length || this.ids.screens.includes(c.node.userData?.id))); return this.mons; },
  mouse() { return (this.sys.byBehavior?.('computer') ?? []).find((c) => c.role === 'mouse') ?? null; },
  board() { return (this.sys.byBehavior?.('keyboard') ?? [])[0] ?? null; },
  power() {
    const { sys } = this; this.live = !this.live; if (!this.live) { this.leave(); this.boot = 0; } else { this.boot = 1.9; this.os.lock(); } sys.audio?.play?.('button_down', { at: this.node, gain: 0.3, rate: 0.9 }); this.redraw();
  },
  redraw() { this.os.touch(); for (const m of this.screens()) m.pic?.redraw(); },
  nudge(dx, dy) { const { p } = this.os; let s = p.s, x = p.x + dx, y = p.y + dy; if (s === 0 && x >= SIZE[0][0] && this.screens().some((m) => m.n === 1 && m.on)) { s = 1; x -= SIZE[0][0]; y *= SIZE[1][1] / SIZE[0][1]; } else if (s === 1 && x < 0) { s = 0; x += SIZE[0][0]; y *= SIZE[0][1] / SIZE[1][1]; } this.os.move(s, x, y); this.moved = true; },

  /** The windows are painted once and kept: while only the arrow moves, that picture is copied. */
  paint(c, n) {
    if (this.boot > 0) { const [w, h] = SIZE[n]; c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#050607'; c.fillRect(0, 0, w, h); if (n === 0 && this.boot < 1.4) { c.fillStyle = '#c9ced1'; c.font = '600 26px Inter, Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('MERRIN', w / 2, h / 2); } return; }
    const [w, h] = SIZE[n]; let b = this.back[n]; if (!b && typeof document !== 'undefined') { b = this.back[n] = document.createElement('canvas'); b.width = w; b.height = h; this.os.dirty[n] = true; } if (!b) { this.os.draw(c, n); this.os.cursor(c, n); return; }
    if (this.os.dirty[n]) this.os.draw(b.getContext('2d'), n); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.drawImage(b, 0, 0); this.os.cursor(c, n);
  },
  tick(dt) {
    const { sys } = this;
    if (!this.key && this.parts.get('power')) { const j = sys.joints?.of?.(this.parts.get('power')); if (j) { this.key = j; this.off.push(j.on('press', () => this.power())); } }
    if (this.boot > 0) { const was = this.boot; this.boot -= dt; if (this.boot <= 0 || (was >= 1.4 && this.boot < 1.4)) this.redraw(); if (this.boot <= 0) sys.audio?.play?.('beep', { at: this.node, gain: 0.12 }); }
    // fan: comes up fast, runs down slowly; a little louder right after the start
    const want = this.live ? (this.boot > 0 ? 1.35 : 1) : 0; this.spin += (want - this.spin) * (1 - Math.exp(-dt * (want > this.spin ? 2.2 : 0.7))); if (this.spin < 0.01) this.spin = 0; const fan = this.parts.get('fan'), light = this.parts.get('light'); if (light) light.visible = this.live; if (fan && this.spin) fan.rotation.z -= this.spin * 62 * dt;
    if (this.spin > 0.02) { this.voice ??= sys.audio?.loop?.('pc_fan', { at: this.node, gain: 0.3, rate: 0.8 }) ?? { }; this.voice.gain = 0.34 * this.spin; this.voice.rate = 0.55 + 0.45 * this.spin; } else if (this.voice) { this.voice.stop?.(0.3); this.voice = null; }
    if (!this.live) return; const m = this.os.now().getMinutes(); if (m !== this.minute) { this.minute = m; this.os.touch(); } const { p, dirty } = this.os;
    if ((dirty[0] || dirty[1] || this.moved || p.s !== this.seen) && sys.time - this.last >= HZ) { this.last = sys.time; for (const q of this.screens()) if (dirty[q.n] || q.n === p.s || q.n === this.seen) q.pic?.redraw(); this.seen = p.s; this.moved = false; }
    if (this.saveAt && sys.time > this.saveAt) { this.saveAt = 0; try { sys.state?.set?.(STORE, JSON.parse(JSON.stringify(this.os.data))); } catch { /* storage is full */ } }
    if (this.mode) this.look(dt); else if (this.fov) this.lens(dt);
  },

  // ---------------------------------------------------------------- the person at the computer
  enter(at = null) {
    const { sys } = this; if (this.mode || sys.play?.active || sys.grab?.held) return false; if (!this.live) { this.power(); return true; } const S = this.screens(), any = S.find((m) => m.on && m.panel); if (!any) return false; const c = sys.canvas, pl = sys.player, inp = sys.input;
    const mode = (this.mode = { off: [], center: new THREE.Vector3(), span: 0.8, held: new Map(), home: null, pressed: false }), box = new THREE.Box3(); for (const m of S) if (m.panel && m.on) box.expandByObject(m.panel); const kb = this.board(); if (kb) { kb.node.getWorldPosition(_v); _v.y += 0.02; box.expandByPoint(_v); } box.getCenter(mode.center); box.getSize(_v); mode.span = Math.hypot(_v.x, _v.z); mode.tall = _v.y;
    const mouse = this.mouse(); if (mouse) { mode.home = mouse.node.getWorldPosition(new THREE.Vector3()); any.panel.updateWorldMatrix(true, false); mode.right = new THREE.Vector3(1, 0, 0).transformDirection(any.panel.matrixWorld).setY(0).normalize(); }
    if (pl) pl.frozen = true; this.fov ||= sys.view?.fov ?? 0; if (inp) { inp.enabled = false; inp.unlock?.(); }
    if (at) { const uv = this.uvAt(S.find((m) => m.n === at.n), at.point); if (uv) this.os.move(at.n, uv.x * SIZE[at.n][0], uv.y * SIZE[at.n][1]); }
    if (c?.addEventListener) { const on = (t, n, f, o) => { t.addEventListener(n, f, o); mode.off.push(() => t.removeEventListener(n, f, o)); }; on(c, 'pointermove', (e) => this.point(e)); on(c, 'pointerdown', (e) => this.press(e)); on(globalThis, 'pointerup', (e) => this.lift(e)); on(globalThis, 'blur', () => this.letGo()); on(c, 'wheel', (e) => this.os.wheel(e.deltaY > 0 ? -1 : 1), { passive: true }); }
    if (inp?.capture) mode.off.push(inp.capture((e) => this.type(e))); mode.off.push(sys.events.on('lock', (on) => { if (on) this.leave(); })); sys.events.emit('play', { on: true, node: this.node, notes: false }); this.moved = true; return true;
  },
  leave(click = false) {
    const m = this.mode; if (!m) return; const { sys } = this; this.letGo(); this.mode = null; for (const f of m.off.splice(0)) f(); if (sys.player) sys.player.frozen = false; if (sys.input) sys.input.enabled = true; if (sys.canvas?.style) sys.canvas.style.cursor = ''; sys.events.emit('play', { on: false, node: this.node }); if (click) sys.input?.lock?.();
  },
  letGo() { const m = this.mode; if (!m) return; for (const j of m.held.values()) j.finger?.(false); m.held.clear(); if (m.pressed) { m.pressed = false; this.os.up(); } },
  /** Picture coordinates 0..1 (v down) of a world point on a monitor: a short ray straight onto the glass. */
  uvAt(m, point) { if (!m?.panel) return null; const cam = this.sys.camera; _d.copy(point).sub(cam.position); const l = _d.length(); ray.set(cam.position, _d.divideScalar(l || 1)); ray.far = l + 0.05; m.panel.updateWorldMatrix(true, false); return ray.intersectObject(m.panel, false)[0]?.uv ?? null; },
  /** The monitor under the free pointer: {m, uv} or null. */
  under(e) { const c = this.sys.canvas, w = c?.clientWidth || globalThis.innerWidth || 1, h = c?.clientHeight || globalThis.innerHeight || 1, cam = this.sys.camera; cam.updateMatrixWorld(); _v.set((e.clientX / w) * 2 - 1, 1 - (e.clientY / h) * 2, 0.5).unproject(cam); ray.set(cam.position, _v.sub(cam.position).normalize()); ray.far = 6; let best = null, d = Infinity; for (const m of this.screens()) { if (!m.on || !m.panel) continue; m.panel.updateWorldMatrix(true, false); const x = ray.intersectObject(m.panel, false)[0]; if (x?.uv && x.distance < d) { d = x.distance; best = { m, uv: x.uv }; } } return best; },
  point(e) {
    const u = this.under(e), st = this.sys.canvas?.style; if (st) st.cursor = u ? 'none' : 'default'; if (!u) return null; const [w, h] = SIZE[u.m.n]; this.os.move(u.m.n, u.uv.x * w, u.uv.y * h); this.moved = true; return u;
  },
  press(e) {
    if (!this.mode) return; const u = this.point(e); if (!u) { this.leave(true); return; } e.preventDefault?.(); const b = e.button === 2 ? 2 : 0, mouse = this.mouse(); mouse?.joints[b ? 'right' : 'left']?.finger?.(true, 0.5); if (!mouse) this.sys.audio?.play?.('mouse_click', { at: u.m.node, gain: 0.3 }); this.mode.pressed = true; this.mode.button = b ? 'right' : 'left'; this.os.down(b, this.sys.time);
  },
  lift() { const m = this.mode; if (!m?.pressed) return; m.pressed = false; this.mouse()?.joints[m.button]?.finger?.(false); this.os.up(); },
  /** Everything typed on the real keyboard. True = the game does not see it. */
  type(e) {
    const m = this.mode; if (!m) return false; if (e.type === 'keyup') { m.held.get(e.code)?.finger?.(false); m.held.delete(e.code); return false; } if (/^F(5|11|12)$/.test(e.code)) return false; if (e.code === 'Escape') { this.leave(false); return true; }
    if (!e.repeat) { const j = this.board()?.keyOf?.(e.code); if (j) { j.finger?.(true, 0.6); m.held.set(e.code, j); } } if (/^(Shift|Control|Alt|CapsLock)/.test(e.code)) return true; this.os.key({ code: e.code, char: e.key?.length === 1 ? e.key : null, shift: !!e.shiftKey, ctrl: !!(e.ctrlKey || e.metaKey) }); return true;
  },
  /** One key of the board went down under a finger, not in the mode: called by keyboard.js. Shift waits for the next key. */
  typed(code) {
    if (this.mode || !this.live || this.boot > 0) return; if (/^Shift/.test(code)) { this.shift = true; return; } if (code === 'CapsLock') { this.caps = !this.caps; return; } if (/^(Control|Alt|Meta|Context|Fn)/.test(code) && !/^Meta/.test(code)) return; this.os.key({ code, char: charOf(code, this.shift, this.caps), shift: this.shift, ctrl: false }); this.shift = false;
  },
  /** The head turns to the monitors, the picture comes closer until they and the keyboard fit, and the mouse follows the arrow over the mat. */
  look(dt) {
    const { sys, mode, os } = this, pl = sys.player, cam = sys.camera, k = 1 - Math.exp(-dt * 5); _v.copy(mode.center).sub(pl?.eye ?? cam.position); const h = Math.hypot(_v.x, _v.z), d = Math.max(_v.length(), 0.25); if (d > 3.2) { this.leave(); return; }
    if (pl?.yaw !== undefined) { const yaw = Math.atan2(-_v.x, -_v.z), pitch = Math.atan2(_v.y, h); pl.yaw += Math.atan2(Math.sin(yaw - pl.yaw), Math.cos(yaw - pl.yaw)) * k; pl.pitch += (pitch - pl.pitch) * k; }
    if (this.fov && sys.setFov) { const want = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.max((mode.span * 0.56) / (cam.aspect || 1.6), mode.tall * 0.60) / d)), 24, this.fov), now = sys.view.fov; if (Math.abs(want - now) > 0.05) sys.setFov(now + (want - now) * k); }
    const mouse = this.mouse(), body = mouse && sys.physics?.body?.(mouse.node); if (!body || !mode.home || !body.isDynamic?.() || sys.grab?.held === mouse.node) return; const { p } = os, u = (p.s ? SIZE[0][0] + p.x * 1.25 : p.x) / (SIZE[0][0] * 2) - 0.25, v = p.y / SIZE[p.s][1] - 0.5; mouse.node.getWorldPosition(_v); if (_v.distanceTo(mode.home) > 0.25) { mode.home.copy(_v); return; }
    _w.copy(mode.home).addScaledVector(mode.right, clamp(u, -0.25, 0.75) * 0.10); _w.x += -mode.right.z * v * 0.05; _w.z += mode.right.x * v * 0.05; _w.sub(_v); _w.y = 0; const l = _w.length(); if (l < 0.0012) return; _w.multiplyScalar(Math.min(14, 0.5 / l)); const lv = body.linvel(); body.setLinvel({ x: _w.x, y: lv.y, z: _w.z }, true);
  },
  /** Afterwards the lens goes back. */
  lens(dt) { const { sys } = this, now = sys.view?.fov; if (!sys.setFov || now === undefined) { this.fov = 0; return; } const d = this.fov - now; if (Math.abs(d) < 0.1) { sys.setFov(this.fov); this.fov = 0; } else sys.setFov(now + d * (1 - Math.exp(-dt * 7))); },
  stop() { this.leave(); this.voice?.stop?.(0.2); this.voice = null; },
  use(ev) { return ev?.part === 'power' ? false : this.enter(); },
  words(ev) { if (this.mode) return ''; if (ev?.part === 'power') return this.live ? 'Turn off computer' : 'Turn on computer'; return this.live ? 'Use computer' : 'Turn on computer'; },
};
const ROLES = { main: mainRole, screen: screenRole, mouse: mouseRole };

export default {
  name: 'computer',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.hs = hs; this.role = ROLES[hs.role] ? hs.role : 'main'; this.n = hs.n ? 1 : 0; this.off = []; this.parts = partsOf(sys, node); Object.assign(this, ROLES[this.role]); this.start(); },
  main() { if (this.role === 'main') return this; if (!this._main || this._main.dead) this._main = (this.sys.byBehavior?.('computer') ?? []).find((c) => c.role === 'main') ?? null; return this._main; },
  update(dt) { this.tick(dt); },
  dispose() { this.dead = true; this.stop?.(); for (const f of this.off) f(); this.off.length = 0; },
  interact(kind, ev) { if (kind !== 'use' || ev?.held || ev?.part === 'power' || ev?.part === 'left' || ev?.part === 'right' || ev?.part === 'wheel') return false; return this.use(ev); },
  prompt(ev) { return ev?.held ? null : this.words(ev); },
};
