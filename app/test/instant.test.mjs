// The small house of the first second: the files of app/instant.mjs, their reader in src/world/instant_worker.js and what src/world/instant.js promises. Without a browser, about 10 s.
//   node --test app/test/instant.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url';
import { photos, room, sun, unzip } from '../src/world/instant_worker.js'; import * as tool from '../instant.mjs'; import { createInstant, LOOKS } from '../src/world/instant.js'; import { LOOK } from '../src/render/config.js'; import { caster, REACH } from '../instant_shade.mjs'; import { SKY } from '../instant_photos.mjs';

const B = fileURLToPath(new URL('../../build/instant/', import.meta.url)), index = fs.existsSync(`${B}index.json`) ? JSON.parse(fs.readFileSync(`${B}index.json`)) : null, skip = index ? false : 'build/instant has not been made: node app/instant.mjs';
const whole = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), bytes = (f) => whole(fs.readFileSync(path.join(B, f))), open = (f) => whole(zlib.gunzipSync(fs.readFileSync(path.join(B, f))));      // unzip() of the page goes through a stream: 20 s for one room in node on a full machine, this way 0.03 s

test('numbers come back as they were taken apart', () => {
  const a = Uint16Array.from({ length: 4000 }, (_, i) => (i * 7919 + (i % 13) * 40000) & 65535), p = tool.planes(a, 10), head = { min: [0, 0, 0], span: [1, 1, 1], solid: 3, things: 0, cut: 0, corners: 400, parts: { vertices: [0, p.length, 400], index: [p.length, 6, 3, 2], table: [p.length + 6, 48, 1] } }, j = Buffer.from(JSON.stringify(head)), pre = Buffer.alloc(8); pre.write('HIN1', 0, 'latin1'); pre.writeUInt32LE(j.length, 4);
  const f = Buffer.concat([pre, j, p, tool.planes(Uint16Array.from([0, 1, 2]), 1), Buffer.alloc(48)]), r = room(f.buffer.slice(f.byteOffset, f.byteOffset + f.length)); assert.deepEqual(r.vertices, a); assert.deepEqual([...r.index], [0, 1, 2]); assert.equal(r.materials, 1);
});

test('a picture becomes blocks of 4 x 4 and the holes of leaves stay holes', () => {
  const S = 8, f = new Float32Array(S * S * 4); for (let i = 0; i < S * S; i++) { const x = i % S; f.set([0.5, 0.25, 0.1, x < 4 ? 0 : 255], i * 4); } const b = tool.encodeBC1(f, S, true); assert.equal(b.length, 32);
  assert.equal(b.readUInt32LE(4), 0xffffffff, 'left block: nothing but holes'); assert.ok(b.readUInt16LE(0) <= b.readUInt16LE(2), 'with holes the first colour is the smaller one'); const c = b.readUInt16LE(8), r = ((c >> 11) * 255) / 31, g = (((c >> 5) & 63) * 255) / 63; assert.ok(Math.abs(r - 188) < 9 && Math.abs(g - 137) < 6, `colour ${r} ${g}`);
});

test('what stands behind a wall is not seen, what stands before it is', () => {
  const quad = (z, s) => [-s, -s, z, s, -s, z, s, s, z, -s, s, z], pos = Float32Array.from([...quad(-2, 3), ...quad(-3, 1), ...quad(-1, 0.2)]), idx = new Uint32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7, 8, 9, 10, 8, 10, 11]), h = tool.look(pos, idx, [[0, 0, 0]], 64);
  assert.ok(h[0] > 0 && h[1] > 0, 'the wall'); assert.equal(h[2] + h[3], 0, 'behind the wall'); assert.ok(h[4] + h[5] > 0, 'before it');
});

test('the look is that of the engine: a number changed in render/config.js belongs into LOOKS of world/instant.js too, or one sees the change to the real house', () => {
  for (const [k, v] of Object.entries(LOOKS)) assert.equal(v, k === 'maxExposure' ? LOOK.maxExposureDay : LOOK[k], k);
});

test('soft shadow: under a table less light, beside it all of it, and only as far as it reaches', () => {
  const box = (x, y, z, s) => [[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]].flatMap(([a, , c]) => [x + a * s, y, z + c * s]), pos = Float32Array.from([...box(0, 0, 0, 4), ...box(0, 0.1, 0, 0.5)]), idx = new Uint32Array([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7]), all = caster(pos, idx, new Float32Array([1, 1, 1, 1])), loose = caster(pos, idx, new Float32Array([0, 0, 1, 1]));
  assert.equal(loose.count, 2); assert.ok(loose.open(0, 0, 0, 0, 1, 0) < 0.35, 'under it'); const edge = loose.open(0.5, 0, 0, 0, 1, 0); assert.ok(edge > 0.4 && edge < 0.9, `at its edge ${edge}`); assert.equal(loose.open(0.5 + REACH + 0.02, 0, 0, 0, 1, 0), 1, 'beside it'); assert.equal(all.open(3, 0, 3, 0, 1, 0), 1, 'the floor does not shade itself'); assert.equal(loose.near([2, 0, 2], [3, 1, 3]), false); assert.ok(caster(pos, new Uint32Array([0, 2, 1, 0, 3, 2, 4, 6, 5, 4, 7, 6]), new Float32Array([0, 0, 1, 1])).open(0, 0.02, 0, 0, 1, 0) > 0.8, 'the inside of a thing (a jar, a seat) is no shadow'); assert.equal(caster(pos, idx, new Float32Array(4)).open(0, 0, 0, 0, 1, 0), 1, 'no loose things at all');
});

