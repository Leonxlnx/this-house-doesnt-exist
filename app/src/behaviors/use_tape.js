// Tape on a roll or in a dispenser. {"behavior": "use_tape"}; "width" (m) and "clear" are read from the drawing and the name when they are missing.
//   dispenser: pull at its front, the strip comes with the hand; letting go tears it at the knife and it is in the hand (use_sticky puts it somewhere).
//   roll in the hand: right button on a surface and move: the end sticks where the hand began, the strip gets longer, letting go tears it off. It holds what lies under it.
import * as THREE from 'three';
import { Rub, Steer, boxOf, carryStuck, clamp, give, handFrame, isHeld, islands, loose, note, onPlane, orient, pile, plain, propOf, recOf, seedOf, sound, stickTo, v3, adopt, release } from './use_common.js';
import { meanUv, strip } from './use_sheet.js';

const LONG = 0.6, SHORT = 0.018, PULL = 0.7;           // metres of one strip, metres per second it leaves the roll
const _y = v3(0, 1, 0), _p = v3(), _n = v3(), _t = v3(), _d = v3(), _q = new THREE.Quaternion(), _s = v3(), _m = new THREE.Matrix4();
export default {
  name: 'use_tape',
  setup(node, hs, sys) { this.sys = sys; this.desk = /dispenser/.test(hs.name ?? '') || hs.kind === 'dispenser'; this.clear = hs.clear ?? /^tape$|dispenser|packing|clear/.test(hs.name ?? ''); this.steer = new Steer(sys); this.rub = new Rub(sys, 'tape'); this.job = null; this.n = 0; this.left = hs.left ?? 3 + (seedOf(node) % 23) / 2; },                   // metres: rolls in a house are half used, some nearly empty
  dispose() { this.drop(); this.rub.stop(); },
  learn() {
    if (this.box) return; const list = islands(this.node), b = (this.box = boxOf(this.node)); const s = b.getSize(v3()); this.R = (Math.max(s.x, s.z) / 2) || 0.03; this.w = this.hs.width ?? (this.desk ? 0.0185 : s.y);
    if (this.clear) this.look = { mat: plain('tape_clear', '#efeadb', 0.22, { transparent: true, opacity: 0.32, depthWrite: false }), uv: [0.5, 0.5] }; else this.look = meanUv(list, (e) => { const q = e.box.getSize(_s); return Math.max(q.x, q.z) > this.R * 1.9; }); this.look.mat ??= plain('tape_plain', '#3d6fae', 0.7);
    this.mouth = v3(this.desk ? b.min.x + 0.003 : 0, this.desk ? b.min.y + s.y * 0.53 : b.min.y + s.y / 2, (b.min.z + b.max.z) / 2);
  },
  prompt(ev) { if (!this.desk || ev?.held || this.left <= 0) return null; this.learn(); this.node.worldToLocal(_p.copy(ev.point)); return _p.x < this.box.min.x + 0.045 ? 'Pull tape' : null; },
  can(ev) { if (this.desk || this.left <= 0 || !(ev.distance < 1.6)) return null; const rec = ev.node ? recOf(this.sys, ev.node) : this.sys.grab?.surface?.rec; return rec && rec.node !== this.node ? 'Stick a strip on' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') { const j = this.job; if (j) { j.hand.copy(ev.hand); if (j.kind === 'desk') { j.way += Math.hypot(ev.dx, ev.dy); } } return true; } if (kind === 'release') { this.finish(); return true; }
    if (kind !== 'press') return false; if (this.left <= 0) { if (ev.tool ? !isHeld(sys, node) || this.desk || !(ev.distance < 1.6) : !this.desk || ev.held) return false; if (ev.tool) note(sys, 'The roll is empty'); return !!ev.tool; }
    if (this.desk && !ev.tool && !ev.held && ev.node) { this.learn(); node.worldToLocal(_p.copy(ev.point)); if (_p.x > this.box.min.x + 0.045) return false; this.job = { kind: 'desk', hand: ev.hand.clone(), start: ev.hand.clone(), way: 0, len: 0.01, preview: null }; return true; }
    if (!ev.tool || !isHeld(sys, node) || this.desk) return false; const s = sys.grab?.surface, rec = ev.node ? recOf(sys, ev.node) : s?.rec; if (!rec || rec.node === node || ev.distance > 1.6) return false; this.learn(); if (!this.steer.start(node, v3(0, this.mouth.y, 0), { speed: 1.3 })) return false;
    const host = rec.node; host.updateWorldMatrix(true, false); this.job = { kind: 'roll', rec, host, hand: ev.hand.clone(), p: host.worldToLocal(ev.point.clone()), n: ev.normal.clone().transformDirection(_m.copy(host.matrixWorld).invert()), len: 0, dir: handFrame(sys, ev.normal).right.clone(), ready: false, preview: null }; sound(sys, 'stick', ev.point, 0.7); return true;
  },
  /** The strip while it grows: a unit long mesh that is scaled, so nothing is built per picture. Along its own z. */
  ghost(j) { if (!j.preview) { j.preview = strip(this.w, 1, this.look.mat, { uv: this.look.uv, nx: 1, nz: 6 }); this.sys.scene.add(j.preview); adopt(this.sys, j.preview); } return j.preview; },
  drop() { const j = this.job; this.job = null; if (j?.preview) { release(this.sys, j.preview); j.preview.removeFromParent(); j.preview.geometry.dispose(); } if (this.steer.on) this.steer.stop(); this.rub.to(0); },
  fixed(h) {
    carryStuck(this.sys); const j = this.job; if (!j) return; const { sys, node } = this;
    if (j.kind === 'desk') { if (!recOf(sys, node)?.body || node.parent === null) { this.drop(); return; } const want = clamp(j.start.distanceTo(j.hand), 0.01, LONG), step = clamp(want - j.len, 0, PULL * h); j.len += step; j.speed = step / h; return; }
    if (!this.steer.on || !j.host.parent) { this.drop(); return; } j.host.updateWorldMatrix(true, false); _p.copy(j.p).applyMatrix4(j.host.matrixWorld); _n.copy(j.n).transformDirection(j.host.matrixWorld); const goal = onPlane(sys, j.hand, _p, _n, _t); let want = j.len; if (goal) { _d.copy(goal).sub(_p); _d.addScaledVector(_n, -_d.dot(_n)); const l = _d.length(); want = clamp(l, 0, LONG); if (l > 0.012) j.dir.lerp(_d.divideScalar(l), 1 - Math.exp(-h * 18)).normalize(); }
    const step = clamp(want - j.len, -PULL * h, PULL * h); if (j.ready) { j.len += step; j.speed = Math.max(0, step) / h; } else if (this.steer.err < 0.012) j.ready = true;
    // the roll runs ahead on its edge, the tape leaves it at the bottom
    const { away } = { away: _s.crossVectors(_n, j.dir) }; orient(_y, away, null, null, _q); this.steer.aim(_t.copy(_p).addScaledVector(j.dir, j.len).addScaledVector(_n, this.R + 0.001), _q); this.steer.fixed(h);
  },
  /** Where the strip lies now: middle, orientation. */
  pose(j) {
    if (j.kind === 'roll') { _d.crossVectors(_n, j.dir).normalize(); _m.makeBasis(_d, _n, _s.copy(j.dir)); _q.setFromRotationMatrix(_m); return _t.copy(_p).addScaledVector(j.dir, j.len / 2).addScaledVector(_n, 0.0004); }
    const { node, mouth } = this; node.updateWorldMatrix(true, false); _p.copy(mouth).applyMatrix4(node.matrixWorld); _s.copy(j.hand).sub(j.start); if (_s.lengthSq() < 1e-6) _s.set(-1, 0.3, 0).transformDirection(node.matrixWorld); _s.normalize(); _n.set(0, 1, 0); if (Math.abs(_s.y) > 0.95) _n.set(-1, 0, 0).transformDirection(node.matrixWorld); _d.crossVectors(_n, _s).normalize(); _n.crossVectors(_s, _d); _m.makeBasis(_d, _n, _s); _q.setFromRotationMatrix(_m); return _t.copy(_p).addScaledVector(_s, j.len / 2);
  },
  finish() {
    const j = this.job, { sys } = this; if (!j) return; j.len = Math.min(j.len, Math.max(0, this.left)); if (j.len < SHORT) { this.drop(); return; } if (j.kind === 'roll') { j.host.updateWorldMatrix(true, false); _p.copy(j.p).applyMatrix4(j.host.matrixWorld); _n.copy(j.n).transformDirection(j.host.matrixWorld); } const at = this.pose(j).clone(), q = _q.clone(), normal = _n.clone(), dir = (j.kind === 'roll' ? j.dir : _s).clone(), L = j.len, from = _p.clone(); this.drop(); this.left -= L;
    const m = strip(this.w, L, this.look.mat, { uv: this.look.uv, nx: 1, nz: 10, seed: seedOf(this.node) + ++this.n, jag: this.desk ? 0.0003 : 0.0008 }), r = loose(sys, { name: 'strip of tape', mass: Math.max(0.0002, L * this.w * 0.09), mat: 'paper', meshes: [m], cols: [{ size: [this.w, 0.0012, L], at: [0, 0.0006, 0] }], pos: at, quat: q, hs: { behavior: ['use_target', 'use_sticky'], tape: true, both: true, friction: 0.9, grip: { rot: [50, 0, 25], dist: 0.38, right: 0.06, up: -0.06 } } }); if (!r) return; pile(sys, 'tape', r.node, 40); this.strip = r; sound(sys, 'tear_short', at);
    if (j.kind === 'desk') { give(sys, r); return; }
    // everything under the strip: the heaviest thing (or the house) carries it, light things hang on it
    const found = new Set([j.rec]); for (let i = 1; i <= 5; i++) { const hit = sys.physics.raycast(_t.copy(from).addScaledVector(dir, (L * i) / 5.2).addScaledVector(normal, 0.02), _d.copy(normal).negate(), 0.05, { exclude: [r.node, this.node] }); if (hit?.rec) found.add(hit.rec); if (hit?.rec?.kind === 'prop' && hit.rec.mass < 0.05) { const under = sys.physics.raycast(_t, _d, 0.06, { exclude: [r.node, this.node, hit.rec.node] }); if (under?.rec) found.add(under.rec); } }
    const list = [...found].sort((a, b) => (b.kind === 'prop' ? b.mass : 1e6) - (a.kind === 'prop' ? a.mass : 1e6)), base = list[0]; stickTo(sys, r.node, base.node, { quiet: true }); for (const o of list.slice(1)) if (o.kind === 'prop' && o.mass < 0.25 && !o.held && (propOf(sys, base.node) !== o)) stickTo(sys, o.node, base.node, { quiet: true }); this.held = list.length;
  },
  update(dt) {
    const j = this.job; if (!j) { if (this.rub.h) this.rub.to(0, null, dt); return; } if (j.len > 0.004) { if (j.kind === 'roll') { _p.copy(j.p).applyMatrix4(j.host.matrixWorld); _n.copy(j.n).transformDirection(j.host.matrixWorld); } const m = this.ghost(j), at = this.pose(j); m.position.copy(at); m.quaternion.copy(_q); m.scale.set(1, 1, j.len); m.updateMatrixWorld(true); } this.rub.to(clamp((j.speed ?? 0) / 0.35), _t, dt);
  },
};
