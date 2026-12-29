// What is worked out from meshes (hulls, hollow dishes, extents) is kept: a hundred books, nineteen doors and six burner knobs share their
// geometry, also across rooms. The key says what was made, from which vertices, and where they are in the frame of the part.
//
// The pack step can do all of this in advance (pack_shapes.mjs): then a room brings its shapes as plain data in the extras of its scene,
// `learn` takes them in, and nothing has to be computed in the browser. Data of another VERSION is ignored, a shape that is not in it is made here.
import * as THREE from 'three';

/** Count up when the result of any function in shapes.js, convex.js or vessel.js changes: packed shapes of older versions are then not used. */
export const VERSION = 3;
const store = new Map(), packed = new Map(), marks = new WeakMap();
let used = null;

const mix = (h, w) => { h[0] = Math.imul(h[0] ^ w, 2654435761); h[1] = Math.imul(h[1] ^ w, 1597334677); h[0] ^= h[0] >>> 15; h[1] ^= h[1] >>> 13; };
const text = (h) => { let a = Math.imul(h[0] ^ (h[0] >>> 16), 2246822507) ^ Math.imul(h[1] ^ (h[1] >>> 13), 3266489909), b = Math.imul(h[1] ^ (h[1] >>> 16), 2246822507) ^ Math.imul(h[0] ^ (h[0] >>> 13), 3266489909); a >>>= 0; b >>>= 0; return a.toString(36) + '.' + b.toString(36); };

/** {id: the same text for the same vertices, whatever file they came from, far: the largest coordinate}. Of a very dense mesh only some of the numbers are read. */
function mark(g) {
  let m = marks.get(g), far = 1e-6; if (m) return m; const a = g.attributes.position, h = [0xdeadbeef, 0x41c6ce57]; mix(h, a.count); mix(h, g.index?.count ?? 0);
  if (a.array instanceof Float32Array && !a.isInterleavedBufferAttribute && a.itemSize === 3) { const f = a.array, w = new Uint32Array(f.buffer, f.byteOffset, a.count * 3); let step = Math.ceil(w.length / 12000); if (step % 3 === 0) step++; for (let i = 0; i < w.length; i += step) { mix(h, w[i]); far = Math.max(far, Math.abs(f[i])); } }
  else { const f = new Float32Array(3), w = new Uint32Array(f.buffer); for (let i = 0; i < a.count; i++) { f[0] = a.getX(i); f[1] = a.getY(i); f[2] = a.getZ(i); mix(h, w[0]); mix(h, w[1]); mix(h, w[2]); far = Math.max(far, Math.abs(f[0]), Math.abs(f[1]), Math.abs(f[2])); } }
  marks.set(g, (m = { id: text(h), far })); return m;
}

/** Meshes and where they are in the frame `inv` (inverse pose of the part). Taken once, so that nothing changes while a shape is made in pieces. */
export const relative = (meshes, inv) => meshes.map((m) => ({ g: m.geometry, m: new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld) }));
/** Shapes are the same when no vertex lies more than about 0.1 mm elsewhere: turn and scale count as much as the mesh is large (a file in millimetres has a scale of 0.001). */
function keyOf(kind, rel) {
  let s = kind; for (const { g, m } of rel) { const { id, far } = mark(g), e = m.elements; s += '|' + id; for (let i = 0; i < 16; i++) s += ',' + Math.round(e[i] * (i < 12 ? far : 1) * 1e4); }
  const h = [0x9e3779b9, 0x85ebca6b]; for (let i = 0; i < s.length; i++) mix(h, s.charCodeAt(i)); return text(h);
}

/** The value of `make` (a generator function), from the store when the same meshes were there before. Values are {parts, b, far}, shared by everybody: do not change them. */
export function* kept(R, kind, rel, make) {
  const key = keyOf(kind, rel); let v = store.get(key);
  if (!v) { const p = packed.get(key); if (p) { v = revive(R, p); packed.delete(key); } else v = yield* make(rel); store.set(key, v); }
  used?.set(key, v); return v;
}

// ------------------------------------------------------------------------------------------------ plain data
const b64 = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]); return btoa(s); };
const bytes = (t) => { const s = atob(t), u = new Uint8Array(s.length); for (let i = 0; i < u.length; i++) u[i] = s.charCodeAt(i); return u.buffer; };
const xyz = (v) => [v.x, v.y, v.z], obj = ([x, y, z]) => ({ x, y, z });

/** Hulls keep their exact corners (32 bit floats, base64). Twelve equal wedges of a dish are written once. */
function plain(R, v) {
  const seen = new Map(), out = { ...(v.b ? { b: [...v.b.min, ...v.b.max] } : {}), ...(v.far !== undefined ? { far: v.far } : {}), s: [], p: [] };
  for (const { shape: s, pos, rot, vol } of v.parts) {
    if (!seen.has(s)) {
      seen.set(s, out.s.length); const T = R.ShapeType;
      if (s.type === T.ConvexPolyhedron) out.s.push({ v: b64(Float32Array.from(s.vertices)), ...(s.indices ? { i: b64(Uint16Array.from(s.indices)) } : {}) });
      else if (s.type === T.Cuboid) out.s.push({ box: xyz(s.halfExtents) }); else if (s.type === T.Ball) out.s.push({ ball: s.radius });
      else if (s.type === T.Cylinder) out.s.push({ cyl: [s.halfHeight, s.radius] }); else if (s.type === T.Capsule) out.s.push({ cap: [s.halfHeight, s.radius] }); else throw new Error(`shape type ${s.type} cannot be packed`);
    }
    out.p.push([seen.get(s), vol, ...(pos.x || pos.y || pos.z || rot.w !== 1 ? xyz(pos) : []), ...(rot.w !== 1 ? [rot.x, rot.y, rot.z, rot.w] : [])]);
  }
  return out;
}
function revive(R, d) {
  const shapes = d.s.map((s) => (s.v ? new R.ConvexPolyhedron(new Float32Array(bytes(s.v)), s.i ? Uint32Array.from(new Uint16Array(bytes(s.i))) : null) : s.box ? new R.Cuboid(...s.box) : s.ball ? new R.Ball(s.ball) : s.cyl ? new R.Cylinder(...s.cyl) : new R.Capsule(...s.cap)));
  const v = { parts: d.p.map(([i, vol, x = 0, y = 0, z = 0, a = 0, b = 0, c = 0, w = 1]) => ({ shape: shapes[i], pos: { x, y, z }, rot: { x: a, y: b, z: c, w }, vol })) };
  if (d.b) { const min = d.b.slice(0, 3), max = d.b.slice(3); v.b = extent(min, max); } if (d.far !== undefined) v.far = d.far; return v;
}
/** Box from its corners: c = middle, h = half the size. */
export const extent = (min, max) => ({ min, max, c: min.map((v, k) => (v + max[k]) / 2), h: min.map((v, k) => Math.max((max[k] - v) / 2, 0.0005)) });

/** Takes in what the pack step prepared (userData.shapes of a loaded room). */
export function learn(data) { if (data?.v !== VERSION || !data.shapes) return 0; let n = 0; for (const k in data.shapes) if (!store.has(k) && !packed.has(k)) { packed.set(k, data.shapes[k]); n++; } return n; }
/** For the pack step: notes every shape that is asked for while fn runs, and returns them as plain data. */
export function record(R, fn) { used = new Map(); try { fn(); return { v: VERSION, shapes: Object.fromEntries([...used].map(([k, v]) => [k, plain(R, v)])) }; } finally { used = null; } }
export const storeSize = () => ({ made: store.size, packed: packed.size });
