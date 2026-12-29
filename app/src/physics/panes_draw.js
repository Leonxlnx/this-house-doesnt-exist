// Drawing of broken glass for panes.js: what stays in the frame (one mesh), the pieces that fell (one batch per break) and the small cubes of
// tempered glass (instances). Few draw calls, buffers are only touched while something moves.
import * as THREE from 'three';
import { rng } from './fracture.js';
import { areaOf, centreOf, cut } from './panes_pattern.js';

/**
 * Materials that no asset has. The rim of clear float glass is green because one looks along the pane, and it shows what lies behind it, bent: against
 * a bright garden a solid one was a black line. pane_crumb: the clear sides of a small piece of tempered glass, pane_cube: its crushed, whiter ones.
 */
const DEFS = {
  pane_edge: { type: 'glass', thin: false, color: [0.68, 0.86, 0.77], rough: 0.08, ior: 1.52, castShadow: false },
  pane_crumb: { type: 'glass', thin: false, color: [0.80, 0.92, 0.87], rough: 0.10, ior: 1.52, castShadow: false },
  pane_cube: { type: 'standard', color: [0.60, 0.70, 0.655], rough: 0.14, ior: 1.52, castShadow: false },
  pane_dead: { type: 'standard', color: [0.011, 0.011, 0.013], rough: 0.09, ior: 1.52 },
  pane_line: { type: 'standard', color: [0.50, 0.51, 0.53], rough: 0.22 },
  pane_board: { type: 'standard', color: [0.21, 0.185, 0.155], rough: 0.85 },
  pane_bulb: { type: 'standard', color: [0.86, 0.85, 0.82], rough: 0.28 },
};
const PLAIN = new Map();

export class Looks {
  constructor(sys) { this.sys = sys; this.told = false; this.copies = new Map(); }
  get lib() { const M = this.sys.world?.materials; if (M && !this.told) { this.told = true; M.define(DEFS); } return M; }
  plain(name) { let m = PLAIN.get(name); if (!m) { const d = DEFS[name]; m = new THREE.MeshStandardMaterial({ name, color: d ? new THREE.Color().setRGB(...d.color) : 0xffffff, roughness: d?.rough ?? 0.02 }); PLAIN.set(name, m); } return m; }
  /** The material `name` in the light the mesh `like` stands in. */
  of(name, like) {
    const M = this.lib, i = [].concat(like.material)[0]?.userData?.hs; if (!M) return this.plain(name); const light = i?.light ?? null, mode = light?.probes ? 'probe' : 'env';
    return M.get(name, { mode, light });
  }
  /** What the pane itself is made of, as the pieces wear it: lit by probes, never by a lightmap. */
  glass(like) { const M = this.lib, m = [].concat(like.material)[0], i = m?.userData?.hs; return M && i ? M.get(i.name, { mode: i.light?.probes ? 'probe' : 'env', light: i.light ?? null }) : m; }
  batched(m) { return this.lib && m.userData?.hs ? this.lib.batched(m) : m; }
  /** The same for instances: a copy of its own, because three.js looks a shader up again, slowly, whenever instances and single meshes take turns with one material. */
  instanced(m) {
    const M = this.lib; if (!M || !m.userData?.hs) return m; for (const [base, copy] of this.copies) if (!M.owns(base)) { M.drop(copy); this.copies.delete(base); }         // their room is gone
    let c = this.copies.get(m); if (!c) this.copies.set(m, (c = M.unique(m))); return c;
  }
}

const attr = (a, n) => new THREE.BufferAttribute(a, n);
export function geometryOf(g) { const b = new THREE.BufferGeometry(); b.setAttribute('position', attr(g.position, 3)); b.setAttribute('normal', attr(g.normal, 3)); b.setAttribute('uv', attr(g.uv, 2)); b.setIndex(attr(g.index, 1)); return b; }

