// Paper towel holder (blender/assets/kitchenware/paper_towel.py): {"behavior":"paper_towel"} on the stand, which is a loose thing itself.
// Parts: roll (endless rotary joint; r, core, h in metres on its hs), flap (the loose end as modelled), sheet (empty at the free edge).
// A pull on the paper (button held, mouse moved) pays it out and the roll turns; after one sheet it tears and lies in the hand. A click does the same by itself.
// The roll gets thinner. The torn sheet wipes like every paper (use_wipe: right button on a surface, soaks up until it is wet) and is crumpled in the air (use_paper), the same as a tissue.
import { THREE, hsOf, partsOf, play, smooth } from './kitchen_util.js';

const SHEET = 0.28, PAPER = 0.0003, FREE = 0.075, SEG = 14, KEEP = 10;               // metres of one sheet, thickness of a layer, loose end, cells of the strip, torn sheets that stay
const at = new THREE.Vector3();
const shown = (n) => { if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } };

/** Two-sided sheet of nx x ny cells; put(u, v, out) gives the points, uv in metres. */
function paper(nx, ny, w, h) {
  const n = (nx + 1) * (ny + 1), g = new THREE.BufferGeometry(), uv = new Float32Array(n * 4), idx = [];
  for (let s = 0; s < 2; s++) for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const k = (s * n + j * (nx + 1) + i) * 2; uv[k] = (i / nx) * w; uv[k + 1] = (j / ny) * h; }
  for (let s = 0; s < 2; s++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = s * n + j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; if (s) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c); }
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
  return { g, put(fn, gap = 0.0004) { const p = g.attributes.position; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { fn(i / nx, j / ny, at); const k = j * (nx + 1) + i; p.setXYZ(k, at.x, at.y, at.z); p.setXYZ(k + n, at.x, at.y, at.z); } p.needsUpdate = true; g.computeVertexNormals(); const q = g.attributes.normal; for (let k = 0; k < n; k++) p.setXYZ(k, p.getX(k) + q.getX(k) * gap, p.getY(k) + q.getY(k) * gap, p.getZ(k) + q.getZ(k) * gap); g.computeBoundingSphere(); g.computeBoundingBox(); return g; } };
}

