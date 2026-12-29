// Soft things that show the weight on them: mattress with duvet, bean bag, armchair, trampoline mat.
//   {"behavior":"seat","soft":"bed"} on the mesh object that gives (or above it: then every mesh under it). A desk chair may carry it too, its castors are done by the physics.
// The person's body (physics/player.js) says where it stands, sits or lies and how deep: event `dent` {node, point, depth, shape: 'feet' | 'seat' | 'lie', dir}. The colliders stay as
// they are, only the picture gives. Every dent is a soft hollow that follows at once and fills up again slowly (foam) or quickly (springs); a trampoline mat becomes a cone.
const KIND = {                        // rise: per second, how fast the hollow fills up; soft: share of the depth that shows; wide: metres, factor on the size of the hollow
  bed: { rise: 3.2, show: 0.9, wide: 1.15 }, sofa: { rise: 2.0, show: 0.8, wide: 1 }, chair: { rise: 2.2, show: 0.7, wide: 0.9 }, pillow: { rise: 1.3, show: 1, wide: 0.9 },
  beanbag: { rise: 0.35, show: 0.9, wide: 1.5 }, trampoline: { rise: 400, show: 1, wide: 1 },
};
/** Half sizes of a hollow, along the body and across, metres. */
const SHAPE = { feet: [0.15, 0.17], seat: [0.20, 0.23], lie: [0.62, 0.22] };
const PRESS = 26, MOST = 4, STEP = 0.0006, FAR = 2.6;             // per second going down; hollows at once; metres of change worth a new picture; how many half sizes a hollow reaches

