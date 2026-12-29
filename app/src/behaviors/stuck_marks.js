// What sticks to a pane or a wall goes with it. Nose prints, tape, pencil marks and stickers of a room are one mesh per material (dtr_*, blender/assets/small/traces.py)
// a third of a millimetre in front of glass or paint. When that pane breaks, or a hole opens in that piece of wall, their triangles there are taken out of the mesh.
// Of a double pane often only the sheet that was hit breaks: then only what sticks on that one goes, the prints on the other side stay on glass that still stands.
// Repairing brings them back. Works on the events 'pane' and 'damage', needs nothing in the assets.
import * as THREE from 'three';
import { geometryOf, soupOf } from './damage_shape.js';

const MARK = /^dtr_/, OFF = 0.03, RIM = 0.004;               // metres from the middle of the glass (a double pane is 2 cm thick), and over its edge: what sticks half on the frame stays
/** Metres around the point of a hit in a wall: [any part of a mark, its middle]. A hole is 6 to 13 cm wide, a crater 2 to 5. */
const HOLE = { 'wall hole': [0.028, 0.05], 'wall crater': [0.008, 0.014] };
const _t = new THREE.Triangle(), _c = new THREE.Vector3(), _p = new THREE.Vector3();

export default {
  name: 'stuck_marks', house: true, still: true,
  setup(node, hs, sys) {
    this.sys = sys; this.worn = new Map(); this.n = 0;       // mesh -> {geometry as it was built, cuts: Map(key -> test)}
    this.off = [sys.events.on('pane', (e) => this.pane(e)), sys.events.on('damage', (e) => { if (HOLE[e.what] && e.point) this.hole(e.point, HOLE[e.what]); }), sys.events.on('room:unload', (room) => this.forget(room))];
  },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; for (const m of [...this.worn.keys()]) { this.worn.get(m).cuts.clear(); this.dress(m); } },

  pane({ id, state }) {
    if (state === 'repaired') { this.mend(id); return; } if (state !== 'broken') return;
    const P = this.sys.panes; let u = null; for (const x of P?.units ?? []) if (x.id === id) { u = x; break; } if (!u?.outline?.length) return;
    u.mesh.updateWorldMatrix(true, false); const back = new THREE.Matrix4().multiplyMatrices(u.mesh.matrixWorld, u.toMesh).invert(), b = new THREE.Box2(); for (const p of u.outline) b.expandByPoint(p); b.expandByScalar(RIM);
    const sheets = u.sheets.map((s) => [s.z, s.state === 2]), gone = (z) => { let d = 1e9, g = true; for (const [at, out] of sheets) if (Math.abs(z - at) < d) { d = Math.abs(z - at); g = out; } return g; };          // as it is now: when the other sheet follows there is a second event
    this.cut(id, () => { _t.getMidpoint(_c).applyMatrix4(back); return Math.abs(_c.z) < OFF && _c.x > b.min.x && _c.x < b.max.x && _c.y > b.min.y && _c.y < b.max.y && gone(_c.z); });
  },
  hole(at, [near, mid]) {
    const p = at.clone(), key = `hole ${this.n++}`, n = this.cut(key, () => _t.getMidpoint(_c).distanceTo(p) < mid || _t.closestPointToPoint(p, _p).distanceTo(p) < near);
    if (n) this.sys.damage?.undo?.(() => this.mend(key));
  },

  /** test() is asked for every triangle, which lies in _t in world space. Returns how many go. */
  cut(key, test) {
    const list = []; this.sys.scene.traverse((m) => { if (m.isMesh && !m.isBatchedMesh && !m.isInstancedMesh && MARK.test(m.material?.name ?? '')) list.push(m); }); let all = 0;
    for (const m of list) {
      const w = this.worn.get(m) ?? { geometry: m.geometry, cuts: new Map() }; m.updateWorldMatrix(true, false); const n = this.count(w.geometry, m.matrixWorld, test); if (!n) continue;
      w.cuts.set(key, test); this.worn.set(m, w); this.dress(m); all += n;
    }
    return all;
  },
  count(g, M, test) { const A = g.attributes.position, ix = g.index, n = ix ? ix.count : A.count; let hit = 0; for (let i = 0; i + 2 < n; i += 3) { [_t.a, _t.b, _t.c].forEach((v, k) => v.fromBufferAttribute(A, ix ? ix.getX(i + k) : i + k).applyMatrix4(M)); if (test()) hit++; } return hit; },
  mend(key) { for (const [m, w] of [...this.worn]) if (w.cuts.delete(key)) this.dress(m); },
  /** The mesh without what the cuts take. Nothing cut any more: the geometry it was built with. */
  dress(m) {
    const w = this.worn.get(m), old = m.geometry; if (!w.cuts.size) { m.geometry = w.geometry; this.worn.delete(m); }
    else {
      const M = m.matrixWorld.clone(), s = soupOf(w.geometry, M), W = 3 * s.w, d = s.d; let to = 0;
      for (let i = 0; i < d.length; i += W) { _t.a.fromArray(d, i); _t.b.fromArray(d, i + s.w); _t.c.fromArray(d, i + 2 * s.w); let gone = false; for (const test of w.cuts.values()) if (test()) { gone = true; break; } if (!gone) { if (to !== i) d.copyWithin(to, i, i + W); to += W; } }
      if (!to) { for (let k = 1; k < 3; k++) d.copyWithin(k * s.w, 0, s.w); to = W; }                       // nothing left: one triangle without a size, a mesh without corners is trouble everywhere
      m.geometry = geometryOf({ keys: s.keys, w: s.w, d: d.slice(0, to) }, M.invert());
    }
    if (old !== w.geometry) old.dispose(); this.sys.world?.touch?.(m);
  },
  forget(room) { for (const [m, w] of [...this.worn]) for (let o = m; o; o = o.parent) if (o === room?.group) { w.cuts.clear(); this.dress(m); break; } },
};
