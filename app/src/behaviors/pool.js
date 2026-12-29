// Pool table. {"behavior": "pool", "pool": {"bed": 0.746, ...}} on the root of the table (numbers: TABLE in pool_physics.js, bed = height of the cloth above the floor).
// Balls that lie or roll on the cloth belong to pool_physics.js: it moves them on their exact paths, their Rapier bodies follow (kinematic). As long as nothing moves they are ordinary things.
// What falls into a pocket, jumps off the table or is taken by a hand goes back to Rapier at once, a ball that is rolled or thrown onto the cloth comes in.
// Friends: pool_ball.js (says which ball it is), pool_cue.js (shoots), pool_rack.js (the triangle), pool_chalk.js.
import * as THREE from 'three';
import { AWAY, FALL, Pool, RACK, REST, TABLETOP } from './pool_physics.js';

/** All tables and all balls of the house. */
export const tables = new Set(), balls = new Set();
const v3 = () => new THREE.Vector3(), clamp = (x, a, b) => (x < a ? a : x > b ? b : x), ease = (t) => t * t * (3 - 2 * t);
const _p = v3(), _v = v3(), _w = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();
/** Table axes (x along, y across, z up) to three (y up). */
const AXES = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
const QUIET = 0.10;                            // seconds without motion until the balls are ordinary things again

