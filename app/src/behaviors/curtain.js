// Linen drapes on a rod: {"behavior":"curtain"} on every panel, a slide joint whose origin is the leading edge. Value 0 = gathered at the side of
// the window, max = drawn to the middle. The cloth is computed again from the UVs with the same formula as blender/assets/living/curtain.py
// (pleat()): U = arc length from the leading edge, so the linen keeps its length while the pleats open and close. The outer edge and the rings
// at it stay where they are. The cloth lags behind the hand, swings out, and moves in the air of an open window.
//   hs: side (-1 left, 1 right), stack (width when gathered), pleats, arc (cloth per pleat), height, seed, tile (of the texture)
const REACH = 2.6;                           // metres from the rod to a window that blows into this curtain
const SWING = { k: 26, c: 2.6 };             // stiffness and damping of the cloth as a pendulum, 1/s2 and 1/s
const FAST = 0.9;                            // m/s when one click draws it
const { sin, cos, PI, min, max, abs, sqrt, exp } = Math;
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

/** Depth of a pleat whose cloth has the length `arc` while the pleats stand `pitch` apart (curtain.py: amplitude). */
function amplitude(pitch, arc) {
  let lo = 0, hi = arc;
  for (let n = 0; n < 18; n++) {
    const A = (lo + hi) / 2; let L = 0, px = 0, py = 0;
    for (let i = 1; i <= 32; i++) { const t = i / 32, x = pitch * (t - 0.06 * sin(4 * PI * t)), y = A * sin(2 * PI * t); L += Math.hypot(x - px, y - py); px = x; py = y; }
    if (L < arc) lo = A; else hi = A;
  }
  return lo;
}

