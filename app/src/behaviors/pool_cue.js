// Billiard cue. {"behavior": "pool_cue", "tip": 0.7365, "axis": 0.0148}: the tip lies at +X, `tip` metres from the origin, `axis` = height of the middle line above it.
// In the hand, over a ball on the table: hold the right button, pull the mouse back and push it forward. The cue goes where the person looks; how fast the hand moves is how hard the ball is hit;
// where the middle of the picture lies on the ball is where the tip hits it: low = draw, high = follow, left and right = side spin. The wheel lifts the butt (jump, masse).
// A short right click plays a calm shot by itself. Without chalk the tip slips earlier.
import * as THREE from 'three';
import { G as BIT, GROUPS, groups } from '../physics/groups.js';
import { balls, tables } from './pool.js';
import { clearance, REST } from './pool_physics.js';

export const cues = new Set();
const v3 = () => new THREE.Vector3(), clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _a = v3(), _b = v3(), _c = v3(), _x = v3(), _y = v3(), _z = v3(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion();
const PULL = 0.32, CALM_SHOT = 2.0, SHOTS = 7, FAST = 7.4;
const AIMING = groups(BIT.HELD, BIT.ASK);                                                              // while somebody aims the cue touches nothing: it goes over the rail and between the balls

export default {
  name: 'pool_cue',
  setup(node, hs, sys) { this.sys = sys; this.long = hs.tip ?? 0.7365; this.axis = hs.axis ?? 0.0148; this.mass = hs.mass ?? 0.54; this.chalk = 3; this.s = null; this.back = 0; cues.add(this); this.off = sys.events?.on?.('drop', (e) => { if (e.node === node) this.stop(false); }); },
  dispose() { this.stop(false); cues.delete(this); this.off?.(); },
  owns(node) { for (let n = node; n; n = n.parent) if (n === this.node) return true; return false; },
  chalkUp() { this.chalk = SHOTS; },
  /** Tip and direction of the cue in the world. */
  tip(p, d) { const b = this.sys.physics.byNode.get(this.node)?.body, t = b?.translation(), q = b?.rotation(); if (!b) return; _q.set(q.x, q.y, q.z, q.w); d.set(1, 0, 0).applyQuaternion(_q); p.set(this.long, this.axis, 0).applyQuaternion(_q).add(t); },

  // ================================================================ what is in front
  ball(ev) { const n = ev?.node; if (!n) return null; for (const b of balls) if (b.sys === this.sys && b.node === n) return b; return null; },
  table(b) { const r = this.sys.physics.byNode.get(b.node); if (!r?.body) return null; for (const t of tables) if (t.sys === this.sys && (t.entry(b.node) || t.over(r))) return t; return null; },
  can(ev) { const b = this.ball(ev), t = b && this.table(b); return t ? (t.busy ? 'The balls are still moving' : 'Shoot') : null; },
  inHand(ev) { return this.ball(ev) ? { right: 'Play a calm shot', rightHold: 'Pull back and push to shoot', wheel: null } : null; },

  interact(kind, ev) {
    if (!ev.tool) return false;
    if (kind === 'press') { const b = this.ball(ev), t = b && this.table(b); if (!t) return false; if (t.busy || this.s) return true; return this.aim(t, b, ev); }
    if (!this.s) return kind !== 'use'; const s = this.s;
    if (kind === 'drag') { if (s.mode === 'aim') { s.to = clamp(s.to - ev.dy, -0.05, PULL); s.pulled = Math.max(s.pulled, s.to); if (ev.wheel) s.lift = clamp(s.lift + ev.wheel * 0.07, 0, 1.0); } return true; }
    if (kind === 'release') { if (s.mode === 'aim') { if ((ev.click || ev.time < 0.26) && s.pulled < 0.08) { s.mode = 'calm'; s.t = 0; } else this.stop(); } return true; }
    return false;
  },

  // ================================================================ aiming
  aim(table, ball, ev) {
    const sys = this.sys, rec = sys.physics.byNode.get(this.node); if (!rec?.body) return false; table.hold(true); const e = table.entry(ball.node); if (!e || e.b.state !== REST) { table.hold(false); return true; }
    const cam = sys.camera; cam.getWorldDirection(_z); const d = table.dirIn(_z, _a), dir = Math.atan2(d.y, d.x), R = table.pool.t.R; cam.matrixWorld.extractBasis(_x, _y, _z); const c = table.outside(e.b.p[0], e.b.p[1], e.b.p[2], _b); _c.copy(ev.point).sub(c);
    let a = _c.dot(_x), b = _c.dot(_y); const off = Math.hypot(a, b) / R, k = off < 0.14 ? 0 : (0.72 * Math.min(1, (off - 0.14) / 0.80)) / off; a *= k; b *= k;                             // the middle of the ball is a little wider than a point
    this.s = { table, e, rec, dir, a, b, mode: 'aim', back: 0.10, to: 0.05, v: 0, pulled: 0, lift: 0, up: 0, t: 0, from: this.pose(rec), blend: 0, V: 0 };
    rec.body.setBodyType(sys.RAPIER.RigidBodyType.KinematicPositionBased, true); for (const col of rec.colliders ?? []) col.setCollisionGroups(AIMING); return true;
  },
  pose(rec) { const t = rec.body.translation(), q = rec.body.rotation(); return { p: v3().set(t.x, t.y, t.z), q: new THREE.Quaternion(q.x, q.y, q.z, q.w) }; },
  /** Everything back to the hand. */
  stop(held = true) {
    const s = this.s; if (!s) return; this.s = null; s.table.hold(false); const b = s.rec.body; if (!b?.isValid?.()) return; b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true);
    for (const c of s.rec.colliders ?? []) c.setCollisionGroups(held && s.rec.held ? GROUPS.held : GROUPS.prop); this.back = 0.8;
  },
  fixed(h) {
    const hand = this.sys.interact?.hand; if (this.back > 0) { this.back -= h; if (hand?.node === this.node) hand.lost = hand.slip = 0; } const s = this.s; if (!s) return; if (hand?.node === this.node) hand.lost = hand.slip = 0;
    if (!s.rec.body?.isValid?.()) { this.s = null; s.table.hold(false); return; } s.t += h; s.blend = Math.min(1, s.blend + h / 0.22); const { R } = s.table.pool.t, was = s.back;
    if (s.mode === 'aim') { const k = 1 - Math.exp(-h * 70); s.back += (s.to - s.back) * k; if (s.blend < 1) s.back = Math.max(s.back, 0.004); }
    else if (s.mode === 'calm') { const t = s.t; if (t < 0.42) s.back = 0.05 + 0.13 * Math.sin((Math.PI / 2) * (t / 0.42)); else if (t > 0.54) { s.v += (CALM_SHOT * CALM_SHOT) / (2 * 0.18) * h; s.back -= s.v * h; } }
    else { s.go = Math.max(0, s.go - 26 * h * (0.4 + s.go)); s.back -= s.go * h; if (s.t > 0.30) { this.stop(); return; } }
    const v = (was - s.back) / Math.max(h, 1e-4); if (s.mode !== 'done') s.speed = s.speed === undefined ? 0 : s.speed + (v - s.speed) * Math.min(1, h * 90);
    const want = Math.max(clearance(s.table.pool, s.e.b, s.dir, R + s.b), s.lift); if (s.mode !== 'done') s.up += (want - s.up) * (1 - Math.exp(-h * 14));
    if (s.mode !== 'done' && s.back <= 0 && s.blend >= 1) this.hit(s, s.mode === 'calm' ? CALM_SHOT : Math.min(FAST, s.speed * (1 + 0.55 * s.speed)));
    this.draw(s);
  },
  hit(s, V) {
    s.back = 0; if (V < 0.05) { s.to = Math.max(s.to, 0.004); return; } const sure = this.chalk > 0 ? 0.56 : 0.36; const pool = s.table.pool; s.table.shots++; const ok = pool.strike(s.e.b, s.dir, s.a, s.b, s.up, V, this.mass, sure); s.table.still = 0; this.chalk = Math.max(0, this.chalk - 1);
    if (!ok) this.sys.ui?.note?.(this.chalk > 0 ? 'The tip slipped off, aim nearer to the middle' : 'The tip slipped off, it needs chalk', 3); s.mode = 'done'; s.t = 0; s.go = Math.min(1.1, V * 0.35); s.at = [...s.e.b.p];
  },
  /** Puts the cue where the shot needs it. */
  draw(s) {
    const T = s.table, { R } = T.pool.t, cu = Math.cos(s.up), su = Math.sin(s.up), cx = Math.cos(s.dir), cy = Math.sin(s.dir), p = s.at ?? s.e.b.p, k = Math.sqrt(Math.max(0, R * R - s.a * s.a - s.b * s.b)) + s.back + (s.mode === 'aim' ? 0.0005 : 0);
    T.outside(p[0] + cy * s.a + cx * su * s.b - cx * cu * k, p[1] - cx * s.a + cy * su * s.b - cy * cu * k, p[2] + cu * s.b + su * k, _a); T.dirOut(cx * cu, cy * cu, -su, _x); _z.set(0, 1, 0).cross(_x).negate().normalize(); _y.crossVectors(_z, _x); _q.setFromRotationMatrix(_m.makeBasis(_x, _y, _z));
    _a.sub(_b.set(this.long, this.axis, 0).applyQuaternion(_q)); if (s.blend < 1) { const t = s.blend * s.blend * (3 - 2 * s.blend); _a.lerp(s.from.p, 1 - t); _q.slerp(s.from.q, 1 - t); } s.rec.body.setNextKinematicTranslation(_a); s.rec.body.setNextKinematicRotation(_q);
  },
};
