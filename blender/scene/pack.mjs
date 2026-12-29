// Export stage: build/scene/<room>.json + .bin -> build/rooms/<room>.glb (meshopt compressed) and build/manifest.json.
// Plain node, no Blender:  node blender/scene/pack.mjs [--rooms a,b] [--force] [--plain]      (--plain: with all triangles, to see whether a hole comes from the thinning step; --rooms none: light maps and manifest,
// and the geometry of rooms whose new light is ready: a GLB and the maps that belong to it always change together)
// File conventions: app/README.md and app/src/core/README.md section 3.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { packLightmap } from '../../tools/lightmap_pack.mjs';
import { webFiles } from '../../tools/web_files.mjs';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const BUILD = path.join(ROOT, 'build'), SCENE = path.join(BUILD, 'scene'), VERSION = 2;
const need = createRequire(path.join(ROOT, 'app', 'package.json'));
const read = (f, def = null) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return def; } };
/** Renames over an existing file. Windows refuses that while somebody has it open: after three seconds it is written in place instead. */
function replace(from, to) {
  for (let i = 0; i < 300; i++) { try { fs.renameSync(from, to); return; } catch { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 200); } }
  fs.copyFileSync(from, to); fs.unlinkSync(from);
}
export function writeAtomic(f, data) { fs.mkdirSync(path.dirname(f), { recursive: true }); const t = `${f}.${process.pid}.tmp`; fs.writeFileSync(t, data); replace(t, f); }

// ------------------------------------------------------------------ GLB
/** Float positions and UVs keep their meaning (no node scaling), the exponential filter only drops bits nobody sees. */
const BITS = { pos: 19, uv: 17 };

/** Collision shapes, worked out here with the code of the page instead of in the browser (app/src/physics/pack_shapes.mjs). A room without them works too, it only takes longer to start. */
async function withShapes(id, g, log) { const { addShapes } = await import('../../app/src/physics/pack_shapes.mjs'); try { return await addShapes(g); } catch (e) { log(`${id}: no collision shapes in the file, ${e.message}`); return g; } }

/** Triangles nobody can see are taken out on the way to the app (cook/lanes/D/tools_diet/lighter.mjs: fixed surfaces move by 0.1 to 0.3 mm at most, the light maps stay valid; loose things go on until they are under their price; what lies behind shut fronts becomes nodes with extras.tuck, app/src/world/tucked.js hides them). build/scene keeps them all, for Cycles and for the next assembly. If that step fails, the room is packed as it is. */
const LANE = path.join(ROOT, 'cook', 'lanes', 'D'), THIN = path.join(LANE, 'tools_diet', 'lighter.mjs'), TUCK = true, WITH = [THIN, path.join(LANE, 'tools_diet', 'tucked.mjs'), path.join(LANE, 'tools_budget', 'lighten.mjs')];      // WITH: all that decides which triangles stay, for the stamp
export async function lighter(id, doc, bin, kinds, log, file = THIN) {
  try { const { thinScene } = await import(pathToFileURL(file).href), t = await thinScene(doc, bin, kinds, undefined, TUCK); log(`${id}: ${t.before} -> ${t.after} triangles`); return t; } catch (e) { log(`${id}: packed with all its triangles, ${e.message}`); return { doc, bin }; }
}

async function encoder() { const { MeshoptEncoder } = await import(pathToFileURL(need.resolve('meshoptimizer/encoder')).href); await MeshoptEncoder.ready; return MeshoptEncoder; }

