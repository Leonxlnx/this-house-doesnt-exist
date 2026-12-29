// Arcade machine of the loft. {"behavior": "arcade", "group": "<light group of the marquee>"} on the root. Parts (hs.part): screen, stick, fire, boost, shield, start1, start2, slot_l, slot_r, marquee.
// The game is meteor_mile.js. A click on the screen or the stick: the person stands in front of it, the keyboard plays (arrows or A D W S, space fires, shift boosts, E or a click ends it). Without that every part works too:
// the stick follows the mouse as long as it is held, the buttons are real buttons, a quarter in the hand goes into a slot, with an empty hand one comes out of the cup beside the machine.
import * as THREE from 'three';
import { H, Mile, Picture, W } from './meteor_mile.js';
const STORE = 'meteor_mile', TILT = 0.24, NEAR = 1.7, KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'fire', KeyJ: 'fire', ShiftLeft: 'boost', ShiftRight: 'boost', KeyK: 'boost', KeyL: 'shield', ControlLeft: 'shield', ControlRight: 'shield', Enter: 'start1', Digit1: 'start1', Numpad1: 'start1', Digit2: 'start2', Numpad2: 'start2', Digit5: 'coin', KeyC: 'coin' };
const X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
/** Tones of the machine: [frequency, change of it in Hz until the end, seconds, wave, loudness]. Several are played one after the other. */
const TONES = { fire: [[920, -640, 0.07, 'square', 0.16]], chip: [[300, -120, 0.04, 'square', 0.14]], close: [[660, 80, 0.05, 'triangle', 0.3], [990, 0, 0.06, 'triangle', 0.3]], boost: [[120, 170, 0.30, 'sawtooth', 0.16]], shield: [[330, 200, 0.10, 'triangle', 0.3], [660, 330, 0.16, 'triangle', 0.3]], save: [[520, -320, 0.18, 'triangle', 0.35]], die: [[260, -200, 0.5, 'sawtooth', 0.3]], start: [[392, 0, 0.09, 'square', 0.16], [523, 0, 0.09, 'square', 0.16], [659, 0, 0.09, 'square', 0.16], [784, 0, 0.22, 'square', 0.16]], mile: [[523, 0, 0.08, 'square', 0.16], [659, 0, 0.08, 'square', 0.16], [784, 0, 0.08, 'square', 0.16], [1047, 0, 0.30, 'square', 0.16]], extra: [[880, 0, 0.07, 'square', 0.16], [1175, 0, 0.07, 'square', 0.16], [1568, 0, 0.20, 'square', 0.16]], coin: [[988, 0, 0.07, 'square', 0.18], [1319, 0, 0.24, 'square', 0.18]], no: [[150, 0, 0.16, 'square', 0.16]], tick: [[740, 0, 0.03, 'square', 0.12]], ok: [[988, 0, 0.09, 'square', 0.16]], over: [[392, 0, 0.16, 'square', 0.16], [330, 0, 0.16, 'square', 0.16], [262, 0, 0.36, 'square', 0.16]] };

