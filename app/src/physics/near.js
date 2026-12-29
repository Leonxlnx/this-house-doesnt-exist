// Only what is near something that moves costs physics.
// Rapier 0.21 lays out its list of contacts anew over ALL pairs of parts that touch as soon as anything is written to a body, also those of sleeping things: 19,560 pairs with the whole house (28 Dec, node), 2 to 4 ms for each write.
// Pairs of fixed with fixed are not kept at all. So a loose thing that has come to rest is FIRM: a fixed body, in the same place, with the same shapes. Rays, the hand and the person find it as before (that is the difference
// to switching it off), and it turns loose in the step in which something could move it:
//   somebody writes to its body (a hand, a push, a behaviour, wakeUp): units.js tells it before the write. What touches it comes loose too, unless it was only woken
//   something that moves by itself comes close: watch(), once per step, with as much way ahead as the coming steps go
//   a door, drawer or lid that moves would touch it, or what it lies on moves. A drawer takes its things along by itself (ride.js)
//   something awake leans on it or pushes it: press()
//   what it lies on or leans on is taken out of the world
// When it sleeps again it becomes firm again. For everybody outside a firm thing is a sleeping dynamic body: isSleeping, isDynamic, isFixed and bodyType answer like that (units.js).
// '?no=near': all things stay dynamic, as until 28 Dec, and world/crowd.js switches off what is far away.
import * as THREE from 'three';
import { G } from './groups.js';

const CELL = 0.5;                  // metres, grid of the firm things
const SKIN = 0.004;                // metres round something that moves
const FALL = 0.008;                // the same on top for what a throw and gravity may add on the way
const SLOW = 0.02;                 // m/s: slower than this a thing has not moved ...
const MOVED = 0.001 ** 2;          // ... until it is a millimetre from where it was when its neighbours were looked for
const WAIT = 0.4, LONGEST = 40;    // seconds a thing sleeps before it becomes firm. Twice as long each time it comes loose again soon
const ROUND = 60;                  // so many things become firm in one go
const MOST = 24;                   // so many come loose with one push
const HEAVY = 40;                  // times the weight of what flies at it: it does not move by that (a cup and a table), so it stays firm unless press() says otherwise
const PRESS = 0.25;                // of its own weight: pressed harder than this a firm thing comes loose
const FIXED = 1, DYNAMIC = 0;
/**
 * A door or a drawer only moves along its own way, and a fixed body not at all: where both have no way out, the engine divides by nothing. A tin that stood 0.01 mm deep in the bottom of a drawer pushed with 5e11 N s, the drawer never slept, and what lay
 * beside it was thrown out. So a firm thing does not meet doors and drawers; swept() turns it loose before one gets there.
 */
const JOINTS = G.JOINT | G.CONTROL, meet = (r, on) => { for (const c of r.colliders ?? []) if (c.isValid()) { const raw = c.colliderSet.raw, g = raw.coCollisionGroups(c.handle) >>> 0, to = (on ? g | JOINTS : g & ~JOINTS) >>> 0; if (to !== g) raw.coSetCollisionGroups(c.handle, to); } };
const _c = new THREE.Vector3(), _h = new THREE.Vector3(), _d = new THREE.Vector3(), _v = new THREE.Vector3(), _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
const live = (b) => { try { return !!b && b.isValid(); } catch { return false; } };
/** Things that something else holds, pulls or bends: they keep their body as it is. */
const special = (r) => { const h = r.hs ?? {}, b = [].concat(h.behavior ?? []); return !!(h.hang || h.strip || r.strip || h.balloon || h.soft || h.cord || r.core || h.tether || h.stuck === true || b.includes('lamp') || b.includes('sofa_cushion')); };

