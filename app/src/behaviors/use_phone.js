// The phone can be used: {"behavior": ["use_phone", "gadget_screen"]} (gadget_screen draws the lock screen, the photo and the weather and lets it sleep; this one is asked first).
// With the phone in the hand the right button is the finger on the glass: press and move, a ring shows where it is, letting go taps there, a quick move swipes (up from the lower edge =
// home, right = back). E turns the page as before. Apps: messages (cook/FAMILY.md), calculator, timer that really rings, light, photo, weather, note.
import * as THREE from 'three';
import { clamp, isHeld, note, propOf, sound } from './use_common.js';

const W = 384, H = 802, FONT = 'Inter, "Helvetica Neue", Arial, sans-serif', GLASS = 0.0668;       // pixels of gadget_screen.js, width of the glass in metres
export const THREADS = [
  ['Jess', '#b5653f', [[0, 'Theo says popsicles'], [1, 'Of course he does'], [0, 'Where are you'], [1, 'Kitchen. Phone is in the kitchen too']]],
  ['Dave', '#3a8f5d', [[0, 'Need the sawhorses back?'], [1, 'Keep em till the party'], [0, 'Whose ladder'], [1, 'Mine. Sorry. Sunday']]],
  ['Karen, office', '#4b7bb8', [[0, 'Ribbon photo is on the front page, your ear is in it'], [1, 'Best ear in the county']]],
  ['Mom', '#6d5796', [[0, 'We bring the potato salad'], [1, 'You are the best'], [0, 'I know']]],
  ['Library', '#5a6066', [[0, 'A book is due on Tuesday']]],
];
const APPS = [['messages', 'Messages', '#3a8f5d'], ['photo', 'Photos', '#d9a13a'], ['weather', 'Weather', '#4b7bb8'], ['notes', 'Notes', '#c9a25a'], ['calc', 'Calculator', '#3b3f45'], ['timer', 'Timer', '#a5452f'], ['torch', 'Light', '#6d5796']];
const KEYS = ['C', '±', '%', '÷', '7', '8', '9', '×', '4', '5', '6', '−', '1', '2', '3', '+', '0', '.', '⌫', '='];
const LIST = ['corn, 8 ears', 'ice', 'popsicles', 'charcoal', 'dog food', 'screws 2 1/2'];
/** Four rules and percent, as on every phone: enter(k) returns the text on the display. */
export class Calc {
  constructor() { this.clear(); }
  clear() { this.a = null; this.op = null; this.t = '0'; this.fresh = true; }
  get value() { return parseFloat(this.t) || 0; }
  show(x) { this.t = !Number.isFinite(x) ? 'Error' : Math.abs(x) >= 1e10 || (x !== 0 && Math.abs(x) < 1e-7) ? x.toExponential(4) : String(+x.toFixed(8)); this.fresh = true; }
  solve() { if (this.op === null || this.a === null) return; const b = this.value, a = this.a; this.show({ '+': a + b, '−': a - b, '×': a * b, '÷': b === 0 ? NaN : a / b }[this.op]); this.a = null; this.op = null; }
  enter(k) {
    if (this.t === 'Error' && k !== 'C') this.clear(); if (k === 'C') this.clear(); else if (/^\d$/.test(k)) { if (this.fresh) { this.t = k; this.fresh = false; } else if (this.t.replace(/\D/g, '').length < 10) this.t = this.t === '0' ? k : this.t + k; } else if (k === '.') { if (this.fresh) { this.t = '0.'; this.fresh = false; } else if (!this.t.includes('.')) this.t += '.'; }
    else if (k === '⌫') { if (!this.fresh) this.t = this.t.length > 1 ? this.t.slice(0, -1) : '0'; } else if (k === '±') this.t = this.t.startsWith('-') ? this.t.slice(1) : this.value ? '-' + this.t : this.t; else if (k === '%') this.show((this.a !== null && /[+−]/.test(this.op) ? this.a : 1) * this.value / 100); else if (k === '=') this.solve(); else { if (this.op && !this.fresh) this.solve(); this.a = this.value; this.op = k; this.fresh = true; } return this.t;
  }
}
const text = (c, s, x, y, size, color, weight = 500, align = 'left') => { c.font = `${weight} ${size}px ${FONT}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'middle'; c.fillText(s, x, y); };
const box = (c, x, y, w, h, r, fill) => { c.beginPath(); c.roundRect(x, y, w, h, r); c.fillStyle = fill; c.fill(); };
const wrap = (c, s, w) => { const out = []; let l = ''; for (const q of s.split(/(?<= )/)) { if (l && c.measureText(l + q).width > w) { out.push(l); l = q; } else l += q; } out.push(l); return out; };
const clock = (s) => { const n = Math.max(0, Math.ceil(s)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

export default {
  name: 'use_phone',
  setup(node, hs, sys) { this.sys = sys; this.page = 'lock'; this.past = []; this.x = W / 2; this.y = H * 0.7; this.down = false; this.calc = new Calc(); this.timer = null; this.ring = 0; this.light = false; this.ticked = new Set(); this.asked = false; this.phase = 0; this.off = [sys.events.on('grab', (e) => { if (e.node === node && !this.told) { this.told = true; sys.interact?.after?.(4.2, () => isHeld(sys, node) && note(sys, 'Hold the right button, that is your finger', 4)); } })]; },
  dispose() { for (const f of this.off) f(); this.lamp?.remove?.(); this.lens?.removeFromParent(); this.unwrap(); },
  // ---------------------------------------------------------------- together with gadget_screen
  get g() { if (this._g) return this._g; const g = (this.sys.interact?.registry?.byNode?.get(this.node) ?? []).find((b) => b.behavior === 'gadget_screen'); if (!g) return null; this._g = g; const me = this; this.own = { draw: g.draw, turn: g.turn, sleep: g.sleep }; g.draw = function (c) { me.draw(c); }; g.turn = function () { me.go('lock'); me.own.turn.call(g); }; g.sleep = function () { me.page = 'lock'; me.past.length = 0; me.own.sleep.call(g); }; return g; },
  unwrap() { if (this._g) { delete this._g.draw; delete this._g.turn; delete this._g.sleep; this._g = null; } },
  redraw() { const g = this.g; if (!g) return; g.wake?.(); },
  // ---------------------------------------------------------------- what a finger can hit: [x, y, w, h, action, argument]
  areas() {
    const p = this.page, l = []; if (p === 'lock') return [[0, 0, W, H, 'go', 'home']]; if (p === 'home') { APPS.forEach(([id], i) => l.push([26 + (i % 4) * 86, 120 + Math.floor(i / 4) * 116, 74, 104, 'go', id])); return l; } if (p !== 'photo' && p !== 'weather') l.push([0, 48, 110, 62, 'back', null]);
    if (p === 'messages') THREADS.forEach((_, i) => l.push([0, 126 + i * 84, W, 84, 'go', `thread:${i}`])); else if (p === 'calc') KEYS.forEach((k, i) => l.push([20 + (i % 4) * 88, 330 + Math.floor(i / 4) * 86, 80, 78, 'key', k])); else if (p === 'timer') { if (this.timer === null) [1, 3, 5, 10, 20].forEach((m, i) => l.push([32, 170 + i * 92, W - 64, 78, 'start', m * 60])); else l.push([W / 2 - 80, 560, 160, 64, 'stop', null]); } else if (p === 'torch') l.push([W / 2 - 90, 260, 180, 220, 'light', null]); else if (p === 'notes') LIST.forEach((_, i) => l.push([20, 150 + i * 58, W - 40, 56, 'tick', i])); return l;
  },
  tap(x, y) { if (this.ring > 0) { this.stopRing(); return true; } const a = this.areas().find(([ax, ay, w, h]) => x >= ax && x < ax + w && y >= ay && y < ay + h); sound(this.sys, 'tap_glass', this.node, 0.8); if (!a) return false; this.act(a[4], a[5]); return true; },
  act(what, v) {
    if (what === 'go') this.go(v); else if (what === 'back') this.back(); else if (what === 'key') this.calc.enter(v); else if (what === 'start') this.timer = v; else if (what === 'stop') this.timer = null; else if (what === 'light') this.torch(!this.light); else if (what === 'tick') { if (this.ticked.has(v)) this.ticked.delete(v); else this.ticked.add(v); } this.redraw(); this.sys.events?.emit?.('phone', { node: this.node, page: this.page, act: what });
  },
  go(p) { if (p === this.page) return; if (p === 'lock' || p === 'home') this.past.length = 0; else this.past.push(this.page); this.page = p; },
  back() { this.page = this.past.pop() ?? 'home'; if (this.page === 'lock') this.page = 'home'; },
  swipe(dx, dy) { sound(this.sys, 'tap_glass', this.node, 0.4); if (Math.abs(dy) > Math.abs(dx)) { if (dy < 0) this.go('home'); else if (this.page === 'home') this.go('lock'); } else if (dx > 0 && this.page !== 'home' && this.page !== 'lock') this.back(); else if (this.page === 'lock') this.go('home'); this.redraw(); },
  // ---------------------------------------------------------------- light and bell
  torch(on) { this.light = on; if (on && !this.lamp) { const at = this.g?.panel ?? this.node; this.lens = new THREE.Object3D(); this.lens.name = 'phone_flash'; this.lens.position.set(0.0095, -0.013, -0.058); at.add(this.lens); this.lamp = this.sys.lights?.small?.(this.lens, { type: 'spot', watts: 14, kelvin: 6200, angle: 46, blend: 1, dir: [0, 0, -1], range: 6, level: 0 }) ?? null; } this.lamp?.set?.(on ? 1 : 0); },
  stopRing() { this.ring = 0; this.timer = null; this.page = 'timer'; this.redraw(); },
  buzz(t) { const r = propOf(this.sys, this.node); if (!r?.body) return; const a = 0.0016 * r.mass * 60; r.body.applyImpulse({ x: a * Math.sin(t * 300) * 0.4, y: isHeld(this.sys, this.node) ? 0 : a * 0.25, z: a * Math.cos(t * 260) * 0.4 }, true); },
  // ---------------------------------------------------------------- finger
  interact(kind, ev) {
    if (kind === 'drag') { if (!this.down) return true; const k = (W / GLASS) * 0.9; this.x = clamp(this.x + ev.dx * k, 4, W - 4); this.y = clamp(this.y - ev.dy * k, 4, H - 4); this.speed = this.speed * 0.7 + 0.3 * Math.hypot(ev.dx, ev.dy); this.redraw(); return true; }
    if (kind === 'release') { if (!this.down) return true; this.down = false; const dx = this.x - this.x0, dy = this.y - this.y0, l = Math.hypot(dx, dy); if (this.t < 0.32 && l > W * 0.18) { this.x = this.x0; this.y = this.y0; this.swipe(dx, dy); } else this.tap(this.x, this.y); this.redraw(); return true; }
    if (kind !== 'press' || !ev.tool || !isHeld(this.sys, this.node) || !this.g) return false; const lit = this.g.goal > 0; this.redraw(); if (!lit) { this.down = false; return true; } this.down = true; this.t = 0; this.speed = 0; this.x0 = this.x; this.y0 = this.y; return true;
  },
  update(dt) {
    void this.g; if (this.down) { this.t += dt; if (!isHeld(this.sys, this.node)) this.down = false; } if (this.timer !== null && this.ring === 0) { const was = Math.ceil(this.timer); this.timer -= dt; if (this.timer <= 0) { this.ring = 1e-3; this.page = 'timer'; this.redraw(); this.sys.events?.emit?.('timer', { node: this.node }); } else if (Math.ceil(this.timer) !== was && this.page === 'timer' && this.g?.goal > 0) this.g.screen?.redraw?.(); }
    if (this.ring > 0) { const was = this.ring; this.ring += dt; const beat = (t) => Math.floor(t / 0.26), n = beat(this.ring) % 8; if (beat(was) !== beat(this.ring) || was < 0.002) { if (n < 4) try { this.sys.audio?.tone?.({ at: this.node, freq: n % 2 ? 1175 : 988, partials: [1, 0.3, 0.15], attack: 0.004, hold: 0.09, decay: 0.12, gain: 0.35, db: 60 }); } catch { /* silent */ } if (n === 4) sound(this.sys, 'buzz', this.node); } if (n >= 4 && n < 7) this.buzz(this.ring); if (this.ring > 40) this.stopRing(); else if (this.g?.goal === 0) this.redraw(); }
  },
  // ---------------------------------------------------------------- picture
  draw(c) {
    const g = this._g, p = this.page, d = g.now?.() ?? new Date(); if (p === 'lock') { this.own.draw.call(g, c); } else if (p === 'photo' || p === 'weather') { const was = g.page; g.page = p === 'photo' ? 2 : 3; this.own.draw.call(g, c); g.page = was; } else { c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; this[`draw_${p.split(':')[0]}`](c, d); if (p !== 'home') text(c, '‹ Back', 22, 78, 19, p === 'calc' || p === 'torch' ? '#e0a184' : '#a5452f', 550); }
    const dark = ['calc', 'torch', 'home', 'photo', 'lock', 'weather'].includes(p); if (p !== 'lock') { box(c, W / 2 - 66, H - 16, 132, 5, 2.5, dark ? 'rgba(255,255,255,.75)' : 'rgba(20,22,24,.75)'); if (p !== 'photo' && p !== 'weather') text(c, `${((d.getHours() + 11) % 12) + 1}:${String(d.getMinutes()).padStart(2, '0')}`, 34, 30, 20, dark ? '#fff' : '#1d1f22', 600); }
    if (this.down) { c.lineWidth = 3; c.strokeStyle = 'rgba(255,255,255,.95)'; c.beginPath(); c.arc(this.x, this.y, 21, 0, 7); c.stroke(); c.lineWidth = 1.5; c.strokeStyle = 'rgba(0,0,0,.45)'; c.beginPath(); c.arc(this.x, this.y, 23, 0, 7); c.stroke(); }
  },
  draw_home(c) { const q = c.createLinearGradient(0, 0, 0, H); q.addColorStop(0, '#6f93ab'); q.addColorStop(0.6, '#d9b48c'); q.addColorStop(1, '#4d5f5a'); c.fillStyle = q; c.fillRect(0, 0, W, H); APPS.forEach(([id, name, col], i) => { const x = 32 + (i % 4) * 86, y = 124 + Math.floor(i / 4) * 116; box(c, x, y, 62, 62, 15, col); this.icon(c, id, x + 31, y + 31); text(c, name, x + 31, y + 78, 12.5, '#fff', 600, 'center'); }); },
  icon(c, id, x, y) {
    c.strokeStyle = c.fillStyle = '#fff'; c.lineWidth = 3.4; c.lineCap = c.lineJoin = 'round'; c.beginPath(); if (id === 'messages') { c.roundRect(x - 17, y - 14, 34, 23, 9); c.fill(); c.beginPath(); c.moveTo(x - 9, y + 6); c.lineTo(x - 11, y + 16); c.lineTo(x, y + 8); c.fill(); } else if (id === 'photo') { c.arc(x + 7, y - 7, 4.5, 0, 7); c.moveTo(x - 17, y + 13); c.lineTo(x - 5, y - 4); c.lineTo(x + 4, y + 7); c.lineTo(x + 9, y + 2); c.lineTo(x + 17, y + 13); c.stroke(); } else if (id === 'weather') { c.arc(x, y, 8, 0, 7); c.fill(); for (let i = 0; i < 8; i++) { const a = (i * Math.PI) / 4; c.beginPath(); c.moveTo(x + 13 * Math.cos(a), y + 13 * Math.sin(a)); c.lineTo(x + 18 * Math.cos(a), y + 18 * Math.sin(a)); c.stroke(); } } else if (id === 'notes') { for (let i = 0; i < 4; i++) { c.moveTo(x - 14, y - 12 + i * 8); c.lineTo(x + (i === 3 ? 4 : 14), y - 12 + i * 8); } c.stroke(); } else if (id === 'calc') { for (const [a, b] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) { c.moveTo(x + a - 5, y + b); c.lineTo(x + a + 5, y + b); if (a < 0 && b < 0) { c.moveTo(x + a, y + b - 5); c.lineTo(x + a, y + b + 5); } } c.stroke(); } else if (id === 'timer') { c.arc(x, y + 2, 14, 0, 7); c.moveTo(x, y + 2); c.lineTo(x + 6, y - 5); c.moveTo(x - 4, y - 18); c.lineTo(x + 4, y - 18); c.stroke(); } else { c.moveTo(x - 9, y - 15); c.lineTo(x + 9, y - 15); c.lineTo(x + 5, y - 5); c.lineTo(x + 5, y + 16); c.lineTo(x - 5, y + 16); c.lineTo(x - 5, y - 5); c.closePath(); c.stroke(); }
  },
  sheet(c, title) { c.fillStyle = '#f7f7f5'; c.fillRect(0, 0, W, H); text(c, title, W / 2, 78, 21, '#17181a', 650, 'center'); c.fillStyle = '#d9d9d6'; c.fillRect(0, 112, W, 1); },
  draw_messages(c) { this.sheet(c, 'Messages'); THREADS.forEach(([name, col, l], i) => { const y = 126 + i * 84; c.fillStyle = col; c.beginPath(); c.arc(46, y + 42, 24, 0, 7); c.fill(); text(c, name[0], 46, y + 43, 22, '#fff', 600, 'center'); text(c, name, 84, y + 29, 18.5, '#17181a', 650); c.font = `450 16px ${FONT}`; let s = l[l.length - 1][1]; while (c.measureText(s).width > W - 116 && s.length > 4) s = s.slice(0, -2); text(c, s === l[l.length - 1][1] ? s : s.trimEnd() + '…', 84, y + 54, 16, '#77787c', 450); c.fillStyle = '#e4e4e1'; c.fillRect(84, y + 83, W - 84, 1); }); },
  draw_thread(c) { const [name, , l] = THREADS[+this.page.split(':')[1]]; this.sheet(c, name); let y = 136; for (const [me, s] of l) { c.font = `450 17px ${FONT}`; const q = wrap(c, s, 226), w = Math.max(...q.map((t) => c.measureText(t.trimEnd()).width)) + 30, h = q.length * 23 + 18, x = me ? W - w - 16 : 16; box(c, x, y, w, h, 19, me ? '#3f7d5a' : '#e5e5e2'); q.forEach((t, i) => text(c, t, x + 15, y + 21 + i * 23, 17, me ? '#fff' : '#1d1f22', 450)); y += h + 9; } },
  draw_calc(c) { c.fillStyle = '#16181a'; c.fillRect(0, 0, W, H); const t = this.calc.t; text(c, t, W - 28, 262, t.length > 9 ? 44 : 66, '#fff', 350, 'right'); if (this.calc.op) text(c, this.calc.op, 32, 262, 30, '#e0a184', 500); KEYS.forEach((k, i) => { const x = 20 + (i % 4) * 88, y = 330 + Math.floor(i / 4) * 86, op = i % 4 === 3; box(c, x, y, 80, 78, 24, op ? '#b8593c' : i < 4 ? '#4a4e53' : '#2c2f33'); text(c, k, x + 40, y + 40, 29, '#fff', 450, 'center'); }); },
  draw_timer(c) { this.sheet(c, 'Timer'); if (this.timer === null) { [1, 3, 5, 10, 20].forEach((m, i) => { box(c, 32, 170 + i * 92, W - 64, 78, 20, '#ecebe7'); text(c, `${m} minute${m > 1 ? 's' : ''}`, 58, 209 + i * 92, 21, '#1d1f22', 550); }); return; } text(c, this.ring > 0 ? 'Time is up' : clock(this.timer), W / 2, 380, this.ring > 0 ? 46 : 92, '#17181a', 350, 'center'); box(c, W / 2 - 80, 560, 160, 64, 32, '#a5452f'); text(c, 'Stop', W / 2, 592, 22, '#fff', 600, 'center'); },
  draw_torch(c) { c.fillStyle = this.light ? '#2b2721' : '#141517'; c.fillRect(0, 0, W, H); if (this.light) { const q = c.createLinearGradient(0, 0, 0, 270); q.addColorStop(0, 'rgba(255,236,190,.0)'); q.addColorStop(1, 'rgba(255,236,190,.55)'); c.fillStyle = q; c.beginPath(); c.moveTo(W / 2 - 40, 270); c.lineTo(W / 2 - 130, 0); c.lineTo(W / 2 + 130, 0); c.lineTo(W / 2 + 40, 270); c.fill(); } box(c, W / 2 - 52, 270, 104, 200, 30, this.light ? '#f2e4c0' : '#35383c'); box(c, W / 2 - 20, 330, 40, 74, 20, this.light ? '#b8593c' : '#55595e'); text(c, this.light ? 'On' : 'Off', W / 2, 520, 24, '#fff', 550, 'center'); },
  draw_notes(c) { this.sheet(c, 'Store'); LIST.forEach((t, i) => { const y = 178 + i * 58, on = this.ticked.has(i); c.lineWidth = 2; c.strokeStyle = on ? '#3a8f5d' : '#a9a9a4'; c.beginPath(); c.arc(44, y, 12, 0, 7); c.stroke(); if (on) { c.fillStyle = '#3a8f5d'; c.beginPath(); c.arc(44, y, 7.5, 0, 7); c.fill(); } text(c, t, 72, y + 1, 20, on ? '#a2a29d' : '#1d1f22', 450); }); },
};