export default {
  name: 'pool',
  setup(node, hs, sys) {
    this.sys = sys; this.bed = hs.pool?.bed ?? 0.746; this.pool = new Pool(hs.pool ?? {}); this.on = false; this.still = 0; this.holds = 0; this.flights = null; this.list = []; this.offs = []; this.place = null; this.shots = 0; tables.add(this);
    this.offGrab = sys.events?.on?.('grab', (e) => this.taken(e.node));
  },
  dispose() { tables.delete(this); this.offGrab?.(); if (this.on) this.release(); },

  // ================================================================ places
  frame() {
    if (this.place) return this.place; const n = this.node; n.updateWorldMatrix(true, false); const m = new THREE.Matrix4().makeTranslation(0, this.bed, 0).premultiply(n.matrixWorld), q = new THREE.Quaternion(); m.decompose(_p, q, _v); q.multiply(AXES);
    m.compose(_p, q, _v.set(1, 1, 1)); return (this.place = { m, inv: m.clone().invert(), q, qi: q.clone().invert() });
  },
  /** World position -> table axes. */
  inside(p, out = _w) { return out.copy(p).applyMatrix4(this.frame().inv); },
  outside(x, y, z, out = _w) { return out.set(x, y, z).applyMatrix4(this.frame().m); },
  dirIn(d, out = _v) { return out.copy(d).applyQuaternion(this.frame().qi); },
  dirOut(x, y, z, out = _v) { return out.set(x, y, z).applyQuaternion(this.frame().q); },
  rec(node) { const r = this.sys.physics.byNode.get(node); return r?.body?.isValid?.() ? r : null; },
  /** A ball that lies on, rolls over or comes down on the cloth. */
  over(rec, room = 0.004) {
    const t = this.pool.t, p = this.inside(_p.copy(rec.body.translation())); if (Math.abs(p.x) > t.L / 2 - t.R * 0.6 || Math.abs(p.y) > t.W / 2 - t.R * 0.6) return null; const z = p.z - t.R; if (z < -0.003 || z > room) return null;
    for (const q of this.pool.pockets) if (Math.hypot(p.x - q.x, p.y - q.y) < q.r) return null; return p;
  },
  /** Rolls or falls. One step of gravity is no movement: every ball that lies has it. */
  goes(rec) { const l = rec.body.linvel(); return Math.hypot(l.x, l.z) > 0.02 || Math.abs(l.y) > 0.2; },
  get busy() { return this.pool.moving || !!this.flights; },

  // ================================================================ in and out of the exact world
  /** Takes over every ball on the cloth. */
  begin() {
    if (this.on) return; this.on = true; this.still = 0; this.list.length = 0; this.pool.balls.length = 0; this.pool.events.length = 0;
    for (const b of balls) { const r = this.rec(b.node); if (r && !r.held && b.sys === this.sys) this.enter(b, r); }
    this.untangle();
  },
  enter(ball, rec, room = 0.06) {
    const p = this.over(rec, room); if (!p) return null; const { R } = this.pool.t, b = this.pool.add(ball.n, p.x, p.y), l = rec.body.linvel(), a = rec.body.angvel(), v = this.dirIn(_v.set(l.x, l.y, l.z)); b.p[2] = Math.max(R, p.z);
    if (Math.hypot(v.x, v.y) > 0.004 || Math.abs(v.z) > 0.2 || p.z > R + 0.0012) { b.v[0] = v.x; b.v[1] = v.y; b.v[2] = v.z; const w = this.dirIn(_v.set(a.x, a.y, a.z)); b.w[0] = w.x; b.w[1] = w.y; b.w[2] = w.z; b.state = TABLETOP; if (p.z > R + 0.0012 || b.v[2] > 0.05) b.hop = true; else { b.p[2] = R; b.v[2] = 0; } } else b.p[2] = R;
    const q = rec.body.rotation(), e = { ball, rec, b, from: new THREE.Quaternion(q.x, q.y, q.z, q.w), off: null, sent: '' }; this.list.push(e); rec.body.setBodyType(this.sys.RAPIER.RigidBodyType.KinematicPositionBased, true);
    e.off = this.sys.physics.contacts?.(rec.node, (c) => this.pushed(e, c)); return e;
  },
  /** Balls that came in a hair inside each other are set side by side. */
  untangle() { const B = this.pool.balls, D = 2 * this.pool.t.R; for (let k = 0; k < 8; k++) { let any = false; for (let i = 0; i < B.length; i++) for (let j = 0; j < i; j++) { const x = B[i].p[0] - B[j].p[0], y = B[i].p[1] - B[j].p[1], d = Math.hypot(x, y); if (d < D - 1e-6 && Math.abs(B[i].p[2] - B[j].p[2]) < 0.01) { const s = (D - d) / 2 / (d || 1); B[i].p[0] += x * s; B[i].p[1] += y * s; B[j].p[0] -= x * s; B[j].p[1] -= y * s; any = true; } } if (!any) return; } },
  /** Something that is not a ball stands in the way: a cup, a cue, a hand with a book. */
  pushed(e, c) {
    if (!c.point || e.b.state !== TABLETOP || this.owns(c.other)) return; const p = this.inside(_p.copy(c.point)), b = e.b; let x = b.p[0] - p.x, y = b.p[1] - p.y; const d = Math.hypot(x, y); if (d < 0.004) return; x /= d; y /= d;
    const vn = -(b.v[0] * x + b.v[1] * y); if (vn <= 0) return; const dv = Math.min((1.5 * c.impulse) / this.pool.t.m, 1.35 * vn); b.v[0] += x * dv; b.v[1] += y * dv;
  },
  owns(node) { return node === this.node || [...balls].some((b) => b.node === node); },
  /** One ball goes back to Rapier with the speed it has. */
  leave(e, keep = true) {
    const i = this.list.indexOf(e); if (i >= 0) this.list.splice(i, 1); const k = this.pool.balls.indexOf(e.b); if (k >= 0) this.pool.balls.splice(k, 1); e.off?.(); const body = e.rec.body; if (!body?.isValid?.()) return;
    body.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); if (keep) { const v = this.dirOut(e.b.v[0], e.b.v[1], e.b.v[2]); const s = v.length(); if (s > 5) v.multiplyScalar(5 / s); body.setLinvel(v, true); body.setAngvel(this.dirOut(e.b.w[0], e.b.w[1], e.b.w[2]).clampLength(0, 60), true); } else { body.setLinvel({ x: 0, y: 0, z: 0 }, true); body.setAngvel({ x: 0, y: 0, z: 0 }, true); }
  },
  /** Everything rests: the balls are ordinary things again. */
  release() { this.on = false; for (const e of [...this.list]) this.leave(e, false); this.pool.balls.length = 0; },
  taken(node) { const e = this.list.find((x) => x.rec.node === node); if (e) { this.leave(e, false); this.still = 0; } if (this.flights) this.flights = this.flights.filter((f) => f.ball.node !== node); },
  /** pool_cue.js holds the balls while somebody aims. */
  hold(on) { this.holds = Math.max(0, this.holds + (on ? 1 : -1)); if (on) this.begin(); this.still = 0; },
  entry(node) { return this.list.find((e) => e.rec.node === node) ?? null; },

  // ================================================================ every step
  fixed(h) {
    if (this.flights) this.fly(h);
    if (!this.on) { for (const b of balls) { if (b.sys !== this.sys) continue; const r = this.sys.physics.byNode.get(b.node); if (!r?.body || !r.awake || r.held || this.flights) continue; if (this.goes(r) && this.over(r)) { this.begin(); break; } } if (!this.on) return; }
    const { pool } = this; if (pool.moving) { pool.step(h); this.still = 0; } else if (!this.holds && !this.flights) { this.still += h; if (this.still > QUIET) { this.release(); return; } }
    if (pool.events.length) this.hear();
    for (const e of [...this.list]) { const b = e.b; if (b.state === AWAY) { this.send(e); this.leave(e); if (b.pocket >= 0) this.sys.events?.emit?.('pool', { table: this.node, ball: b.n, pocket: b.pocket }); continue; } if (b.state !== REST || e.sent !== 'rest') this.send(e); e.sent = b.state === REST ? 'rest' : ''; }
    for (const b of balls) { if (b.sys !== this.sys || this.flights) continue; const r = this.rec(b.node); if (r && !r.held && !this.list.some((e) => e.rec === r) && r.awake && this.over(r, 0.012)) { this.enter(b, r); this.untangle(); } }          // rolled or thrown onto the cloth
  },
  send(e) {
    const b = e.b, body = e.rec.body; if (!body?.isValid?.()) return; const p = this.outside(b.p[0], b.p[1], b.p[2], _p), f = this.frame(); _q.set(b.q[0], b.q[1], b.q[2], b.q[3]).premultiply(f.q).multiply(f.qi).multiply(e.from);
    if (b.state === AWAY) { body.setTranslation(p, true); body.setRotation(_q, true); } else { body.setNextKinematicTranslation(p); body.setNextKinematicRotation(_q); }
  },
  hear() {
    const a = this.sys.audio, ev = this.pool.events, at = (e) => this.outside(e.x, e.y, 0.03, v3()); let n = 0; ev.sort((x, y) => y.j - x.j);
    for (const e of ev) {
      if (++n > 5) break; try {
        if (e.type === 'click') { const g = clamp((e.j / 0.55) ** 0.75, 0, 1); if (g > 0.012) a?.play?.('ball_click', { at: at(e), gain: g, rate: 0.96 + 0.08 * ((e.x * 997) % 1) }); }
        else if (e.type === 'cue') { a?.play?.('ball_click', { at: at(e), gain: clamp(0.10 + e.j * 0.45, 0, 0.8), rate: e.slips ? 1.3 : 0.62 }); a?.impact?.('leather', 'wood', e.j * 0.5, at(e)); }
        else if (e.type === 'rail') a?.impact?.('rubber', 'plastic', e.j * 0.55, at(e));
        else if (e.type === 'pocket') a?.play?.('pocket_drop', { at: at(e), gain: clamp(0.25 + e.j * 0.7, 0, 0.9) });
        else if (e.type === 'leather') a?.impact?.('leather', 'plastic', e.j, at(e));
        else if (e.type === 'slate') a?.impact?.('stone', 'plastic', e.j * 0.5, at(e));
      } catch (x) { this.sys.report?.('pool sound', x); }
    }
    ev.length = 0;
  },

  // ================================================================ racking
  /** Every ball comes back to its place, one after the other. */
  rack() {
    if (this.busy) return false; if (this.on) this.release(); const spots = this.pool.rackSpots(0.00003, () => Math.sin(++this.shots * 12.9898) * 0.999), all = [...balls].filter((b) => b.sys === this.sys), out = [];
    const add = (n, x, y, k) => { const b = all.find((q) => q.n === n), r = b && this.rec(b.node); if (!r || r.held) return; const p = v3().copy(this.inside(_p.copy(r.body.translation()))), q = r.body.rotation(); r.body.setBodyType(this.sys.RAPIER.RigidBodyType.KinematicPositionBased, true); out.push({ ball: b, rec: r, from: p, to: v3().set(x, y, this.pool.t.R), q: new THREE.Quaternion(q.x, q.y, q.z, q.w), t: -0.045 * k, done: false, spin: (n * 2.399) % 6.28 }); };
    RACK.forEach((n, i) => add(n, spots[i][0], spots[i][1], i)); add(0, -this.pool.t.L / 4, 0, 16); this.flights = out.length ? out : null; return !!this.flights;
  },
  fly(h) {
    let left = false;
    for (const f of this.flights) {
      f.t += h; if (f.done || f.t < 0) { left ||= !f.done; continue; } const body = f.rec.body; if (!body?.isValid?.()) { f.done = true; continue; } const t = clamp(f.t / 0.85, 0, 1), top = Math.max(f.from.z, 0) + 0.11, go = ease(clamp((t - 0.22) / 0.52, 0, 1)), z = t < 0.30 ? f.from.z + (top - f.from.z) * ease(t / 0.30) : top + (f.to.z - top) * ease(clamp((t - 0.62) / 0.38, 0, 1));
      const p = this.outside(f.from.x + (f.to.x - f.from.x) * go, f.from.y + (f.to.y - f.from.y) * go, z, _p); body.setNextKinematicTranslation(p); body.setNextKinematicRotation(_q.copy(f.q).premultiply(_q2.setFromAxisAngle(_v.set(Math.cos(f.spin), 0.4, Math.sin(f.spin)).normalize(), 2.4 * go)));
      if (t >= 1) { f.done = true; try { this.sys.audio?.play?.('ball_click', { at: p.clone(), gain: 0.10, rate: 0.98 }); } catch { /* no sound */ } } else left = true;
    }
    if (!left) { const l = this.flights; this.flights = null; for (const f of l) { const b = f.rec.body; if (!b?.isValid?.()) continue; this.outside(f.to.x, f.to.y, f.to.z, _p); b.setTranslation(_p, true); b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); } }
  },

  // ================================================================ hands
  /** The pocket at this world point: its number, when it is below the rail. */
  pocketAt(point) { const p = this.inside(_p.copy(point)); if (p.z > 0.045 || p.z < -0.34) return -1; let best = -1, d = 0.125; this.pool.pockets.forEach((q, i) => { const l = Math.hypot(p.x - q.x, p.y - q.y); if (l < d) { d = l; best = i; } }); return best; },
  /** Highest ball in a net. */
  ballIn(i) { const q = this.pool.pockets[i]; let best = null, z = -9; for (const b of balls) { const r = b.sys === this.sys ? this.rec(b.node) : null; if (!r || r.held) continue; const p = this.inside(_p.copy(r.body.translation())); if (p.z < 0 && p.z > -0.36 && Math.hypot(p.x - q.x, p.y - q.y) < 0.09 && p.z > z) { z = p.z; best = b; } } return best; },
  prompt(ev) { if (ev?.held || !ev?.point) return null; const i = this.pocketAt(ev.point); return i >= 0 && this.ballIn(i) ? 'Take a ball out' : null; },
  interact(kind, ev) { if (kind !== 'use' || ev.held || !ev.point) return false; const i = this.pocketAt(ev.point), b = i >= 0 ? this.ballIn(i) : null; return b ? this.sys.grab?.take?.(b.node) === true : false; },
};
export { AWAY, FALL, REST, TABLETOP };
