// What the hand would take: a ray through the middle of the picture plus a narrow cone of rays around it, so that small parts
// (a knob on a panel, a key on a hook, a switch) are easy to hit. Every ray is a real ray: a thing behind a door is never found.
import * as THREE from 'three';
import { partOfHeld } from './hand.js';
import { GROUPS } from '../physics/groups.js';

/** How far a person reaches from the eye, metres (leaning and a small step included). */
const REACH = 2.4, REACH_SMALL = 2.1;
/** Rings of the cone: [angle in degrees, rays, how much a thing found there loses]. */
const RINGS = [[0.6, 5, 0.35], [1.35, 7, 0.85], [2.2, 9, 1.55]];
/** How much a kind of thing wants the hand. Small controls win against the panel they sit on. */
const WEIGHT = { press: 3, toggle: 3, knob: 3, lever: 3, turn: 2.8, pull: 1.5, prop: 2.2, shard: 1.2, thing: 1, seat: 0.9, surface: 0 };
/** A direct hit on something at least this wanted needs no cone. */
const SURE = 2.5;
const STICKY = 0.25;
/** A remote control or a calculator is nothing but keys: from further away than this (m) the hand takes the whole thing, only close by it finds one key. */
const KEYS_NEAR = 0.75;

const OFFSETS = RINGS.flatMap(([deg, n, loss], k) => Array.from({ length: n }, (_, i) => {
  const a = ((i + k * 0.5) / n) * Math.PI * 2, t = Math.tan(THREE.MathUtils.degToRad(deg)); return { x: Math.cos(a) * t, y: Math.sin(a) * t, loss };
}));
const _d = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3();

/**
 * target: { kind, rec, node, joint, lever, point, normal, distance, chain, part, seat }
 *   kind     press | toggle | knob (turned between two fingers) | lever (springs back) | turn (a long handle: faucet, wheel) |
 *            pull (door, drawer, lid) | prop | shard | seat | thing (only a behaviour) | surface
 *   joint    the joint the hand moves: the door for its handle
 *   chain    behaviour instances that may answer, nearest first
 *   seat     node of a seat when the person can sit down here
 */
export class Aim {
  constructor(sys, registry) {
    this.sys = sys; this.registry = registry; this.info = new WeakMap(); this.roots = new WeakMap();
    this.target = null;                                      // what would be used, or null
    this.surface = { rec: null, point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: Infinity };   // what the middle ray hits
    this.exclude = null; this.ray = null; this.recHit = null; this.tHit = 0;
    this.was = new Float64Array(9); this.wasFor = null; this.answer = undefined; this.kept = 0; this.count = -1; this.version = -1;      // the last question, see same()
    this.accept = (c) => { const r = this.phys.recs.get(c.handle); return !!r && r !== this.exclude && r.kind !== 'player' && !(r.joint && this.exclude && partOfHeld(r, this.exclude)); };
  }
  get phys() { return this.sys.physics; }

  /**
   * The camera stands still, the hand holds what it held and nothing in the house moved or was changed: then the answer is still the same, and up to 23 rays
   * need not be cast. Asked again after 20 pictures all the same, for what moves without the physics.
   */
  same(eye, dir, up, exclude) {
    const w = this.was, p = this.phys, c = p.changes?.n; const calm = p.calm === true, still = this.answer !== undefined && this.answer === this.target && this.wasFor === exclude && (calm ? this.count === c : this.target?.rec?.awake !== true) && this.version === this.registry.version && ++this.kept < (calm ? 20 : 5) && !this.sys.input?.pressed?.('Mouse0') && !this.sys.input?.pressed?.('KeyE') &&
      w[0] === eye.x && w[1] === eye.y && w[2] === eye.z && w[3] === dir.x && w[4] === dir.y && w[5] === dir.z && w[6] === up.x && w[7] === up.y && w[8] === up.z; if (still) return true;
    w[0] = eye.x; w[1] = eye.y; w[2] = eye.z; w[3] = dir.x; w[4] = dir.y; w[5] = dir.z; w[6] = up.x; w[7] = up.y; w[8] = up.z; this.wasFor = exclude; this.count = c; this.version = this.registry.version; this.kept = 0; return false;
  }

