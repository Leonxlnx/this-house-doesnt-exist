// What sticks: a sticky note, a strip of tape. In the hand, a click on a wall, a door, a cupboard, a box or a table sticks it there; it moves with the door and comes off when it is taken.
// {"behavior": "use_sticky"}; "both": true holds what lies below it as well (tape over a note on the wall).
import * as THREE from 'three';
import { Rub, boxOf, handFrame, having, isHeld, orient, propOf, recOf, sound, stickTo, unstick, v3, carryStuck, hostOf, tapped } from './use_common.js';

const _n = v3(), _c = v3(), _q = new THREE.Quaternion(), _y = Object.freeze(v3(0, 1, 0)), _yd = Object.freeze(v3(0, -1, 0)), _z = Object.freeze(v3(0, 0, -1));
const BAD = /water|bath|glass_of|food/;
/** Puts a flat thing on a surface: its own y becomes the normal, its own -z (top of the page) points up. turn: a hand never hangs it quite straight. */
export function stickOn(sys, node, point, normal, host, { turn = 0, lift = 0.0006, up = null, face = 1 } = {}) {          // face -1: its upper side goes to the surface (a sheet with glue on it)
  const b = boxOf(node), { away } = handFrame(sys, normal, v3(), v3()), wall = Math.abs(normal.y) < 0.6, top = up ?? (wall ? _c.set(0, 1, 0).clone() : away); orient(face < 0 ? _yd : _y, normal, _z, top, _q); _q.premultiply(new THREE.Quaternion().setFromAxisAngle(_n.copy(normal), turn)); const c = b.getCenter(v3()); c.y = face < 0 ? b.max.y : b.min.y; const p = point.clone().addScaledVector(normal, lift).sub(c.applyQuaternion(_q)); if (isHeld(sys, node)) sys.grab.drop(); sys.physics.place(node, p, _q.clone()); return stickTo(sys, node, host);
}
export default {
  name: 'use_sticky',
  setup(node, hs, sys) { this.sys = sys; this.hs = hs; this.used = 0; this.peel = new Rub(sys, 'tape'); this.off = sys.events?.on?.('grab', (e) => { if (e.node === node && this.stuck) { this.stuck = false; this.used++; sound(sys, 'peel', node); } }); },
  dispose() { this.off?.(); this.peel.stop(); unstick(this.sys, this.node, false); },
  can(ev) { return this.spot(ev) ? 'Stick' : null; },
  spot(ev) { if (!ev?.point || !(ev.distance < 1.6) || !ev.normal) return null; const s = this.sys.grab?.surface, rec = ev.node ? recOf(this.sys, ev.node) : s?.rec ?? null; if (rec && (rec.node === this.node || BAD.test(rec.hs?.name ?? ''))) return null; return rec ?? s?.rec ?? null; },
  stick(ev) {
    const { sys, node } = this, host = this.spot(ev); if (!host) return false; const turn = (Math.random() - 0.5) * (this.hs.tape ? 0.12 : 0.16); if (!stickOn(sys, node, ev.point, ev.normal, host.node, { turn })) return false; this.stuck = true;
    // a strip over something light holds it on what is behind it
    if (this.hs.both) { const r = propOf(sys, node), b = r.bh, light = host.kind === 'prop' && host.mass < 0.05 ? host : null; if (light) { const d = ev.normal.clone().negate(), behind = sys.physics.raycast(ev.point.clone().addScaledVector(ev.normal, 0.01), d, 0.12, { exclude: [node, light.node] }); if (behind?.rec && behind.distance < 0.03 + b.y * 2 + light.radius) stickTo(sys, light.node, behind.node, { quiet: true }); } } return true;
  },
  /** A short click of the right button (or E) sticks it; holding the button is for what else can be done with it: crumple a note. */
  interact(kind, ev) {
    if (kind === 'drag') { if (this.pass) this.pass.interact('drag', ev); else if (this.wait && (this.way = (this.way ?? 0) + Math.hypot(ev.dx, ev.dy)) > 0.03) this.hand(); return true; }
    if (kind === 'release') { const p = this.pass, w = this.wait; this.pass = this.wait = null; if (p) return p.interact('release', ev); if (w && !this.stick(w)) { if (tapped(ev)) return true; this.sys.grab?.toss?.(0.2); } return true; }
    if (!ev.tool || !isHeld(this.sys, this.node)) return false; if (kind === 'press') { if (!this.spot(ev)) return false; this.wait = ev; this.t = 0; this.way = 0; return true; } return kind === 'use' && !this.sys.input?.down?.('Mouse2') ? this.stick(ev) : false;
  },
  hand() { const p = having(this.sys, this.node, 'crumple'); if (p && this.wait && p.interact('press', this.wait)) this.pass = p; if (p) this.wait = null; },
  update(dt) { if (this.wait && (this.t += dt) > 0.3) this.hand(); },
  fixed() { carryStuck(this.sys); if (this.stuck && !hostOf(this.node)) this.stuck = false; },
};
