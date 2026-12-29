// What lies still in a drawer goes along with it. While a drawer moves gently its things are out of the solver and keep their place in it, and when it stands again they lie there asleep, as before.
// Friction does the same in a real drawer, and here it cost 27 ms of processor time in every step (cutlery drawer, 23 things awake, 28 Dec, node). As soon as something happens that friction would not hold (the drawer is thrown,
// hits its stop hard or meets something, somebody touches one of the things, something else comes into the drawer) they are bodies again, with the speed of the drawer.
// Only things that are known to fit: they lay in the drawer when it was shut, and nobody has moved them since. Whatever is new in an open drawer is simulated until it was shut once. '?no=ride' switches it off.
import * as THREE from 'three';

const JERK = 0.45;            // m/s in one step of 1/60 s: more than that no friction holds, things slide or fly
const ASIDE = 0.004, TURN = Math.cos((1.5 * Math.PI) / 360);      // metres and half an angle: so far a thing may lie from where it lay when the drawer was shut
const STANDS = 2;             // steps without movement until the things are put down
const MOST = 90;              // things in one drawer
const _c = new THREE.Vector3(), _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), ZERO = { x: 0, y: 0, z: 0 };

/** hs of things that something else holds, pulls or bends: they stay what they are, and with them everything in the same drawer. */
const special = (r) => { const h = r.hs ?? {}; return !!(h.hang || h.strip || r.strip || h.balloon || h.soft || h.cord || r.held || r.core); };

export class Rides {
  constructor(phys) { this.phys = phys; this.all = new Map(); this.busy = false; this.off = (phys.sys.params?.get('no') ?? '').split(',').includes('ride'); this.taken = 0; this.spilled = 0; }
  get size() { return this.all.size; }
  of(j) { return this.all.has(j); }
  /** A drawer of the house on a straight rail without anything that moves in it by itself. */
  fits(j) { return !this.off && j.kind === 'slide' && j.mode === 'body' && j.aligned && !j.owner.body && !j.children.some((c) => c.body) && !!j.bc; }