  /** Nearest thing on a ray, sensors of touchable parts included. Result in recHit and tHit. normal: gets the normal there. */
  cast(o, d, max, normal = null) {
    const R = this.sys.RAPIER, w = this.phys.world; this.ray ??= new R.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -1 });
    const r = this.ray; r.origin.x = o.x; r.origin.y = o.y; r.origin.z = o.z; r.dir.x = d.x; r.dir.y = d.y; r.dir.z = d.z;
    const h = normal ? w.castRayAndGetNormal(r, max, true, undefined, GROUPS.ask, undefined, undefined, this.accept) : w.castRay(r, max, true, undefined, GROUPS.ask, undefined, undefined, this.accept);
    if (normal && h?.normal) normal.set(h.normal.x, h.normal.y, h.normal.z);
    this.recHit = h ? this.phys.recs.get(h.collider.handle) ?? null : null; this.tHit = h ? h.timeOfImpact : max; return !!h;
  }

  /** Looks along dir from the eye. right, up: axes of the picture. exclude: record of the thing in the hand. */
  find(eye, dir, right, up, exclude = null) {
    if (!this.phys?.world || !this.phys.recs) return (this.target = null); if (this.same(eye, dir, up, exclude)) return this.target;
    this.exclude = exclude; const was = this.target?.key; let best = null, bestScore = 0, bestT = 0;
    const s = this.surface, hit = this.cast(eye, dir, 12, s.normal); s.rec = hit ? this.recHit : null; s.distance = hit ? this.tHit : Infinity; s.point.copy(eye).addScaledVector(dir, s.distance === Infinity ? 12 : s.distance);
    if (hit) { const sc = this.score(this.recHit, this.tHit, 0, was, s.point); if (sc > 0) { best = this.recHit; bestScore = sc; bestT = this.tHit; } }
    _d.copy(dir);
    if (bestScore < SURE) for (const o of OFFSETS) {
      _v.copy(dir).addScaledVector(right, o.x).addScaledVector(up, o.y).normalize(); if (!this.cast(eye, _v, REACH)) continue;
      const sc = this.score(this.recHit, this.tHit, o.loss, was, null); if (sc > bestScore) { best = this.recHit; bestScore = sc; bestT = this.tHit; _d.copy(_v); }
    }
    if (best && bestT > KEYS_NEAR && !exclude) best = this.little(best) ?? best;
    return (this.answer = this.target = best ? this.describe(best, _w.copy(eye).addScaledVector(_d, bestT), bestT, _d) : null);
  }

  score(rec, t, loss, was, point) {
    const i = this.about(rec), small = i.weight >= 2.4; if (t > (small ? REACH_SMALL : REACH)) return 0;
    let w = i.weight; if (!w && point && this.seatAt(rec, point)) w = WEIGHT.seat;
    return w ? w - loss + (i.key === was ? STICKY : 0) : 0;
  }

  /** The small loose thing whose key this is, or null. */
  little(rec) { if (rec.joint?.kind !== 'press') return null; const p = this.phys, n = p.movingAncestor(rec.node), r = n && p.byNode.get(n); return r?.kind === 'prop' && r.mass < 0.4 && r.radius < 0.16 ? r : null; }

  /** What a record is, without the place where it was hit. */
  about(rec) {
    let i = this.info.get(rec); if (i && i.version === this.registry.version) return i;
    i = { kind: 'surface', weight: 0, joint: null, lever: null, key: rec, version: this.registry.version };
    const j = rec.kind === 'joint' ? rec.joint : null;
    if (j && !j.hs.driven) {
      const parent = j.feel.name === 'lever_handle' && j.parentJoint ? j.parentJoint : null;
      if (parent) { i.kind = 'pull'; i.joint = parent; i.lever = j; i.weight = 2.6; i.key = parent; }
      else {
        i.joint = j; i.key = j;
        i.kind = j.kind === 'press' || j.kind === 'toggle' ? j.kind : j.kind !== 'rotary' ? 'pull' : j.feel.spring ? 'lever' : j.arm > 0.05 && !j.detents ? 'turn' : 'knob';
        i.weight = WEIGHT[i.kind]; if (i.kind === 'pull' && j.bh && (Math.max(j.bh.x, j.bh.y, j.bh.z) < 0.09 || (j.kind === 'slide' && j.hs.spring))) i.weight = 2.4;     // the lever of a toaster is small, what it carries inside the slots is not
      }
    } else if (rec.kind === 'prop' || rec.kind === 'shard') { i.kind = rec.kind; i.weight = rec.kind === 'prop' && rec.radius > 0.28 ? 1.6 : WEIGHT[rec.kind]; }
    else if (this.registry.chain(rec.node).some((b) => b.interact)) { i.kind = 'thing'; i.weight = rec.kind === 'pick' ? 2 : WEIGHT.thing; i.key = this.registry.chain(rec.node)[0]; }
    this.info.set(rec, i); return i;
  }

  describe(rec, point, distance, dir) {
    const i = this.about(rec); let t = this.target;
    if (!t || t.key !== i.key || t.rec !== rec) {
      const node = rec.node; t = { key: i.key, rec, node, kind: i.kind, joint: i.joint, lever: i.lever, chain: this.registry.chain(node), part: this.registry.hs(node).part ?? null, seat: null, since: this.sys.time, point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0 };
    }
    t.point.copy(point); t.distance = distance; if (this.surface.rec === rec) t.normal.copy(this.surface.normal); else t.normal.copy(dir).negate();
    t.seat = this.seatAt(rec, point); if (t.kind === 'surface' && t.seat) t.kind = 'seat';
    return t;
  }

  /** The seat somebody means who points at this place of a chair or sofa. */
  seatAt(rec, point) {
    const seats = this.phys.seats; if (!seats?.length || !rec.node || (rec.kind !== 'static' && rec.kind !== 'prop' && rec.kind !== 'pick')) return null;
    const root = this.rootOf(rec.node); let best = null, d = 0.95;
    for (const s of seats) { if (this.rootOf(s.node) !== root) continue; s.node.getWorldPosition(_v); const h = Math.hypot(_v.x - point.x, _v.z - point.z) + Math.max(0, Math.abs(point.y - _v.y) - 0.5) * 0.5; if (h < d) { d = h; best = s.node; } }
    return best && best !== this.sys.player?.seated ? best : null;
  }
  /** The asset instance a node belongs to. */
  rootOf(node) { let r = this.roots.get(node); if (r) return r; r = node; for (let n = node; n && !n.isScene; n = n.parent) if (n.userData?.asset || n.userData?.id) { r = n; if (n.userData.asset) break; } this.roots.set(node, r); return r; }

  /** A target for a known node, for calls from code (__house.use, tests). */
  of(node, point = null, normal = null) {
    let rec = this.phys.recOf?.(node) ?? null;
    if (!rec) { let found = null; node.traverse((n) => { found ??= this.phys.byNode?.get(n) ?? null; }); rec = found && !this.registry.chain(node).length ? found : null; }
    const p = point ?? node.getWorldPosition(new THREE.Vector3()), chain = this.registry.chain(node);
    if (!rec) { const seat = this.phys.seats?.find((s) => this.rootOf(s.node) === this.rootOf(node))?.node ?? null; return { key: node, rec: null, node, kind: seat && !chain.length ? 'seat' : 'thing', joint: null, lever: null, chain, part: this.registry.hs(node).part ?? null, seat, point: p, normal: normal ?? new THREE.Vector3(0, 1, 0), distance: 1 }; }
    const i = this.about(rec); return { key: i.key, rec, node: rec.node, kind: i.kind, joint: i.joint, lever: i.lever, chain: chain.length ? chain : this.registry.chain(rec.node), part: this.registry.hs(node).part ?? null, seat: rec.kind === 'prop' ? this.seatAt(rec, p) : null, point: p, normal: normal ?? new THREE.Vector3(0, 1, 0), distance: 1 };
  }
}
