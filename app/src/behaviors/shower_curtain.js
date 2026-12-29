// Shower curtain on a tension rod: {"behavior":"shower_curtain"} on the cloth, a slide joint whose origin is the leading edge on the rod. Value 0 = gathered at the wall,
// max = drawn along the whole tub. The cloth keeps its length: at every height it is a curve whose direction swings to and fro, twelve folds at the hooks run together into
// eight at the hem. Same formula as drape() in blender/assets/bath/shower_curtain.py; the points are found again from the UVs: U = place along the cloth (m),
// V = height above the hem (m), back side V - BACK, seams V - 2 BACK. The frosted liner (child with part "liner") leans in over the rim of the tub and follows, the hooks run along.
//   hs: stack (width when gathered), height, seed. Liner: height, seed.
const L = 1.80, N = 12, M = 8, BACK = 7.2, COLS = 14 * N, W_MAX = 2.10, MEAN = 11, FULL = 1.464;
const SWING = { k: 24, c: 2.8 }, FAST = 0.8;                        // the cloth as a pendulum, 1/s2 and 1/s; m/s when one click draws it
const { sin, cos, PI, min, max, abs, sqrt, hypot, exp } = Math, DS = L / COLS;
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), ease = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const q = new Float64Array(COLS + 1), Y = new Float64Array(COLS + 1), C = new Float64Array(COLS + 1), HOOK = new Float64Array(N);

/** One height h of the cloth between x = left and x = right, written to x, y, drop from index at. */
export function drape(h, H, left, right, sd, liner, x, y, drop, at = 0) {
  const b = 0.97 * ease((H - 0.10 - h) / (H * 0.70)), n = COLS + 1;
  for (let i = 0; i < n; i++) {
    const s = i / COLS, k = s * N, u = 2 * PI * s, fa = 2 * PI * k, fb = 2 * PI * (s * M + 0.26 * sin(u + sd) + 0.10 * sin(2.7 * u + 2 * sd) + 0.17 * sd) + 0.60 * (1 - h / H) * sin(0.7 * u + 1.3 * sd);
    const aa = (1 - b) * (1 + 0.07 * sin(0.9 * k + sd)), ab = b * (1 + 0.13 * sin(1.3 * u + 1.7 * sd + 1.1 * h) + 0.08 * sin(3.1 * u + sd)), re = aa * cos(fa) + ab * cos(fb), im = aa * sin(fa) + ab * sin(fb);
    q[i] = im * max(hypot(re, im), 0.06) ** -0.80 + 0.04 * b * sin(1.6 * u + 3 * sd);
  }
  let lo = 0, hi = W_MAX; const want = (right - left) / DS;
  for (let t = 0; t < 12; t++) { const w = (lo + hi) / 2; let e = (cos(w * q[0]) + cos(w * q[COLS])) / 2; for (let i = 1; i < COLS; i++) e += cos(w * q[i]); if (e > want) lo = w; else hi = w; }
  const w = (lo + hi) / 2; x[at] = Y[0] = 0; let c0 = cos(w * q[0]), s0 = sin(w * q[0]);
  for (let i = 1; i < n; i++) { const c = cos(w * q[i]), s = sin(w * q[i]); x[at + i] = x[at + i - 1] + (c + c0) * DS / 2; Y[i] = Y[i - 1] + (s + s0) * DS / 2; c0 = c; s0 = s; }
  const shift = right - x[at + COLS]; for (let i = 0; i < n; i++) x[at + i] += shift;                                                  // the outer edge stays at the wall
  C[0] = 0; for (let i = 1; i < n; i++) C[i] = C[i - 1] + (Y[i] + Y[i - 1]) / 2; for (let j = 0; j < N; j++) HOOK[j] = Y[7 + 14 * j];
  let top = -1e9; for (let i = 0; i < n; i++) { const a = max(i - MEAN, 0), e = min(i + MEAN, COLS); y[at + i] = Y[i] - 0.8 * (C[e] - C[a]) / (e - a); if (y[at + i] > top) top = y[at + i]; }
  let most = -1e9; for (let i = 0; i < n; i++) { const p = clamp(i / 14 - 0.5, 0, N - 1), j = min(p | 0, N - 2), hook = HOOK[j] + (HOOK[j + 1] - HOOK[j]) * (p - j), v = (1 - b) * (Y[i] - hook) + b * (y[at + i] - top); y[at + i] = v; if (v > most) most = v; }
  const over = max(0, most - 0.004), g = clamp((1 - (right - left) / L) * 2.2, 0.25, 1), f = clamp((h - H + 0.28) / 0.28, 0, 1) ** 2, sign = liner ? -1 : 1;
  for (let i = 0; i < n; i++) { const k = i / 14, u = 2 * PI * i / COLS; y[at + i] = sign * (y[at + i] - over); drop[at + i] = g * f * (0.0115 + 0.0030 * sin(1.9 * k + sd)) * (1 - cos(2 * PI * (k - 0.5))) / 2 + 0.0035 * b * sin(2.3 * u + 2.2 * sd); }
}
/** x of the leading and of the outer edge at height h, for a curtain that is width wide on the rod. */
export function edges(h, H, width, liner) {
  const f = 1 - h / H; if (!liner) return [-0.17 * min(width, 0.60) * ease(f * 1.15) * clamp((FULL - width) / 0.6, 0, 1), width];
  const c = clamp((width - 0.90) / 0.55, 0, 1); return [f * (0.150 * c - 0.140 * (1 - c)), width - 0.158 * f];
}
export const lean = (h, H, liner) => (liner ? 0.003 + 0.172 * max(0, 1 - h / H) ** 0.96 : 0);

