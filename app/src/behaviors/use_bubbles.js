// Bubble wrap. {"behavior": "use_bubbles"}. A click pops the bubble one points at, the right button with the wrap in the hand pops one after the other. What is flat stays flat.
// In the asset every bubble is a small cap of its own (10 mm), so the one that was hit is really pressed down.
import * as THREE from 'three';
import { adopt, alive, islands, isHeld, sound, touch, v3 } from './use_common.js';

const NEAR = 0.022, _a = v3(), _b = v3(), _c = v3(), _n = v3();
export default {
  name: 'use_bubbles',
  setup(node, hs, sys) { this.sys = sys; this.list = null; this.popped = 0; this.busy = 0; this.next = 0; },
  /** Caps that still stand: base, direction and height are read from their corners. */
  learn() {
    if (this.list) return; const { sys, node } = this, all = islands(node).filter((e) => { const s = e.box.getSize(_a); return e.tris.length <= 90 && Math.max(s.x, s.y, s.z) < 0.014; }), own = new Map(); this.list = [];
    for (const e of all) { let m = own.get(e.mesh); if (!m) { m = alive(new THREE.Mesh(e.mesh.geometry.clone(), e.mesh.material)); m.name = 'bubbles'; m.position.copy(e.mesh.position); m.quaternion.copy(e.mesh.quaternion); m.scale.copy(e.mesh.scale); m.castShadow = e.mesh.castShadow; m.receiveShadow = true; e.mesh.parent.add(m); own.set(e.mesh, m); }
      const P = m.geometry.attributes.position, ids = [...new Set(e.tris)]; _n.set(0, 0, 0); for (let i = 0; i < e.tris.length; i += 3) { _a.fromBufferAttribute(P, e.tris[i]); _b.fromBufferAttribute(P, e.tris[i + 1]).sub(_a); _c.fromBufferAttribute(P, e.tris[i + 2]).sub(_a); _n.add(_b.cross(_c)); } if (_n.lengthSq() < 1e-14) continue; const n = _n.clone().normalize(); let lo = 9, hi = -9; for (const i of ids) { const d = _a.fromBufferAttribute(P, i).dot(n); lo = Math.min(lo, d); hi = Math.max(hi, d); } this.list.push({ m, ids, n, lo, high: hi - lo, at: e.box.getCenter(v3()), flat: hi - lo < 0.0018 }); }
    for (const [old] of own) { old.visible = false; touch(sys, old); } for (const m of own.values()) adopt(sys, m); this.left = this.list.filter((q) => !q.flat).length;
  },
  pop(q) { if (!q || q.flat) return false; q.flat = true; const P = q.m.geometry.attributes.position; for (const i of q.ids) { _a.fromBufferAttribute(P, i); const d = _a.dot(q.n) - q.lo; _a.addScaledVector(q.n, -d * (0.86 + 0.1 * Math.random())); P.setXYZ(i, _a.x, _a.y, _a.z); } P.needsUpdate = true; q.m.geometry.computeVertexNormals(); touch(this.sys, q.m); this.left--; this.popped++; sound(this.sys, 'pop', this.node.localToWorld(q.at.clone()), 0.7 + 0.6 * Math.random(), 0.85 + 0.4 * Math.random()); return true; },
  near(point) { const p = this.node.worldToLocal(point.clone()); let best = null, d = NEAR; for (const q of this.list) if (!q.flat) { const l = q.at.distanceTo(p); if (l < d) { d = l; best = q; } } return best; },
  prompt(ev) { return ev?.held || this.left === 0 ? null : 'Pop a bubble'; },
  interact(kind, ev) {
    if (kind === 'drag') return true; if (kind === 'use' && !ev.tool && !ev.held && ev.point) { this.learn(); return this.pop(this.near(ev.point)); } if (kind === 'release') { this.busy = 0; return true; } if (!ev.tool || !isHeld(this.sys, this.node)) return false;
    if (kind === 'press') { this.learn(); if (!this.left) return false; this.busy = 1; this.next = 0; const l = this.list.filter((q) => !q.flat); this.from = l[Math.floor(Math.random() * l.length)].at.clone(); return true; } return kind === 'use' && !this.sys.input?.down?.('Mouse2') ? (this.learn(), this.pop(this.list.find((q) => !q.flat))) : false;
  },
  /** Two thumbs: from one bubble to its neighbours, not quite in time. */
  update(dt) { if (!this.busy) return; if (!isHeld(this.sys, this.node)) { this.busy = 0; return; } if ((this.next -= dt) > 0) return; this.next = 0.09 + 0.16 * Math.random(); let best = null, d = 9; for (const q of this.list) if (!q.flat) { const l = q.at.distanceTo(this.from) + 0.006 * Math.random(); if (l < d) { d = l; best = q; } } if (!best) { this.busy = 0; return; } this.from.copy(best.at); this.pop(best); },
};