export function glb(doc, bin, E) {
  const F = new Float32Array(bin.buffer, bin.byteOffset, bin.byteLength / 4), U = new Uint32Array(bin.buffer, bin.byteOffset, bin.byteLength / 4);
  const arr = (d) => (d.t === 'f32' ? F : U).subarray(d.o / 4, d.o / 4 + d.n * d.w);
  const json = { asset: { version: '2.0', generator: 'house pack.mjs' }, extensionsUsed: ['EXT_meshopt_compression', 'KHR_mesh_quantization'], extensionsRequired: ['EXT_meshopt_compression', 'KHR_mesh_quantization'], scene: 0, scenes: [{ nodes: [] }], nodes: [], meshes: [], materials: [], accessors: [], bufferViews: [], buffers: [] };
  const out = []; let size = 0, raw = 0; const mats = new Map();
  /** One compressed stream. The fallback buffer has only a size: every reader of these files knows the extension. */
  function view(data, count, stride, mode, filter, target) {
    const enc = E.encodeGltfBuffer(data, count, stride, mode); json.bufferViews.push({ buffer: 1, byteOffset: raw, byteLength: count * stride, ...(mode === 'ATTRIBUTES' ? { byteStride: stride } : {}), target, extensions: { EXT_meshopt_compression: { buffer: 0, byteOffset: size, byteLength: enc.byteLength, byteStride: stride, count, mode, ...(filter ? { filter } : {}) } } });
    out.push(enc); size += enc.byteLength; const pad = (4 - (size % 4)) % 4; if (pad) { out.push(new Uint8Array(pad)); size += pad; } raw += Math.ceil((count * stride) / 4) * 4; return json.bufferViews.length - 1;
  }
  const accessor = (a) => json.accessors.push(a) - 1, bytes = (a) => new Uint8Array(a.buffer, a.byteOffset, a.byteLength);
  const material = (n) => { if (!mats.has(n)) { mats.set(n, json.materials.length); json.materials.push({ name: n }); } return mats.get(n); };
  function primitive(p) {
    const n = p.pos.n, collider = p.mat === 'collider', idx = Uint32Array.from(arr(p.idx)), [remap, unique] = E.reorderMesh(idx, true, false);   // idx is rewritten in place
    const take = (d, w = d.w) => { const s = arr(d), o = new Float32Array(unique * w); for (let i = 0; i < n; i++) { const t = remap[i]; if (t !== 0xffffffff) for (let k = 0; k < d.w; k++) o[t * w + k] = s[i * d.w + k]; } return o; };
    const small = unique < 65536, ix = small ? Uint16Array.from(idx) : idx, attributes = {}, pos = take(p.pos), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    const fp = E.encodeFilterExp(pos, unique, 12, BITS.pos, 'SharedComponent'); for (let i = 0; i < pos.length; i++) { const k = i % 3; if (pos[i] < lo[k]) lo[k] = pos[i]; if (pos[i] > hi[k]) hi[k] = pos[i]; }
    attributes.POSITION = accessor({ bufferView: view(fp, unique, 12, 'ATTRIBUTES', 'EXPONENTIAL', 34962), componentType: 5126, count: unique, type: 'VEC3', min: lo, max: hi });
    if (!collider) {
      attributes.NORMAL = accessor({ bufferView: view(E.encodeFilterOct(take(p.nrm, 4), unique, 8, 12), unique, 8, 'ATTRIBUTES', 'OCTAHEDRAL', 34962), componentType: 5122, normalized: true, count: unique, type: 'VEC3' });
      attributes.TEXCOORD_0 = accessor({ bufferView: view(E.encodeFilterExp(take(p.uv), unique, 8, BITS.uv, 'SharedComponent'), unique, 8, 'ATTRIBUTES', 'EXPONENTIAL', 34962), componentType: 5126, count: unique, type: 'VEC2' });
      if (p.lm) { const l = take(p.lm), q = new Uint16Array(l.length); for (let i = 0; i < l.length; i++) q[i] = Math.round(Math.min(Math.max(l[i], 0), 1) * 65535); attributes.TEXCOORD_1 = accessor({ bufferView: view(bytes(q), unique, 4, 'ATTRIBUTES', null, 34962), componentType: 5123, normalized: true, count: unique, type: 'VEC2' }); }
    }
    const indices = accessor({ bufferView: view(bytes(ix), ix.length, small ? 2 : 4, 'TRIANGLES', null, 34963), componentType: small ? 5123 : 5125, count: ix.length, type: 'SCALAR' });
    return { attributes, indices, ...(collider ? {} : { material: material(p.mat) }) };
  }
  for (const m of doc.meshes) json.meshes.push({ name: m.name, primitives: m.prims.map(primitive), ...(m.extras ? { extras: m.extras } : {}) });
  doc.nodes.forEach((n, i) => {
    json.nodes.push({ name: n.name, ...(n.mesh !== undefined ? { mesh: n.mesh } : {}), ...(n.t ? { translation: n.t } : {}), ...(n.q ? { rotation: n.q } : {}), ...(n.s ? { scale: n.s } : {}), ...(n.extras ? { extras: n.extras } : {}) });
    if (n.parent === undefined) json.scenes[0].nodes.push(i); else (json.nodes[n.parent].children ??= []).push(i);
  });
  json.buffers.push({ byteLength: size }, { byteLength: raw, extensions: { EXT_meshopt_compression: { fallback: true } } });
  for (const k of ['materials', 'meshes', 'accessors', 'bufferViews']) if (!json[k].length) delete json[k];
  let js = Buffer.from(JSON.stringify(json)); js = Buffer.concat([js, Buffer.alloc((4 - (js.length % 4)) % 4, 0x20)]); const body = Buffer.concat(out);
  const head = Buffer.alloc(20), mid = Buffer.alloc(8); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + js.length + body.length, 8); head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4e4f534a, 16); mid.writeUInt32LE(body.length, 0); mid.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([head, js, mid, body]);
}

