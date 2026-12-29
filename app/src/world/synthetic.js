// The test house: used while build/manifest.json does not exist, and with ?synthetic=1. Two rooms, a window, a door on a hinge, a
// cabinet with a drawer and doors, a lamp with a switch, a screen, a mirror and loose things on a table. It has the same shape as a
// real build (extras with id, asset, hs, col_ children, lightmaps per light group, probes), and its light is baked here in a second
// with a small ray tracer over boxes, so that every engine module can be tested with sensible light. The good bake is kept in
// build/synthetic/ (made by cook/lanes/A/tests/bake_synthetic.mjs); when the boxes change it no longer fits and a quick, noisy one is made here.
import * as THREE from 'three';
import { toThree } from '../core/axes.js';
import { Plan, OUTSIDE } from './plan.js';
import { ProbeVolume } from './light.js';

const T = 0.1, H = 2.7, SUN = new THREE.Vector3(-0.714, 0.616, 0.333).normalize(), SUN_E = [4.1, 3.75, 3.25], LAMP = new THREE.Vector3(2.7, 2.05, -2.0), LAMP_SCALE = 0.04, LAMP_LED = 40, LAMP_W = LAMP_LED * LAMP_SCALE, DENSITY = 16;
const ROOMS = { test_room: { x: [0, 5.2], y: [0, 4.4] }, test_hall: { x: [5.2, 7.8], y: [0, 4.4] } };

const MATERIALS = {
  t_floor: { type: 'standard', col: 'canvas:planks', nrm: 'canvas:planks_n', orm: 'canvas:planks_o', size: [1.2, 1.8], rough: [0.34, 0.62], normal: 0.6 },
  t_wall: { type: 'standard', color: [0.895, 0.885, 0.86], rough: 0.85 }, t_trim: { type: 'standard', color: [0.905, 0.9, 0.885], rough: 0.38 }, t_ceiling: { type: 'standard', color: [0.905, 0.9, 0.89], rough: 0.92 },
  t_green: { type: 'standard', color: [0.36, 0.41, 0.35], rough: 0.42 }, t_stone: { type: 'standard', color: [0.9, 0.895, 0.88], rough: 0.18 }, t_oak: { type: 'standard', color: [0.76, 0.62, 0.46], rough: 0.48 },
  t_brass: { type: 'standard', color: [0.78, 0.6, 0.34], rough: 0.3, metal: 1 }, t_steel: { type: 'standard', color: [0.79, 0.78, 0.765], rough: 0.25, metal: 1 }, t_black: { type: 'standard', color: [0.16, 0.16, 0.16], rough: 0.4 },
  t_ceramic: { type: 'standard', color: [0.88, 0.87, 0.84], rough: 0.14 }, t_blue: { type: 'standard', color: [0.24, 0.36, 0.47], rough: 0.7 }, t_rust: { type: 'standard', color: [0.62, 0.34, 0.22], rough: 0.7 },
  t_linen: { type: 'fabric', color: [0.82, 0.78, 0.71], rough: 0.9 }, t_glass: { type: 'glass', color: [0.97, 0.99, 0.98], rough: 0.0 }, t_shade: { type: 'emissive', color: [1, 0.9, 0.76], strength: 3.4 },
  t_screen: { type: 'screen', strength: 1.4 }, t_mirror: { type: 'mirror' }, t_grass: { type: 'standard', color: [0.4, 0.47, 0.25], rough: 0.95 }, t_rubber: { type: 'standard', color: [0.72, 0.2, 0.14], rough: 0.55 },
};

// ------------------------------------------------------------------ geometry: boxes with uv in metres
const FACES = [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]];
/** Quads of a box given in three axes: centre c, size s. Each quad: origin corner, two edge vectors, normal. */
function quads(c, s) {
  return FACES.map(([ax, sg]) => {
    const n = new THREE.Vector3(), u = new THREE.Vector3(), v = new THREE.Vector3(); n.setComponent(ax, sg); 
    const [ui, vi] = ax === 1 ? [0, 2] : ax === 0 ? [2, 1] : [0, 1]; u.setComponent(ui, s[ui]); v.setComponent(vi, s[vi]); if (new THREE.Vector3().crossVectors(u, v).dot(n) < 0) u.negate();
    const o = new THREE.Vector3(...c).addScaledVector(n, s[ax] / 2).addScaledVector(u, -0.5).addScaledVector(v, -0.5); return { o, u, v, n };
  });
}
/** Mesh from quads. charts: lightmap rectangles in the same order, or null for loose things. */
function meshOf(list, charts, name, uvOffset = 0) {
  const pos = [], nor = [], uv = [], uv1 = [], idx = [];
  list.forEach((q, i) => {
    const k = pos.length / 3, lu = q.u.length(), lv = q.v.length(); for (const [a, b] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const p = q.o.clone().addScaledVector(q.u, a).addScaledVector(q.v, b); pos.push(p.x, p.y, p.z); nor.push(q.n.x, q.n.y, q.n.z); uv.push(a * lu + uvOffset, 1 - b * lv); if (charts) { const c = charts[i]; uv1.push(c.x0 + (c.x1 - c.x0) * a, c.y0 + (c.y1 - c.y0) * b); } }
    idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); if (charts) g.setAttribute('uv1', new THREE.Float32BufferAttribute(uv1, 2)); g.setIndex(idx);
  return new THREE.Mesh(g, named(name));
}
const mats = new Map(); const named = (n) => { let m = mats.get(n); if (!m) { m = new THREE.MeshStandardMaterial(); m.name = n; mats.set(n, m); } return m; };
const node = (id, asset, hs, at) => { const o = new THREE.Object3D(); o.name = id ?? 'part'; if (id) o.userData.id = id; if (asset) o.userData.asset = asset; if (hs) o.userData.hs = JSON.stringify(hs); if (at) toThree(at, o.position); return o; };
let cols = 0;
/** Invisible box collider, centre and size in Blender axes, relative to the parent. */
function col(parent, at, size) { const m = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[2], size[1]), named('t_wall')); m.name = `col_${++cols}`; toThree(at, m.position); m.visible = false; parent.add(m); return m; }

