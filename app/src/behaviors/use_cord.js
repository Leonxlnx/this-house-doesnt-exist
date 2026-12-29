// Extension cord (coil, heap, reel). {"behavior": "use_cord"}. In the hand: right button at an outlet plugs it in, then the cord pays out behind whoever carries it, up to its length; a click with a
// lamp on it (or with it on a lamp) plugs the lamp in, and the light works there. Right button once more pulls the plug, so does walking on when the cord is at its end.
import * as THREE from 'three';
import { adopt, alive, boxOf, isHeld, mesh, meshesOf, note, plain, propOf, release, sound, tapped, toNode, touch, v3 } from './use_common.js';
import { socketNear } from './use_socket.js';

const LONG = { cord: 7.6, reel: 15 }, N = 30, SIDES = 5, _a = v3(), _b = v3(), _n = v3(), _w = v3(), _s = v3(), _q = new THREE.Quaternion();
/** A cord between two points that lies on the floor: points with friction, drawn as one tube. */
export class Line {
  constructor(sys, a, b, length, r, material) { this.sys = sys; this.r = r; this.length = length; this.p = Array.from({ length: N }, (_, i) => a.clone().lerp(b, i / (N - 1))); this.o = this.p.map((x) => x.clone()); this.low = this.p.map((x) => this.floor(x)); this.k = 0; this.live = 1; const g = new THREE.BufferGeometry(), n = N * SIDES, ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); for (let i = 0; i < N - 1; i++) for (let j = 0; j < SIDES; j++) { const q = i * SIDES + j, w = i * SIDES + ((j + 1) % SIDES); ix.push(q, q + SIDES, w, w, q + SIDES, w + SIDES); } g.setIndex(ix); this.mesh = alive(mesh(g, material, null, 'cord')); this.head = mesh(new THREE.BoxGeometry(0.026, 0.021, 0.034), material, null, 'plug'); this.node = new THREE.Group(); this.node.name = 'use_cord_line'; this.node.add(this.mesh, this.head); sys.scene.add(this.node); adopt(sys, this.node); this.nx = v3(0, 0, 1); }
  floor(p) { const h = this.sys.physics.raycast(_a.copy(p).setY(p.y + 0.05), _b.set(0, -1, 0), 4, { filter: (r) => r.kind === 'static' || (r.kind === 'prop' && r.mass > 4 && !r.held) }); return h ? h.point.y : p.y - 0.3; }
  step(h, a, b, nb) {
    const { p, o, low, r } = this, last = N - 1, seg = this.length / last, g = -9.81 * h * h; let move = Math.max(p[0].distanceTo(a), p[last].distanceTo(b)); if (move > 1e-4) this.live = 1; if (this.live <= 0) return; this.nx.copy(nb); for (let i = 0; i < 2; i++) { this.k = (this.k + 1) % N; low[this.k] = this.floor(p[this.k]); }
    for (let i = 1; i < last; i++) { const x = p[i], y = o[i], k = x.y <= low[i] + r * 1.5 ? 0.78 : 0.99; _w.subVectors(x, y); y.copy(x); x.x += _w.x * k; x.y += _w.y * 0.99 + g; x.z += _w.z * k; }
    for (let it = 0; it < 10; it++) { p[0].copy(a); p[last].copy(b); p[last - 1].lerp(_w.copy(b).addScaledVector(nb, seg * 0.5), 0.5); for (let i = 0; i < last; i++) { _w.subVectors(p[i + 1], p[i]); const l = _w.length() || 1e-6; if (l <= seg) continue; const e = (l - seg) / l, wa = i ? 1 : 0, wb = i + 1 < last ? 1 : 0; if (wa + wb === 0) continue; p[i].addScaledVector(_w, (e * wa) / (wa + wb)); p[i + 1].addScaledVector(_w, (-e * wb) / (wa + wb)); } for (let i = 1; i < last; i++) if (p[i].y < low[i] + r) p[i].y = low[i] + r; }
    move = 0; for (let i = 1; i < last; i++) move = Math.max(move, p[i].distanceToSquared(o[i])); this.live = move < 4e-9 ? this.live - h * 2 : 1; this.dirty = true;
  }
  draw() {
    if (!this.dirty) return; this.dirty = false; const { p, r } = this, P = this.mesh.geometry.attributes.position, W = this.mesh.geometry.attributes.normal; _n.set(0.2, 0.9, 0.3); let k = 0; for (let i = 0; i < N; i++) { _w.subVectors(p[Math.min(i + 1, N - 1)], p[Math.max(i - 1, 0)]); if (_w.lengthSq() < 1e-12) _w.set(0, 0, 1); _w.normalize(); _n.addScaledVector(_w, -_n.dot(_w)); if (_n.lengthSq() < 1e-6) _n.set(_w.y, _w.z, _w.x).addScaledVector(_w, -(_w.y * _w.x + _w.z * _w.y + _w.x * _w.z)); _n.normalize(); _s.crossVectors(_w, _n); for (let j = 0; j < SIDES; j++, k++) { const t = (j / SIDES) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), x = _n.x * c + _s.x * s, y = _n.y * c + _s.y * s, z = _n.z * c + _s.z * s; W.setXYZ(k, x, y, z); P.setXYZ(k, p[i].x + x * r, p[i].y + y * r, p[i].z + z * r); } }
    P.needsUpdate = W.needsUpdate = true; this.mesh.geometry.computeBoundingSphere(); this.head.position.copy(p[N - 1]).addScaledVector(this.nx, 0.014); this.head.quaternion.setFromUnitVectors(_a.set(0, 0, 1), this.nx); touch(this.sys, this.node);
  }
  dispose() { release(this.sys, this.node); this.node.removeFromParent(); this.mesh.geometry.dispose(); this.head.geometry.dispose(); }
}
export default {
  name: 'use_cord',
  setup(node, hs, sys) { this.sys = sys; this.max = hs.length ?? (/reel/.test(hs.name ?? '') ? LONG.reel : LONG.cord); this.plug = null; this.source = null; this.line = null; this.spot = null; this.ends = null; this.power_ = false; },
  dispose() { this.line?.dispose(); this.line = null; },
  get powered() { return !!this.plug && (!this.source || (this.source !== this && this.source.powered)); },
  /** Two ends from the drawing: the socket is the part farthest out, the cord to the wall leaves on the other side. */
  learn() { if (this.ends) return this.ends; let far = null, d = 0; const b = boxOf(this.node), c = b.getCenter(v3()); for (const m of meshesOf(this.node)) { const M = toNode(this.node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i += 2) { _a.fromBufferAttribute(P, i).applyMatrix4(M); if (_a.y > b.min.y + 0.05) continue; const l = Math.hypot(_a.x - c.x, _a.z - c.z); if (l > d) { d = l; far = _a.clone(); } } } far ??= v3(0.15, 0.01, 0); const out = far.clone().sub(c).setY(0).normalize(); return (this.ends = { p: far, n: out, from: c.clone().addScaledVector(out, -d * 0.7).setY(b.min.y + 0.012) }); },
  female() { const e = this.learn(); this.node.updateWorldMatrix(true, false); return { p: e.p.clone().applyMatrix4(this.node.matrixWorld), n: e.n.clone().transformDirection(this.node.matrixWorld) }; },
  prompt(ev) { if (!ev?.held || ev.tool) return null; const b = this.lampOf(ev.held); return b ? 'Plug lamp in' : null; },
  lampOf(node) { return this.sys.interact?.registry?.byNode?.get(node)?.find((b) => b.behavior === 'use_socket') ?? null; },
  can(ev) { return !this.plug && ev.point && ev.distance < 1.8 && socketNear(this.sys, ev.point, 0.32, this.node) ? 'Plug in' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'use' && ev.held && !ev.tool) { const b = this.lampOf(ev.held); if (!b) return false; b.plugInto({ ...this.female(), cord: this }); return true; } if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'drag') return true;
    if (kind === 'press') { this.spot = this.plug ? null : ev.point && ev.distance < 1.8 ? socketNear(sys, ev.point, 0.32, node) : null; return !!this.spot || !!this.plug; }
    if (kind === 'release') { if (this.spot) this.connect(this.spot); else if (this.plug && tapped(ev)) this.pull(); this.spot = null; return true; } return false;
  },
  connect(s) {
    const { sys } = this; if (s.cord && (s.cord === this || s.cord.source === this)) return false; const from = this.learn().from.clone().applyMatrix4(this.node.matrixWorld); if (from.distanceTo(s.p) > this.max) { note(sys, 'It does not reach'); return false; } this.plug = { p: s.p.clone(), n: s.n.clone() }; this.source = s.cord ?? null; let m = null; for (const x of meshesOf(this.node)) if (/cord|rubber|orange|green/.test(x.material?.name ?? '')) m ??= x.material; this.line?.dispose(); this.line = new Line(sys, from, this.plug.p, Math.min(this.max, from.distanceTo(this.plug.p) * 1.06 + 0.3), 0.0042, m && !m.map ? m : plain('cord', /reel|coil/.test(this.node.name) ? '#d8651d' : '#c9611f', 0.55)); sound(sys, 'plug_in', s.p); sys.events?.emit?.('plug', { node: this.node, into: s.cord?.node ?? null }); return true;
  },
  pull(popped = false) { if (!this.plug) return; sound(this.sys, 'plug_out', this.plug.p); if (popped) note(this.sys, 'The plug came out of the wall'); this.plug = null; this.source = null; this.line?.dispose(); this.line = null; this.sys.events?.emit?.('plug', { node: this.node, into: null, out: true }); },
  fixed(h) {
    if (!this.plug || !this.line) return; const r = propOf(this.sys, this.node); if (!r?.body) { this.pull(); return; } if (this.source) { const o = this.source.female(); this.plug.p.copy(o.p); this.plug.n.copy(o.n); } _s.copy(this.learn().from).applyQuaternion(_q.copy(r.q1)).add(r.p1); const d = _s.distanceTo(this.plug.p); if (d > this.max) { this.pull(true); return; } this.line.length = Math.max(this.line.length, Math.min(this.max, d * 1.04 + 0.15)); this.line.step(h, _s.clone(), this.plug.p, this.plug.n);
  },
  update() { this.line?.draw(); },
};