export default {
  name: 'shower_curtain',
  setup(node, hs, sys) {
    this.sys = sys; this.stack = hs.stack ?? 0.46; this.H = hs.height ?? 1.87; this.seed = hs.seed ?? 0; this.joint = null; this.sheets = null; this.bad = false; this.swing = this.speed = this.vLast = 0; this.shown = -1; this.shownSwing = 0; this.quiet = 0; this.noise = null;
    this.rings = []; this.liner = null; for (const n of node.children) { const h = sys.hs(n); if (h.part === 'ring') this.rings.push([h.i ?? 0, n]); else if (h.part === 'liner') this.liner = { node: n, H: h.height ?? 1.68, seed: h.seed ?? this.seed }; } this.rings.sort((a, b) => a[0] - b[0]);
  },
  dispose() { this.noise?.stop?.(); this.noise = null; },

  /** Finds the rows and columns of every cloth again and gives it geometry of its own. */
  prepare() {
    const { sys, node } = this, list = []; let ring = null; node.traverse((n) => { if (!n.isMesh || n.name.startsWith('col_') || !n.geometry.attributes.uv) return; let p = n; while (p !== node && !(ring = sys.hs(p).part)) p = p.parent; if (p !== node && ring === 'ring') return; list.push([n, p !== node && ring === 'liner']); });
    this.sheets = [];
    for (const [mesh, liner] of list) {
      const g = mesh.geometry.clone(), T = g.attributes.uv, count = T.count, H = liner ? this.liner.H : this.H, rows = [], side = new Uint8Array(count), row = new Uint16Array(count), col = new Uint16Array(count); let ok = true;
      for (let i = 0; i < count; i++) {
        const u = T.getX(i) / DS, v = T.getY(i), s = v < -1.5 * BACK ? 2 : v < -0.5 * BACK ? 1 : 0, h = v + s * BACK; if (u < -0.4 || u > COLS + 0.4 || h < -0.01 || h > H + 0.01) { ok = false; break; }
        let r = rows.findIndex((x) => abs(x - h) < 2.5e-4); if (r < 0) { rows.push(h); r = rows.length - 1; } side[i] = s; row[i] = r; col[i] = Math.round(u);
      }
      if (!ok || rows.length < 2 || rows.length > 80) continue;
      const order = rows.map((h, i) => [h, i]).sort((a, b) => a[0] - b[0]), to = []; order.forEach(([, i], j) => { to[i] = j; }); for (let i = 0; i < count; i++) row[i] = to[row[i]];
      const { BufferAttribute, Vector3, Sphere } = sys.THREE, size = rows.length * (COLS + 1), pos = new Float32Array(count * 3), nrm = new Float32Array(count * 3); g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('normal', new BufferAttribute(nrm, 3));
      g.boundingSphere = new Sphere(new Vector3(FULL / 2, H / 2, 0), hypot(FULL / 2 + 0.2, H / 2, 0.35)); g.boundingBox = null; mesh.geometry = g; sys.world?.batches?.forget?.(mesh.hsRec ?? {});
      this.sheets.push({ g, liner, H, h: order.map((x) => x[0]), side, row, col, count, pos, nrm, x: new Float32Array(size), y: new Float32Array(size), z: new Float32Array(size), drop: new Float32Array(size) });
    }
    if (!this.sheets.length) this.bad = true;
  },

  update(dt) {
    if (!this.joint) { this.joint = this.sys.joints.of(this.node); if (!this.joint) return; } if (this.bad || !(dt > 0)) return; dt = min(dt, 0.05);
    const j = this.joint, v = -j.velocity; this.speed += (-SWING.k * this.swing - SWING.c * this.speed) * dt - clamp((v - this.vLast) * 0.36, -0.4, 0.4); this.swing = clamp(this.swing + this.speed * dt, -0.22, 0.22); this.vLast = v; if (abs(this.swing) < 4e-4 && abs(this.speed) < 2e-3) this.swing = this.speed = 0;
    if ((j.value !== this.shown || this.swing !== this.shownSwing) && (this.sheets || j.value !== j.min || this.swing)) this.lay(j.value); this.shown = j.value; this.sound(abs(v), dt);
  },
  sound(speed, dt) {
    if (speed > 0.03) { this.noise ??= this.sys.audio.loop('curtain_rings', { at: this.node, gain: 0 }); this.quiet = 0; if (this.noise) { this.noise.gain = min(0.7, speed * 0.9); this.noise.rate = 1.05 + min(speed, 1.5) * 0.3; } }
    else if (this.noise) { this.noise.gain = 0; if ((this.quiet += dt) > 0.4) { this.noise.stop?.(); this.noise = null; } }
  },

  /** Lays the cloth for a position of the slide. In here y of the asset is -z of the node, as glTF turns it. */
  lay(value) {
    if (!this.sheets) { this.prepare(); if (this.bad) return; } const width = this.stack + (value - this.joint.min), n = COLS + 1; this.shownSwing = this.swing;
    for (const s of this.sheets) {
      const { h, H, liner, x, y, z, drop, side, row, col, count, pos, nrm, g } = s, nr = h.length, seed = liner ? this.liner.seed : this.seed;
      for (let r = 0; r < nr; r++) { const [a, e] = edges(h[r], H, width, liner), f = clamp(1 - h[r] / H, 0, 1), lag = this.swing * f * f, l = lean(h[r], H, liner); drape(h[r], H, a, e, seed, liner, x, y, drop, r * n); for (let i = r * n; i < (r + 1) * n; i++) { x[i] += lag; z[i] = -(y[i] + l); } }
      for (let i = 0, o = 0; i < count; i++, o += 3) {
        const r = row[i], c = col[i], k = r * n + c, l = c > 0 ? k - 1 : k, e = c < COLS ? k + 1 : k, d = r > 0 ? k - n : k, u = r < nr - 1 ? k + n : k, ax = x[e] - x[l], ay = drop[l] - drop[e], az = z[e] - z[l], bx = x[u] - x[d], by = h[min(r + 1, nr - 1)] - drop[u] - h[max(r - 1, 0)] + drop[d], bz = z[u] - z[d];
        let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx; const m = (side[i] === 1 ? -1 : 1) / (sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= m; ny *= m; nz *= m;
        const t = liner ? 0 : side[i] === 2 ? 0.00185 : h[r] < 0.050 || h[r] > H - 0.0252 ? 0.0016 : 0.0006; pos[o] = x[k] + nx * t; pos[o + 1] = h[r] - drop[k] + ny * t; pos[o + 2] = z[k] + nz * t; nrm[o] = nx; nrm[o + 1] = ny; nrm[o + 2] = nz;
      }
      g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
    }
    const cloth = this.sheets.find((s) => !s.liner && s.h.length > 4); if (cloth) { const top = (cloth.h.length - 1) * n; for (const [i, node] of this.rings) node.position.x = cloth.x[top + 7 + 14 * i]; }
  },

  interact(kind, ev) {
    if (kind !== 'use' || !this.joint || ev.held) return false; const j = this.joint; if (abs(j.velocity) > 0.05) j.target(j.value); else j.target(j.open01 > 0.5 ? j.min : j.max, { speed: FAST }); return true;
  },
  prompt(ev) { const j = this.joint; return !j || ev?.held ? null : abs(j.velocity) > 0.05 ? 'Stop' : j.open01 > 0.5 ? 'Open shower curtain' : 'Close shower curtain'; },
};
