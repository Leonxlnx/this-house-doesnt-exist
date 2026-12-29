// What was written, drawn, highlighted or rubbed out on a thing. The strokes are kept as numbers (metres on the face that was written on), so they survive
// crumpling, cutting and a change of rooms; in a browser they are drawn on a transparent copy of that face. Helper of the use_* behaviours, not a behaviour.
import * as THREE from 'three';
import { adopt, matName, meshesOf, release, toNode } from './use_common.js';

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _n = new THREE.Matrix3(), _box = new THREE.Box3();
const LIFT = 0.00015;                          // metres above the paper: enough at half a metre, invisible from the side
const DENSE = 4000, THIN = 1800, MANY = 14;    // pixels per metre; after 14 written faces new ones get the coarse grid
const MAXPX = 1024;
/** Which own axes run right and up on a face whose normal is axis a. */
const RIGHT = [2, 0, 0], ABOVE = [1, 2, 1];
const all = new WeakMap(); let faces = 0;

export class Ink {
  static of(sys, node, create = true) { let i = all.get(node); if (!i && create) all.set(node, (i = new Ink(sys, node))); return i ?? null; }
  constructor(sys, node) { this.sys = sys; this.node = node; this.faces = new Map(); this.hidden = false; }
  get empty() { for (const f of this.faces.values()) if (f.strokes.length) return false; return true; }
  /** The face with this world normal, or null when the thing is not flat there. */
  face(normal) {
    _a.copy(normal).applyMatrix3(_n.setFromMatrix4(this.node.matrixWorld).invert()).normalize(); const p = [_a.x, _a.y, _a.z], m = p.map(Math.abs), a = m[0] > m[1] && m[0] > m[2] ? 0 : m[1] > m[2] ? 1 : 2; if (m[a] < 0.7) return null; const s = p[a] < 0 ? -1 : 1, key = (s < 0 ? '-' : '+') + 'xyz'[a];
    let f = this.faces.get(key); if (!f) this.faces.set(key, (f = this.make(key, a, s))); return f;
  }
  make(key, a, s) { return { key, a, s, u: RIGHT[a], v: ABOVE[a], strokes: [], box: null, mesh: null, canvas: null, ctx: null, tex: null, dirty: false, drawn: null }; }
  /** World point on a face -> metres in its plane. */
  local(f, world, out = [0, 0]) { const p = this.node.worldToLocal(_b.copy(world)); out[0] = p.getComponent(f.u); out[1] = p.getComponent(f.v); return out; }
  /** o: {color, width, alpha, soft: can be rubbed out, kind} */
  begin(f, o) { const s = { color: '#1d2436', width: 0.0006, alpha: 1, soft: false, kind: 'pen', ...o, pts: [] }; f.strokes.push(s); if (f.strokes.length > 900) f.strokes.shift(); return s; }
  /** Adds a point when the pen moved far enough. Returns the length of the new piece. */
  add(f, s, u, v) { const p = s.pts, n = p.length; let d = 0; if (n) { d = Math.hypot(u - p[n - 2], v - p[n - 1]); if (d < Math.max(0.0002, s.width * 0.12)) return 0; } p.push(u, v); this.paint(f, s, n); return d; }
  /** Rubs out pencil within r metres. A faint trace stays. Returns the length that went, in metres. */
  erase(f, u, v, r) {
    let gone = 0; const out = []; for (const s of f.strokes) {
      if (!s.soft) { out.push(s); continue; } const p = s.pts; let run = null, last = null; const part = (inside) => { const q = { ...s, pts: [], soft: !inside, alpha: inside ? s.alpha * 0.07 : s.alpha }; out.push(q); return q; };
      let hit = false; for (let i = 0; i < p.length; i += 2) if (Math.hypot(p[i] - u, p[i + 1] - v) < r) { hit = true; break; } if (!hit) { out.push(s); continue; }
      for (let i = 0; i < p.length; i += 2) { const inside = Math.hypot(p[i] - u, p[i + 1] - v) < r; if (inside !== last) { const was = run; run = part(inside); if (was && was.pts.length) run.pts.push(was.pts.at(-2), was.pts.at(-1)); last = inside; } if (inside && i) gone += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); run.pts.push(p[i], p[i + 1]); }
    }
    if (gone > 0 || out.length !== f.strokes.length) { f.strokes = out.filter((s) => s.pts.length); f.dirty = true; } return gone;
  }
  /** Length of everything written on a face, metres; soft = only what can be rubbed out. */
  length(f, soft = null) { let l = 0; for (const s of f.strokes) { if (soft !== null && s.soft !== soft) continue; const p = s.pts; for (let i = 2; i < p.length; i += 2) l += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); } return l; }
  copyTo(other) { for (const [k, f] of this.faces) if (f.strokes.length) { const g = other.make(k, f.a, f.s); g.strokes = f.strokes.map((s) => ({ ...s, pts: s.pts.slice() })); g.dirty = true; other.faces.set(k, g); } other.flush(); }

  // ---------------------------------------------------------------- the picture
  /** A transparent copy of the triangles of this face. */
  surface(f) {
    if (f.mesh || this.hidden) return !!f.mesh; const list = meshesOf(this.node), p = [], n = []; _box.makeEmpty();
    for (const m of list) {
      const M = toNode(this.node, m), P = m.geometry.attributes.position, ix = m.geometry.index, count = ix ? ix.count : P.count, q = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], e = new THREE.Vector3(), g = new THREE.Vector3(); if (/glass/.test(matName(m))) continue;
      for (let t = 0; t + 2 < count; t += 3) { for (let k = 0; k < 3; k++) q[k].fromBufferAttribute(P, ix ? ix.getX(t + k) : t + k).applyMatrix4(M); e.subVectors(q[1], q[0]).cross(g.subVectors(q[2], q[0])); const l = e.length(); if (l < 1e-12 || (e.getComponent(f.a) * f.s) / l < 0.45) continue; e.divideScalar(l); for (const c of q) { _box.expandByPoint(c); p.push(c.x + e.x * LIFT, c.y + e.y * LIFT, c.z + e.z * LIFT); n.push(e.x, e.y, e.z); } }
    }
    if (!p.length) return false; f.box = [_box.min.getComponent(f.u), _box.min.getComponent(f.v), _box.max.getComponent(f.u), _box.max.getComponent(f.v)]; const [u0, v0, u1, v1] = f.box, w = Math.max(1e-3, u1 - u0), h = Math.max(1e-3, v1 - v0), t = []; for (let i = 0; i < p.length; i += 3) t.push((p[i + f.u] - u0) / w, (p[i + f.v] - v0) / h);
    const k = Math.min(faces++ < MANY ? DENSE : THIN, MAXPX / Math.max(w, h)); f.px = k; const c = document.createElement('canvas'); c.width = Math.max(8, Math.round(w * k)); c.height = Math.max(8, Math.round(h * k)); f.canvas = c; f.ctx = c.getContext('2d'); f.tex = new THREE.CanvasTexture(c); f.tex.colorSpace = THREE.SRGBColorSpace; f.tex.anisotropy = 4;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(t, 2));
    const mat = new THREE.MeshStandardMaterial({ map: f.tex, transparent: true, depthWrite: false, roughness: 0.55, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }); mat.name = 'use_ink'; f.mesh = new THREE.Mesh(g, mat); f.mesh.name = 'ink'; f.mesh.userData.overlay = true; f.mesh.userData.castShadow = false; f.mesh.castShadow = false; f.mesh.renderOrder = 2; f.mesh.raycast = () => {}; this.node.add(f.mesh); adopt(this.sys, f.mesh); return true;
  }
  /** Draws the new end of a stroke. Transparent ones are drawn as one path later, so that they do not get darker where two pieces meet. */
  paint(f, s, from) { if (typeof document === 'undefined') return; if (s.alpha < 0.95 || !f.ctx) { f.dirty = true; return; } this.line(f, s, Math.max(0, from - 2)); f.tex.needsUpdate = true; }
  line(f, s, from = 0) {
    const c = f.ctx, p = s.pts, [u0, , , v1] = f.box, k = f.px, x = (i) => (p[i] - u0) * k, y = (i) => (v1 - p[i + 1]) * k; if (!p.length) return; c.globalAlpha = s.alpha; c.strokeStyle = c.fillStyle = s.color; c.lineWidth = Math.max(1, s.width * k); c.lineCap = s.kind === 'highlighter' ? 'butt' : 'round'; c.lineJoin = 'round';
    if (p.length - from <= 2) { c.beginPath(); c.arc(x(from), y(from), Math.max(0.6, (s.width * k) / 2), 0, 7); c.fill(); return; } c.beginPath(); c.moveTo(x(from), y(from)); for (let i = from + 2; i < p.length; i += 2) c.lineTo(x(i), y(i)); c.stroke();
    // wax and graphite do not cover the hollows of the paper
    if (s.kind === 'crayon' || s.kind === 'pencil') { c.globalCompositeOperation = 'destination-out'; const g = s.kind === 'crayon' ? 0.30 : 0.16; for (let i = from; i < p.length; i += 2) for (let n = 0; n < 5; n++) { const q = Math.sin((i + 1) * 12.99 + n * 78.23) * 43758.5, r = q - Math.floor(q), z = (q * 7.7) % 1; c.globalAlpha = g; c.beginPath(); c.arc(x(i) + (r - 0.5) * s.width * k, y(i) + z * s.width * k * 0.5, Math.max(0.4, s.width * k * 0.12), 0, 7); c.fill(); } c.globalCompositeOperation = 'source-over'; } c.globalAlpha = 1;
  }
  /** Once per picture: faces whose strokes changed in a way that needs a fresh drawing. */
  flush() { if (typeof document === 'undefined' || this.hidden) return; for (const f of this.faces.values()) if (f.dirty && this.surface(f)) { f.dirty = false; f.ctx.clearRect(0, 0, f.canvas.width, f.canvas.height); for (const s of f.strokes) this.line(f, s); f.tex.needsUpdate = true; } }
  /** The paper is crumpled: the flat copy goes, the strokes stay. show() draws them again on the new surface. */
  hide() { this.hidden = true; for (const f of this.faces.values()) this.drop(f); }
  show() { this.hidden = false; for (const f of this.faces.values()) f.dirty = f.strokes.length > 0; this.flush(); }
  drop(f) { if (!f.mesh) return; release(this.sys, f.mesh); f.mesh.removeFromParent(); f.mesh.geometry.dispose(); f.tex.dispose(); f.mesh = f.canvas = f.ctx = f.tex = null; faces--; }
  dispose() { for (const f of this.faces.values()) this.drop(f); all.delete(this.node); }
}
