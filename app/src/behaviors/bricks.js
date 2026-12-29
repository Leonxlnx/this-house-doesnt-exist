// Things that a child built of bricks (blender/assets/kids/brickset.py: tower and dinosaur on a plate, the machine). {"behavior": ["use_target", "use_brick", "bricks"]}
// use_brick.js does the clicking together. Three things are added here:
// 1. what is already built comes apart brick by brick: every brick node (hs.part "brick") below the plate becomes a joined brick of use_brick.
// 2. a brick that is let go right above studs clicks on by itself, on every brick of the house (one listener for all).
// 3. a building that falls from a table loses bricks where it hits.
import * as THREE from 'three';
import { hsOf as builtHs } from '../physics/shapes.js';
import { brickOf } from './use_brick.js';
import { hsOf, isHeld, propOf, sound, UP, v3 } from './use_common.js';

const NEAR = 0.0055, ABOVE = 0.0090, BELOW = -0.0030;    // m: beside the place on the studs (a stud raster is 8 mm), height over it
const LEVEL = 0.94, SQUARE = Math.cos(0.42);             // cosines: tilt, and 24 degrees off the raster
const WAIT = 0.8;                                        // s after letting go in which it may click on
const CRASH = 2.3, MOST = 5;                             // m/s of a hit that breaks a brick off (a fall from 27 cm), bricks at most
const BEHAVIOR = ['use_target', 'use_brick', 'bricks'];
const _a = v3(), _b = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const isBrick = (r) => /^brick/.test(r?.hs?.name ?? '');
const using = (sys, node) => (sys.interact?.registry?.byNode?.get?.(node) ?? []).find((b) => b.behavior === 'use_brick') ?? null;