  /** The drawer j is about to move: everything that lies in it comes along. False: nothing in it, or something that has to be simulated. */
  take(j) {
    if (this.busy || this.all.has(j) || !this.fits(j) || !live(j.body)) return false; const p = this.phys; if (p.arriving.length || p.builds.size || p.unsettled.size) return false;
    const list = this.inside(j); if (!list.length || list.length > MOST || list.some((r) => !this.calm(r) || !this.knows(j, r))) return false;
    this.busy = true; try {
      for (const r of list) if (!r.body.isEnabled()) p.sys.crowd?.wake?.(r.node);          // it napped in the closed drawer: from now on it is ours
      if (list.some((r) => !live(r.body) || !r.body.isEnabled())) { this.busy = false; return false; }
      const c = p.changes, n = c.n, quiet = c.quiet, things = []; for (const r of list) { r.riding = this; r.quiet = false; things.push({ r, at: r.p1.clone().addScaledVector(j.A, -j.q) }); r.body.setEnabled(false); if (r.firm) r.firm.rides(r); } c.quiet = quiet + c.n - n; if (c.back.length) c.back = c.back.filter((r) => r.riding !== this);
      this.all.set(j, { j, things, v: j.v, still: 0 }); this.taken++; return true;
    } catch (e) { p.report('ride', e); for (const r of list) if (r.riding === this) { r.riding = null; if (live(r.body)) { r.body.setEnabled(true); r.body.wakeUp(); } } this.all.delete(j); return false; } finally { this.busy = false; }
  }
  /** Loose things whose middle is over the drawer and whose foot is below its rim. */
  inside(j) {
    const p = this.phys, out = []; j.poseAt(j.q, _v, _q); const e = _m.makeRotationFromQuaternion(_q).elements, b = j.bc, h = j.bh, half = { x: Math.abs(e[0]) * h.x + Math.abs(e[4]) * h.y + Math.abs(e[8]) * h.z, y: Math.abs(e[1]) * h.x + Math.abs(e[5]) * h.y + Math.abs(e[9]) * h.z, z: Math.abs(e[2]) * h.x + Math.abs(e[6]) * h.y + Math.abs(e[10]) * h.z };
    const mid = new THREE.Vector3(b.x, b.y, b.z).applyQuaternion(_q).add(_v); for (const r of p.near(mid, { x: half.x, y: half.y + 0.02, z: half.z })) {
      if (r.kind !== 'prop' || !r.body) continue; _c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); if (Math.abs(_c.x - mid.x) > half.x || Math.abs(_c.z - mid.z) > half.z) continue;
      const t = _m.makeRotationFromQuaternion(r.q1).elements, foot = _c.y - (Math.abs(t[1]) * r.bh.x + Math.abs(t[5]) * r.bh.y + Math.abs(t[9]) * r.bh.z); if (foot < mid.y + half.y - 0.004 && foot > mid.y - half.y - 0.01) out.push(r);
    }
    return out;
  }
  calm(r) { return r.placed && !special(r) && !r.riding && !r.broken && (r.thing?.out || (r.body.isEnabled() && r.body.isSleeping())) && !this.phys.list.some((x) => x.body && x.owner.body === r.body); }
  /** Has it lain like this when the drawer was shut? In a shut drawer everything does. */
  knows(j, r) {
    const f = r.fit, x = _v.copy(r.p1).addScaledVector(j.A, -j.q); if (j.atClosed) { r.fit = { j, at: x.clone(), turn: r.q1.clone() }; return true; }
    return !!f && f.j === j && f.at.distanceTo(x) < ASIDE && Math.abs(f.turn.dot(r.q1)) > TURN;
  }

  /** After the drawers have moved. */
  step(h = 1 / 60) {
    for (const [j, R] of [...this.all]) {
      const was = R.v; R.v = j.v; if (!live(j.body)) { this.end(j, false, 0); continue; }
      if (Math.abs(j.v - was) > JERK * h * 60 || this.visited(j)) { this.end(j, false, was); continue; }          // was: a jerk does not take them along
      for (const { r, at } of R.things) { r.p0.copy(r.p1); r.p1.copy(at).addScaledVector(j.A, j.q); this.phys.active.add(r); }
      if (j.v !== 0 || j.hand || j.motor) R.still = 0; else if (++R.still >= STANDS) this.end(j, true, 0);
    }
  }
  /** Something that moves by itself comes into the drawer. */
  visited(j) {
    const m = this.phys.moving; if (!m.length) return false; this.phys.around(j.body, 0.03); const q = j.body.rotation(), t = j.body.translation(); for (const r of m) {
      if (!r.body || !r.bc) continue; _c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); _c.x -= t.x; _c.y -= t.y; _c.z -= t.z; _c.applyQuaternion(_q.set(-q.x, -q.y, -q.z, q.w)).sub(j.bc); const o = r.radius + 0.02;
      if (Math.abs(_c.x) < j.bh.x + o && Math.abs(_c.y) < j.bh.y + o && Math.abs(_c.z) < j.bh.z + o) return true;
    } return false;
  }
  /** The things are bodies again. asleep: they lie as they lay. Otherwise they are awake and go on with the speed v of the drawer. */
  end(j, asleep, v) {
    const R = this.all.get(j); if (!R) return; this.all.delete(j); const p = this.phys, c = p.changes, n = c.n, quiet = c.quiet; if (!asleep) this.spilled++; this.busy = true; try {
      for (const { r, at } of R.things) {
        r.riding = null; const b = r.body; if (!live(b)) continue; r.p0.copy(r.p1); r.p1.copy(at).addScaledVector(j.A, j.q); if (r.firm) { r.firm.lands(r); p.active.add(r); if (asleep) continue; r.firm.loosen(r); } b.setTranslation(r.p1, false); b.setRotation(r.q1, false); b.setLinvel(asleep || !v ? ZERO : _v.copy(j.A).multiplyScalar(v), false); b.setAngvel(ZERO, false);
        r.dozes = asleep; b.setEnabled(true); b.wakeUp(); p.active.add(r);
      }
    } finally { this.busy = false; } if (asleep) c.quiet = quiet + c.n - n;
  }
  /** Somebody pushes, moves or wakes one of them. */
  touched(r) { if (this.busy) return; for (const [j, R] of this.all) if (R.things.some((x) => x.r === r)) { this.end(j, false, j.v); return; } }
  /** One of them is gone (eaten, broken, its room was taken away). */
  lose(r) { r.riding = null; for (const R of this.all.values()) { const i = R.things.findIndex((x) => x.r === r); if (i >= 0) R.things.splice(i, 1); } }
}
const live = (b) => { try { return !!b && b.isValid(); } catch { return false; } };