export function createSynthetic(sys) {
  canvasTextures(sys);
  const solids = [];                                             // {c, s, mat, room, parent?} in three axes, world space at rest
  const B = (room, mat, lo, hi, parent = null) => { const c = [(lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, -(lo[1] + hi[1]) / 2], s = [hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1]]; const b = { c, s, mat, room, parent, min: c.map((v, i) => v - s[i] / 2), max: c.map((v, i) => v + s[i] / 2) }; solids.push(b); return b; };
  const parts = { test_room: [], test_hall: [] }, R = 'test_room', L = 'test_hall';

  // shell. The window opening is in the west wall, the door in the wall between the rooms, a second window in the hall's north wall
  B(R, 't_floor', [-T, -T, -0.2], [5.2, 4.4 + T, 0]); B(L, 't_floor', [5.2, -T, -0.2], [7.8 + T, 4.4 + T, 0]); B(R, 't_ceiling', [-T, -T, H], [5.2, 4.4 + T, H + 0.2]); B(L, 't_ceiling', [5.2, -T, H], [7.8 + T, 4.4 + T, H + 0.2]);
  B(R, 't_wall', [-T, -T, 0], [T, 1.2, H]); B(R, 't_wall', [-T, 3.2, 0], [T, 4.4 + T, H]); B(R, 't_wall', [-T, 1.2, 0], [T, 3.2, 0.9]); B(R, 't_wall', [-T, 1.2, 2.3], [T, 3.2, H]);
  B(R, 't_wall', [T, -T, 0], [5.2, T, H]); B(L, 't_wall', [5.2, -T, 0], [7.8 + T, T, H]); B(R, 't_wall', [T, 4.4 - T, 0], [5.2, 4.4 + T, H]); B(L, 't_wall', [5.2, 4.4 - T, 0], [6, 4.4 + T, H]); B(L, 't_wall', [7.2, 4.4 - T, 0], [7.8 + T, 4.4 + T, H]); B(L, 't_wall', [6, 4.4 - T, 0], [7.2, 4.4 + T, 1]); B(L, 't_wall', [6, 4.4 - T, 2.2], [7.2, 4.4 + T, H]); B(L, 't_wall', [7.8 - T, T, 0], [7.8 + T, 4.4 - T, H]);
  for (const [room, x0, x1] of [[R, 5.14, 5.2], [L, 5.2, 5.26]]) { B(room, 't_wall', [x0, T, 0], [x1, 2.6, H]); B(room, 't_wall', [x0, 3.5, 0], [x1, 4.4 - T, H]); B(room, 't_wall', [x0, 2.6, 2.1], [x1, 3.5, H]); }
  // trim, window frame, casing
  for (const [y, z, w, h] of [[1.2, 0.9, 0.05, 1.4], [3.15, 0.9, 0.05, 1.4], [2.175, 0.9, 0.05, 1.4]]) B(R, 't_trim', [-0.03, y, z], [0.03, y + w, z + h]); B(R, 't_trim', [-0.03, 1.2, 0.9], [0.03, 3.2, 0.95]); B(R, 't_trim', [-0.03, 1.2, 2.25], [0.03, 3.2, 2.3]); B(R, 't_trim', [T, 1.12, 0.86], [T + 0.06, 3.28, 0.9]);
  B(R, 't_trim', [5.12, 2.5, 0], [5.14, 2.6, 2.2]); B(R, 't_trim', [5.12, 3.5, 0], [5.14, 3.6, 2.2]); B(R, 't_trim', [5.12, 2.5, 2.1], [5.14, 3.6, 2.2]); B(R, 't_trim', [T, T, 0], [5.14, T + 0.015, 0.14]); B(R, 't_trim', [T, T, 0], [T + 0.015, 4.3, 0.14]); B(R, 't_trim', [5.125, T, 0], [5.14, 2.5, 0.14]);
  // cabinet along the north wall: open box with two compartments, counter on top
  const cx = [1.9, 3.7]; B(R, 't_green', [cx[0], 3.72, 0.1], [cx[0] + 0.02, 4.3, 0.9]); B(R, 't_green', [cx[1] - 0.02, 3.72, 0.1], [cx[1], 4.3, 0.9]); B(R, 't_green', [2.79, 3.72, 0.1], [2.81, 4.3, 0.9]); B(R, 't_green', [cx[0], 3.72, 0.1], [cx[1], 4.3, 0.12]); B(R, 't_green', [cx[0], 4.28, 0.1], [cx[1], 4.3, 0.9]); B(R, 't_green', [cx[0], 3.78, 0], [cx[1], 4.3, 0.1]); B(R, 't_green', [2.81, 3.74, 0.48], [cx[1] - 0.02, 4.28, 0.5]);
  B(R, 't_stone', [cx[0] - 0.02, 3.66, 0.9], [cx[1] + 0.02, 4.3, 0.94]);
  // table and a shelf
  const tab = [2.0, 1.45]; B(R, 't_oak', [tab[0] - 0.7, tab[1] - 0.4, 0.71], [tab[0] + 0.7, tab[1] + 0.4, 0.74]); for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) B(R, 't_oak', [tab[0] + a * 0.64 - 0.025, tab[1] + b * 0.34 - 0.025, 0], [tab[0] + a * 0.64 + 0.025, tab[1] + b * 0.34 + 0.025, 0.71]);
  B(R, 't_oak', [3.4, T, 1.3], [4.9, 0.32, 1.33]); B(R, 't_oak', [3.4, T, 1.75], [4.9, 0.32, 1.78]); B(L, 't_oak', [7.35, 0.6, 0], [7.7, 2.0, 0.8]);

  // jointed parts: {node, boxes: [solid...]}; boxes are given in world coordinates at rest
  const door = node('door_test', 'synthetic/door', { joint: 'hinge', axis: 'z', min: 0, max: 100, name: 'door', feel: 'door_int', mat: 'wood' }, [5.17, 2.605, 0]);
  const drawer = node(null, null, { joint: 'slide', axis: '-y', min: 0, max: 0.42, name: 'top drawer', feel: 'drawer_soft', mat: 'wood' }, [2.35, 3.72, 0.7]), low = node(null, null, { joint: 'slide', axis: '-y', min: 0, max: 0.42, name: 'lower drawer', feel: 'drawer_soft', mat: 'wood' }, [2.35, 3.72, 0.33]);
  const left = node(null, null, { joint: 'hinge', axis: 'z', min: 0, max: -105, name: 'left door', feel: 'cabinet_soft', mat: 'wood' }, [2.815, 3.72, 0.5]), right = node(null, null, { joint: 'hinge', axis: 'z', min: 0, max: 105, name: 'right door', feel: 'cabinet_soft', mat: 'wood' }, [3.695, 3.72, 0.5]);
  const cab = node('cabinet_test', 'synthetic/cabinet', null, [0, 0, 0]); cab.add(drawer, low, left, right);
  const part = (room, root, n, boxes) => parts[room].push({ root, node: n, boxes });
  part(R, door, door, [B(R, 't_trim', [5.15, 2.605, 0.01], [5.19, 3.495, 2.095], door)]);
  const front = (n, x0, x1, z0, z1) => [B(R, 't_green', [x0, 3.7, z0], [x1, 3.72, z1], n)];
  part(R, cab, drawer, [...front(drawer, 1.903, 2.797, 0.56, 0.895), ...tray(drawer, 1.93, 2.77, 0.58, 0.72)]); part(R, cab, low, [...front(low, 1.903, 2.797, 0.105, 0.555), ...tray(low, 1.93, 2.77, 0.13, 0.36)]); part(R, cab, left, front(left, 2.815, 3.252, 0.105, 0.895)); part(R, cab, right, front(right, 3.258, 3.695, 0.105, 0.895));
  function tray(n, x0, x1, z0, z1) { return [B(R, 't_oak', [x0, 3.73, z0], [x1, 4.24, z0 + 0.012], n), B(R, 't_oak', [x0, 3.73, z0], [x0 + 0.014, 4.24, z1], n), B(R, 't_oak', [x1 - 0.014, 3.73, z0], [x1, 4.24, z1], n), B(R, 't_oak', [x0, 4.226, z0], [x1, 4.24, z1], n), B(R, 't_oak', [x0, 3.722, z0], [x1, 3.736, z1], n)]; }

  // ---------------------------------------------------------------- rays against boxes
  /** Nearest hit distance along d from o, box index in hit.i. */
  const hit = { t: 0, i: -1, ax: 0, sg: 1 }; let open = false;       // open: doors and drawers of the cabinet are not there (its inside is baked like that)
  function trace(ox, oy, oz, dx, dy, dz, max) {
    let best = max, bi = -1, ba = 0; const ix = 1 / (dx || 1e-9), iy = 1 / (dy || 1e-9), iz = 1 / (dz || 1e-9);
    for (let i = 0; i < solids.length; i++) {
      const b = solids[i], a = b.min, c = b.max; if (open && b.parent && b.parent !== door) continue; let t0 = 1e-4, t1 = best, k = 0, u, v;
      u = (a[0] - ox) * ix; v = (c[0] - ox) * ix; if (u > v) { const q = u; u = v; v = q; } if (u > t0) { t0 = u; k = 0; } if (v < t1) t1 = v; if (t0 > t1) continue;
      u = (a[1] - oy) * iy; v = (c[1] - oy) * iy; if (u > v) { const q = u; u = v; v = q; } if (u > t0) { t0 = u; k = 1; } if (v < t1) t1 = v; if (t0 > t1) continue;
      u = (a[2] - oz) * iz; v = (c[2] - oz) * iz; if (u > v) { const q = u; u = v; v = q; } if (u > t0) { t0 = u; k = 2; } if (v < t1) t1 = v; if (t0 > t1) continue;
      if (t0 > 1e-4 && t0 < best) { best = t0; bi = i; ba = k; }
    }
    hit.t = best; hit.i = bi; hit.ax = ba; hit.sg = ba === 0 ? -Math.sign(dx) : ba === 1 ? -Math.sign(dy) : -Math.sign(dz); return bi >= 0;
  }
  const albedo = new Map(); const alb = (m) => { let a = albedo.get(m); if (!a) { const c = new THREE.Color().setRGB(...(MATERIALS[m].color ?? [0.7, 0.58, 0.44]), THREE.SRGBColorSpace); albedo.set(m, (a = [c.r, c.g, c.b])); } return a; };
  const sky = (dy) => (dy > 0 ? [0.55 + 0.3 * (1 - dy), 0.78 + 0.27 * (1 - dy), 1.25 - 0.1 * (1 - dy)] : [0.34, 0.36, 0.26]);
  /** Radiance arriving from a direction: [sky part r g b, lamp part r g b]. The second bounce is a constant. */
  const rad = new Float32Array(6);
  function radiance(o, d) {
    rad.fill(0); if (!trace(o.x, o.y, o.z, d.x, d.y, d.z, 60)) { const s = sky(d.y); rad[0] = s[0]; rad[1] = s[1]; rad[2] = s[2]; return; }
    const { t, i, ax, sg } = hit, a = alb(solids[i].mat), n = ax === 0 ? SUN.x * sg : ax === 1 ? SUN.y * sg : SUN.z * sg, px = o.x + d.x * t + (ax === 0 ? sg * 0.002 : 0), py = o.y + d.y * t + (ax === 1 ? sg * 0.002 : 0), pz = o.z + d.z * t + (ax === 2 ? sg * 0.002 : 0);
    rad[0] = a[0] * 0.14; rad[1] = a[1] * 0.14; rad[2] = a[2] * 0.14; if (n > 0 && !trace(px, py, pz, SUN.x, SUN.y, SUN.z, 60)) for (let c = 0; c < 3; c++) rad[c] += (a[c] * SUN_E[c] * n) / Math.PI;
    const l = lampAt(px, py, pz, ax === 0 ? sg : 0, ax === 1 ? sg : 0, ax === 2 ? sg : 0) + 0.05; rad[3] = a[0] * l; rad[4] = a[1] * l * 0.8; rad[5] = a[2] * l * 0.55;
  }
  /** Direct light of the lamp, irradiance / pi. */
  function lampAt(x, y, z, nx, ny, nz) { const dx = LAMP.x - x, dy = LAMP.y - y, dz = LAMP.z - z, r = Math.hypot(dx, dy, dz), c = (dx * nx + dy * ny + dz * nz) / r; if (c <= 0 || trace(x, y, z, dx / r, dy / r, dz / r, r - 0.02)) return 0; return ((LAMP_W / (4 * Math.PI)) * c) / (r * r) / Math.PI; }

  // ---------------------------------------------------------------- the finished bake, from the file or made now
  const RAYS = +sys.params.get('rays') || 0, baked = {};
  function fingerprint() { let h = 2166136261; for (const ch of JSON.stringify([4, ROOMS, SUN_E, LAMP, LAMP_W, DENSITY, MATERIALS, solids.map((b) => [b.min, b.max, b.mat, b.room])])) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return (h >>> 0).toString(36); }
  /** {maps: [sky, lamp] as RGBA half floats, sh: [sky, lamp] as Float32Array}. items must have their place in the atlas. */
  async function light(room, items, S) {
    const grid = probeGrid(room), map = S * S * 8, num = grid.n * 27, file = `${room}-${fingerprint()}.bin`;
    let data = null; if (!RAYS) { try { const r = await fetch(`/build/synthetic/${file}`); if (r.ok) { const b = await r.arrayBuffer(); if (b.byteLength === map * 2 + num * 8) data = b; } } catch { /* bake it here */ } }
    if (!data) {
      console.info(`[synthetic] baking ${room} (no build/synthetic/${file})`);
      const maps = fill(items, S, RAYS || 28), sh = probes(grid); data = new ArrayBuffer(map * 2 + num * 8);
      maps.forEach((m, i) => new Uint16Array(data, i * map, map / 2).set(m)); sh.forEach((v, i) => new Float32Array(data, map * 2 + i * num * 4, num).set(v));
    }
    baked[room] = { file, data };
    return { grid, maps: [0, 1].map((i) => new Uint16Array(data, i * map, map / 2)), sh: [0, 1].map((i) => new Float32Array(data, map * 2 + i * num * 4, num)) };
  }

  // ---------------------------------------------------------------- lightmaps
  const inside = (p) => Object.entries(ROOMS).some(([, r]) => p.x > r.x[0] && p.x < r.x[1] && -p.z > r.y[0] && -p.z < r.y[1] && p.y > 0 && p.y < H);
  /** Quads of a room with their rectangles in the atlas. */
  function atlas(room, S) {
    const items = []; for (const b of solids) if (b.room === room) for (const q of quads(b.c, b.s)) items.push({ b, q, d: inside(q.o.clone().addScaledVector(q.u, 0.5).addScaledVector(q.v, 0.5).addScaledVector(q.n, 0.02)) ? DENSITY : 0.5 });
    for (const it of items) { it.w = Math.max(3, Math.ceil(it.q.u.length() * it.d) + 1); it.h = Math.max(3, Math.ceil(it.q.v.length() * it.d) + 1); }
    let x = 1, y = 1, rowH = 0; for (const it of [...items].sort((a, b) => b.h - a.h)) { if (x + it.w + 1 > S) { x = 1; y += rowH + 1; rowH = 0; } it.x = x; it.y = y; x += it.w + 1; rowH = Math.max(rowH, it.h); if (y + it.h > S) throw new Error('synthetic lightmap is full'); }
    for (const it of items) it.chart = { x0: (it.x + 0.5) / S, y0: (it.y + 0.5) / S, x1: (it.x + it.w - 0.5) / S, y1: (it.y + it.h - 0.5) / S };
    return items;
  }
  function fill(items, S, N) {
    const maps = [new Uint16Array(S * S * 4), new Uint16Array(S * S * 4)], half = THREE.DataUtils.toHalfFloat, one = half(1), p = new THREE.Vector3(), d = new THREE.Vector3(), t1 = new THREE.Vector3(), t2 = new THREE.Vector3(), G = 0.7548776662, K = 0.569840291;
    for (const it of items) {
      const { q, w, h } = it, buf = new Float32Array(w * h * 6), dead = []; t1.copy(q.u).normalize(); t2.copy(q.v).normalize();
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        p.copy(q.o).addScaledVector(q.u, Math.min(Math.max(i / (w - 1), 0.004), 0.996)).addScaledVector(q.v, Math.min(Math.max(j / (h - 1), 0.004), 0.996)).addScaledVector(q.n, 0.004);
        if (it.d > 1 && solids.some((b) => !b.parent && b !== it.b && p.x > b.min[0] && p.x < b.max[0] && p.y > b.min[1] && p.y < b.max[1] && p.z > b.min[2] && p.z < b.max[2])) { dead.push(j * w + i); continue; }     // buried in another wall
        open = !it.b.parent && p.x > cx[0] && p.x < cx[1] && p.y > 0.1 && p.y < 0.9 && p.z < -3.725;
        const k = (j * w + i) * 6, n = it.d < 1 ? 6 : N, ja = (((i * 12.9898 + j * 78.233) % 1) - 0.5) * 0.12, jb = (((i * 39.346 + j * 11.135) % 1) - 0.5) * 0.12;     // nearly the same rays for every texel: soft steps instead of blotches
        for (let s = 0; s < n; s++) { const a = (1.06 + ja + s * G) % 1, b = (1.5 + jb + s * K) % 1, r = Math.sqrt(a), f = b * Math.PI * 2, c = Math.sqrt(1 - a); d.copy(q.n).multiplyScalar(c).addScaledVector(t1, r * Math.cos(f)).addScaledVector(t2, r * Math.sin(f)); radiance(p, d); for (let c2 = 0; c2 < 6; c2++) buf[k + c2] += rad[c2] / n; }
        const l = lampAt(p.x, p.y, p.z, q.n.x, q.n.y, q.n.z); buf[k + 3] += l; buf[k + 4] += l * 0.8; buf[k + 5] += l * 0.55;
      }
      open = false; spread(buf, w, h, dead);
      for (let j = -1; j <= h; j++) for (let i = -1; i <= w; i++) for (let m = 0; m < 2; m++) for (let c = 0; c < 3; c++) {
        let v = 0, g = 0; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const X = Math.min(Math.max(i, 0), w - 1) + a, Y = Math.min(Math.max(j, 0), h - 1) + b; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const f = (a ? 1 : 2) * (b ? 1 : 2); v += buf[(Y * w + X) * 6 + m * 3 + c] * f; g += f; }
        const o = ((it.y + j) * S + it.x + i) * 4; maps[m][o + c] = half(v / g); maps[m][o + 3] = one;
      }
    }
    return maps;
  }
  /** Texels without light of their own take the average of their neighbours, from the edge inwards. */
  function spread(buf, w, h, dead) {
    const gone = new Set(dead); while (gone.size) {
      const now = []; for (const k of gone) { const x = k % w, y = (k / w) | 0, near = [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].filter(([a, b]) => a >= 0 && b >= 0 && a < w && b < h && !gone.has(b * w + a)); if (near.length) now.push([k, near]); }
      if (!now.length) return; for (const [k, near] of now) for (let c = 0; c < 6; c++) buf[k * 6 + c] = near.reduce((v, [a, b]) => v + buf[(b * w + a) * 6 + c], 0) / near.length; for (const [k] of now) gone.delete(k);
    }
  }
  function probeGrid(room) {
    const r = ROOMS[room], step = 0.55, count = [Math.floor((r.x[1] - r.x[0] - 0.5) / step) + 1, Math.floor((H - 0.4) / step) + 1, Math.floor((r.y[1] - r.y[0] - 0.5) / step) + 1], origin = [r.x[0] + 0.25, 0.2, -r.y[1] + 0.25], n = count[0] * count[1] * count[2]; return { step, count, origin, n };
  }
  function probes({ step, count, origin, n }) {
    const sh = new Float32Array(n * 27), lamp = new Float32Array(n * 27), p = new THREE.Vector3(), d = new THREE.Vector3(), M = 72; let i = 0;
    const add = (out, o, dir, c, w) => { const { x, y, z } = dir, b = [0.282095, 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y, 1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)]; for (let q = 0; q < 9; q++) for (let k = 0; k < 3; k++) out[o + q * 3 + k] += b[q] * c[k] * w; };
    for (let c = 0; c < count[2]; c++) for (let b = 0; b < count[1]; b++) for (let a = 0; a < count[0]; a++, i++) {
      p.set(origin[0] + a * step, origin[1] + b * step, origin[2] + c * step); if (solids.some((s) => p.x > s.min[0] && p.x < s.max[0] && p.y > s.min[1] && p.y < s.max[1] && p.z > s.min[2] && p.z < s.max[2])) continue;
      for (let s = 0; s < M; s++) { const y = 1 - ((s + 0.5) / M) * 2, q = Math.sqrt(1 - y * y), f = s * 2.399963; d.set(q * Math.cos(f), y, q * Math.sin(f)); radiance(p, d); add(sh, i * 27, d, [rad[0], rad[1], rad[2]], (4 * Math.PI) / M); add(lamp, i * 27, d, [rad[3], rad[4], rad[5]], (4 * Math.PI) / M); }
      d.copy(LAMP).sub(p); const l = d.length(); d.divideScalar(l); if (!trace(p.x, p.y, p.z, d.x, d.y, d.z, l - 0.02)) { const e = LAMP_W / (4 * Math.PI) / Math.max(l * l, 0.15); add(lamp, i * 27, d, [e, e * 0.8, e * 0.55], 1); }
    }
    return [sh, lamp];
  }

  // ---------------------------------------------------------------- build one room
  async function build(room) {
    if (room === 'ext_test') return outside(); const S = 512, items = atlas(room, S), { grid, maps, sh } = await light(room, items, S), group = new THREE.Group(), byMat = new Map(), statics = node('shell_' + room, 'synthetic/shell');
    const take = (list, parent, at) => { const sets = new Map(); for (const it of list) { let s = sets.get(it.b.mat); if (!s) sets.set(it.b.mat, (s = [[], []])); s[0].push(at ? { ...it.q, o: it.q.o.clone().sub(at) } : it.q); s[1].push(it.chart); } for (const [m, [q, c]] of sets) parent.add(meshOf(q, c, m)); };
    for (const it of items) if (!it.b.parent) { if (!byMat.has(it.b.mat)) byMat.set(it.b.mat, []); byMat.get(it.b.mat).push(it); }
    for (const [, list] of byMat) take(list, group);
    group.add(statics); for (const b of solids) if (b.room === room && !b.parent) col(statics, [b.c[0], -b.c[2], b.c[1]], [b.s[0], b.s[2], b.s[1]]);
    const roots = new Set(); for (const pt of parts[room]) { roots.add(pt.root); take(items.filter((it) => pt.boxes.includes(it.b)), pt.node, pt.node.position); for (const b of pt.boxes) col(pt.node, [b.c[0] - pt.node.position.x, -(b.c[2] - pt.node.position.z), b.c[1] - pt.node.position.y], [b.s[0], b.s[2], b.s[1]]); } for (const r of roots) group.add(r);
    if (room === R) furnish(group); else hall(group);
    const tex = maps.map((data) => { const t = new THREE.DataTexture(data, S, S, THREE.RGBAFormat, THREE.HalfFloatType); t.userData.linear = true; t.minFilter = t.magFilter = THREE.LinearFilter; t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; return t; });
    const volume = new ProbeVolume({ axes: 'three', origin: grid.origin, step: grid.step, count: grid.count, sh: sh[0], groups: { test_main: sh[1] }, kind: 'radiance' });
    return { group, volume, lm: { sky: tex[0], skyScale: 1, groups: ['test_main'], groupTex: sys.world.textures.pack([tex[1]], [room]), scales: [1] } };
  }

  // ---------------------------------------------------------------- things
  const lathe = (pts, mat, n = 40) => { const g = new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), n); return new THREE.Mesh(g, named(mat)); };
  const boxMesh = (s, mat, at = [0, 0, 0]) => meshOf(quads([at[0], at[2], -at[1]], [s[0], s[2], s[1]]), null, mat);
  const cyl = (r, h, mat, at) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 24), named(mat)); toThree(at, m.position); return m; };
  function handle(n, at, length = 0.12) { const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.005, length, 4, 12), named('t_brass')); m.rotation.z = Math.PI / 2; toThree(at, m.position); n.add(m); }
  function prop(group, id, asset, hs, at, ...meshes) { const n = node(id, asset, { prop: true, ...hs }, at); n.add(...meshes); group.add(n); return n; }
  function furnish(g) {
    handle(drawer, [0, -0.05, 0.03]); handle(low, [0, -0.05, 0.02]); handle(left, [0.39, -0.05, 0.3], 0.08); handle(right, [-0.39, -0.05, 0.3], 0.08);
    const lever = node(null, null, { joint: 'rotary', axis: 'x', min: 0, max: 38, name: 'handle', feel: 'lever_handle', mat: 'metal' }, [-0.045, 0.82, 1.0]), l = new THREE.Mesh(new THREE.CapsuleGeometry(0.009, 0.1, 4, 12), named('t_brass')); l.rotation.x = Math.PI / 2; toThree([0, -0.06, 0], l.position); lever.add(l, cyl(0.009, 0.05, 't_brass', [0.02, 0, 0])); door.add(lever);
    // loose things
    const mug = [[0, 0], [0.036, 0], [0.041, 0.004], [0.042, 0.09], [0.0405, 0.0935], [0.0385, 0.09], [0.0375, 0.008], [0, 0.007]], plate = [[0, 0.004], [0.07, 0.004], [0.075, 0], [0.085, 0.002], [0.13, 0.017], [0.132, 0.02], [0.128, 0.02], [0.085, 0.007], [0, 0.007]], tumbler = [[0, 0], [0.032, 0], [0.034, 0.003], [0.039, 0.12], [0.0378, 0.121], [0.0355, 0.118], [0.031, 0.012], [0, 0.011]];
    const mugMesh = () => { const m = lathe(mug, 't_ceramic'), h = new THREE.Mesh(new THREE.TorusGeometry(0.026, 0.005, 10, 24, Math.PI), named('t_ceramic')); h.rotation.z = -Math.PI / 2; h.position.set(0.04, 0.047, 0); m.add(h); return m; };
    for (const [i, x, y] of [[1, 2.3, 1.62], [2, 1.62, 1.3], [3, 2.5, 3.95]]) prop(g, `mug_${i}`, 'synthetic/mug', { mass: 0.34, mat: 'ceramic', collider: 'hull', breakable: true, name: 'mug' }, [x, y, i === 3 ? 0.9405 : 0.7405], mugMesh());
    for (let i = 0; i < 5; i++) prop(g, `plate_${i + 1}`, 'synthetic/plate', { mass: 0.55, mat: 'ceramic', collider: 'hull', breakable: true, name: 'plate' }, [3.25, 3.95, 0.5005 + i * 0.0085], lathe(plate, 't_ceramic', 56));
    for (let i = 0; i < 4; i++) prop(g, `tumbler_${i + 1}`, 'synthetic/tumbler', { mass: 0.22, mat: 'glass', collider: 'cylinder', breakable: true, name: 'glass' }, [2.0 + i * 0.11, 4.05 + (i % 2) * 0.05, 0.9405], lathe(tumbler, 't_glass'));
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.06, 40, 28), named('t_rubber')); prop(g, 'ball', 'synthetic/ball', { mass: 0.12, mat: 'rubber', collider: 'sphere', name: 'ball' }, [1.2, 3.0, 0.0605], ball);
    const tones = ['t_blue', 't_rust', 't_green', 't_linen', 't_black', 't_blue', 't_linen', 't_rust', 't_green']; let x = 3.5; tones.forEach((m, i) => { const w = 0.022 + ((i * 7) % 5) * 0.005, h = 0.2 + ((i * 3) % 4) * 0.02; prop(g, `book_${i + 1}`, 'synthetic/book', { mass: 0.4, mat: 'paper', collider: 'box', name: 'book' }, [x + w / 2, 0.22, 1.3305 + h / 2], boxMesh([w, 0.15, h], m)); x += w + 0.001; });
    for (let i = 0; i < 6; i++) { const f = boxMesh([0.018, 0.17, 0.003], 't_steel'); prop(g, `fork_${i + 1}`, 'synthetic/fork', { mass: 0.045, mat: 'metal', collider: 'box', name: 'fork' }, [2.1 + i * 0.05, 3.98, 0.5945], f); }
    prop(g, 'cushion', 'synthetic/cushion', { mass: 0.5, mat: 'fabric', collider: 'box', name: 'cushion' }, [4.3, 1.0, 0.0705], boxMesh([0.45, 0.45, 0.14], 't_linen'));
    // ?crowd=3000: many more things on racks along the wall, to measure what a full house costs
    const crowd = +sys.params.get('crowd') || 0, kinds = [['mug', mugMesh(), 0.34, 'ceramic', 'hull'], ['plate', lathe(plate, 't_ceramic', 56), 0.55, 'ceramic', 'hull'], ['book', boxMesh([0.03, 0.15, 0.22], 't_blue'), 0.4, 'paper', 'box'], ['book', boxMesh([0.03, 0.15, 0.22], 't_rust'), 0.4, 'paper', 'box'], ['fork', boxMesh([0.018, 0.17, 0.003], 't_steel'), 0.045, 'metal', 'box']];
    for (let i = 0; i < crowd; i++) { const [name, m, mass, mat, collider] = kinds[i % kinds.length]; prop(g, `crowd_${i}`, `synthetic/${name}`, { mass, mat, collider, name }, [0.4 + ((i * 0.145) % 4.6), 0.45 + (Math.floor(i / 32) % 5) * 0.2, 0.12 + Math.floor(i / 160) * 0.12], m.clone(true)); }
    // lamp over the table with its light group, switch beside the door
    const lamp = node('pendant', 'synthetic/pendant', null, [LAMP.x, -LAMP.z, LAMP.y]), shade = new THREE.Mesh(new THREE.SphereGeometry(0.11, 40, 24), named('t_shade')), light = node(null, null, { light: { group: 'test_main', type: 'point', watts: LAMP_LED, kelvin: 2900 } }, [0, 0, 0]); lamp.add(shade, light, cyl(0.004, 0.5, 't_brass', [0, 0, 0.36])); g.add(lamp);
    const sw = node('switch_test', 'synthetic/switch', null, [5.135, 2.3, 1.15]), rocker = node(null, null, { joint: 'toggle', axis: 'y', min: -8, max: 8, name: 'light switch', feel: 'switch', light: 'test_main', mat: 'plastic' }, [-0.006, 0, 0]); rocker.add(boxMesh([0.008, 0.032, 0.062], 't_trim')); sw.add(boxMesh([0.005, 0.075, 0.12], 't_trim'), rocker); col(rocker, [0, 0, 0], [0.02, 0.04, 0.07]); g.add(sw);
    const tv = node('screen_test', 'synthetic/screen', null, [0.13, 0.62, 1.45]), pic = new THREE.Mesh(new THREE.PlaneGeometry(0.76, 0.44), named('t_screen')); pic.geometry.attributes.uv.array.forEach((v, i, a) => { if (i % 2) a[i] = 1 - v; }); pic.rotation.y = Math.PI / 2; pic.position.x = 0.0215; tv.add(boxMesh([0.04, 0.8, 0.48], 't_black'), pic); g.add(tv);
    const mir = node('mirror_test', 'synthetic/mirror', null, [1.3, T + 0.02, 1.45]), glass = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.9), named('t_mirror')); glass.rotation.y = Math.PI; glass.position.z = -0.0165; mir.add(boxMesh([0.66, 0.03, 0.96], 't_brass'), glass); g.add(mir);
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(1.95, 1.35), named('t_glass')); pane.rotation.y = Math.PI / 2; toThree([0, 2.2, 1.6], pane.position); const win = node('window_test', 'synthetic/window'); win.add(pane); g.add(win); col(win, [0, 2.2, 1.6], [0.02, 2, 1.4]);
  }
  function hall(g) { for (let i = 0; i < 3; i++) prop(g, `box_${i + 1}`, 'synthetic/box', { mass: 0.6, mat: 'cardboard', collider: 'box', name: 'box' }, [7.52, 0.9 + i * 0.35, 0.8 + 0.1005], boxMesh([0.24, 0.24, 0.2], ['t_rust', 't_blue', 't_linen'][i])); }
  function outside() {
    const g = new THREE.Group(), n = node('ground', 'synthetic/ground'); n.add(meshOf(quads([4, -0.3, -2], [80, 0.2, 80]), null, 't_grass')); col(n, [4, 2, -0.3], [80, 80, 0.2]); g.add(n);
    for (let i = 0; i < 9; i++) { const h = 2.5 + (i % 3), b = node(`far_${i}`, 'synthetic/far'); b.add(boxMesh([1.6, 1.6, h], i % 2 ? 't_green' : 't_wall', [-9 - (i % 4) * 2.5, -6 + i * 2.1, h / 2 - 0.2])); g.add(b); }
    return { group: g, volume: null, lm: null };
  }

  const plan = new Plan(new Map(Object.entries(ROOMS).map(([id, r]) => [id, { id, level: 'f1', boxes: [new THREE.Box3(new THREE.Vector3(r.x[0], -0.2, -r.y[1]), new THREE.Vector3(r.x[1], H + 0.2, -r.y[0]))] }])), [
    { id: 'door_test', a: R, b: L, points: [[5.2, 2.6, 0], [5.2, 3.5, 0], [5.2, 3.5, 2.1], [5.2, 2.6, 2.1]].map((p) => toThree(p)), door: 'door_test', solid: true },
    { id: 'win_test', a: R, b: OUTSIDE, points: [[0, 1.2, 0.9], [0, 3.2, 0.9], [0, 3.2, 2.3], [0, 1.2, 2.3]].map((p) => toThree(p)) }, { id: 'win_hall', a: L, b: OUTSIDE, points: [[6, 4.4, 1], [7.2, 4.4, 1], [7.2, 4.4, 2.2], [6, 4.4, 2.2]].map((p) => toThree(p)) },
  ]);
  return { build, baked, plan, materials: MATERIALS, toSun: SUN, manifest: { lampScale: LAMP_SCALE, rooms: [{ id: R, level: 'f1' }, { id: L, level: 'f1' }, { id: 'ext_test', level: 'ext' }], spawn: { position: [4.4, 0.8, 0], target: [1.4, 3.2, 1.1], eye: true, room: R } } };
}