export class Near {
  constructor(phys) {
    const p = (this.phys = phys), off = (p.sys.params?.get('no') ?? '').split(','); this.on = !off.includes('near') && typeof p.R?.RigidBody?.prototype?.isDynamic === 'function';
    this.grid = new Map(); this.count = 0; this.stamp = 0; this.dry = new Map(); this.half = []; this.found = []; this.time = 0; this.next = 0; this.freed = 0; this.made = 0; this.quieted = null; this.ways = new Map(); this.leaves = null; this.turn = 0; this.hit = [];
  }
  /** Before the first room: what is firm needs no naps (world/crowd.js). Lids, flocks and everything that is drawn go on as they are. */
  begin() {
    if (!this.on) return; const p = this.phys, C = p.sys.crowd; if (Object.hasOwn(p, 'come')) delete p.come; if (C?.times && this.quieted !== C) { this.quieted = C; C.times.far = C.times.shut = Infinity; } this.leaves = null;
    const w = p.world, plain = w.removeCollider; if (this.taps !== w) { this.taps = w; w.removeCollider = (c, wake) => { if (wake && this.count) try { this.beside(boxOf(c)); } catch (e) { p.report?.('near', e); } return plain.call(w, c, wake); }; }      // the engine would have woken what lay on it
  }

  // ---------------------------------------------------------------- grid
  lay(r) {
    this.box(r, r.near ??= { c: new THREE.Vector3(), h: new THREE.Vector3(), cells: [], stamp: 0 }); const { c, h, cells } = r.near, at = (v) => Math.floor(v / CELL);
    for (let x = at(c.x - h.x), X = at(c.x + h.x); x <= X; x++) for (let y = at(c.y - h.y), Y = at(c.y + h.y); y <= Y; y++) for (let z = at(c.z - h.z), Z = at(c.z + h.z); z <= Z; z++) { const k = ((x + 512) * 1024 + z + 512) * 256 + y + 64; let s = this.grid.get(k); if (!s) this.grid.set(k, (s = new Set())); s.add(r); cells.push(k); }
  }
  lift(r) { const l = r.near?.cells; if (!l) return; for (const k of l) { const s = this.grid.get(k); s?.delete(r); if (s && !s.size) this.grid.delete(k); } l.length = 0; }
  /** World box of a loose thing. */
  box(r, out) { const e = _m.makeRotationFromQuaternion(r.q1).elements, b = r.bh; out.c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); out.h.set(Math.abs(e[0]) * b.x + Math.abs(e[4]) * b.y + Math.abs(e[8]) * b.z, Math.abs(e[1]) * b.x + Math.abs(e[5]) * b.y + Math.abs(e[9]) * b.z, Math.abs(e[2]) * b.x + Math.abs(e[6]) * b.y + Math.abs(e[10]) * b.z); return out; }
  /** Every firm thing whose box touches this one goes into found. */
  query(c, h) {
    const n = ++this.stamp, at = (v) => Math.floor(v / CELL), out = this.found;
    for (let x = at(c.x - h.x), X = at(c.x + h.x); x <= X; x++) for (let z = at(c.z - h.z), Z = at(c.z + h.z); z <= Z; z++) for (let y = at(c.y - h.y), Y = at(c.y + h.y); y <= Y; y++) {
      const s = this.grid.get(((x + 512) * 1024 + z + 512) * 256 + y + 64); if (s) for (const r of s) { const k = r.near; if (k.stamp === n) continue; k.stamp = n; if (Math.abs(k.c.x - c.x) <= k.h.x + h.x && Math.abs(k.c.y - c.y) <= k.h.y + h.y && Math.abs(k.c.z - c.z) <= k.h.z + h.z) out.push(r); }
    } return out;
  }

  // ---------------------------------------------------------------- loose and firm
  /** It is a dynamic body again, awake, where it lies. The engine gives a body its weight back only when it looks at it, so a push in the same moment would be lost: recompute. */
  loosen(r) {
    if (!r.firm) return false; r.firm = null; this.count--; this.freed++; this.lift(r); const b = r.body; if (!live(b)) return false; const raw = b.rawSet, i = this.half.indexOf(r); if (i >= 0) { this.half.splice(i, 1); raw.rbSetEnabled(b.handle, true); }
    meet(r, true); raw.rbSetBodyType(b.handle, DYNAMIC, true); raw.rbRecomputeMassPropertiesFromColliders(b.handle, b.colliderSet.raw); this.phys.changes.n++; const k = r.near; (k.sat ??= new THREE.Vector3()).copy(r.p1); k.times = this.time - (k.since ?? -99) < 12 ? Math.min((k.times ?? 0) + 1, 7) : 0; return true;
  }
  /** Somebody writes to its body (units.js, before the write). moves: it is pushed, moved or taken, so what touches it has to know. */
  touch(r, moves) {
    if (!r.firm) return; this.found.length = 0; if (moves) { this.found.push(r); this.spread(Infinity, true); } else this.loosen(r);
  }
  free() { const l = this.found; for (const r of l) this.loosen(r); l.length = 0; }
  /**
   * What is in found comes loose, and with it what stands beside it or on it, and so on: a push goes through a whole row of books at once, and a firm book in it would be a wall. What carries it stays: press() sees to that.
   * most: weight of all that comes loose, not more than what pushes could move. taken: the first one is taken away, then also what carried it, if that is light enough to have been kept in balance by it.
   */
  spread(most = Infinity, taken = false) {
    const l = this.found; let sum = 0, n = 0; for (let i = 0; i < l.length; i++) {
      const r = l[i]; if (!this.loosen(r)) continue; sum += r.mass; if (++n >= MOST || sum > most) continue; this.box(r, r.near); const low = r.near.c.y - r.near.h.y + 0.006, from = l.length; let to = from; _h.copy(r.near.h).addScalar(SKIN); this.query(_c.copy(r.near.c), _h);
      for (let k = from; k < l.length; k++) { const o = l[k]; if (o.near.c.y + o.near.h.y > low || (taken && !i && o.mass < 5 * r.mass)) l[to++] = o; } l.length = to;
    } l.length = 0;
  }
  /** All that touches this box comes loose: what was there is gone. */
  beside(x) { if (!x || !this.count) return; this.found.length = 0; _h.copy(x.h).addScalar(0.01); if (this.query(_c.copy(x.c), _h).length) this.free(); }
  /** A door, drawer or lid is taken out. */
  gone(j) { if (this.on && this.count && j.room !== this.leaves && live(j.body)) { const x = boxOfBody(j.body); if (!x) return; const t = j.body.translation(), q = j.body.rotation(); this.beside(turned(x, _p.set(t.x, t.y, t.z), _q.set(q.x, q.y, q.z, q.w))); } }
  /** May it be firm? */
  may(r) {
    const b = r.body; if (!r.placed || r.kind !== 'prop' || r.held || r.riding || r.broken || r.firm || !live(b) || (r.keeps ??= special(r)) || b.rawSet.rbBodyType(b.handle) !== DYNAMIC || !b.isEnabled() || !b.isSleeping()) return false;
    let tied = false; this.phys.world.impulseJoints.forEachJointHandleAttachedToRigidBody(b.handle, () => { tied = true; }); return !tied;
  }
  /** It fell asleep (index.js, rest). */
  rests(r) { if (this.on && !r.firm && r.kind === 'prop' && !(r.keeps ??= special(r))) this.dry.set(r, this.time); }
  /** A room of the finished house has come: its things are there already, firm if app/rest.mjs left them so. */
  meets(r) { if (!this.on) return; const b = r.body; if (b.rawSet.rbBodyType(b.handle) === FIXED) { r.firm = this; this.count++; this.lay(r); } else this.dry.set(r, -99); }
  lose(r) { this.dry.delete(r); const i = this.half.indexOf(r); if (i >= 0) this.half.splice(i, 1); if (r.firm) { r.firm = null; this.count--; } this.lift(r); if (this.count && r.room !== this.leaves && r.near && r.body && r.bc) this.beside(this.box(r, r.near)); }

  /**
   * What sleeps becomes firm. For one step it is switched off: only then the engine forgets the pairs it had. Those that touch each other go together, so that none of them is woken by the others.
   * now: all that can, whatever the time (app/rest.mjs).
   */
  dryUp(now = false) {
    const l = [], p = this.phys, up = []; if (!now) for (const r of p.active) if (r.awake && r.body && r.bc && !r.firm) up.push(this.box(r, { c: new THREE.Vector3(), h: new THREE.Vector3() })); for (const [r, t] of this.dry) { if (!r.body || r.firm) { this.dry.delete(r); continue; } if (now || this.time - t > Math.min(WAIT * 2 ** (r.near?.times ?? 0), LONGEST)) { if (this.may(r)) { if (!now && this.touching(r).some((j) => j.braced && !j.atClosed && j.angular)) this.dry.set(r, this.time); /* it keeps an open door from closing: the door would start again */ else if (!up.length || !this.close(r, up)) l.push(r); } else if (!p.active.has(r) || r.keeps) this.dry.delete(r); } if (!now && l.length > 400) break; }
    if (l.length && !now) this.together(l);
    if (!l.length) return 0;
    const inside = new Set(l); let n = 0; for (const g of p.groupsOf(l)) {
      if (n && n + g.length > ROUND && !now) break; for (const { r } of g) { if (!inside.has(r)) continue; const b = r.body, raw = b.rawSet; p.read(r); raw.rbSetBodyType(b.handle, FIXED, false); meet(r, false); raw.rbSetEnabled(b.handle, false); r.firm = this; this.count++; this.lay(r); r.near.since = this.time; this.half.push(r); this.dry.delete(r); n++; }
    } this.made += n; p.changes.n += n; return n;
  }
  /** The doors and drawers that touch it. */
  touching(r) { const { world: w, recs } = this.phys, out = []; for (const c of r.colliders) if (c.isValid()) w.contactPairsWith(c, (o) => { const t = recs.get(o.handle); if (t?.joint) out.push(t.joint); }); return out; }
  /** Out of l comes what would wake a neighbour that still has to wait, also through the drawer both lie in: they go together, later. */
  together(l) {
    const ins = new Set(l); let out = [...this.dry.keys()].filter((r) => r.body && r.bc && !ins.has(r) && live(r.body)); if (!out.length) return; const doors = new Set();
    const lies = (r) => this.touching(r), on = l.map(lies);
    while (out.length && l.length) { const b = out.map((r) => this.box(r, { c: new THREE.Vector3(), h: new THREE.Vector3() })); for (const r of out) for (const j of lies(r)) doors.add(j); out = []; for (let k = l.length - 1; k >= 0; k--) if (on[k].some((j) => doors.has(j)) || this.close(l[k], b, SKIN)) { on.splice(k, 1); out.push(...l.splice(k, 1)); } }
  }
  /** Something awake is so near that it would come loose again at once (one plate of a heap still rocks). */
  close(r, up, o = 0.03) { const { c, h } = this.box(r, (r.near ??= { c: new THREE.Vector3(), h: new THREE.Vector3(), cells: [], stamp: 0 })); return up.some((x) => Math.abs(x.c.x - c.x) < x.h.x + h.x + o && Math.abs(x.c.y - c.y) < x.h.y + h.y + o && Math.abs(x.c.z - c.z) < x.h.z + h.z + o); }
  /** The second half of it, a step later. */
  back() { const l = this.half; if (!l.length) return; for (const r of l) if (live(r.body) && !r.riding) r.body.rawSet.rbSetEnabled(r.body.handle, true); this.phys.changes.n += l.length; l.length = 0; }

  // ---------------------------------------------------------------- every step
  /** Before the world moves. act: doors, drawers and lids that are not at rest. */
  before(h, act) {
    if (!this.on) return; this.time += h; this.back(); if (this.count) this.watch(h, act); if (this.dry.size && this.time > this.next) { this.next = this.time + 0.1; this.dryUp(); }
  }
  watch(h, act) {
    const p = this.phys, ahead = 2.2 * h; this.turn++; for (const r of p.active) {
      if (!r.awake || !r.body || !r.bc || r.firm) continue; const l = r.lv, w = r.wv, s = Math.hypot(l.x, l.y, l.z), t = Math.hypot(w.x, w.y, w.z) * r.radius, k = (r.near ??= { c: new THREE.Vector3(), h: new THREE.Vector3(), cells: [], stamp: 0 }); if ((this.turn + r.id) % 2 === 0) this.press(r, k, h); if (!k.sat) k.sat = r.p1.clone(); else if (s + t < SLOW && k.sat.distanceToSquared(r.p1) < MOVED) continue;
      k.sat.copy(r.p1); this.box(r, k); _d.copy(l).multiplyScalar(ahead); const o = SKIN + Math.min(t * ahead, r.radius) + (s > 0.15 ? FALL : 0); _c.copy(k.c).addScaledVector(_d, 0.5); _h.set(k.h.x + Math.abs(_d.x) / 2 + o, k.h.y + Math.abs(_d.y) / 2 + o, k.h.z + Math.abs(_d.z) / 2 + o); this.found.length = 0; const f = this.query(_c, _h); if (f.length) { let n = 0; for (const o of f) if (o.mass < HEAVY * r.mass || s > 7) f[n++] = o; f.length = n; if (n) this.spread(10 * r.mass); }
    }
    for (const j of act) if (j.bc && (j.hand || j.motor || j.v) && Math.abs(j.v) * j.arm > 1e-3) this.swept(j, ahead);
    if (this.ways.size) for (const [b, x] of this.ways) this.foreign(b, x, ahead);
  }
  /** Somebody awake leans on a firm thing, or pushes it: with more than a quarter of its weight it could tip or slide, so it comes loose. */
  press(r, k, h) {
    this.box(r, k); _h.copy(k.h).addScalar(SKIN); this.found.length = 0; if (!this.query(_c.copy(k.c), _h).length) return; const { world: w, recs } = this.phys, hit = this.hit; hit.length = 0;
    for (const c of r.colliders) if (c.isValid()) w.contactPairsWith(c, (o) => { const t = recs.get(o.handle); if (!t?.firm || hit.includes(t)) return; let J = 0; w.contactPair(c, o, (m) => { for (let i = m.numContacts() - 1; i >= 0; i--) J += Math.abs(m.contactImpulse(i)) + Math.abs(m.contactTangentImpulseX(i)) + Math.abs(m.contactTangentImpulseY(i)); }); if (J > PRESS * t.mass * 9.81 * h) hit.push(t); });
    this.found.length = 0; if (hit.length) { this.found.push(...hit); hit.length = 0; this.free(); }
  }
  /** What a door, drawer or lid would touch in the coming steps, looked at in its own frame: the box round a leaf that stands open at an angle is full of things it never meets. */
  swept(j, ahead) {
    j.updateFrame(); j.poseAt(j.q, _p, _q); _q.normalize(); const e = _m.makeRotationFromQuaternion(_q).elements, b = j.bh, way = Math.abs(j.v) * j.arm * ahead + SKIN; _c.copy(j.bc).applyQuaternion(_q).add(_p);
    _h.set(Math.abs(e[0]) * b.x + Math.abs(e[4]) * b.y + Math.abs(e[8]) * b.z + way, Math.abs(e[1]) * b.x + Math.abs(e[5]) * b.y + Math.abs(e[9]) * b.z + way, Math.abs(e[2]) * b.x + Math.abs(e[6]) * b.y + Math.abs(e[10]) * b.z + way); this.found.length = 0; const l = this.query(_c, _h); if (!l.length) return; let n = 0;
    for (const r of l) {
      const k = r.near, t = k.h; _v.subVectors(k.c, _p); if (j.angular) _d.crossVectors(j.A, _v).multiplyScalar(j.v * ahead); else _d.copy(j.A).multiplyScalar(j.v * ahead); let meets = true;
      for (let i = 0; i < 3 && meets; i++) { const x = e[i * 4], y = e[i * 4 + 1], z = e[i * 4 + 2], at = _v.x * x + _v.y * y + _v.z * z - j.bc.getComponent(i), s = _d.x * x + _d.y * y + _d.z * z, half = b.getComponent(i) + Math.abs(x) * t.x + Math.abs(y) * t.y + Math.abs(z) * t.z + SKIN; meets = at > Math.min(0, s) - half && at < Math.max(0, s) + half; }
      if (meets) l[n++] = r;
    } l.length = n; if (n) this.free();
  }
  /** A body that moves by itself and has no record (the leaves of the garage door): index.js tells about it. It pushes what stands in its way. */
  strange(b) { if (this.on && !this.ways.has(b) && live(b) && b.isKinematic()) this.ways.set(b, { p: null, still: 0 }); }
  foreign(b, x, ahead) {
    if (!live(b)) { this.ways.delete(b); return; } const t = b.translation(), q = b.rotation(); if (!x.box) x.box = boxOfBody(b); if (!x.box) { this.ways.delete(b); return; } _q.set(q.x, q.y, q.z, q.w); if (x.p && x.p.distanceToSquared(t) < 1e-10 && Math.abs(x.q.dot(_q)) > 1 - 1e-10) { if (++x.still > 30) this.ways.delete(b); return; } x.still = 0;
    const e = _m.makeRotationFromQuaternion(_q).elements, h = x.box.h, o = 0.02 + (x.p ? x.p.distanceTo(t) * 2.5 : 0.02); (x.p ??= new THREE.Vector3()).copy(t); (x.q ??= new THREE.Quaternion()).copy(_q); _c.copy(x.box.c).applyQuaternion(_q).add(x.p);
    _h.set(Math.abs(e[0]) * h.x + Math.abs(e[4]) * h.y + Math.abs(e[8]) * h.z + o, Math.abs(e[1]) * h.x + Math.abs(e[5]) * h.y + Math.abs(e[9]) * h.z + o, Math.abs(e[2]) * h.x + Math.abs(e[6]) * h.y + Math.abs(e[10]) * h.z + o); this.found.length = 0; if (this.query(_c, _h).length) this.free();
  }

  // ---------------------------------------------------------------- in a drawer that moves (ride.js)
  /** It goes along: nobody finds it at its old place. */
  rides(r) { this.lift(r); const i = this.half.indexOf(r); if (i >= 0) this.half.splice(i, 1); }
  /** It lies in the drawer again, at r.p1, r.q1, and is as firm as before. */
  lands(r) { const b = r.body, raw = b.rawSet; raw.rbSetTranslation(b.handle, r.p1.x * 10, r.p1.y * 10, r.p1.z * 10, false); raw.rbSetRotation(b.handle, r.q1.x, r.q1.y, r.q1.z, r.q1.w, false); raw.rbSetEnabled(b.handle, true); r.dozes = false; this.phys.changes.n++; this.lift(r); this.lay(r); }      // * 10: the engine computes in decimetres (units.js)
  stats() { return { firm: this.count, waiting: this.dry.size, freed: this.freed, made: this.made }; }
}

