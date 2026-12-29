// Market umbrella over the patio table. Its crank (part "crank", rotary) lifts the runner: struts push the ribs out, the cloth gets tight. E opens or closes it, the wheel turns the crank by hand.
//   {"behavior": "patio_umbrella"} on the root; the part "top" carries the measures {n, rib, r0, on, strut, open, closed_deg, open_deg, valance, na, nr} of blender/assets/outside/yard_umbrella.py.
// The picture was built at top.open. The first turn of the crank looks up which rib and which point of the cloth every vertex belongs to, from then on the vertices follow the same formulas as in Python.
import * as THREE from 'three';
import { clamp, hsOf, lerp, partsOf, play } from './kitchen_util.js';

const RAD = Math.PI / 180, TAU = Math.PI * 2, STEP = 0.0008;      // share of the way that is worth a new picture
const SPEED = 820;                                                // degrees per second of the crank when E turns it: three and a half seconds from shut to open
const LOST = 0.03;                                                // a vertex further than this from every point of the formula stays where it is
const _m = new THREE.Matrix4(), _i = new THREE.Matrix4(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _r = [0, 0];

/** The umbrella in numbers. Frame: x out along rib 0, y across, z up along the pole, origin at the hub (Blender axes of "top"). */
export class Shape {
  constructor(h) { this.n = h.n ?? 8; this.rib = h.rib ?? 1.34; this.r0 = h.r0 ?? 0.03; this.on = h.on ?? 0.38; this.strut = h.strut ?? 0.52; this.a0 = (h.closed_deg ?? 3.2) * RAD; this.a1 = (h.open_deg ?? 75) * RAD; this.valance = h.valance ?? 0.105; this.na = h.na ?? 6; this.nr = h.nr ?? 9; }
  /** Angle between the pole and the line from the hub to the point t of a rib. */
  angle(t, o) { return lerp(this.a0, this.a1, o) - 0.11 * o * t; }
  ribAt(t, o, out) { const b = this.angle(t, o); out[0] = this.r0 + this.rib * t * Math.sin(b); out[1] = -this.rib * t * Math.cos(b); return out; }
  runner(o) { const p = this.ribAt(this.on, o, _r); return p[1] - Math.sqrt(Math.max(this.strut ** 2 - (p[0] - 0.034) ** 2, 0)); }
  cloth(p, i, j, o, out) {
    const { n, na, nr } = this, u = i / na, a = ((p + u) / n) * TAU, tight = Math.cos(Math.PI / n) / Math.cos(((u - 0.5) * TAU) / n), belly = Math.sin(Math.PI * u), t = Math.min(j, nr) / nr, b = this.angle(t, o), r = this.r0 + this.rib * t * Math.sin(b), hang = (1 - o) * belly * t;
    let q = r * (tight * o + 1 - o) * (1 - 0.018 * belly * t * o) + 0.105 * hang * (0.6 + 0.4 * Math.sin(p * 2.4 + 0.7)) + 0.012, z = -this.rib * t * Math.cos(b) + 0.014 + 0.012 * belly * t * o * (1 - t); const c = a + 0.55 * hang * Math.sin(p * 1.7 + 0.3);
    if (j > nr) { q += 0.012 * o + 0.004 * Math.sin(p * 3 + u * 7); z -= this.valance * (1 - 0.1 * belly); }
    return out.set(q * Math.cos(c), q * Math.sin(c), z);
  }
}
const toBlender = (v) => v.set(v.x, -v.z, v.y), toThree = (v) => v.set(v.x, v.z, -v.y);

export default {
  name: 'patio_umbrella',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.top = this.parts.get('top') ?? null; const h = this.top ? hsOf(sys, this.top) : {}; this.shape = new Shape(h); this.built = h.open ?? 1; this.o = this.shown = this.built; this.joint = null; this.skins = null; this.way = 0; this.rest = 0; this.t = Math.random() * 9; this.blow = 0; this.look = 0; this.goal = 0; this.beat = 0; this.pause = 1 / 30;
    const r = this.parts.get('runner'); this.runner = r ?? null; this.runner0 = r ? r.position.y : 0;
  },
  dispose() { for (const s of this.skins ?? []) { s.mesh.geometry = s.old; s.geometry.dispose(); } this.skins = null; },
  get isOpen() { return this.o > 0.5; },

  // ---------------------------------------------------------------- which vertex is what
  /** Own copy of a mesh, positions and normals in the frame of the top (Blender axes). */
  own(mesh, kind) {
    const old = mesh.geometry, g = old.clone(), P = old.attributes.position, N = old.attributes.normal, n = P.count, p = new Float32Array(3 * n), m = new Float32Array(3 * n), { THREE: T } = this.sys, A = (T ?? THREE).BufferAttribute;
    mesh.updateWorldMatrix(true, false); _m.copy(this.top.matrixWorld).invert().multiply(mesh.matrixWorld); const back = _m.clone().invert(), nm = new THREE.Matrix3().setFromMatrix4(_m);
    for (let i = 0; i < n; i++) { toBlender(_v.fromBufferAttribute(P, i).applyMatrix4(_m)).toArray(p, 3 * i); if (N) toBlender(_v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize()).toArray(m, 3 * i); }
    g.setAttribute('position', new A(new Float32Array(3 * n), 3)); g.setAttribute('normal', new A(new Float32Array(3 * n), 3)); g.boundingSphere = new THREE.Sphere(_v.set(0, -0.62, 0).applyMatrix4(back).clone(), 1.62 * back.getMaxScaleOnAxis()); g.boundingBox = null; g.morphAttributes = {};
    return { mesh, old, geometry: g, kind, n, p, m, back, turn: new THREE.Matrix3().setFromMatrix4(back), a: new Float32Array(n), b: new Float32Array(n), c: new Float32Array(n), d: new Float32Array(n) };
  },
  meshes(name) { const out = [], n = this.parts.get(name); n?.traverse((m) => { if (m.isMesh && !m.isInstancedMesh && !m.name.startsWith('col_') && m.geometry?.attributes?.position) out.push(m); }); return out; },
  learn() {
    if (this.skins || !this.top) return !!this.skins; const S = this.shape, o = this.built, H = S.nr + 2, W = S.na + 1; this.top.updateWorldMatrix(true, false); this.skins = [];
    const grid = new Float32Array(S.n * W * H * 3); for (let p = 0; p < S.n; p++) for (let i = 0; i < W; i++) for (let j = 0; j < H; j++) S.cloth(p, i, j, o, _v).toArray(grid, 3 * ((p * W + i) * H + j));
    for (const mesh of this.meshes('canopy')) {
      const s = this.own(mesh, 'canopy'), { p } = s; for (let k = 0; k < s.n; k++) { let best = -1, d0 = LOST * LOST; for (let q = 0; q < grid.length; q += 3) { const d = (grid[q] - p[3 * k]) ** 2 + (grid[q + 1] - p[3 * k + 1]) ** 2 + (grid[q + 2] - p[3 * k + 2]) ** 2; if (d < d0) { d0 = d; best = q / 3; } } s.a[k] = best; }
      this.skins.push(s);
    }
    const y0 = S.runner(o), e = S.ribAt(S.on, o, [0, 0]);
    for (const kind of ['ribs', 'struts']) for (const mesh of this.meshes(kind)) {
      const s = this.own(mesh, kind), { p, m } = s; for (let k = 0; k < s.n; k++) {
        const x = p[3 * k], y = p[3 * k + 1], z = p[3 * k + 2], a = Math.round(Math.atan2(y, x) / (TAU / S.n)) * (TAU / S.n), c = Math.cos(a), q = Math.sin(a), r = x * c + y * q; s.a[k] = a; s.b[k] = -x * q + y * c;
        if (kind === 'ribs') { s.c[k] = Math.hypot(r - S.r0, z); s.d[k] = Math.atan2(r - S.r0, -z) - S.angle(clamp(s.c[k] / S.rib), o); }
        else { const dx = e[0] - 0.034, dz = e[1] - 0.006 - y0, l = Math.hypot(dx, dz); s.c[k] = ((r - 0.034) * dx + (z - y0) * dz) / (l * l); s.d[k] = (-(r - 0.034) * dz + (z - y0) * dx) / l; }
        const nx = m[3 * k], ny = m[3 * k + 1]; m[3 * k] = nx * c + ny * q; m[3 * k + 1] = -nx * q + ny * c;                   // normals along and across their own rib
      }
      this.skins.push(s);
    }
    for (const s of this.skins) { this.sys.world?.batches?.forget?.(s.mesh.hsRec ?? {}); s.mesh.geometry = s.geometry; }
    return true;
  },
  /** Which vertices belong to the skirt, where they hang now and how far each swings: x, y, z of the way for one unit of wind. Made again when the crank has moved. */
  skirt(s, o) {
    const S = this.shape, H = S.nr + 2, W = S.na + 1; if (!s.flap) { const l = []; for (let k = 0; k < s.n; k++) if (s.a[k] >= 0 && s.a[k] % H >= S.nr) l.push(k); s.flap = { ids: Uint32Array.from(l), at: new Float32Array(3 * l.length), way: new Float32Array(3 * l.length), beat: new Uint16Array(l.length), o: NaN }; }
    const f = s.flap; if (f.o === o) return f; f.o = o; for (let n = 0; n < f.ids.length; n++) {
      const id = s.a[f.ids[n]], j = id % H, i = ((id - j) / H) % W, q = Math.floor(id / H / W), w = 0.030 * (j > S.nr ? 1 : 0.25); S.cloth(q, i, j, o, _v); const l = Math.hypot(_v.x, _v.y) || 1; toThree(_w.set((_v.x / l) * w, (_v.y / l) * w, 0)).applyMatrix3(s.turn);
      toThree(_v).applyMatrix4(s.back).toArray(f.at, 3 * n); f.beat[n] = q * W + i; _w.toArray(f.way, 3 * n);
    } return f;
  },
  /** One beat of the wind in the skirt of the open umbrella. Only those vertices move, the iron and the rest of the cloth stay. */
  flap(o, blow) {
    if (!this.skins || Math.abs(this.shown - o) > STEP) this.draw(o); if (!this.skins) return; const S = this.shape, W = S.na + 1, B = (this.beats ??= new Float32Array(S.n * W)); for (let q = 0; q < S.n; q++) { const g = blow * (0.6 + 0.4 * Math.sin(this.t * 2.9 + q)); for (let i = 0; i < W; i++) B[q * W + i] = g * Math.sin(this.t * 7.3 + q * 1.9 + i * 0.9); }
    for (const s of this.skins) { if (s.kind !== 'canopy') continue; const { ids, at, way, beat } = this.skirt(s, this.shown), A = s.geometry.attributes.position, P = A.array; for (let n = 0; n < ids.length; n++) { const k = 3 * ids[n], m = 3 * n, f = B[beat[n]]; P[k] = at[m] + way[m] * f; P[k + 1] = at[m + 1] + way[m + 1] * f; P[k + 2] = at[m + 2] + way[m + 2] * f; } A.needsUpdate = true; }
  },
  /** Does any part of the cloth stand in the picture? (world/visibility.js) */
  get inView() { if (!this.skins) { let any = false, seen = false; this.top.traverse((n) => { if (n.hsRec) { any = true; if (n.hsRec.culled !== true) seen = true; } }); return seen || !any; } for (const s of this.skins) if (s.kind === 'canopy' && s.mesh.hsRec?.culled !== true) return true; return false; },

  // ---------------------------------------------------------------- pictures
  draw(o, blow = 0) {
    if (!this.learn()) return; const S = this.shape, H = S.nr + 2, W = S.na + 1, y0 = S.runner(o), e = S.ribAt(S.on, o, _r), ex = e[0], ez = e[1], was = S.ribAt(S.on, this.built, [0, 0]), turn = Math.atan2(ex - 0.034, -(ez - 0.006 - y0)) - Math.atan2(was[0] - 0.034, -(was[1] - 0.006 - S.runner(this.built)));
    for (const s of this.skins) {
      const { p, m } = s, A = s.geometry.attributes.position, B = s.geometry.attributes.normal, P = A.array, N = B.array;
      if (s.kind === 'canopy') {
        for (let k = 0; k < s.n; k++) {
          const id = s.a[k]; if (id < 0) _v.fromArray(p, 3 * k); else { const j = id % H, i = ((id - j) / H) % W, q = Math.floor(id / H / W); S.cloth(q, i, j, o, _v); if (blow > 0 && j >= S.nr) { const f = blow * (j > S.nr ? 1 : 0.25) * Math.sin(this.t * 7.3 + q * 1.9 + i * 0.9) * (0.6 + 0.4 * Math.sin(this.t * 2.9 + q)); const l = Math.hypot(_v.x, _v.y) || 1; _v.x *= 1 + (0.030 * f) / l; _v.y *= 1 + (0.030 * f) / l; } }
          toThree(_v).applyMatrix4(s.back).toArray(P, 3 * k);
        }
        A.needsUpdate = true; s.geometry.computeVertexNormals(); B.needsUpdate = true; continue;
      }
      if (blow > 0) continue;                                       // iron does not flutter
      for (let k = 0; k < s.n; k++) {
        const c = Math.cos(s.a[k]), q = Math.sin(s.a[k]), side = s.b[k]; let r, z, f;
        if (s.kind === 'ribs') { const t = clamp(s.c[k] / S.rib), b = S.angle(t, o) + s.d[k]; r = S.r0 + s.c[k] * Math.sin(b); z = -s.c[k] * Math.cos(b); f = S.angle(t, o) - S.angle(t, this.built); }
        else { const dx = ex - 0.034, dz = ez - 0.006 - y0, l = Math.hypot(dx, dz), u = s.c[k], w = s.d[k] / l; r = 0.034 + dx * u - dz * w; z = y0 + dz * u + dx * w; f = turn; }
        toThree(_v.set(r * c - side * q, r * q + side * c, z)).applyMatrix4(s.back).toArray(P, 3 * k);
        const nr = m[3 * k], ns = m[3 * k + 1], nz = m[3 * k + 2], cf = Math.cos(f), sf = Math.sin(f), n1 = nr * cf - nz * sf, n2 = nr * sf + nz * cf; toThree(_v.set(n1 * c - ns * q, n1 * q + ns * c, n2)).applyMatrix3(s.turn).normalize().toArray(N, 3 * k);
      }
      A.needsUpdate = true; B.needsUpdate = true;
    }
    if (this.runner) { this.runner.position.y = this.runner0 + S.runner(o) - S.runner(this.built); this.runner.updateMatrixWorld(true); }
    this.shown = o;
  },

  update(dt) {
    const j = (this.joint ??= this.sys.joints?.of?.(this.parts.get('crank')) ?? null); if (!j || !this.top) return; const o = clamp(j.open01), d = o - this.o; this.o = o;
    if (Math.abs(o - this.shown) > STEP || (this.rest > 0 && o !== this.shown)) {
      if (d > 0 && this.shown < 0.86 && o >= 0.86) play(this.sys, 'umbrella_open', this.top, 0.55, 0.8); if (d < 0 && this.shown > 0.80 && o <= 0.80) play(this.sys, 'umbrella_close', this.top, 0.5, 0.8); if ((this.shown < 0.4) !== (o < 0.4)) play(this.sys, 'cloth', this.top, 0.5, 0.7);
      this.draw(o); this.rest = 0.3; return;
    }
    if (this.rest > 0 && (this.rest -= dt) <= 0) this.sys.world?.touch?.(this.top);
    this.flutter(dt, o);
  },
  /** In a wind the skirt of the open umbrella flaps, only while somebody is near enough to see it. */
  flutter(dt, o) {
    if ((this.look -= dt) <= 0) { this.look = 0.4; this.top.getWorldPosition(_v); const far = this.sys.camera ? _v.distanceTo(this.sys.camera.position) : 99, near = o > 0.9 && far < 11, w = near && this.sys.fx?.windAt ? this.sys.fx.windAt(_v, _w) : null; this.goal = w?.isVector3 ? clamp((w.length() - 0.7) / 3) : 0; this.pause = far < 5 ? 1 / 30 : 1 / 15; }
    const was = this.blow; this.blow += (this.goal - this.blow) * (1 - Math.exp(-dt * 1.5)); if (this.blow < 0.02) { if (was >= 0.02) this.draw(o); this.blow = Math.min(this.blow, 0.0199); return; }
    this.t += dt; if ((this.beat += dt) < this.pause || !this.inView) return; this.beat = 0; this.flap(o, this.blow);
  },

  interact(kind) { if (kind !== 'use' || !this.joint) return false; const j = this.joint, goal = j.motor ? j.motor.to / (j.unit || 1) : j.value; j.target(goal > (j.min + j.max) / 2 ? j.min : j.max, { speed: SPEED }); return true; },
  prompt(ev) { return !this.joint || ev?.held ? null : this.isOpen ? 'Close umbrella' : 'Open umbrella'; },
};
