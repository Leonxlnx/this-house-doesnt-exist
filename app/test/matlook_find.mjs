// Where is a material in the built rooms? Reads build/rooms/*.glb without a browser.
//   node app/test/matlook_find.mjs f1_living liv_linen,liv_leather [cells]     biggest patches: centre, facing, area (Blender metres)
//   node app/test/matlook_find.mjs f1_kitchen                                  all materials with their area, largest first
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), req = createRequire(path.join(ROOT, 'app/package.json'));
const { MeshoptDecoder } = await import(pathToFileURL(req.resolve('meshoptimizer')).href);
const T = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
const norm = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535, 5125: 1, 5126: 1 };

export async function load(room) {
  await MeshoptDecoder.ready; const b = fs.readFileSync(path.join(ROOT, 'build/rooms', `${room}.glb`)), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n), views = new Map();
  const view = (i) => { if (views.has(i)) return views.get(i); const v = j.bufferViews[i], m = v.extensions?.EXT_meshopt_compression; let out; if (m) { out = new Uint8Array(m.count * m.byteStride); MeshoptDecoder.decodeGltfBuffer(out, m.count, m.byteStride, new Uint8Array(bin.subarray(m.byteOffset ?? 0, (m.byteOffset ?? 0) + m.byteLength)), m.mode, m.filter); out.stride = m.byteStride; } else { out = new Uint8Array(bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)); out.stride = v.byteStride; } views.set(i, out); return out; };
  const read = (i) => { const a = j.accessors[i], v = view(a.bufferView), C = T[a.componentType], k = N[a.type], st = v.stride || k * C.BYTES_PER_ELEMENT, out = new Float32Array(a.count * k), dv = new DataView(v.buffer, v.byteOffset + (a.byteOffset ?? 0)), bs = C.BYTES_PER_ELEMENT, get = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType]; for (let q = 0; q < a.count; q++) for (let c = 0; c < k; c++) out[q * k + c] = dv[get](q * st + c * bs, true) / (a.normalized ? norm[a.componentType] : 1); return out; };
  const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  const local = (x) => { if (x.matrix) return x.matrix; const [tx, ty, tz] = x.translation ?? [0, 0, 0], [a, b2, c, d] = x.rotation ?? [0, 0, 0, 1], [sx, sy, sz] = x.scale ?? [1, 1, 1]; return [(1 - 2 * (b2 * b2 + c * c)) * sx, 2 * (a * b2 + c * d) * sx, 2 * (a * c - b2 * d) * sx, 0, 2 * (a * b2 - c * d) * sy, (1 - 2 * (a * a + c * c)) * sy, 2 * (b2 * c + a * d) * sy, 0, 2 * (a * c + b2 * d) * sz, 2 * (b2 * c - a * d) * sz, (1 - 2 * (a * a + b2 * b2)) * sz, 0, tx, ty, tz, 1]; };
  const tris = []; const walk = (i, m, id) => {
    const x = j.nodes[i], w = mul(m, local(x)), name = x.extras?.id ?? id;
    if (x.mesh !== undefined && !/^col_/.test(x.name ?? '')) for (const p of j.meshes[x.mesh].primitives) {
      const P = read(p.attributes.POSITION), I = p.indices !== undefined ? read(p.indices) : Float32Array.from({ length: P.length / 3 }, (_, q) => q), mat = j.materials[p.material]?.name, V = new Float32Array(P.length);
      for (let q = 0; q < P.length; q += 3) { const [a, b3, c] = [P[q], P[q + 1], P[q + 2]]; const X = w[0] * a + w[4] * b3 + w[8] * c + w[12], Y = w[1] * a + w[5] * b3 + w[9] * c + w[13], Z = w[2] * a + w[6] * b3 + w[10] * c + w[14]; V[q] = X; V[q + 1] = -Z; V[q + 2] = Y; }
      tris.push({ mat, V, I, id: name, node: x.name });
    }
    for (const c of x.children ?? []) walk(c, w, name);
  };
  const id4 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; for (const r of j.scenes[j.scene ?? 0].nodes) walk(r, id4, null); return tris;
}
/** Patches of one material: triangles collected in cells of 0.4 m and by facing. */
export function patches(tris, mat, cell = 0.4) {
  const m = new Map(); let total = 0;
  for (const t of tris) if (t.mat === mat) for (let q = 0; q < t.I.length; q += 3) {
    const [a, b, c] = [t.I[q] * 3, t.I[q + 1] * 3, t.I[q + 2] * 3], V = t.V, u = [V[b] - V[a], V[b + 1] - V[a + 1], V[b + 2] - V[a + 2]], v = [V[c] - V[a], V[c + 1] - V[a + 1], V[c + 2] - V[a + 2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], A = Math.hypot(...n) / 2; if (!A) continue; total += A;
    const C = [0, 1, 2].map((k) => (V[a + k] + V[b + k] + V[c + k]) / 3), f = [0, 1, 2].map((k) => Math.round(n[k] / (2 * A))), key = C.map((x) => Math.floor(x / cell)).join() + f.join(); let e = m.get(key); if (!e) m.set(key, (e = { A: 0, c: [0, 0, 0], f, ids: new Set() })); e.A += A; for (let k = 0; k < 3; k++) e.c[k] += C[k] * A; e.ids.add(t.id ?? t.node);
  }
  return { total, list: [...m.values()].map((e) => ({ ...e, c: e.c.map((x) => +(x / e.A).toFixed(2)) })).sort((a, b) => b.A - a.A) };
}
if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const [room, names, n = 5] = process.argv.slice(2), t = await load(room);
  if (!names) { const s = new Map(); for (const m of new Set(t.map((x) => x.mat))) s.set(m, patches(t, m).total); console.log([...s].sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v.toFixed(2)}`).join('\n')); }
  else for (const m of names.split(',')) { const p = patches(t, m); console.log(`${m}: ${p.total.toFixed(2)} m2`); for (const e of p.list.slice(0, +n)) console.log(`   at ${e.c.join(', ')}  facing ${e.f.join(' ')}  ${e.A.toFixed(3)} m2  ${[...e.ids].slice(0, 2).join(' ')}`); }
}