/** Everything that still sits in the frame: glass faces and rims, two meshes in the frame of the pane. One piece can be taken out at any time. */
export class Rest {
  /** items: [{solid: {face, edge}, at: [x, y, z]}] */
  constructor(items, { face, edge }) {
    this.group = new THREE.Group(); this.group.name = 'pane_rest'; this.group.matrixAutoUpdate = false; this.ranges = { face: [], edge: [] }; this.left = items.length;
    this.meshes = ['face', 'edge'].map((k) => {
      let nv = 0, ni = 0; for (const it of items) { const s = it.solid[k]; nv += s.position.length / 3; ni += s.index.length; }
      const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), U = new Float32Array(nv * 2), I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni); let v = 0, x = 0;
      for (const it of items) { const s = it.solid[k], [ox, oy, oz] = it.at, n = s.position.length / 3; for (let i = 0; i < n; i++) { P[(v + i) * 3] = s.position[i * 3] + ox; P[(v + i) * 3 + 1] = s.position[i * 3 + 1] + oy; P[(v + i) * 3 + 2] = s.position[i * 3 + 2] + oz; } N.set(s.normal, v * 3); U.set(s.uv, v * 2); this.ranges[k].push([x, s.index.length]); for (let i = 0; i < s.index.length; i++) I[x + i] = s.index[i] + v; v += n; x += s.index.length; }
      const g = geometryOf({ position: P, normal: N, uv: U, index: I }); g.index.setUsage(THREE.DynamicDrawUsage); g.computeBoundingSphere(); const m = new THREE.Mesh(g, k === 'face' ? face : edge); m.name = `pane_${k}`; m.castShadow = false; m.receiveShadow = true; m.userData.castShadow = false; m.userData.pane = true; this.group.add(m); return m;
    });
  }
  hide(i) {
    for (const [j, k] of [[0, 'face'], [1, 'edge']]) { const r = this.ranges[k][i]; if (!r) continue; const ix = this.meshes[j].geometry.index; ix.array.fill(0, r[0], r[0] + r[1]); ix.addUpdateRange(r[0], r[1]); ix.needsUpdate = true; this.ranges[k][i] = null; } this.left--;
  }
  dispose() { this.group.removeFromParent(); for (const m of this.meshes) m.geometry.dispose(); }
}

/** The pieces of one break that move by themselves. */
export class Loose {
  constructor(count, size, { face, edge }) {
    this.used = 0; this.meshes = [];
    for (const [k, mat] of [['face', face], ['edge', edge]]) {
      if (!mat || !size[k]) { this.meshes.push(null); continue; }
      const m = new THREE.BatchedMesh(count, size[k][0], size[k][1], mat); m.name = `pane_loose_${k}`; m.sortObjects = false; m.perObjectFrustumCulled = false; m.frustumCulled = false; m.castShadow = false; m.receiveShadow = true; m.matrixAutoUpdate = false; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 14); m.boundingBox = new THREE.Box3(); this.meshes.push(m);
    }
  }
  show(scene, at) { for (const m of this.meshes) if (m) { m.boundingSphere.center.copy(at); m.boundingBox.setFromCenterAndSize(at, new THREE.Vector3(16, 16, 16)); scene.add(m); } return this; }
  /** Copies a piece into the buffers, not drawn yet. parts: {face, edge} raw buffers or a BufferGeometry as face. Returns its geometry ids. */
  store(parts) { return ['face', 'edge'].map((k, j) => { const m = this.meshes[j], g = parts[k]; return m && g ? m.addGeometry(g.isBufferGeometry ? g : geometryOf(g)) : null; }); }
  /** Draws a stored piece from now on. Returns the ids for move() and free(). */
  add(stored, matrix) { this.used++; return stored.map((g, j) => { if (g === null) return null; const m = this.meshes[j], i = m.addInstance(g); m.setMatrixAt(i, matrix); return i; }); }
  move(ids, matrix) { for (let j = 0; j < 2; j++) if (ids[j] !== null) this.meshes[j].setMatrixAt(ids[j], matrix); }
  free(ids) { for (let j = 0; j < 2; j++) if (ids[j] !== null) { this.meshes[j].setVisibleAt(ids[j], false); ids[j] = null; } this.used--; }
  dispose() { for (const m of this.meshes) if (m) { m.removeFromParent(); m.dispose(); } this.meshes = [null, null]; }
}