export default {
  name: 'arcade',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = {}; node.traverse((n) => { const h = sys.hs(n); if (h?.part && !this.parts[h.part]) this.parts[h.part] = n; }); this.off = []; this.held = new Set(); this.inp = { x: 0, y: 0, fire: false, boost: false, shield: false }; this.pull = null; this.on = false; this.sx = this.sy = 0; this.queue = []; this.acc = 0; this.wired = false; this.free = null; this.taps = {};
    let table = null; try { table = sys.state?.get?.(STORE, null); } catch { /* nothing kept */ } this.game = new Mile(sys.shot ? 7 : (Math.random() * 1e9) | 0, Array.isArray(table) && table.length === 5 ? table : null); this.pic = new Picture();
    if (this.parts.stick) this.q0 = this.parts.stick.quaternion.clone(); if (hs.group) sys.lights?.group?.(hs.group)?.set?.(1, 0);
    this.screen = this.parts.screen ? sys.screen?.(this.parts.screen, 640, 480, (c) => this.paint(c), { hz: 30, strength: 0.25 }) : null; if (sys.shot) for (let i = 0; i < 240; i++) this.game.step(1 / 60, this.inp);
    this.off.push(sys.events?.on?.('lock', (on) => { if (!on && this.on) this.leave(); }) ?? (() => {}));
  },
  dispose() { this.leave(); for (const f of this.off) f(); this.off.length = 0; this.screen?.stop?.(); },

  // ================================================================ the tube
  paint(c) {
    if (!this.small) { const k = document.createElement('canvas'); k.width = W; k.height = H; this.small = k.getContext('2d'); this.data = this.small.createImageData(W, H); this.view = new Uint32Array(this.data.data.buffer); this.lines = this.mask(c.canvas.width, c.canvas.height); }
    this.game.draw(this.pic); this.view.set(this.pic.buf); this.small.putImageData(this.data, 0, 0); const w = c.canvas.width, h = c.canvas.height; c.imageSmoothingEnabled = false; c.fillStyle = '#020203'; c.fillRect(0, 0, w, h); const m = w * 0.018; c.drawImage(this.small.canvas, m, m, w - 2 * m, h - 2 * m); c.globalAlpha = 0.16; c.imageSmoothingEnabled = true; c.drawImage(this.small.canvas, m - 2, m - 1, w - 2 * m + 4, h - 2 * m + 2); c.globalAlpha = 1; c.drawImage(this.lines, 0, 0);
  },
  /** Lines of the beam and darker corners. */
  mask(w, h) { const k = document.createElement('canvas'); k.width = w; k.height = h; const c = k.getContext('2d'); c.fillStyle = 'rgba(0,0,0,.30)'; for (let y = 1; y < h; y += 2) c.fillRect(0, y, w, 1); const g = c.createRadialGradient(w / 2, h / 2, h * 0.42, w / 2, h / 2, h * 0.86); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.55)'); c.fillStyle = g; c.fillRect(0, 0, w, h); return k; },

  // ================================================================ hands
  part(ev) { let n = ev.node; for (let i = 0; n && i < 6; i++, n = n.parent) { const p = this.sys.hs(n)?.part; if (p) return p; if (n === this.node) break; } return ev.part ?? null; },
  coinIn(node) { return node && this.sys.interact?.registry?.chain?.(node)?.some((b) => b.behavior === 'use_coin' || b.name === 'use_coin') ? node : null; },
  cup() { if (!this.parts.slot_l) return null; this.parts.slot_l.getWorldPosition(_v); for (const c of this.sys.byBehavior?.('quarter_cup') ?? []) if (c.node.getWorldPosition(_w).distanceTo(_v) < 2.2) return c; return null; },
  prompt(ev) {
    if (this.on) return ''; const p = this.part(ev); if (p === 'slot_l' || p === 'slot_r') return ev.held ? (this.coinIn(ev.held) ? 'Put the quarter in' : null) : this.cup() ? 'Put a quarter in' : 'It takes a quarter'; if (p === 'shield') return 'Press the coin in the hole';
    if (ev.held) return null; if (p === 'screen' || p === 'stick') return 'Play Meteor Mile'; if (p === 'start1') return this.game.credits ? 'Start' : 'Start, it needs a quarter'; return null;
  },
  interact(kind, ev) {
    if (ev.tool) return false; const p = this.part(ev);
    if (kind === 'press') { if (p === 'stick' && !ev.held) { this.pull = { x: 0, y: 0, moved: 0 }; return true; } return false; }
    if (kind === 'drag') { const d = this.pull; if (!d) return false; d.x = clamp(d.x + ev.dx / 0.03, -1, 1); d.y = clamp(d.y - ev.dy / 0.03, -1, 1); d.moved += Math.abs(ev.dx) + Math.abs(ev.dy); return true; }
    if (kind === 'release') { const d = this.pull; this.pull = null; if (d && ev.click && d.moved < 0.01) this.enter(); return true; }
    if (kind !== 'use') return false; if (p === 'slot_l' || p === 'slot_r') return this.pay(ev.held); if (ev.held) return false; if (p === 'screen' || p === 'stick') { this.enter(); return true; } return false;
  },
  /** A quarter goes in: the one in the hand, or one out of the cup. */
  pay(held) {
    const { sys } = this, at = this.parts.slot_r ?? this.node; if (held) { if (!this.coinIn(held)) return false; sys.grab?.drop?.(); try { sys.physics.remove(held); } catch (e) { sys.report?.('arcade coin', e); } } else { const c = this.cup(); if (!c || c.take?.() === false) { sys.ui?.note?.('It takes a quarter', 2.5); return true; } }
    this.play('coin_slot', at, 0.7); this.later = [...(this.later ?? []), 0.45]; return true;
  },
  play(n, at, gain) { try { this.sys.audio?.play?.(n, { at, gain }); } catch { /* no sound */ } },
  press(part) { if (part === 'start1' || part === 'start2') { if (!this.game.start(part === 'start2' ? 2 : 1) && !this.game.playing) this.sys.ui?.note?.(this.cup() ? 'It takes a quarter. The slot below, there are some in the cup' : 'It takes a quarter', 3); else this.enter(); } else this.taps[part] = 0.12; },

  // ================================================================ in front of the machine
  enter() {
    const { sys } = this; if (this.on || !sys.input?.capture) return; const pl = sys.player; this.on = true; if (pl) pl.frozen = true; this.free = sys.input.capture((e) => this.key(e)); if (!this.told) { this.told = true; sys.ui?.note?.('Arrows steer, space fires, shift boosts, L is the shield, 1 starts, 5 puts a quarter in, E steps back', 6); }
    this.fov = sys.view?.fov ?? 0; sys.events?.emit?.('play', { on: true, node: this.node, notes: false });
  },
  leave() { if (!this.on) return; const { sys } = this; this.on = false; this.free?.(); this.free = null; this.held.clear(); if (sys.player) sys.player.frozen = false; this.back = this.fov; sys.events?.emit?.('play', { on: false, node: this.node }); },
  key(e) {
    if (e.type === 'keyup') { this.held.delete(KEYS[e.code]); return false; } if (e.code === 'KeyE' || e.code === 'Escape' || e.code === 'KeyQ') { this.leave(); return e.code !== 'Escape'; } const k = KEYS[e.code]; if (!k) return false; if (e.repeat) return true;
    if (k === 'coin') this.pay(null); else if (k === 'start1' || k === 'start2') this.finger(k); else { this.held.add(k); if (k === 'fire' || k === 'boost' || k === 'shield') this.finger(k); } return true;
  },
  /** The button really goes down. */
  finger(part) { const j = this.sys.joints?.of?.(this.parts[part]); if (j) { j.finger(true, 0.6); (this.up ??= []).push([j, 0.08]); } else this.press(part); },

  // ================================================================ every step, every picture
  fixed(h) {
    if (!this.wired && this.sys.joints?.of) { const all = ['fire', 'boost', 'shield', 'start1', 'start2'].filter((p) => this.parts[p]); if (all.every((p) => this.sys.joints.of(this.parts[p]))) { this.wired = true; for (const p of all) this.off.push(this.sys.joints.of(this.parts[p]).on('press', () => this.press(p))); } }
    if (this.up) { for (const u of this.up) if ((u[1] -= h) <= 0) u[0].finger(false); this.up = this.up.filter((u) => u[1] > 0); } if (this.later) { this.later = this.later.map((t) => t - h).filter((t) => { if (t <= 0) { this.game.coin(); this.play('coin_drop', this.node, 0.35); } return t > 0; }); if (!this.later.length) this.later = null; }
    for (const k in this.taps) if ((this.taps[k] -= h) <= 0) delete this.taps[k];
  },
  steer() { const K = this.held, p = this.pull, i = this.inp; i.x = p ? p.x : (K.has('right') ? 1 : 0) - (K.has('left') ? 1 : 0); i.y = p ? p.y : (K.has('down') ? 1 : 0) - (K.has('up') ? 1 : 0); const l = Math.hypot(i.x, i.y); if (l > 1) { i.x /= l; i.y /= l; } const down = (n) => K.has(n) || !!this.taps[n] || !!this.sys.joints?.of?.(this.parts[n])?.fingerOn; i.fire = down('fire') || (this.on && !!this.sys.input?.down?.('Mouse0')); i.boost = down('boost'); i.shield = !!this.taps.shield || K.has('shield'); return i; },
  update(dt) {
    const { sys, game } = this; if (sys.shot) return; const pl = sys.player, cam = sys.camera; this.node.getWorldPosition(_v); const far = cam.position.distanceTo(_v);
    if (this.on) { this.look(dt, pl); if (far > NEAR + 1.4) this.leave(); } else if (this.back) { const f = sys.view?.fov, d = this.back - f; if (!sys.setFov || Math.abs(d) < 0.1) { sys.setFov?.(this.back); this.back = 0; } else sys.setFov(f + d * (1 - Math.exp(-dt * 7))); }
    const inp = this.steer(); if (far < 14 || game.playing) { this.acc = Math.min(0.1, this.acc + dt); while (this.acc >= 1 / 60) { game.step(1 / 60, inp); this.acc -= 1 / 60; } } this.stick(dt, inp); this.hear(dt, far); if (game.saved) { game.saved = false; try { sys.state?.set?.(STORE, game.table); } catch { /* not kept */ } }
  },
  /** The person looks at the tube, it fills the picture. */
  look(dt, pl) {
    const s = this.parts.screen, k = 1 - Math.exp(-dt * 5); if (!s || !pl) return; s.getWorldPosition(_v); _v.y -= 0.045; _v.sub(pl.eye ?? this.sys.camera.position); const d = _v.length(), yaw = Math.atan2(-_v.x, -_v.z), pitch = Math.atan2(_v.y, Math.hypot(_v.x, _v.z)); if (pl.yaw !== undefined) { pl.yaw += Math.atan2(Math.sin(yaw - pl.yaw), Math.cos(yaw - pl.yaw)) * k; pl.pitch += (pitch - pl.pitch) * k; }
    if (this.fov && this.sys.setFov) { const want = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(0.30 / Math.max(d, 0.3))), 30, this.fov), now = this.sys.view.fov; if (Math.abs(want - now) > 0.05) this.sys.setFov(now + (want - now) * k); }
  },
  stick(dt, i) {
    const n = this.parts.stick; if (!n) return; const demo = this.game.mode === 'attract', x = demo && !this.pull && !this.on ? 0 : i.x, y = demo && !this.pull && !this.on ? 0 : i.y, k = 1 - Math.exp(-dt * 38), a = this.sx + (x - this.sx) * k, b = this.sy + (y - this.sy) * k; if (Math.abs(a - this.sx) + Math.abs(b - this.sy) < 1e-4) return;
    if (Math.sign(Math.round(a)) !== Math.sign(Math.round(this.sx)) || Math.sign(Math.round(b)) !== Math.sign(Math.round(this.sy))) this.play('knob_tick', n, 0.25); this.sx = a; this.sy = b; n.quaternion.copy(this.q0).multiply(_q.setFromAxisAngle(X, b * TILT)).multiply(_q.setFromAxisAngle(Z, -a * TILT)); if (n.matrixAutoUpdate === false) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } this.sys.world?.touch?.(n);
  },
  hear(dt, far) {
    const q = this.queue, s = this.game.sounds; for (const [n, k] of s) { const l = n === 'boom' ? null : TONES[n]; if (!l) { this.boom(k); continue; } let t = 0; for (const x of l) { q.push([t, x, n === 'close' ? 1 + 0.06 * Math.min(k, 8) : 1]); t += x[2]; } } s.length = 0;
    for (const e of q) if ((e[0] -= dt) <= 0 && far < 16) { const [f, g, d, type, gain] = e[1]; try { this.sys.audio?.tone?.({ at: this.parts.marquee ?? this.node, freq: f * e[2], type, gain, db: 58, attack: 0.003, hold: d, decay: 0.03, glide: g, cut: 5200 }); } catch { /* no sound */ } } this.queue = q.filter((e) => e[0] > 0);
  },
  boom(k) { try { const n = this.sys.audio?.noise?.({ at: this.parts.marquee ?? this.node, color: k > 1 ? 'brown' : 'pink', db: 58, gain: 0.35 + 0.15 * k, cut: 1800 - 400 * k }); this.bangs = [...(this.bangs ?? []), [n, 0.10 + 0.08 * k]]; this.sys.interact?.after?.(0.10 + 0.08 * k, () => n?.stop?.(0.12)); } catch { /* no sound */ } },
};