export default {
  name: 'bricks',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.ready = false; this.fresh = []; this.shock = null; this.off = []; this.age = 0;
    if (sys.events?.on) this.off.push(sys.events.on('drop', (e) => { if (!e?.thrown && this.first) this.dropped(e?.node); }));
  },
  /** One of all instances listens for all bricks. */
  get first() { return (this.sys.interact?.registry?.named?.('bricks') ?? [this])[0] === this; },

  // ---------------------------------------------------------------- what is built already
  wire() {
    const { node, sys } = this, kids = []; node.traverse((n) => { if (n !== node && !n.userData.joined && hsOf(sys, n).part === 'brick') kids.push(n); });
    kids.reverse(); for (let i = 0; i < kids.length; i++) {                                                                 // the top ones first: a brick is measured without those it carries
      if (kids[i].isMesh) kids[i] = this.wrap(kids[i]); const n = kids[i], b = brickOf(n); if (!b) continue; const h = hsOf(sys, n), mass = h.mass ?? 0.0003 * b.nx * b.nz, hs = { prop: true, mass, mat: 'plastic', collider: 'hull', name: 'brick', friction: 0.32, behavior: BEHAVIOR };
      const old = builtHs(n); if (Object.isExtensible(old)) { delete old.part; Object.assign(old, hs); } n.userData.hs = JSON.stringify(hs); n.userData.joined = mass;          // the physics keeps the data it read first
    }
    brickOf(node); const reg = sys.interact?.registry; if (reg?.add) for (const n of kids) if (n.userData.joined) for (const name of BEHAVIOR) if (!reg.byNode.get(n)?.some((b) => b.behavior === name)) reg.add(n, name, this.room ?? null);
  },
  /** A node that is a mesh itself gets a node around it, with everything it carried: use_brick looks at the children. */
  wrap(m) {
    const g = new THREE.Group(); g.name = m.name; g.userData = m.userData; g.position.copy(m.position); g.quaternion.copy(m.quaternion); g.scale.copy(m.scale); const up = m.parent; up.remove(m); up.add(g);
    for (const c of [...m.children]) g.add(c); m.position.set(0, 0, 0); m.quaternion.identity(); m.scale.set(1, 1, 1); m.userData = {}; m.updateMatrix(); g.add(m); g.updateMatrix(); g.updateMatrixWorld(true); return g;
  },

  // ---------------------------------------------------------------- let go over studs
  dropped(node) { const r = propOf(this.sys, node); if (r && isBrick(r) && using(this.sys, node)) this.fresh.push({ r, t: 0 }); },
  /** The place on the studs under a loose brick: true when it clicked on. */
  snap(r) {
    const { sys } = this, phys = sys.physics, node = r.node, b = brickOf(node); if (!b || r.held || !r.body?.isValid?.()) return true; node.updateWorldMatrix(true, false);
    if (_a.copy(b.up).applyQuaternion(r.q1).dot(UP) < LEVEL) return false; const foot = v3(0, 0, 0).applyMatrix4(b.frame).applyQuaternion(r.q1).add(r.p1);
    for (const o of phys.near(foot, { x: 0.004, y: 0.012, z: 0.004 })) {
      if (o === r || o.kind !== 'prop' || o.held || !isBrick(o)) continue; const use = using(sys, o.node); if (!use) continue; const ev = { held: node, point: foot.clone(), node: o.node }, below = use.part(ev), under = below && brickOf(below); if (!under) continue;
      below.updateWorldMatrix(true, false); _b.copy(under.up).transformDirection(below.matrixWorld); if (_b.y < LEVEL) continue; const M = use.seat(below, node, ev); if (!M) continue; const at = M.clone().premultiply(below.matrixWorld); at.decompose(_a, _q, v3());
      const want = v3(0, 0, 0).applyMatrix4(b.frame).applyMatrix4(at), high = foot.y - want.y, side = Math.hypot(foot.x - want.x, foot.z - want.z); if (high > ABOVE || high < BELOW || side > NEAR) continue;
      const turned = 2 * Math.acos(Math.min(1, Math.abs(_q.dot(_q2.copy(r.q1))))); if (Math.cos(turned) < SQUARE || !this.free(use, o.node, node, at)) continue; if (use.join(node, ev)) return true;
    }
    return false;
  },

  /** Is there room for a brick and what it carries at the pose `at`? */
  free(use, below, node, at) {
    const inv = below.matrixWorld.clone().invert(), all = (root) => { const l = []; const go = (n) => { n.updateWorldMatrix(false, false); if (brickOf(n)) l.push(n); for (const c of n.children) if (c.userData.joined) go(c); }; go(root); return l; }, back = node.matrixWorld.clone().invert(), E = 5e-4;
    const mine = all(below).map((n) => use.bounds(n, inv.clone().multiply(n.matrixWorld))), its = all(node).map((n) => use.bounds(n, inv.clone().multiply(at).multiply(back).multiply(n.matrixWorld)));
    return !its.some((a) => mine.some((b) => ['x', 'y', 'z'].every((k) => a.min[k] < b.max[k] - E && a.max[k] > b.min[k] + E)));
  },

  // ---------------------------------------------------------------- a fall
  hit(e) { if (e.speed > CRASH && !isHeld(this.sys, this.node) && (!this.shock || e.speed > this.shock.speed)) this.shock = { speed: e.speed, point: e.point.clone() }; },
  crash() {
    const { sys, node } = this, { speed, point } = this.shock; this.shock = null; const use = using(sys, node), rec = propOf(sys, node); if (!use || !rec || node.userData.joined) return; const n = Math.min(MOST, 1 + Math.floor((speed - CRASH) * 1.6)), v = rec.body.linvel(); let k = 0;
    for (; k < n; k++) {                                                                               // the loose end nearest to the hit
      let best = null, d = 1e9; node.traverse((c) => { if (c === node || !c.userData.joined || c.children.some((x) => x.userData.joined)) return; const x = c.getWorldPosition(_a).distanceTo(point); if (x < d) { d = x; best = c; } }); if (!best) break;
      // like split() of use_brick, but nobody gets it in the hand. Each one comes up 2.2 mm to clear the studs: the ones above it need that much room
      const m = best.userData.joined; best.userData.joined = 0; sys.scene.attach(best); use.shape(-m); best.position.y += (n - k) * 0.0026; best.updateMatrixWorld(true); const r = sys.physics.adopt(best); if (r?.body) { _a.subVectors(r.p1, point).normalize();
        const s = 0.25 * speed * (0.7 + 0.12 * k); r.body.setLinvel({ x: v.x * 0.3 + _a.x * s, y: Math.abs(_a.y) * s + 0.3, z: v.z * 0.3 + _a.z * s }, true); r.body.setAngvel({ x: 9 - 5 * k, y: 4 * k - 6, z: 7 - 3 * k }, true); }
    }
    if (k > 1) sound(sys, 'brick_off', point, 1.2, 0.85);
  },

  update() {
    if (this.ready || ++this.age < 2) return; this.ready = true; if (!this.node.userData.joined) this.wire();
  },
  fixed(h) {
    if (this.fresh.length) this.fresh = this.fresh.filter((f) => (f.t += h) < WAIT && !this.snap(f.r));
    if (this.shock) this.crash(); if (this.ready && this.watched !== (this.watched = propOf(this.sys, this.node))) { this.stop?.(); this.stop = this.watched ? this.sys.physics.contacts(this.node, (e) => this.hit(e)) : null; }
  },
  dispose() { this.stop?.(); this.stop = null; for (const f of this.off) f?.(); this.off = []; this.fresh = []; },
};