/** The world box of a box in the frame p, q. */
function turned(x, p, q) { const e = _m.makeRotationFromQuaternion(q).elements, b = x.h; return { c: x.c.clone().applyQuaternion(q).add(p), h: new THREE.Vector3(Math.abs(e[0]) * b.x + Math.abs(e[4]) * b.y + Math.abs(e[8]) * b.z, Math.abs(e[1]) * b.x + Math.abs(e[5]) * b.y + Math.abs(e[9]) * b.z, Math.abs(e[2]) * b.x + Math.abs(e[6]) * b.y + Math.abs(e[10]) * b.z) }; }
/** Corners that hold a shape, in its own frame. Null: a shape nobody knows the size of. */
function corners(s) {
  const l = [], e = s.halfExtents, R = s.radius ?? 0, H = (s.halfHeight ?? 0) + R; if (e) for (let k = 0; k < 8; k++) l.push([k & 1 ? e.x : -e.x, k & 2 ? e.y : -e.y, k & 4 ? e.z : -e.z]); else if (R) for (let k = 0; k < 8; k++) l.push([k & 1 ? R : -R, k & 2 ? H : -H, k & 4 ? R : -R]); else if (s.vertices?.length) for (let k = 0; k < s.vertices.length; k += 3) l.push([s.vertices[k], s.vertices[k + 1], s.vertices[k + 2]]); else return null; return l;
}
const boxOver = (l, P, Q, lo, hi) => { const v = new THREE.Vector3(); for (const x of l) { v.set(...x).applyQuaternion(Q).add(P); lo.min(v); hi.max(v); } };
const middle = (lo, hi) => (hi.x < lo.x ? null : { c: lo.clone().add(hi).multiplyScalar(0.5), h: hi.clone().sub(lo).multiplyScalar(0.5) });
/** World box of one collider. */
function boxOf(c) { if (!c?.isValid()) return null; const l = corners(c.shape), lo = new THREE.Vector3(Infinity, Infinity, Infinity), hi = new THREE.Vector3(-Infinity, -Infinity, -Infinity), t = c.translation(), r = c.rotation(); if (!l) return null; boxOver(l, new THREE.Vector3(t.x, t.y, t.z), new THREE.Quaternion(r.x, r.y, r.z, r.w), lo, hi); return middle(lo, hi); }
/** Box round all shapes of a body, in its own frame. */
function boxOfBody(b) {
  const lo = new THREE.Vector3(Infinity, Infinity, Infinity), hi = new THREE.Vector3(-Infinity, -Infinity, -Infinity); for (let i = 0; i < b.numColliders(); i++) { const c = b.collider(i), t = c.translationWrtParent(), r = c.rotationWrtParent(); if (!t || !r) continue; const l = corners(c.shape); if (!l) return null; boxOver(l, new THREE.Vector3(t.x, t.y, t.z), new THREE.Quaternion(r.x, r.y, r.z, r.w), lo, hi); } return middle(lo, hi);
}