// ------------------------------------------------------------------------------------------------ cubes of tempered glass
const _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _a = new THREE.Vector3(), _e = new THREE.Quaternion();
const buffers = () => ({ p: [], n: [], u: [], i: [] }), pack = (d) => geometryOf({ position: new Float32Array(d.p), normal: new Float32Array(d.n), uv: new Float32Array(d.u), index: new Uint16Array(d.i) });
/** A flat polygon with normal n into a buffer. */
function plate(d, P, n) { const o = d.p.length / 3; for (const [x, y, z] of P) { d.p.push(x, y, z); d.n.push(...n); d.u.push(x + z, y); } for (let i = 1; i + 1 < P.length; i++) d.i.push(o, o + i, o + i + 1); }
/**
 * A tile of seven small pieces, 1 wide: what one instance is. One tile per 1 to 3 cm of glass looks like one piece per cm. Two forms of the same
 * pieces: whole = as they stand in the pane, each a little smaller than its cell, faces and sides 1 thick (scaled to the glass);
 * crumbs = loose, each turned and laid down its own way on z = 0, 0.17 thick, clear sides and crushed sides apart.
 */
function tile() {
  const rand = rng(11), R = [0.62, 0.55, 0.66, 0.52, 0.6], A = [0.1, 1.42, 2.5, 3.85, 5.05]; let cells = [A.map((a, i) => ({ x: Math.cos(a) * R[i], y: Math.sin(a) * R[i], f: 0 }))];
  while (cells.length < 7) {                                    // the largest is cut across its longer side until there are seven
    cells.sort((a, b) => areaOf(b) - areaOf(a)); const P = cells.shift(), c = centreOf(P); let l = 0, d = 0; for (const p of P) for (const q of P) { const m = Math.hypot(p.x - q.x, p.y - q.y); if (m > l) { l = m; d = Math.atan2(p.y - q.y, p.x - q.x); } }
    const g = d + (rand() - 0.5) * 0.7, nx = Math.cos(g), ny = Math.sin(g), [a, b] = cut(P, nx, ny, nx * c.x + ny * c.y + (rand() - 0.5) * 0.08); if (a && b) cells.push(a, b); else cells.push(P);
  }
  const face = buffers(), side = buffers(), clear = buffers(), pale = buffers(), T = 0.17, v = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Quaternion(), turn = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1);
  cells.forEach((P, k) => {
    const c = centreOf(P), at = (s) => P.map((p) => [c.x + (p.x - c.x) * s, c.y + (p.y - c.y) * s]), out = at(0.985), inn = at(0.93), m = P.length;
    plate(face, inn.map(([x, y]) => [x, y, 0.5]), [0, 0, 1]); plate(face, [...inn].reverse().map(([x, y]) => [x, y, -0.5]), [0, 0, -1]);
    // loose: two thirds lie on a face, the others on a side; none of them parallel to the next
    q.setFromAxisAngle(Z, rand() * 6.283).multiply(turn.setFromAxisAngle(X, (k % 3 === 2 ? Math.PI / 2 : 0) + (rand() - 0.5) * 0.34)); const sx = c.x * 1.45 + (rand() - 0.5) * 0.24, sy = c.y * 1.45 + (rand() - 0.5) * 0.24, shape = (s, z) => at(s).map(([x, y]) => v.set(x - c.x, y - c.y, z).applyQuaternion(q).toArray());
    const lo = shape(0.96, -T / 2), hi = shape(0.96, T / 2), drop = Math.min(...lo.map((p) => p[2]), ...hi.map((p) => p[2])), put = (L) => L.map(([x, y, z]) => [x + sx, y + sy, z - drop]), L = put(lo), H = put(hi), turned = (x, y, z) => n.set(x, y, z).applyQuaternion(q).toArray();
    plate(clear, H, turned(0, 0, 1)); if (k % 3 === 2) plate(pale, [...L].reverse(), turned(0, 0, -1));
    for (let i = 0; i < m; i++) { const j = (i + 1) % m, [ax, ay] = out[i], [bx, by] = out[j], l = Math.hypot(bx - ax, by - ay) || 1, nx = (by - ay) / l, ny = -(bx - ax) / l; plate(side, [[ax, ay, -0.42], [bx, by, -0.42], [bx, by, 0.42], [ax, ay, 0.42]], [nx, ny, 0]); plate((i + k) % 2 ? pale : clear, [L[i], L[j], H[j], H[i]], turned(nx, ny, 0)); }
  });
  return [face, side, clear, pale].map(pack);
}