// ------------------------------------------------------------------ light maps
/** Light as real HDR for the card (BC6H, tools/lightmap_pack.mjs) from the float maps of bake.py. The PNGs next to them are only for looking.
 *  Every version has a name of its own: a page that is still open keeps its files, and no browser shows an old map from its cache. */
const NAMED = new Set();          // light files the manifest on disk still names: open pages ask for them until the new one is written, so they go with the pack after this one
function lightFile(id, group, m, log) {
  const npy = path.join(BUILD, 'lm', 'raw', `${id}_${group}.npy`), out = m.file.replace(/\.png$/, `.${[(m.key ?? '').slice(-12), m.spp ?? 0, m.finish ?? 0, ...(m.border ? [m.border] : [])].join('-')}.bc6`), to = path.join(BUILD, out), time = (p) => (fs.existsSync(p) ? fs.statSync(p).mtimeMs : 0);
  if (!time(npy)) return time(to) ? out : null;
  const mine = path.basename(m.file, '.png'); for (const x of fs.readdirSync(path.join(BUILD, 'lm'))) if (x.startsWith(`${mine}.`) && /\.bc6(\.gz)?$/.test(x) && x.replace(/\.gz$/, '') !== path.basename(out) && !NAMED.has(x.replace(/\.gz$/, '')) && Date.now() - time(path.join(BUILD, 'lm', x)) > 1800e3) { try { fs.unlinkSync(path.join(BUILD, 'lm', x)); } catch {} }
  if (time(to) < time(npy)) { const t = `${to}.${process.pid}.tmp`, r = packLightmap(npy, t); replace(t, to); log(`${out}: ${r.width} x ${r.height}, ${(r.bytes / 1048576).toFixed(1)} MB, ${(r.ms / 1000).toFixed(1)} s`); }
  return out;
}

// ------------------------------------------------------------------ manifest
/** Which rooms touch, from the openings and open sides of spec/house.json. */
export function neighbours(H) {
  const next = { garage: 3.0, f1: 3.1, f2: 6.19, f3: 11.2 }, links = {}, link = (a, b) => { if (a && b && a !== b) { (links[a] ??= new Set()).add(b); (links[b] ??= new Set()).add(a); } }, boxes = [];
  for (const r of H.rooms) { const f = H.levels[r.level].floor - 0.3; boxes.push({ id: r.id, x: r.x, y: r.y, z: [f, next[r.level]] }); if (r.void_above) boxes.push({ id: r.id, x: r.x, y: r.y, z: [3.1, 6.19] }); }
  const at = (x, y, z) => boxes.find((b) => x > b.x[0] && x < b.x[1] && y > b.y[0] && y < b.y[1] && z > b.z[0] && z < b.z[1])?.id ?? 'ext_house';
  for (const o of H.openings) { const w = H.walls.find((q) => q.id === o.wall), v = w.a[0] === w.b[0], z = (o.sill + o.head) / 2, d = 0.3; for (const m of [o.from + 0.2, (o.from + o.to) / 2, o.to - 0.2]) link(...(v ? [at(w.a[0] - d, m, z), at(w.a[0] + d, m, z)] : [at(m, w.a[1] - d, z), at(m, w.a[1] + d, z)])); }          // three places: a wide opening can lead into two rooms
  link('f1_kitchen', 'f1_dining'); link('f1_dining', 'f1_living'); link('f1_foyer', 'f2_hall'); link('f1_foyer', 'f3_loft');
  return Object.fromEntries(Object.entries(links).map(([k, v]) => [k, [...v]]));
}

