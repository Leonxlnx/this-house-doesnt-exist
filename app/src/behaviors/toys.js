// Small toys that do something. {"behavior": "toys", "toy": <kind>, ...}
//   xylophone    bars {x0, dx, n} along the own X axis, long bar first (blender/assets/kids/toybits.py). Whatever hits a bar rings it, a click taps it.
//   night_light  group (blender/assets/kids/lights_kid.py): left on since last night, a tap on the cap switches it.
//   top          axis (Blender axes, from the tip to the handle): a click spins it. It stands, leans more and more, falls over and is an ordinary thing again.
import * as THREE from 'three';
import { boxOf, isHeld, meshesOf, propOf, Rub, sound, toNode, UP, v3 } from './use_common.js';

const _a = v3(), _b = v3(), _c = v3(), _q = new THREE.Quaternion();

// ================================================================ xylophone
/** C major from C6 to C7, what toy sets of eight bars are tuned to. Every one is a little off, each time the same. */
const SCALE = [1046.5, 1174.7, 1318.5, 1396.9, 1568.0, 1760.0, 1975.5, 2093.0], CENTS = [4, -7, 9, 0, -12, 6, -4, 15];
/** A bar that lies free on two nodes: overtones at 2.76 and 5.40 times the lowest, they die away first. [ratio, dB, share of the decay] */
const MODES = [[1, 0, 1], [2.756, -11, 0.32], [5.404, -19, 0.12]];
const AGAIN = 0.07, SOFTEST = 0.10;                      // s between two sounds of the same bar, m/s that is heard
const xylophone = {
  setup() { const b = this.hs.bars ?? {}; this.x0 = b.x0 ?? -0.112; this.dx = b.dx ?? 0.032; this.n = Math.min(b.n ?? 8, SCALE.length); this.last = new Array(this.n).fill(-9); this.top = null; },
  /** Number of the bar under a world point, -1 beside them or on the frame. */
  bar(p) { this.node.worldToLocal(_a.copy(p)); this.top ??= boxOf(this.node).max.y; const i = Math.round((_a.x - this.x0) / this.dx); return i >= 0 && i < this.n && _a.y > this.top - 0.010 ? i : -1; },
  ring(i, p, db, hard = 1) {
    const { sys } = this; if (sys.time - this.last[i] < AGAIN) return; this.last[i] = sys.time; const f = SCALE[i] * 2 ** (CENTS[i] / 1200), long = 1.15 - 0.07 * i;
    for (const [k, less, share] of MODES) { const level = db + less * (2 - hard); if (level > 20) try { sys.audio?.tone?.({ at: p.clone(), freq: f * k, db: level, attack: 0.0015, hold: 0.004, decay: long * share }); } catch { /* no sound is no reason to stop */ } }
  },
  hit(e) { if (e.speed < SOFTEST || isHeld(this.sys, this.node)) return; const i = this.bar(e.point); if (i < 0) return; const wood = /mallet|spoon|block|brick/.test(this.sys.hs?.(e.other)?.name ?? ''); this.ring(i, e.point, Math.min(74, 58 + 9 * Math.log2(e.speed / 0.5 + 0.35)) - (wood ? 0 : 7), wood ? 1 : 0.5); },
  use(ev) { const i = ev.point ? this.bar(ev.point) : -1; if (i < 0) return false; const m = /mallet/.test(this.sys.hs?.(ev.held)?.name ?? ''); if (ev.held && !m && !ev.tool) return false; this.ring(i, ev.point, m ? 66 : 54, m ? 1 : 0.6); return true; },
  prompt(ev) { if (!ev?.point || this.bar(ev.point) < 0) return null; if (ev.held) return /mallet/.test(this.sys.hs?.(ev.held)?.name ?? '') ? 'Play' : null; return 'Tap the bar'; },
};

// ================================================================ night light
const night_light = {
  get group() { return this.hs.group ? this.sys.lights?.group?.(this.hs.group) ?? null : null; },
  /** Forgotten in the morning. Whoever switched it before decides for himself. */
  first() { const g = this.group; if (g && !g.manual && !g.on) g.set(1, 0); },
  use(ev) { if (ev.held && !ev.tool) return false; const g = this.group; if (!g) return false; g.toggle(); sound(this.sys, 'cap', this.node.getWorldPosition(v3()), 0.55, 0.75); return true; },
  prompt(ev) { return ev?.held && !ev.tool ? null : this.group?.on === true ? 'Turn off the night light' : 'Turn on the night light'; },
};