export class Cubes {
  /** face, edge: glass and cracks while it stands; clear, pale: the two kinds of sides of what fell. */
  constructor(n, { face, edge, clear, pale }) {
    this.n = n; const g = tile(); this.meshes = [face, edge, clear, pale].map((m, i) => new THREE.InstancedMesh(g[i], m, n)); this.matrix = this.meshes[0].instanceMatrix; this.fallen = this.meshes[2].instanceMatrix; this.meshes[1].instanceMatrix = this.matrix; this.meshes[3].instanceMatrix = this.fallen;
    for (const a of [this.matrix, this.fallen]) { a.setUsage(THREE.DynamicDrawUsage); a.array.fill(0); a.needsUpdate = true; } this.loose = new Uint8Array(n); this.slot = new Int32Array(n); for (let i = 0; i < n; i++) this.slot[i] = i; this.parted = 0; this.meshes[2].count = this.meshes[3].count = 0;      // slot: place of a tile in the buffer of its form
    for (const m of this.meshes) { m.name = 'pane_cubes'; m.frustumCulled = false; m.castShadow = false; m.receiveShadow = true; m.matrixAutoUpdate = false; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 12); }
    this.pos = new Float32Array(n * 3); this.vel = new Float32Array(n * 3); this.rot = new Float32Array(n * 4); this.axis = new Float32Array(n * 3); this.spin = new Float32Array(n); this.size = new Float32Array(n * 3); this.when = new Float32Array(n); this.hits = new Uint8Array(n);
    this.active = new Int32Array(n); this.count = 0;                       // indices that wait or fly
  }
  show(scene, at) { for (const m of this.meshes) { m.boundingSphere.center.copy(at); scene.add(m); } return this; }
  /** Pose and size of a tile into the buffer of its form. By hand: thousands of them per picture while a pane comes down. */
  write(i) {
    const p = i * 3, r = i * 4, { rot, pos, size } = this, l = this.loose[i], a = (l ? this.fallen : this.matrix).array, o = this.slot[i] * 16, x = rot[r], y = rot[r + 1], z = rot[r + 2], w = rot[r + 3], sy = size[p + 1], sx = l ? sy : size[p], sz = l ? sy : size[p + 2];
    a[o] = (1 - 2 * (y * y + z * z)) * sx; a[o + 1] = 2 * (x * y + w * z) * sx; a[o + 2] = 2 * (x * z - w * y) * sx; a[o + 3] = 0; a[o + 4] = 2 * (x * y - w * z) * sy; a[o + 5] = (1 - 2 * (x * x + z * z)) * sy; a[o + 6] = 2 * (y * z + w * x) * sy; a[o + 7] = 0;
    a[o + 8] = 2 * (x * z + w * y) * sz; a[o + 9] = 2 * (y * z - w * x) * sz; a[o + 10] = (1 - 2 * (x * x + y * y)) * sz; a[o + 11] = 0; a[o + 12] = pos[p]; a[o + 13] = pos[p + 1]; a[o + 14] = pos[p + 2]; a[o + 15] = 1;
  }
  /** A tile leaves the pane: from now on it is a handful of single pieces. */
  part(i) { const o = this.slot[i] * 16; this.matrix.array.fill(0, o, o + 16); this.matrix.needsUpdate = true; this.loose[i] = 1; this.slot[i] = this.parted++; this.meshes[2].count = this.meshes[3].count = this.parted; }
  /** Everything has come down: only what is still there costs something from now on, and only while somebody looks. */
  calm() {
    const { slot, loose, pos, size, n } = this, a = this.matrix.array, lo = new THREE.Vector3(Infinity, Infinity, Infinity), hi = lo.clone().negate(); let k = 0;
    for (let i = 0; i < n; i++) { if (size[i * 3]) { _p.set(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]); lo.min(_p); hi.max(_p); } if (loose[i]) continue; const o = slot[i] * 16; if (o !== k * 16) a.copyWithin(k * 16, o, o + 16); slot[i] = k++; }
    this.meshes[0].count = this.meshes[1].count = k; this.matrix.needsUpdate = true; if (lo.x <= hi.x) for (const m of this.meshes) { m.boundingSphere.center.addVectors(lo, hi).multiplyScalar(0.5); m.boundingSphere.radius = lo.distanceTo(hi) / 2 + 0.05; m.frustumCulled = true; }
  }
  /** Moves everything that flies. land(i, x, y, z, y before this step) returns the height a cube comes to rest on there, -Infinity while nothing is known below it. */
  step(dt, t, land) {
    const { pos, vel, rot, axis, spin, when, hits, active, size } = this; let k = 0, moved = false;
    for (let j = 0; j < this.count; j++) {
      const i = active[j], p = i * 3, r = i * 4; if (t < when[i]) { active[k++] = i; continue; } moved = true; if (!this.loose[i]) this.part(i);
      vel[p + 1] -= 9.81 * dt; pos[p] += vel[p] * dt; pos[p + 1] += vel[p + 1] * dt; pos[p + 2] += vel[p + 2] * dt;
      if (spin[i]) {                                                // a small turn about its axis
        const h = spin[i] * dt * 0.5, ax = axis[p] * h, ay = axis[p + 1] * h, az = axis[p + 2] * h, x = rot[r], y = rot[r + 1], z = rot[r + 2], w = rot[r + 3], qx = x + ax * w + ay * z - az * y, qy = y + ay * w + az * x - ax * z, qz = z + az * w + ax * y - ay * x, qw = w - ax * x - ay * y - az * z, n = 1 / Math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw);
        rot[r] = qx * n; rot[r + 1] = qy * n; rot[r + 2] = qz * n; rot[r + 3] = qw * n;
      }
      let stay = false;
      if (vel[p + 1] < 0) {
        const y = land(i, pos[p], pos[p + 1], pos[p + 2], pos[p + 1] - vel[p + 1] * dt);
        if (pos[p + 1] <= y) {
          pos[p + 1] = y; const v = -vel[p + 1]; hits[i]++;
          if (hits[i] < 4 && v > 0.55) { const b = 0.16 + 0.16 * Math.random(); vel[p + 1] = v * b; vel[p] = vel[p] * 0.55 + (Math.random() - 0.5) * v * 0.28; vel[p + 2] = vel[p + 2] * 0.55 + (Math.random() - 0.5) * v * 0.28; spin[i] *= 0.6; }
          else { stay = true; this.rest(i); }
        } else if (pos[p + 1] < -9) { stay = true; size[p] = size[p + 1] = size[p + 2] = 0; }
      }
      this.write(i); if (!stay) active[k++] = i;
    }
    this.count = k; if (moved) { this.fallen.needsUpdate = true; if (!k) this.calm(); } return moved;
  }
  /** Lies down flat, with a little lean from what is under it. */
  rest(i) {
    const r = i * 4, p = i * 3; _q.setFromAxisAngle(_a.set(0, 1, 0), Math.random() * 6.283); _e.setFromAxisAngle(_a.set(1, 0, 0), -Math.PI / 2 + (Math.random() - 0.5) * 0.16); _q.multiply(_e);
    rot4(this.rot, r, _q); this.vel[p] = this.vel[p + 1] = this.vel[p + 2] = 0;
  }
  /** A foot or a thing pushes the ones that lie within r of a point. */
  kick(x, y, z, r, speed) {
    let n = 0; const busy = new Set(); for (let j = 0; j < this.count; j++) busy.add(this.active[j]);
    for (let i = 0; i < this.n; i++) { const p = i * 3, dx = this.pos[p] - x, dz = this.pos[p + 2] - z, d2 = dx * dx + dz * dz; if (d2 > r * r || Math.abs(this.pos[p + 1] - y) > 0.12 || !this.size[p]) continue; n++; if (busy.has(i) || Math.random() < 0.45) continue; const d = Math.sqrt(d2) || 0.01, v = speed * (0.3 + 0.7 * Math.random()); this.vel[p] = (dx / d) * v; this.vel[p + 2] = (dz / d) * v; this.vel[p + 1] = v * 0.6; this.hits[i] = 2; this.when[i] = 0; this.spin[i] = 9; this.active[this.count++] = i; }
    if (n) for (const m of this.meshes) m.frustumCulled = false;
    return n;
  }
  dispose() { for (const m of this.meshes) { m.removeFromParent(); m.geometry.dispose(); m.dispose(); } this.count = 0; }
}
const rot4 = (a, i, q) => { a[i] = q.x; a[i + 1] = q.y; a[i + 2] = q.z; a[i + 3] = q.w; };