test('the page takes a file apart as the browser unzips it', { skip }, async () => { const small = Object.entries(index.rooms).sort((a, b) => a[1].bytes - b[1].bytes)[0][1], [a, b] = [new Uint8Array(await unzip(bytes(small.file))), new Uint8Array(open(small.file))]; assert.equal(a.length, b.length); assert.ok(Buffer.from(a.buffer).equals(Buffer.from(b.buffer))); });

test('every room of the list has its file, whole and in order', { skip }, async () => {
  const ids = Object.keys(index.rooms); assert.ok(ids.length >= 1); for (const id of [...index.start, ...index.next]) assert.ok(index.rooms[id], id); assert.equal(new Set([...index.start, ...index.next]).size, ids.length);
  for (const id of ids) {
    const e = index.rooms[id]; assert.equal(fs.statSync(path.join(B, e.file)).size, e.bytes, `${id}: bytes`); const r = room(open(e.file)), V = r.vertices; assert.equal(r.corners, V.length / 10, `${id}: corners`); const ix = r.wide ? new Uint32Array(r.index.buffer) : r.index; assert.equal(ix.length, r.solid + r.cut); let top = 0; for (const i of ix) if (i > top) top = i; assert.ok(top < r.corners, `${id}: index`);
    let m = 0, lit = 0; for (let i = 3; i < V.length; i += 10) { const k = V[i] & 16383; if (k > m) m = k; if (V[i] & 32768 && (V[i + 5] | V[i + 6])) lit++; } assert.ok(m < r.materials, `${id}: material`); assert.ok(lit > 0, `${id}: light in the corners`);
    for (const p of r.pictures) { let n = 0; for (let k = 0; k < p.levels; k++) n += ((p.size >> k) ** 2 / 2) * p.layers; assert.equal(p.data.length, n, `${id}: picture ${p.size}`); } if (r.light) assert.equal(r.light.data.length, r.light.w * r.light.h, `${id}: light map`); for (let k = 0; k < r.materials; k++) { const t = r.table.subarray(k * 12, k * 12 + 12); assert.ok(t.every(Number.isFinite), `${id}: table`); if (t[7] >= 0) { const S = [512, 256, 128][Math.floor(t[7] / 256)], p = r.pictures.find((x) => x.size === S); assert.ok(p && t[7] % 256 < p.layers, `${id}: picture of material ${k}`); } }
  }
});

test('small enough for the first second', { skip }, () => {
  const mb = (l) => l.reduce((n, id) => n + index.rooms[id].bytes, 0) / 1048576, all = mb(Object.keys(index.rooms)); assert.ok(mb(index.start) < 10, `start rooms ${mb(index.start).toFixed(1)} MB`); assert.ok(all < 40, `all rooms ${all.toFixed(1)} MB`); const t = index.start.reduce((n, id) => n + index.rooms[id].triangles, 0); assert.ok(t < 340000, `${t} triangles at the start`);
});

test('what the rooms mirror: a photograph for every room, windows bright, softer sizes keep the light', { skip: skip || !index?.photos }, () => {
  const P = index.photos, w = photos(open(P.file)), dome = P.sky ? P.sky[0] * P.sky[1] : 0; let one = 0; for (let k = 0; k < P.levels; k++) one += 6 * (P.size >> k) ** 2; assert.equal(w.length, one * P.list.length + dome); for (const id of Object.keys(index.rooms)) assert.equal(P.list.filter((p) => p.rooms.includes(id)).length, 1, id);
  const lum = (q) => { const s = 2 ** ((q >>> 27) - 24); return ((q & 511) * 0.2126 + ((q >>> 9) & 511) * 0.7152 + ((q >>> 18) & 511) * 0.0722) * s; }; P.list.forEach((p, i) => { let a = 0, top = 0, b = 0; const n = 6 * P.size ** 2, last = 6 * (P.size >> (P.levels - 1)) ** 2; for (let k = 0; k < n; k++) { const v = lum(w[i * one + k]); a += v / n; if (v > top) top = v; } for (let k = 0; k < last; k++) b += lum(w[(i + 1) * one - last + k]) / last; assert.ok(a > 1e-5 && top > a, `${p.rooms}: ${a}`); assert.ok(b > a * 0.4 && b < a * 2.5, `${p.rooms}: ${a} becomes ${b}`); if (p.beside) for (const id of p.beside.rooms) assert.ok(id === null || P.list.some((x) => x.rooms.includes(id) && x.box.join() === p.box.join()), `${p.rooms} beside ${id}`); });
  if (dome) { assert.deepEqual(P.sky, SKY); const s = w.subarray(w.length - dome); let blue = 0; for (const q of s) if (((q >>> 18) & 511) > (q & 511) * 1.2) blue++; assert.ok(blue > dome * 0.2, `blue sky at ${blue} of ${dome} points`); }
});

