// Steel tip dart. {"behavior": "dart", "tip": 0.066, "stuck": true?}: the tip lies at +X. In the hand: hold the right button to aim, the hand gets calmer in the first second, let go to throw. It flies tip first and sticks in the board,
// in cork, wood and drywall; it bounces off metal, glass and stone. stuck: it sits in the thing in front of its tip when the house loads.
import * as THREE from 'three';
import { boards } from './dart_board.js';
import { carryStuck, hostOf, isHeld, propOf, recOf, stickTo } from './use_common.js';
import { groundOf } from './use_peg.js';
const v3 = () => new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0), _a = v3(), _d = v3(), _t = v3(), _r = v3(), _u = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), SPEED = 14.5, DEEP = 0.0075, WILD = 0.030, CALM = 0.0065, G = 9.81;
const PAST = (x) => !(x.kind === 'prop' && x.mass < 0.15 && hostOf(x.node));                                             // a thing that sticks to something is light: the dart goes past it into what is behind
const gauss = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(Math.random() * 6.2832);

export default {
  name: 'dart',
  setup(node, hs, sys) { this.sys = sys; this.long = hs.tip ?? 0.066; this.sits = hs.stuck === true; this.aim = null; this.fly = null; this.tries = 0; },
  can(ev) { return ev?.distance === undefined || ev.distance > 1 ? 'Throw' : null; },
  inHand() { return { right: 'Hold to aim, let go to throw' }; },
  interact(kind, ev) {
    if (!ev.tool || !isHeld(this.sys, this.node)) return false; if (kind === 'press') { this.aim = { t: 0 }; return true; } if (kind === 'drag') { const a = this.aim; if (a) a.t = Math.max(0, a.t - (Math.abs(ev.dx) + Math.abs(ev.dy)) * 0.7); return !!a; }
    if (kind === 'release') { const a = this.aim; this.aim = null; if (a) this.toss(a.t); return true; } return false;
  },
  /** How far off the hand is, as an angle, after t seconds of aiming. */
  shake(t) { return CALM + (WILD - CALM) * Math.exp(-t / 0.32); },
  toss(t) {
    const { sys, node } = this, r = propOf(sys, node), cam = sys.camera; if (!r?.body) return; cam.updateMatrixWorld(); cam.getWorldDirection(_d); cam.matrixWorld.extractBasis(_r, _u, _a); const from = v3().copy(cam.position).addScaledVector(_r, 0.09).addScaledVector(_u, -0.05).addScaledVector(_d, 0.34), hit = sys.physics.raycast(cam.position, _d, 12, { exclude: [node] }), to = v3().copy(cam.position).addScaledVector(_d, hit?.distance ?? 9);
    const s = this.shake(t); sys.grab.drop(); _t.copy(to).sub(from); const d = _t.length(), T = d / SPEED; _t.divideScalar(d).addScaledVector(_r, gauss() * s).addScaledVector(_u, gauss() * s).normalize().multiplyScalar(SPEED); _t.y += 0.5 * G * T; _q.setFromUnitVectors(X, _a.copy(_t).normalize()); sys.physics.place(node, from, _q); r.body.setLinvel(_t, true); r.body.setAngvel({ x: 0, y: 0, z: 0 }, true); r.body.enableCcd?.(true); this.fly = { t: 0, r }; try { sys.audio?.play?.('card_flick', { at: from, gain: 0.20, rate: 0.7 }); } catch { /* no sound */ }
  },
  tipOf(r, out) { const p = r.body.translation(), q = r.body.rotation(); return out.set(this.long, 0, 0).applyQuaternion(_q2.set(q.x, q.y, q.z, q.w)).add(p); },
  /** Is there something in front of the tip that holds a point? */
  meet(r, dir, reach) { this.tipOf(r, _a).addScaledVector(dir, -0.030); const h = this.sys.physics.raycast(_a, dir, reach + 0.030, { exclude: [this.node], filter: PAST }); return h && h.rec !== r ? h : null; },
  /** A point needs its own hole: next to a dart that is already there it goes in 6 mm beside it. */
  beside(h, dir) { for (const b of boards) if (b.sys === this.sys && b.at(h.point)) for (const o of b.darts) { if (o === this.node) continue; const r = propOf(this.sys, o); if (!r?.p1) continue; _t.set(this.long, 0, 0).applyQuaternion(r.q1).add(r.p1).sub(h.point); _t.addScaledVector(dir, -_t.dot(dir)); const d = _t.length(); if (d < 0.006) h.point.addScaledVector(d > 1e-4 ? _t.divideScalar(d) : _t.set(1, 0, 0), d - 0.006); } },
  settle(h, dir) {
    const { sys, node } = this, r = propOf(sys, node), q = _q.setFromUnitVectors(X, dir).clone(), p = v3().copy(h.point).addScaledVector(dir, DEEP - this.long); sys.physics.place(node, p, q); r.p1?.copy?.(p); r.q1?.copy?.(q); stickTo(sys, node, h.rec.node, { quiet: true });
    for (const b of boards) if (b.sys === sys && b.owns(h.node ?? h.rec.node)) { b.hit(node, h.point); return b; } return null;
  },
  fixed(h) {
    if (this.aim) this.aim.t += h; carryStuck(this.sys); const { sys, node } = this; if (this.sits) { const r = propOf(sys, node); if (!r?.body) return; if (++this.tries > 40) { this.sits = false; return; } _d.copy(X).applyQuaternion(_q2.copy(r.q1)); const m = this.meet(r, _d, 0.03); if (m) { this.sits = false; stickTo(sys, node, m.rec.node, { quiet: true }); for (const b of boards) if (b.sys === sys && b.at(m.point)) b.darts.add(node); } return; }
    const f = this.fly; if (!f) return; f.t += h; const r = f.r; if (!r.body?.isValid?.() || r.held || hostOf(node) || f.t > 3) { this.fly = null; return; } const l = r.body.linvel(), s = Math.hypot(l.x, l.y, l.z); if (s < 2.5) { this.fly = null; return; } _d.set(l.x, l.y, l.z).divideScalar(s); r.body.setRotation(_q.setFromUnitVectors(X, _d), true); r.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
    const m = this.meet(r, _d, s * h * 1.6 + 0.004); if (!m) return; this.fly = null; const n = m.normal ?? _u.copy(_d).negate(), square = -_d.dot(n); if (m.rec.kind === 'prop' && m.rec.mass < 0.15) return; if (square < 0.55 || groundOf(m.rec, n) === 'hard') return; const dir = _d.clone(); this.beside(m, dir); const b = this.settle(m, dir); try { sys.audio?.play?.('pin_in', { at: m.point, gain: 0.7, rate: b ? 0.8 : 1 }); sys.audio?.impact?.('wood', 'wood', 0.05, m.point); } catch { /* no sound */ } void recOf;
  },
};