export default {
  name: 'curtain',
  setup(node, hs, sys) {
    this.sys = sys; this.side = hs.side ?? 1; this.stack = hs.stack ?? 0.6; this.n = hs.pleats ?? 10; this.arc = hs.arc ?? 0.35; this.H = hs.height ?? 2.6; this.seed = hs.seed ?? 0; this.joint = null; this.cloth = null; this.bad = false;
    this.swing = this.speed = 0; this.vLast = 0; this.air = this.airGoal = 0; this.t = this.seed * 7; this.shown = -1; this.shownSwing = 0; this.open = new Map(); this.rings = []; this.noise = null; this.quiet = 0; this.stale = false; this.beat = ((this.seed * 0.37) % 1) / 15; this.at = new sys.THREE.Vector3(); this.p = new sys.THREE.Vector3();
    for (const n of node.children) { const h = sys.hs(n); if (h.part === 'ring') this.rings.push([h.i ?? 0, n]); }
    this.off = [sys.events.on('opening', (e) => {
      if (e.kind !== 'window' || !e.node?.getWorldPosition) return; node.getWorldPosition(this.at); e.node.getWorldPosition(this.p); this.p.y = this.at.y; if (this.p.distanceTo(this.at) > REACH) return;
      this.open.set(e.id, e.open01 ?? 0); this.airGoal = 0; for (const v of this.open.values()) this.airGoal = max(this.airGoal, v);
    })];
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.noise?.stop?.(); this.noise = null; },

  /** Sorts the vertices of the panel into a grid of columns (k, along the cloth) and rows (h, height). */
  prepare() {
    let mesh = null; this.node.traverse((n) => { if (!mesh && n.isMesh && n.geometry.attributes.uv && !n.name.startsWith('col_') && this.sys.hs(n).part !== 'ring' && n.geometry.attributes.position.count > 400) mesh = n; });
    if (!mesh) { this.bad = true; return; }
    const g = mesh.geometry.clone(), P = g.attributes.position, T = g.attributes.uv, count = P.count, rows = [], ks = [], find = (list, v, eps) => { for (let i = 0; i < list.length; i++) if (abs(list[i] - v) < eps) return i; list.push(v); return list.length - 1; };
    const col = new Uint16Array(count), row = new Uint16Array(count), back = new Uint8Array(count);
    for (let i = 0; i < count; i++) { col[i] = find(ks, T.getX(i) / this.arc, 0.004); row[i] = find(rows, P.getY(i), 0.0008); back[i] = abs(T.getY(i)) > 5 ? 1 : 0; }
    const order = (list) => { const o = list.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]), to = new Uint16Array(list.length); o.forEach(([, i], j) => { to[i] = j; }); return [Float32Array.from(o, (x) => x[0]), to]; };
    const [k, kTo] = order(ks), [h, hTo] = order(rows), nc = k.length, nr = h.length, cell = new Uint32Array(count); for (let i = 0; i < count; i++) cell[i] = hTo[row[i]] * nc + kTo[col[i]];
    const { BufferAttribute, Vector3, Sphere } = this.sys.THREE, pos = new Float32Array(count * 3), nrm = new Float32Array(count * 3); g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('normal', new BufferAttribute(nrm, 3));
    const full = this.stack + (this.joint.max - this.joint.min); g.boundingSphere = new Sphere(new Vector3(this.side * full / 2, this.H / 2, 0), Math.hypot(full / 2, this.H / 2, 0.35)); g.boundingBox = null;
    mesh.geometry = g; this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); this.cloth = { mesh, g, k, h, nc, nr, cell, back, x: new Float32Array(nc * nr), z: new Float32Array(nc * nr), lining: new Float32Array(nc * nr), pos, nrm, count }; this.rings.sort((a, b) => a[0] - b[0]);
  },

  update(dt) {
    if (!this.joint) { this.joint = this.sys.joints.of(this.node); if (!this.joint) return; }
    if (this.bad || !(dt > 0)) return; dt = min(dt, 0.05); const j = this.joint, v = j.velocity * -this.side;                   // metres per second to the right of somebody in front of it
    // the hem as a pendulum that hangs on the moving heading
    this.speed += (-SWING.k * this.swing - SWING.c * this.speed) * dt - clamp((v - this.vLast) * 0.42, -0.5, 0.5); this.swing = clamp(this.swing + this.speed * dt, -0.30, 0.30); this.vLast = v;
    this.air += (this.airGoal - this.air) * (1 - exp(-dt * 0.8)); if (this.air > 0.004) this.t += dt; else if (this.airGoal === 0) this.air = 0;
    const still = abs(this.swing) < 4e-4 && abs(this.speed) < 2e-3; if (still) { this.swing = 0; this.speed = 0; }
    // pulled or swinging: laid in every picture. Only the wind in it: 30 times a second near by, 15 from 5 m on, and only while it stands in the picture (five panels were 11 ms a picture, four of them out of sight)
    if (this.air > 0) this.stale = true; this.beat += dt;
    if (j.value !== this.shown || this.swing !== this.shownSwing || (this.stale && (!this.cloth || this.inView()))) { this.stale = false; this.beat = 0; if (this.cloth || (this.shown = j.value) !== j.min || this.air > 0 || this.swing) this.drape(j.value); }
    this.sound(abs(v), dt);
  },
  /** Is it time to lay the cloth again for the wind, and does anybody see it? (world/visibility.js) */
  inView() {
    const m = this.cloth.mesh, r = m.hsRec ?? this.node.hsRec, c = this.sys.camera?.position; if (r && r.batched !== true && r.culled === true) return false; if (!c || this.air === 0) return true;
    const e = m.matrixWorld.elements; return this.beat >= (Math.hypot(e[12] - c.x, e[13] - c.y, e[14] - c.z) < 5 ? 0.03 : 0.06);
  },
  sound(speed, dt) {
    if (speed > 0.03) { this.noise ??= this.sys.audio.loop('curtain_rings', { at: this.node, gain: 0 }); this.quiet = 0; if (this.noise) { this.noise.gain = min(0.6, speed * 0.7); this.noise.rate = 0.8 + min(speed, 1.5) * 0.3; } }
    else if (this.noise) { this.noise.gain = 0; if ((this.quiet += dt) > 0.4) { this.noise.stop?.(); this.noise = null; } }
  },

  /** Lays the cloth for a position of the slide. */
  drape(value) {
    if (!this.cloth) { this.prepare(); if (!this.cloth) return; }
    const { k, h, nc, nr, x, z: face, lining, cell, back, pos, nrm, count, g } = this.cloth, { n, seed, H, side, swing, air, t } = this; this.shown = value; this.shownSwing = swing;
    const width = this.stack + (value - this.joint.min), pitch = width / n, A = amplitude(pitch, this.arc);
    for (let r = 0, c = 0; r < nr; r++) {
      const hh = h[r], f = 1 - hh / H, free = f > 0 ? 1 - (1 - f) ** 2.5 : 0, a0 = A * (0.72 + 0.28 * clamp(f * 9, 0, 1)), lag = swing * free * free, gust = air * free * (0.10 + 0.05 * sin(t * 1.1 + hh * 0.7) + 0.03 * sin(t * 2.3 + seed));
      for (let i = 0; i < nc; i++, c++) {
        const q = k[i], kk = q + free * (0.24 * sin(q * 1.7 + seed + hh * 0.5) + 0.13 * sin(q * 2.9 + seed * 2.3 - hh * 0.8)) * clamp(min(q, n - q), 0, 1), th = 2 * PI * kk;
        const a = a0 * (1 + free * (0.30 * sin(q * 2.13 + seed * 1.9) + 0.18 * sin(q * 0.61 + hh * 0.8 + seed) - 0.14));
        x[c] = side * pitch * (kk - 0.06 * sin(2 * th)) + lag;
        face[c] = a * sin(th) + free * (0.014 + 0.012 * sin(q * 0.8 + hh * 2.1 + seed)) + gust * (1 + 0.5 * sin(q * 0.9 - t * 1.7 + hh * 1.2)) + air * free * 0.02 * sin(q * 2.2 + t * 3.1 - hh * 2);
        lining[c] = face[c] - clamp(min(q, n - q) * 2, 0, 1) * (0.012 + 0.65 * a * (1 + sin(th)));          // hangs behind the cloth in shallower folds: no sun through the flanks
      }
    }
    for (let i = 0, o = 0; i < count; i++, o += 3) {
      const c = cell[i], z = back[i] ? lining : face, ci = c % nc, l = ci > 0 ? c - 1 : c, r = ci < nc - 1 ? c + 1 : c, d = c >= nc ? c - nc : c, u = c < nc * (nr - 1) ? c + nc : c;
      const ax = x[r] - x[l], az = z[r] - z[l], bx = x[u] - x[d], by = h[(u / nc) | 0] - h[(d / nc) | 0], bz = z[u] - z[d], s = side * (back[i] ? -1 : 1);            // front side looks into the room
      let nx = -az * by, ny = az * bx - ax * bz, nz = ax * by; const len = s / (sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= len; ny *= len; nz *= len;
      const w = h[(c / nc) | 0] < 0.105 ? 0.0012 : 0.0005; pos[o] = x[c] + nx * w; pos[o + 1] = h[(c / nc) | 0]; pos[o + 2] = z[c] + nz * w; nrm[o] = nx; nrm[o + 1] = ny; nrm[o + 2] = nz;
    }
    g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; for (const [i, node] of this.rings) node.position.x = side * (i + 0.25) * pitch;
  },

  interact(kind, ev) {
    if (kind !== 'use' || !this.joint || ev.held) return false; const j = this.joint;
    if (abs(j.velocity) > 0.05) j.target(j.value); else j.target(j.open01 > 0.5 ? j.min : j.max, { speed: FAST });
    return true;
  },
  prompt(ev) { const j = this.joint; return !j || ev?.held ? null : abs(j.velocity) > 0.05 ? 'Stop' : j.open01 > 0.5 ? 'Open curtain' : 'Close curtain'; },
};