// ================================================================ spinning top
const SPIN = 90, SLOW = 40, FALLS = 18;                  // rad/s from two fingers, where it begins to lean, where it falls
const top = {
  setup() { const a = this.hs.axis ?? [0, 0, 1]; this.axis = v3(a[0], a[2], -a[1]).normalize(); this.w = 0; this.tip = null; },
  /** The tip is the lowest point along the axis, looked up once in the drawing. */
  measure() { let low = 1e9; this.tip = v3(); for (const m of meshesOf(this.node)) { const M = toNode(this.node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); const d = _a.dot(this.axis); if (d < low) { low = d; this.tip.copy(_a); } } } },
  use(ev) {
    if (ev.held) return false; const { sys } = this, phys = sys.physics, r = propOf(sys, this.node); if (!r?.body) return false; if (!this.tip) this.measure(); const hit = phys.raycast(_a.copy(r.p1).setY(r.p1.y + 0.01), _b.set(0, -1, 0), 0.09, { exclude: this.node }); if (!hit || hit.normal.y < 0.98) return false;
    const com = r.body.worldCom?.() ?? r.p1; this.foot = v3(com.x, hit.point.y + 0.0006, com.z); const q = new THREE.Quaternion().setFromUnitVectors(_a.copy(this.axis).applyQuaternion(r.q1), UP).multiply(r.q1), p = this.foot.clone().sub(_b.copy(this.tip).applyQuaternion(q));
    phys.place(this.node, p, q); for (const c of r.colliders ?? []) { c.setEnabled(false); c.setEnabled(true); }                        // Rapier forgets where it lay
    this.w = SPIN * (0.85 + 0.3 * Math.random()); this.turn = Math.random() * 6.28; this.drift = Math.random() * 6.28; this.long = null; sound(sys, 'wind', p, 0.8, 1.3); return true;
  },
  prompt(ev) { return ev?.held || this.w > 0 ? null : 'Spin the top'; },
  step(h) {
    if (!this.w) return; const r = propOf(this.sys, this.node), b = r?.body; if (!b?.isValid?.() || r.held) { this.w = 0; return; }
    const w = (this.w -= (1.4 + 0.05 * this.w) * h), lean = 0.03 + 0.55 * Math.max(0, 1 - w / SLOW) ** 2; this.turn += Math.min(14, 840 / w) * h; this.drift += 0.7 * h; this.foot.x += 0.010 * Math.cos(this.drift) * h; this.foot.z += 0.010 * Math.sin(this.drift) * h;
    const want = v3(Math.sin(lean) * Math.cos(this.turn), Math.cos(lean), Math.sin(lean) * Math.sin(this.turn)), is = _a.copy(this.axis).applyQuaternion(_q.copy(b.rotation())), c = b.worldCom(); this.long ??= _b.set(c.x, c.y, c.z).sub(this.foot).dot(UP);
    const go = _b.copy(this.foot).addScaledVector(want, this.long).sub(c), off = go.length(); if (w < FALLS || is.dot(want) < 0.86 || off > 0.016) { this.fall(b, want); return; }              // slow, or somebody pushed it
    go.multiplyScalar(0.4 / h).clampLength(0, 0.6); b.setLinvel({ x: go.x, y: go.y, z: go.z }, true); _c.crossVectors(is, want).multiplyScalar(0.5 / h).addScaledVector(want, w); b.setAngvel({ x: _c.x, y: _c.y, z: _c.z }, true);
  },
  /** It touches the ground with its rim and runs off in a curve. */
  fall(b, want) { const w = this.w; this.w = 0; b.setAngvel({ x: want.x * w * 0.5 + want.z * 5, y: w * 0.45, z: want.z * w * 0.5 - want.x * 5 }, true); b.setLinvel({ x: want.x * 0.12, y: 0, z: want.z * 0.12 }, true); },
  hum(dt) { if (this.w > 0 || this.rub) { this.rub ??= new Rub(this.sys, 'wheels'); this.rub.to(this.w > 0 ? 0.10 + 0.0016 * this.w : 0, this.foot, dt); if (!this.w && !this.rub.h) this.rub = null; } },
  stop() { this.rub?.stop(); this.rub = null; },
};

const KINDS = { xylophone, night_light, top };
export default {
  name: 'toys',
  setup(node, hs, sys) { this.node = node; this.hs = hs; this.sys = sys; this.begun = false; this.off = null; const kind = KINDS[hs.toy]; if (kind) Object.defineProperties(this, Object.fromEntries(Object.entries(Object.getOwnPropertyDescriptors(kind)).map(([k, d]) => [k === 'setup' ? 'ready' : k === 'prompt' ? 'say' : k, { ...d, configurable: true }]))); this.ready?.(); },
  update(dt) {
    if (!this.begun) { this.begun = true; this.first?.(); }
    if (this.hit && !this.off) { const r = propOf(this.sys, this.node); if (r) this.off = this.sys.physics.contacts(this.node, (e) => this.hit(e)); }
    this.hum?.(dt);
  },
  fixed(h) { this.step?.(Math.min(h, 1 / 60)); },
  interact(kind, ev) { return kind === 'use' && ev && this.use ? this.use(ev) : false; },
  prompt(ev) { return this.say?.(ev) ?? null; },
  dispose() { this.off?.(); this.off = null; this.stop?.(); },
};