/** The same choice as scenelib.sky_facts(): spec/sky.json first, else the numbers measured by the last Blender run. */
function skyFacts() {
  const s = read(path.join(ROOT, 'spec', 'sky.json')); if (!s || !fs.existsSync(path.join(ROOT, s.hdr))) return read(path.join(BUILD, 'sky.json'));
  return { hdr: path.join(ROOT, s.hdr), gain: s.skyIntensity ?? 1, turn: ((s.rotation ?? 0) * Math.PI) / 180, clip: 24, sun: s.sunColor.map((c) => c * s.sunIntensity), toSun: s.toSun, sh: s.sh };
}

/** Samples a map needs to count as final, and the most noise it may have left (ENOUGH, NOISE in bake.py). */
const FINAL = 128, NOISE = 0.03;
/** The garden as bake.py names it (its variable outside): a sheet over the hashes of all outdoor rooms. */
export function gardenNow(H) { const inside = new Set(H.rooms.map((r) => r.id)), hashes = fs.readdirSync(SCENE).filter((f) => f.endsWith('.blend')).map((f) => f.slice(0, -6)).filter((r) => !inside.has(r)).sort().map((r) => read(path.join(SCENE, `${r}.json`))?.hash).filter(Boolean); return crypto.createHash('sha1').update(`[${hashes.map((h) => JSON.stringify(h)).join(', ')}]`).digest('hex').slice(0, 16); }
/** What is wrong with the light of every room, in short words, by the same rules as summary() in bake.py. Old light on a changed room, or a room with another garden than its neighbour, is never final.
 *  sees: {room: rooms it sees}, as bake.py wrote it into build/lm/<room>.json; without that the rooms it touches. Never the outdoors: its maps know no garden. */
export function judge(rooms, states, garden, sees = {}) {
  const sky = (id) => states[id]?.sky, away = new Set(rooms.filter((r) => r.exterior).map((r) => r.id));
  for (const r of rooms) {
    if (r.exterior) continue; const maps = Object.values(states[r.id] ?? {}), why = [];
    if (!r.lightmaps) why.push('no light map');
    if (maps.some((m) => m.moved)) why.push('moved light'); if (sky(r.id) && sky(r.id).outside !== garden) why.push('older garden');
    const other = (sees[r.id] ?? r.portals).filter((q) => !away.has(q) && !/^ext/.test(q) && sky(q) && sky(r.id) && (sky(q).outside !== sky(r.id).outside || !!sky(q).moved !== !!sky(r.id).moved)); if (other.length) why.push(`other light than ${other.join(', ')}`);
    const spp = maps.length ? Math.min(...maps.map((m) => m.spp ?? 0)) : 0; if (maps.length && !maps.some((m) => m.moved) && spp < FINAL) why.push(`${spp} samples`);
    const noise = maps.length ? Math.max(...maps.map((m) => m.noise ?? 0)) : null; if (noise > NOISE) why.push(`noise ${(noise * 100).toFixed(1)} %`);
    r.light = { final: !why.length, spp, noise, ...(why.length ? { why } : {}) };
  }
}