test('the sun: the garden is lit, the floor of the foyer behind the front door is not', { skip: skip || !index?.sun }, () => {
  const S = index.sun, d = sun(open(S.file), S.frames.map((f) => f.size)); assert.equal(d.length, 2);
  const free = (p, F, a) => { const dot = (q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2], u = Math.floor(((dot(F.x) - F.lo[0]) / (F.hi[0] - F.lo[0])) * F.size), v = Math.floor(((dot(F.y) - F.lo[1]) / (F.hi[1] - F.lo[1])) * F.size), z = ((dot(F.d) - S.deep[0]) / (S.deep[1] - S.deep[0])) * 65535; return a[v * F.size + u] < z + 40; };
  assert.equal(free([5.8, 0.02, -4], S.frames[0], d[0]), false, 'middle of the house'); let lit = 0; for (let x = 2; x < 20; x++) for (let y = 18; y < 28; y++) if (free([x, 1.2, -y], S.frames[1], d[1])) lit++; assert.ok(lit > 40, `garden: ${lit} of 180 places have sun`);
});

/** A context that only counts. */
function paper(attributes = { depth: true }) {
  const calls = {}, made = { texture: 0, buffer: 0, array: 0 }, consts = new Map(), gl = new Proxy({ getContextAttributes: () => attributes, getExtension: (n) => (/parallel/.test(n) ? { COMPLETION_STATUS_KHR: 1 } : /s3tc/.test(n) ? { COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT: 2 } : /bptc/.test(n) ? { COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT: 3 } : /aniso/.test(n) ? { TEXTURE_MAX_ANISOTROPY_EXT: 4 } : {}), getProgramParameter: (p, q) => (q === gl.ACTIVE_UNIFORMS ? 0 : true), createTexture: () => { made.texture++; return {}; }, deleteTexture: (t) => { if (t) made.texture--; }, createBuffer: () => { made.buffer++; return {}; }, deleteBuffer: (b) => { if (b) made.buffer--; }, createVertexArray: () => { made.array++; return {}; }, deleteVertexArray: (b) => { if (b) made.array--; }, drawingBufferWidth: 320, drawingBufferHeight: 180, }, {
    get(o, k) { if (k in o) return o[k]; if (/^[A-Z0-9_]+$/.test(k)) { if (!consts.has(k)) consts.set(k, 1000 + consts.size); return consts.get(k); } return (...a) => { calls[k] = (calls[k] ?? 0) + 1; void a; return /^(create|fence|getUniform)/.test(k) ? {} : null; }; } }); return { gl, calls, made };
}
test('rooms come, are drawn once each, fade and give everything back', { skip }, async () => {
  const before = globalThis.fetch; globalThis.fetch = async (u) => { const f = String(u).split('?')[0].split('/').pop(); return { ok: fs.existsSync(B + f), status: 404, json: async () => JSON.parse(fs.readFileSync(B + f)), arrayBuffer: async () => (f.endsWith('.bin') ? open(f) : bytes(f)) }; };
  try {
    const { gl, calls, made } = paper(), said = [], I = createInstant({ gl, report: (w, e) => said.push(`${w}: ${e.message}`) }), eye = [index.spawn?.position?.[0] ?? 5.8, 1.6, -1.2], P = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, -1, 0, 0, -0.1, 0]), V = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -eye[0], -eye[1], -eye[2], 1]); assert.equal(I.draw({ view: V, proj: P, eye }), 0, 'nothing there yet');
    await I.start(null, { rest: false }); for (const id of index.start) assert.ok(I.ready(id), id); const n = I.draw({ view: V, proj: P, eye, dt: 0.016 }); assert.ok(n >= 1 && n <= index.start.length, `${n} rooms`); assert.equal(I.stats.calls, n, 'one call per room'); assert.equal(calls.readPixels ?? 0, 0, 'nothing is ever read back from the card while somebody walks'); assert.equal(calls.getBufferSubData ?? 0, 0); assert.equal(calls.finish ?? 0, 0); assert.ok(calls.drawElements >= n);
    const id = index.start[0], t = made.texture; I.fade(id); for (let i = 0; i < 40; i++) I.draw({ view: V, proj: P, eye, dt: 0.016 }); assert.equal(I.ready(id), false, 'gone after its third of a second'); assert.ok(made.texture < t); await I.load('no_such_room'); assert.match(said.join(), /no_such_room/); I.dispose(); assert.equal(made.buffer, 0, 'buffers given back'); assert.equal(made.array, 0);
  } finally { globalThis.fetch = before; }
});