/** Oak planks painted on canvases, so that tiling, normal maps and ORM maps are exercised without files. */
function canvasTextures(sys) {
  const W = 512, HH = 768, mk = () => { const c = document.createElement('canvas'); c.width = W; c.height = HH; return c; }, col = mk(), nrm = mk(), orm = mk(), a = col.getContext('2d'), b = nrm.getContext('2d'), c = orm.getContext('2d');
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647; b.fillStyle = 'rgb(128,128,255)'; b.fillRect(0, 0, W, HH); c.fillStyle = 'rgb(255,128,0)'; c.fillRect(0, 0, W, HH); const n = 6, w = W / n;
  for (let i = 0; i < n; i++) {
    const cut = rnd() * HH; for (const [y0, y1] of [[cut - HH, cut], [cut, cut + HH]]) {
      const v = 0.92 + rnd() * 0.16; a.fillStyle = `rgb(${200 * v},${168 * v},${128 * v})`; a.fillRect(i * w, y0, w, y1 - y0);
      for (let k = 0; k < 70; k++) { const x = i * w + rnd() * w, q = 0.02 + rnd() * 0.07; a.strokeStyle = `rgba(112,78,46,${q})`; a.lineWidth = 0.5 + rnd() * 1.6; a.beginPath(); a.moveTo(x, y0); a.bezierCurveTo(x + rnd() * 6 - 3, y0 + HH * 0.3, x + rnd() * 6 - 3, y0 + HH * 0.6, x, y1); a.stroke(); c.strokeStyle = `rgba(255,${90 + rnd() * 110},0,0.25)`; c.lineWidth = a.lineWidth; c.beginPath(); c.moveTo(x, y0); c.lineTo(x, y1); c.stroke(); }
      a.fillStyle = 'rgba(60,40,24,.55)'; a.fillRect(i * w, y0 - 1, w, 2); b.fillStyle = 'rgb(128,86,240)'; b.fillRect(i * w, y0 - 1.5, w, 1.5); b.fillStyle = 'rgb(128,170,240)'; b.fillRect(i * w, y0, w, 1.5);
    }
    a.fillStyle = 'rgba(60,40,24,.5)'; a.fillRect(i * w - 0.8, 0, 1.6, HH); b.fillStyle = 'rgb(172,128,240)'; b.fillRect(i * w - 1.5, 0, 1.5, HH); b.fillStyle = 'rgb(84,128,240)'; b.fillRect(i * w, 0, 1.5, HH); c.fillStyle = 'rgb(150,170,0)'; c.fillRect(i * w - 1, 0, 2, HH);
  }
  const tex = sys.world.textures; for (const [name, cv] of [['planks', col], ['planks_n', nrm], ['planks_o', orm]]) tex.provide(`canvas:${name}`, cv);
}