export default {
  name: 'paper_towel',
  setup(node, hs, sys) {
    this.sys = sys; const p = (this.p = Object.fromEntries(partsOf(sys, node))), h = p.roll ? hsOf(sys, p.roll) : {}; this.r0 = this.r = h.r ?? 0.05; this.core = h.core ?? 0.021; this.h = h.h ?? 0.279; this.out = 0; this.pulling = false; this.auto = false; this.q = 0; this.torn = []; this.strip = null; this.pull = 0;
    this.paperMesh = null; p.flap?.traverse((n) => { if (!this.paperMesh && n.isMesh) this.paperMesh = n; }); this.body = null; p.roll?.children.forEach((n) => { if (n !== p.flap && !n.name.startsWith('col_') && (n.isMesh || n.children.length) && !this.body) this.body = n; });
    this.y0 = p.roll?.position.y ?? 0; if (p.flap) this.f0 = p.flap.quaternion.clone();
  },
  get empty() { return this.r < this.core + 0.0015; },
  get joint() { return (this.j ??= this.sys.joints?.of?.(this.p.roll) ?? null); },
  /** The loose end stays in front while the roll turns behind it. */
  face() { const j = this.joint, f = this.p.flap; if (!j || !f) return; f.quaternion.setFromAxisAngle(Y, -j.q).multiply(this.f0); shown(f); },
  /** The paper between the roll and the hand, s metres pulled out. */
  show(s) {
    const f = this.p.flap; if (s <= 0) { if (this.strip) this.strip.visible = false; if (f) f.visible = !this.empty; return; }
    if (!this.strip) { this.sheet = paper(SEG, 4, SHEET + FREE, this.h); this.strip = new THREE.Mesh(this.sheet.g, this.paperMesh?.material ?? new THREE.MeshStandardMaterial({ name: 'cookware_paper', color: 0xf4f2ea, roughness: 0.96 })); this.strip.name = 'paper_strip'; this.strip.castShadow = this.strip.receiveShadow = true; this.strip.frustumCulled = false; this.node.add(this.strip); try { this.sys.world?.adopt?.(this.strip); } catch { /* optional */ } }
    const L = FREE + s, r = this.r * 1.01 + 0.0006, k = smooth(0, 0.03, s); this.sheet.put((u, v, o) => { const d = u * L; o.set(-d, this.y0 + v * this.h - 0.010 * k * u * u, r + 0.10 * d + (0.35 * d * d) / (d + 0.2) + 0.0035 * Math.sin(u * 5 + v * 2.2) * u); }); this.strip.visible = true; if (f) f.visible = false;
  },
  advance(d) {
    if (this.empty) return; d = Math.min(d, SHEET - this.out); if (d <= 0) return; this.out += d; const j = this.joint; if (j) j.set(j.value - (d / this.r) * 57.2958); this.face(); this.show(this.out); this.pull += d; if (this.pull > 0.045) { this.pull = 0; play(this.sys, 'paper_rustle', this.p.roll, 0.18, 1.15); } if (this.out >= SHEET - 1e-4) this.tear();
  },
  tear() {
    const { sys } = this, s = this.out; this.out = 0; this.pulling = this.auto = false; this.show(0); if (s < 0.05) return; this.r = Math.sqrt(Math.max(this.core ** 2, this.r ** 2 - (s * PAPER) / Math.PI)); const k = this.r / this.r0;
    if (this.body) { this.body.scale.x = this.body.scale.z = k; shown(this.body); } if (this.p.flap) { this.p.flap.scale.set(k, 1, k); this.p.flap.visible = !this.empty; shown(this.p.flap); } play(sys, 'paper_tear', this.p.roll, 0.55, 1.1);
    const a = Math.random() * 6; const g = paper(12, 12, s, this.h).put((u, v, o) => o.set((u - 0.5) * s, 0.0011 + 0.0010 * Math.sin(u * 7 + a) * Math.sin(v * 5 + a), (v - 0.5) * this.h), 0.0003), m = new THREE.Mesh(g, this.paperMesh?.material ?? this.strip.material), o = new THREE.Object3D(); m.name = 'paper_towel_mesh'; m.castShadow = m.receiveShadow = true; o.name = 'paper_towel'; o.add(m);
    o.userData = { id: `paper_towel_${Date.now() % 1e6}_${this.torn.length}`, hs: { prop: true, mass: 0.004, mat: 'paper', collider: 'box', name: 'paper towel', behavior: ['use_wipe', 'use_paper'], uses: false, litres: 0.015, thin: true, air: 1.8, trash: 'trash', grip: { rot: [58, 0, 0], dist: 0.42 } } };
    (this.p.sheet ?? this.node).getWorldPosition(o.position); o.position.addScaledVector(this.away(), 0.10); sys.scene.add(o); o.updateMatrixWorld(true); const rec = sys.physics?.adopt?.(o); if (!rec) { o.removeFromParent(); return; } this.torn.push({ node: o }); if (!sys.grab?.held) sys.grab?.take?.(o);
    if (this.torn.length > KEEP) { const i = this.torn.findIndex((t) => t.node !== sys.grab?.held); if (i >= 0) { const [t] = this.torn.splice(i, 1); try { sys.physics.remove(t.node); } catch { t.node.removeFromParent(); } } }
  },
  /** Direction from the stand to the front, level. */
  away() { this.node.updateWorldMatrix(true, false); V.set(0, 0, 1).transformDirection(this.node.matrixWorld); V.y = 0; return V.lengthSq() > 1e-6 ? V.normalize() : V.set(0, 0, 1); },
  update(dt) {
    if (this.auto) this.advance(dt * 0.95); else if (!this.pulling && this.out > 0) { this.out = Math.max(0, this.out - dt * 0.25); this.show(this.out); }
    if (this.joint && this.joint.q !== this.q) { this.q = this.joint.q; this.face(); }
  },
  interact(kind, ev) {
    const on = ev.part === 'roll' || ev.part === 'flap' || ev.part === 'sheet'; if (kind === 'drag') { if (!this.pulling) return false; this.advance(Math.hypot(ev.dx ?? 0, ev.dy ?? 0)); return true; }
    if (kind === 'release') { if (!this.pulling) return false; this.pulling = false; if (ev.click && this.out < 0.03) this.auto = !this.empty; else if (this.out > SHEET * 0.55) this.tear(); return true; }
    if (!on || ev.tool || this.empty || this.sys.grab?.held === this.node) return false; if (kind === 'press') { if (ev.held) return false; this.pulling = true; this.auto = false; return true; } if (kind === 'use') { this.auto = true; return true; } return false;
  },
  prompt(ev) { return (ev.part === 'roll' || ev.part === 'flap') && !ev.held ? (this.empty ? 'The roll is empty' : 'Tear off a paper towel') : null; },
  dispose() { this.strip?.geometry.dispose(); this.strip?.removeFromParent(); this.strip = null; this.torn = []; },
};
const Y = new THREE.Vector3(0, 1, 0), V = new THREE.Vector3();