export default {
  name: 'seat',
  setup(node, hs, sys) {
    let soft = typeof hs.soft === 'string' ? hs.soft : null; for (let n = node.parent; n && !soft && !n.userData?.room; n = n.parent) { const h = sys.hs(n); if (typeof h.soft === 'string') soft = h.soft; }
    this.sys = sys; this.kind = soft; this.look = KIND[soft] ?? KIND.sofa; this.skins = null; this.busy = false; this.root = rootOf(node);
    this.hollows = Array.from({ length: MOST }, () => ({ x: 0, y: 0, z: 0, a: 0.2, b: 0.2, cos: 1, sin: 0, goal: 0, now: 0, shown: 0, live: false, parts: [] })); this.off = soft ? [sys.events.on('dent', (e) => this.feel(e))] : [];
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; for (const s of this.skins ?? []) { s.mesh.geometry = s.old; s.geometry.dispose(); } this.skins = null; },

  /** Somebody stands, sits or lies on something, or has left it (depth 0). */
  feel(e) {
    const L = this.hollows; if (!e.depth || !e.node || rootOf(e.node) !== this.root) { for (const h of L) h.goal = 0; this.busy ||= L.some((h) => h.live); return; }
    const [a, b] = SHAPE[e.shape] ?? SHAPE.feet, p = e.point; let h = null, free = null; for (const x of L) { if (x.live && Math.hypot(x.x - p.x, x.z - p.z) < 0.08 && x.a === a * this.look.wide) h = x; if (!x.live) free ??= x; else x.goal = 0; }
    if (!h && this.kind === 'trampoline') { h = L[0]; free = h; }                                      // one mat, one hollow: it moves with the feet
    if (!h || (h === free && this.kind === 'trampoline')) { h = free ?? L.reduce((m, x) => (x.now < m.now ? x : m)); if (h.live && this.kind !== 'trampoline') this.wipe(h); const l = Math.hypot(e.dir?.x ?? 0, e.dir?.z ?? 1) || 1; h.x = p.x; h.y = p.y; h.z = p.z; h.a = a * this.look.wide; h.b = b * this.look.wide; h.sin = (e.dir?.x ?? 0) / l; h.cos = (e.dir?.z ?? 1) / l; if (!h.live) h.now = h.shown = 0; if (!this.reach(h)) return; h.live = true; }
    h.goal = e.depth * this.look.show; this.busy = true;
  },
  update(dt) {
    if (!this.busy) return; let change = 0, busy = false; for (const h of this.hollows) { if (!h.live) continue; h.now += (h.goal - h.now) * (1 - Math.exp(-dt * (h.goal > h.now && this.kind !== 'trampoline' ? PRESS : this.look.rise))); if (Math.abs(h.goal - h.now) < STEP) h.now = h.goal; change = Math.max(change, Math.abs(h.now - h.shown)); if (h.now !== h.goal) busy = true; }
    if (change > STEP || !busy) this.draw(); this.busy = busy;
  },

  // ================================================================ the meshes
  /** Own copies of the covers, made when somebody touches them for the first time. */
  prepare() {
    const { BufferAttribute } = this.sys.THREE; this.skins = []; this.node.traverse((mesh) => {
      if (!mesh.isMesh || mesh.isInstancedMesh || mesh.name.startsWith('col_') || !mesh.geometry?.attributes?.position) return; const old = mesh.geometry, geometry = old.clone(), P = geometry.attributes.position, N = geometry.attributes.normal, n = P.count, p = new Float32Array(n * 3), m = N ? new Float32Array(n * 3) : null;
      for (let i = 0; i < n; i++) { p[3 * i] = P.getX(i); p[3 * i + 1] = P.getY(i); p[3 * i + 2] = P.getZ(i); if (N) { m[3 * i] = N.getX(i); m[3 * i + 1] = N.getY(i); m[3 * i + 2] = N.getZ(i); } }
      geometry.setAttribute('position', new BufferAttribute(p.slice(), 3)); if (N) geometry.setAttribute('normal', new BufferAttribute(m.slice(), 3)); geometry.boundingSphere = old.boundingSphere?.clone() ?? null; geometry.boundingBox = old.boundingBox?.clone() ?? null;
      this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); mesh.geometry = geometry; this.skins.push({ mesh, old, geometry, p, m, n, sum: new Float32Array(n), gx: new Float32Array(n), gz: new Float32Array(n), touched: new Uint32Array(n), count: 0 });
    });
    return this.skins.length > 0;
  },
  /** Which vertices belong to a hollow, how much, and the slope there. False when nothing is in reach. */
  reach(h) {
    if (!this.skins && !this.prepare()) return false; let any = false; const cone = this.kind === 'trampoline', far = cone ? 9 : FAR;
    this.skins.forEach((s, k) => {
      s.mesh.updateWorldMatrix(true, false); const e = s.mesh.matrixWorld.elements, { p, n } = s, part = (h.parts[k] ??= { idx: new Uint32Array(n), w: new Float32Array(n), gx: new Float32Array(n), gz: new Float32Array(n), count: 0 }); let c = 0, R = 0; if (cone) { const b = (s.old.boundingBox ?? (s.old.computeBoundingBox(), s.old.boundingBox)); R = (Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2) * Math.hypot(e[0], e[1], e[2]); }
      const mx = e[12], mz = e[14];
      for (let i = 0; i < n; i++) {
        const x = p[3 * i], y = p[3 * i + 1], z = p[3 * i + 2], wx = e[0] * x + e[4] * y + e[8] * z + mx - h.x, wz = e[2] * x + e[6] * y + e[10] * z + mz - h.z; let w = 0, sx = 0, sz = 0;
        if (cone) {                                                        // straight lines from the feet to the frame, rounded under the feet
          const cx = h.x - mx, cz = h.z - mz, r = Math.hypot(wx, wz), ux = r > 1e-5 ? wx / r : 1, uz = r > 1e-5 ? wz / r : 0, b = cx * ux + cz * uz, D = b * b + R * R - cx * cx - cz * cz; if (D <= 0) continue; const edge = Math.sqrt(D) - b, q = Math.sqrt(r * r + 0.03); if (r >= edge || edge < 0.05) continue; const full = Math.sqrt(edge * edge + 0.03) - 0.173; w = 1 - (q - 0.173) / full; sx = -wx / q / full; sz = -wz / q / full;
        } else {
          const u = (wx * h.sin + wz * h.cos) / h.a, v = (wx * h.cos - wz * h.sin) / h.b, d = u * u + v * v; if (d > far * far) continue; const wy = e[1] * x + e[5] * y + e[9] * z + e[13] - h.y, up = wy > -0.02 ? 1 : wy < -0.34 ? 0 : 1 - (-0.02 - wy) / 0.32; if (up <= 0 || wy > 0.3) continue;      // the underside stays where it is
          const g = Math.exp(-0.5 * d) - Math.exp(-0.5 * far * far); w = g * up; sx = -w * ((u * h.sin) / h.a + (v * h.cos) / h.b); sz = -w * ((u * h.cos) / h.a - (v * h.sin) / h.b);
        }
        part.idx[c] = i; part.w[c] = w; part.gx[c] = sx; part.gz[c++] = sz;
      }
      part.count = c; if (c) any = true;
    }); return any;
  },
  wipe(h) { h.now = h.shown = 0; h.live = false; },
  /** Adds up the hollows: the deepest wins, the slopes are added by their share. */
  draw() {
    const L = this.hollows; this.skins?.forEach((s, k) => {
      const { p, m, sum, gx, gz, touched } = s, P = s.geometry.attributes.position, N = s.geometry.attributes.normal, a = P.array, b = N?.array, e = s.mesh.matrixWorld.elements, len = Math.hypot(e[0], e[1], e[2]) || 1; for (let j = 0; j < s.count; j++) { const i = touched[j]; sum[i] = -1; }
      let old = s.count; const was = old; for (const h of L) { const q = h.live ? h.parts[k] : null; if (!q) continue; for (let j = 0; j < q.count; j++) { const i = q.idx[j]; if (sum[i] === 0) { touched[old++] = i; sum[i] = -1; } } } void was; for (let j = 0; j < old; j++) { const i = touched[j]; sum[i] = 0; gx[i] = gz[i] = 0; }
      for (const h of L) { const q = h.live ? h.parts[k] : null; if (!q || !h.now) continue; for (let j = 0; j < q.count; j++) { const i = q.idx[j], w = q.w[j] * h.now; if (w > sum[i]) { sum[i] = w; gx[i] = q.gx[j] * h.now; gz[i] = q.gz[j] * h.now; } } }
      // straight down in the frame of the mesh (its axes may be turned and scaled)
      const dx = e[1] / len, dy = e[5] / len, dz = e[9] / len; let keep = 0;
      for (let j = 0; j < old; j++) {
        const i = touched[j], t = 3 * i, w = sum[i] / len; a[t] = p[t] - dx * w; a[t + 1] = p[t + 1] - dy * w; a[t + 2] = p[t + 2] - dz * w;
        if (b) { const ny = m[t] * dx + m[t + 1] * dy + m[t + 2] * dz, X = gx[i] * ny, Z = gz[i] * ny, x = m[t] + (e[0] * X + e[2] * Z) / len, y = m[t + 1] + (e[4] * X + e[6] * Z) / len, z = m[t + 2] + (e[8] * X + e[10] * Z) / len, l = 1 / (Math.sqrt(x * x + y * y + z * z) || 1); b[t] = x * l; b[t + 1] = y * l; b[t + 2] = z * l; }
        if (sum[i] > 0) touched[keep++] = i;
      }
      s.count = keep; P.needsUpdate = true; if (N) N.needsUpdate = true;
    });
    for (const h of L) { h.shown = h.now; if (h.live && !h.goal && !h.now) h.live = false; } this.sys.world?.touch?.(this.node);
  },
};
const rootOf = (node) => { let r = node; for (let n = node; n && !n.isScene; n = n.parent) { if (n.userData?.room && !n.userData?.asset) break; if (n.userData?.asset || n.userData?.id) r = n; if (n.userData?.asset) break; } return r; };