const STAMPS = path.join(BUILD, 'rooms', 'stamps.json');        // {room: "scene hash|version of glb()|lightmap layout"} of the packed GLBs
export function manifest(log = console.log, wrong = []) {
  const stamps = read(STAMPS, {}), H = read(path.join(ROOT, 'spec', 'house.json')), sky = skyFacts(), near = neighbours(H), rooms = [], states = {}, sees = {};
  NAMED.clear(); for (const q of JSON.stringify(read(path.join(BUILD, 'manifest.json'), {})).match(/[^"/]+\.bc6/g) ?? []) NAMED.add(q);
  for (const f of fs.readdirSync(SCENE).filter((x) => /^\w+\.json$/.test(x)).sort()) try {
    const d = read(path.join(SCENE, f)); if (!d?.room || !fs.existsSync(path.join(BUILD, 'rooms', `${d.room}.glb`))) continue; const id = d.room, bake = read(path.join(BUILD, 'lm', `${id}.json`)), [hash, , layout = hash === d.hash ? d.bake : null] = (stamps[id] ?? '').split('|');
    const r = { id, level: H.rooms.find((q) => q.id === id)?.level ?? 'ext', aabb: d.aabb, glb: `rooms/${id}.glb`, portals: near[id] ?? [], v: hash || d.hash };
    // light only when it belongs to this atlas: after a change of the geometry the old maps would land on the wrong surfaces
    if (bake && bake.layout === layout) { const maps = Object.entries(bake.maps).map(([k, m]) => { try { return [k, lightFile(id, k, m, log)]; } catch (e) { wrong.push(`light map ${id} ${k}: ${e.message}`); return [k, null]; } }).filter(([, p]) => p), sky = maps.find(([k]) => k === 'sky'); if (maps.length) r.lightmaps = { ...(sky ? { sky: sky[1] } : {}), groups: Object.fromEntries(maps.filter(([k]) => k !== 'sky')) }; const old = maps.map(([k]) => k).filter((k) => bake.maps[k].moved); if (old.length) r.moved = old; if (maps.length) states[id] = Object.fromEntries(maps.map(([k]) => [k, bake.maps[k]])); if (Array.isArray(bake.sees)) sees[id] = bake.sees; }          // moved: old light on a changed room, not to be judged
    if (bake?.probes && fs.existsSync(path.join(BUILD, bake.probes))) r.probes = bake.probes;
    if (/^ext/.test(id)) { r.exterior = true; if (d.materials?.some((n) => /lawn|turf/i.test(n))) r.ground = true; } rooms.push(r);          // ground: a real lawn is in there, the app needs no stand-in (world/standin.js)
  } catch (e) { wrong.push(`${f}: ${e.message}`); }
  try { judge(rooms, states, gardenNow(H), sees); } catch (e) { wrong.push(`what is final: ${e.message}`); }
  const m = { version: VERSION, built: new Date().toISOString(), rooms, materials: 'materials.json', lampScale: 0.04, spawn: { position: [5.8, 1.2, 0], yaw: 0, room: 'f1_foyer' } };
  if (sky) { const k = Math.max(...sky.sun); m.sky = { hdr: null, gain: sky.gain, turn: sky.turn, clip: sky.clip, sunColor: sky.sun.map((c) => +(c / k).toFixed(5)), sunIntensity: k, toSun: sky.toSun, sh: sky.sh }; if (sky.hdr && fs.existsSync(sky.hdr)) { const to = path.join(BUILD, 'sky', path.basename(sky.hdr)); if (!fs.existsSync(to) || fs.statSync(to).size !== fs.statSync(sky.hdr).size || fs.statSync(to).mtimeMs < fs.statSync(sky.hdr).mtimeMs) { fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(sky.hdr, to); } m.sky.hdr = `sky/${path.basename(sky.hdr)}`; } }
  try { webFiles(m, BUILD, log); } catch (e) { wrong.push(`files for the browser: ${e.message}`); }          // gzip copies and the small sky (tools/web_files.mjs); without them the page takes the plain files
  writeAtomic(path.join(BUILD, 'manifest.json'), JSON.stringify(m, null, 1)); return m;
}

/** Flat average colours for materials, only while tools/textures.mjs has not written the real build/materials.json. */
export async function fallbackMaterials() {
  const f = path.join(BUILD, 'materials.json'), have = read(f); if (have && !have._fallback) return false;
  const defs = {}, raw = {}; for (const x of fs.readdirSync(path.join(ROOT, 'materials')).filter((n) => n.endsWith('.json')).sort()) Object.assign(raw, read(path.join(ROOT, 'materials', x), {}));
  const sharp = (await import(pathToFileURL(need.resolve('sharp')).href)).default, seen = new Map(), res = (k, d = 0) => { const r = raw[k]; return r?.extends && d < 5 ? { ...res(r.extends, d + 1), ...r } : { ...r }; };
  for (const k of Object.keys(raw)) {
    if (k.startsWith('_') || typeof raw[k] !== 'object') continue; const { maps = {}, extends: _, ...d } = res(k); defs[k] = d; const p = maps.col && path.join(ROOT, maps.col);
    if (p && fs.existsSync(p)) { if (!seen.has(p)) { const s = await sharp(p).resize(1, 1, { fit: 'fill' }).removeAlpha().raw().toBuffer().catch(() => null); seen.set(p, s && [...s.subarray(0, 3)].map((v) => v / 255)); } const c = seen.get(p), t = d.tint ?? [1, 1, 1]; if (c) d.color = c.map((v, i) => +(v * t[i]).toFixed(3)); }
    if (Array.isArray(d.rough)) d.rough = (d.rough[0] + d.rough[1]) / 2;
  }
  writeAtomic(f, JSON.stringify({ _fallback: { color: [1, 0, 1] }, ...defs })); return true;
}

// ------------------------------------------------------------------ command line
export async function pack({ rooms = null, force = false, plain = false, log = console.log } = {}) {
  const wrong = []; let E = null; const { VERSION: shapes } = await import('../../app/src/physics/store.js'), stamps = read(STAMPS, {}), code = crypto.createHash('sha1').update(glb.toString() + JSON.stringify(BITS) + `shapes ${shapes}` + (plain ? 'plain' : `tuck ${TUCK}` + WITH.map((f) => (fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : '')).join(''))).digest('hex').slice(0, 8);          // only what changes a GLB
  try { if (await fallbackMaterials()) log('materials.json: flat colours (tools/textures.mjs has not run yet)'); } catch (e) { wrong.push(`build/materials.json: ${e.message}`); }
  const known = read(path.join(BUILD, 'materials.json'), {}), lost = new Map();
  for (const f of fs.readdirSync(SCENE).filter((x) => /^\w+\.json$/.test(x)).sort()) try {
    const id = f.slice(0, -5), doc = read(path.join(SCENE, f)); if (!doc?.meshes) continue; const out = path.join(BUILD, 'rooms', `${id}.glb`), stamp = `${doc.hash}|${code}|${doc.bake}`;
    if (rooms && !rooms.includes(id) && !(stamps[id] && read(path.join(BUILD, 'lm', `${id}.json`))?.layout === doc.bake)) continue;
    if (!force && stamps[id] === stamp && fs.existsSync(out)) continue;
    E ??= await encoder(); const b = fs.readFileSync(path.join(SCENE, `${id}.bin`)), bin = b.byteOffset % 4 ? Buffer.from(new Uint8Array(b)) : b, t = plain ? { doc, bin } : await lighter(id, doc, bin, known, log), g = await withShapes(id, glb(t.doc, t.bin, E), log); writeAtomic(out, g); stamps[id] = stamp; writeAtomic(STAMPS, JSON.stringify(stamps)); log(`packed ${id}: ${(b.length / 1048576).toFixed(1)} -> ${(g.length / 1048576).toFixed(1)} MB`);
  } catch (e) { wrong.push(`${f.slice(0, -5)} keeps its old file: ${e.message}`); }                                    // one broken room does not hold up the others
  for (const f of fs.readdirSync(SCENE).filter((x) => /^\w+\.json$/.test(x))) for (const n of read(path.join(SCENE, f))?.materials ?? []) if (!known[n]) lost.set(n, f.slice(0, -5));
  if (lost.size) log(`not in build/materials.json (run tools/textures.mjs, or the name is wrong): ${[...lost].slice(0, 12).map(([n, r]) => `${n} in ${r}`).join(', ')}${lost.size > 12 ? ` and ${lost.size - 12} more` : ''}`);
  const m = manifest(log, wrong); log(`manifest: ${m.rooms.length} rooms, with light: ${m.rooms.filter((r) => r.lightmaps).map((r) => r.id).join(', ') || 'none'}`);
  const open = m.rooms.filter((r) => r.light && !r.light.final); if (open.length) log(`light that is NOT FINAL: ${open.map((r) => `${r.id} (${(r.light.why ?? []).join('; ')})`).join(', ')}`);
  if (wrong.length) log(`\n===== ${wrong.length} FAILED while packing =====\n${wrong.join('\n')}`); m.failed = wrong; return m;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const a = process.argv.slice(2), i = a.indexOf('--rooms'), m = await pack({ rooms: i >= 0 ? a[i + 1].split(',') : null, force: a.includes('--force'), plain: a.includes('--plain') }); if (m.failed.length) process.exitCode = 1;
}
