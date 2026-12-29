// Finished rooms: builds every room of the house once, with the very code of the page (tidy, moves, records, batches, flocks and their coarser sizes), and writes what came out as plain memory:
// build/frozen/<room>.<hash>.bin (gzip) and build/frozen/index.json. The page takes that over instead of doing the work at every visit (src/world/frozen.js, frozen_worker.js).
//   node app/freeze.mjs                 the rooms whose file, moves, tidiness or code has changed (about 5 s a room on the full machine), to be run after every pack
//   node app/freeze.mjs f1_foyer,...    these rooms;   --all: all of them;   --check: only say what does not fit any more (exit code 1)
//                                       --quick: only those that do not fit any more, not the ones that were made with older code and are the same (frozen.test.mjs --file tells)
// A page never shows anything old: every room has a key (frozen.js, keyOf), and one that does not fit is built from its file as before. `code` in the index is for this tool and the test alone:
// whoever changes how a room is laid out counts VERSION in frozen_worker.js up, or runs this tool.
// What is NOT in there: light maps, probes, materials, everything that depends on the hour or on what else is loaded. Corners are not in there either: the file says where they lie in the
// room file of the build, only what moves or tidy have changed comes along.
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { pathToFileURL } from 'node:url';
import * as THREE from 'three'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { SETTINGS } from './src/core/quality.js'; import { boxToThree } from './src/core/axes.js';
import { createMaterials } from './src/world/materials.js'; import { createLights, ProbeVolume } from './src/world/light.js'; import { RECORD, KINDS, SIDES, createRecords } from './src/world/records.js'; import { MEMBER, createBatches } from './src/world/batches.js';
import { createVisibility } from './src/world/visibility.js'; import { createOcclusion } from './src/world/occlusion.js'; import { OUTSIDE, housePlan, isExterior } from './src/world/plan.js'; import { unpackRoom } from './src/world/packed.js'; import { buildRoom } from './src/world/roomfile.js';
import { STANDARD, createTidy } from './src/world/tidy.js'; import { createMoves } from './src/world/moves.js'; import { createCrowd } from './src/world/crowd.js'; import { F, entitiesOf, keyOf, thawGroup } from './src/world/frozen.js'; import { NAMES, PART, STREAM, VERSION, assemble, readFrozen, writeFrozen } from './src/world/frozen_worker.js';

const HERE = process.env.HOUSE_APP ?? import.meta.dirname, ROOT = path.resolve(HERE, '..'), BUILD = path.join(ROOT, 'build'), OUT = path.join(BUILD, 'frozen'), CODE = ['roomfile', 'packed', 'tidy', 'moves', 'records', 'batches', 'crowd', 'materials', 'plan', 'frozen', 'frozen_worker'];
const json = (p) => JSON.parse(fs.readFileSync(path.join(BUILD, p), 'utf8')), maybe = (p) => { try { return json(p); } catch { return null; } }, bufferOf = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), run = (g) => { for (;;) { const r = g.next(); if (r.done) return r.value; } };
export const codeOf = () => { const h = crypto.createHash('sha1'); for (const n of CODE) h.update(fs.readFileSync(path.join(HERE, 'src/world', `${n}.js`), 'utf8').replace(/\r/g, '')); h.update(fs.readFileSync(path.join(ROOT, 'spec/house.json'))); return h.digest('hex').slice(0, 12); };

/** The world as src/world/index.js puts it together, without a card, without pictures and without the other modules. */
export async function createHouse({ params = '' } = {}) {
  const none = () => {}, errors = [], manifest = json('manifest.json'), moves = maybe('moves.json'), tidyFile = maybe('tidy.json'), HOUSE = JSON.parse(fs.readFileSync(path.join(ROOT, 'spec/house.json'), 'utf8')), tex = () => new THREE.Texture(), NONE = Object.freeze({}), cache = new WeakMap();
  const sys = { THREE, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(48, 16 / 9, 0.05, 200), canvas: { width: 1920, height: 1080 }, settings: { ...SETTINGS.high }, params: new URLSearchParams(params), events: { on: () => none, emit: none }, state: { get: (k, d) => d, set: none, has: () => false }, report: (w, e) => errors.push(`${w}: ${e?.message ?? e}`), shot: false, time: 0, dt: 1 / 60, frame: 0, timeOfDay: 'afternoon' };
  sys.hs = (n) => { const raw = n?.userData?.hs; if (!raw) return NONE; const old = cache.get(n); if (old && old.raw === raw) return old.hs; const hs = typeof raw === 'object' ? raw : JSON.parse(raw) ?? NONE; cache.set(n, { raw, hs }); return hs; };
  const textures = { white: tex(), flat: tex(), whiteLinear: tex(), black: tex(), load: async () => tex() }, plan = housePlan(HOUSE), materials = createMaterials(sys, textures), lights = createLights(sys, materials), visibility = createVisibility(sys), tidy = createTidy(sys), batches = createBatches(sys, { visibility, materials }), occlusion = createOcclusion(sys, { visibility });
  // one list of moves for both: by itself records.js knows none outside a page
  const lay = createMoves(sys, moves ?? {}), records = createRecords(sys, { materials, lights, batches, occlusion, visibility, plan: () => plan, hsOf: sys.hs, moves: lay }); tidy.use(tidyFile); materials.define(json(manifest.materials ?? 'materials.json')); materials.define({ default: { type: 'standard', color: [0.8, 0.79, 0.77], rough: 0.6 } });
  visibility.link({ plan, records, batches, occlusion }); visibility.mainFrustum = new THREE.Frustum(); sys.scene.matrixAutoUpdate = false; visibility.install(sys.scene);
  const W = { rooms: new Map(), materials, lights, visibility, records, batches, occlusion, tidy, get plan() { return plan; }, onRoom: () => none, roomAt: (p) => plan.roomAt(p, 0.35) }; sys.world = W; const crowd = createCrowd(sys, W);
  // dust and marks are part of what tells two materials apart (materials.kin): in the page they come a little later, and what differs there must not lie in one batch here
  try { const { createWear } = await import('./src/render/wear.js'), fetch0 = globalThis.fetch; globalThis.fetch = async () => { throw new Error('no pictures here'); }; const n = errors.length; try { createWear(sys); } finally { await null; globalThis.fetch = fetch0; } await new Promise((ok) => { setTimeout(ok, 5); }); errors.length = n; } catch (e) { console.log(`[freeze] without the wear layer: ${e.message}`); }
  for (const m of manifest.rooms) W.rooms.set(m.id, { id: m.id, aabb: boxToThree(m.aabb), group: null, entities: [], colliders: [], loaded: false, exterior: isExterior(m), info: m }); await MeshoptDecoder.ready;
  const fileOf = (id) => bufferOf(fs.readFileSync(path.join(BUILD, W.rooms.get(id).info.glb)));
  function light(room) { const m = room.info, gids = Object.keys(m.lightmaps?.groups ?? {}).slice(0, 12), probes = m.probes ? maybe(m.probes) : null; let volume = null; try { volume = probes && new ProbeVolume(probes); } catch { /* the page does without them too */ } volume ??= room.exterior ? null : new ProbeVolume({ origin: [0, 0, 0], step: 1, count: [1, 1, 1], sh: new Array(27).fill(0.1), axes: 'three', kind: 'radiance' }); lights.addRoom(room.id, { lm: m.lightmaps?.sky ? { sky: tex(), skyScale: 1, groups: gids, groupTex: gids.length ? tex() : null, scales: gids.map(() => 1) } : null, volume }); }
  const isCol = (n) => /^col_/.test(n.userData.name ?? n.name), stay = (g) => g.traverse((n) => { if ((n.userData.id || n.userData.hs || n.userData.asset) && !isCol(n)) return; n.updateMatrix(); n.matrixAutoUpdate = false; });
  /** As the page does it from the file of the room. Returns {room, parts}. */
  async function live(id) {
    const room = W.rooms.get(id), m = room.info, parts = unpackRoom(fileOf(id), MeshoptDecoder); if (!parts) throw new Error('only GLTFLoader can read this room'); const group = run(buildRoom(run(tidy.thin(id, parts, m.v)))); run(tidy.clear(id, group, m.v)); group.name = id; group.userData.room = id; room.group = group; group.traverse((n) => { if (n.isMesh) n.userData.fromFile = true; });
    room.entities = []; room.colliders = []; group.traverse((n) => { if (n === group) return; const u = n.userData; if (isCol(n)) { room.colliders.push(n); n.visible = false; } else if (u.id || u.hs || u.asset) room.entities.push({ node: n, id: u.id ?? null, asset: u.asset ?? null, hs: sys.hs(n), room }); });
    const names = new Set(); group.traverse((n) => { if (n.isMesh) names.add(n.material.name.replace(/\.\d{3}$/, '')); }); await Promise.all([...names].map((n) => (materials.has(n) ? materials.ready(n) : null))); light(room); room.records = run(records.fill(group, room)); stay(group); run(batches.build(room, room.records)); await crowd.drain(); group.updateMatrixWorld(true); return { room, parts };
  }
  /** The same from what is frozen. r: from assemble(). */
  function thaw(id, r) { const room = W.rooms.get(id); run(thawGroup(r)); room.group = r.group; light(room); run(entitiesOf(r, room, sys.hs, none)); room.records = run(records.thaw(r, room)); run(batches.thaw(room, r, room.records)); return room; }
  function remove(id) { const r = W.rooms.get(id); batches.remove(r); occlusion.remove(r); records.remove(r.group); lights.removeRoom(id); r.group.traverse((n) => { if (n.isMesh) n.geometry.dispose(); }); r.group = null; r.records = null; r.entities = []; r.colliders = []; r.loaded = false; }
  // what would make every finished room wrong without anybody noticing
  if (!materials.has('default') || !materials.has('floor_oak')) throw new Error('no materials'); if (tidyFile && !tidy.stats.off && !Object.keys(tidyFile.rooms ?? {}).length) throw new Error('no tidy.json');
  return { sys, W, manifest, moves, tidyFile, tidy, crowd, lay, errors, light, live, thaw, remove, fileOf, keyOf: (id) => keyOf(W.rooms.get(id).info, moves, tidyFile, tidy.level), run };
}

const CODES = new Map([[Int8Array, 5120], [Uint8Array, 5121], [Int16Array, 5122], [Uint16Array, 5123], [Uint32Array, 5125], [Float32Array, 5126]]);
/** What is written down about a room that was built just now. pristine: the unpacked file once more, untouched. -> ArrayBuffer of writeFrozen */
export function freeze(H, { room, parts }, pristine) {
  const { W, sys } = H, { group, records: recs } = room, plan = W.plan, nodes = [], at = new Map(), isCol = (n) => /^col_/.test(n.userData.name ?? n.name), look = (n) => { for (const c of n.children) { if (c.isBatchedMesh) continue; at.set(c, nodes.length); nodes.push(c); look(c); } }; look(group);
  const table = () => { const l = [], m = new Map(); return { l, of(v) { let i = m.get(v); if (i === undefined) { m.set(v, (i = l.length)); l.push(v); } return i; } }; }, names = table(), groups = table(), rooms = table(), shapes = table(), looks = table(), streams = [], owned = [], known = new Map(), recAt = new Map(recs.map((r, i) => [r, i])); let ownBytes = 0;
  const blockAt = new Map(parts.blocks.map((b, i) => [b, i]));
  /** Where the numbers of an attribute lie: in the room file, or, when something was moved or cut, in here. */
  function stream(a) {
    if (!a) return -1; let s = known.get(a); if (s !== undefined) return s; known.set(a, (s = streams.length / STREAM)); const array = a.data ? a.data.array : a.array, step = (a.data ? a.data.stride : a.itemSize) * array.BYTES_PER_ELEMENT, k = blockAt.get(array.buffer), bytes = new Uint8Array(array.buffer, array.byteOffset, array.byteLength); if (a.offset) throw new Error('an attribute that begins inside of a row');
    let from = -1; if (k !== undefined) { const was = new Uint8Array(pristine.blocks[k], array.byteOffset, array.byteLength); if (Buffer.compare(bytes, was) === 0) from = parts.starts[k] + array.byteOffset; }
    if (from < 0) { from = ownBytes; owned.push([ownBytes, bytes]); ownBytes += Math.ceil(bytes.length / 8) * 8; streams.push(1); } else streams.push(0); streams.push(from, a.count, a.itemSize, CODES.get(array.constructor), a.normalized ? 1 : 0, step); return s;
  }
  const n = nodes.length, parents = new Int32Array(n), flags = new Uint16Array(n), meshes = new Int32Array(n), mats = new Int32Array(n), poses = new Float64Array(n * 10), texts = []; let part = [], size = 0;
  const joints = [...W.records.joints.values()].filter((j) => at.has(j.node)), jointAt = new Map(joints.map((j, i) => [j, i])); for (const j of joints) if (j.p.distanceTo(j.p0) > 0) throw new Error('a joint has moved');
  nodes.forEach((o, i) => {
    const u = o.userData, col = isCol(o); parents[i] = o.parent === group ? -1 : at.get(o.parent); flags[i] = (o.isMesh ? F.MESH : 0) | (col ? F.COLLIDER : 0) | (o.visible ? 0 : F.HIDDEN) | (o.matrixAutoUpdate ? F.AUTO : 0) | (o.children.length ? F.NAMED : 0) | (sys.hs(o).light ? F.LIGHT : 0) | (!col && (u.id || u.hs || u.asset) ? F.ENTITY : 0);
    meshes[i] = o.isMesh ? shapes.of(o.geometry) : o.isGroup ? -2 : -1; const m = o.isMesh ? o.material : null; if (Array.isArray(m)) throw new Error('several materials on one mesh'); mats[i] = m ? looks.of(o.hsRec ? o.hsRec.name : m.name) : -1; o.position.toArray(poses, i * 10); o.quaternion.toArray(poses, i * 10 + 3); o.scale.toArray(poses, i * 10 + 7);
    const { batched, ...data } = u, t = JSON.stringify([o.name, Object.keys(data).length ? data : 0]); if (size && size + t.length > 40000) { texts.push(`[${part.join()}]`); part = []; size = 0; } part.push(t); size += t.length; // eslint-disable-line no-unused-vars
  }); if (part.length) texts.push(`[${part.join()}]`);
  const forms = [], bounds = []; for (const g of shapes.l) { for (const k of NAMES) forms.push(stream(g.attributes[k])); for (const k of Object.keys(g.attributes)) if (!NAMES.includes(k)) throw new Error(`attribute ${k}`); if (g.groups.length) throw new Error('groups'); forms.push(stream(g.index)); const b = g.boundingBox, s = g.boundingSphere; bounds.push(...(b ? [...b.min, ...b.max] : new Array(6).fill(NaN)), ...(s ? [...s.center, s.radius] : new Array(4).fill(NaN))); }

  const N = new Float64Array(recs.length * RECORD), chains = [];
  recs.forEach((r, i) => {
    const o = i * RECORD, spot = r.side ? null : W.records.placeAt(r.center, r.radius, r.kind === 'prop' ? null : room.id), portal = (p) => { const k = p ? plan.portals.indexOf(p) : -1; if (p && k < 0) throw new Error('a doorway that is not in the plan'); return k; };
    N.set([at.get(r.mesh), names.of(r.name), r.center.x, r.center.y, r.center.z, r.radius, KINDS.indexOf(r.kind), r.mode === 'lm' ? 1 : 0, r.group ? groups.of(r.group) : -1, r.side ? SIDES.indexOf(r.side) : 0, portal(r.way), r.shift, r.press ? 1 : 0, r.mesh.castShadow ? 1 : 0, r.blind ? r.blind.side : 9, r.blind ? r.blind.y : 0,
      !spot ? -2 : spot.room === OUTSIDE ? -1 : rooms.of(spot.room), portal(spot?.door), spot?.width ?? 0, chains.length, r.chain.length, r.shown ? 1 : 0], o); for (const j of r.chain) chains.push(jointAt.get(j)); if (r.own || r.mix) throw new Error('a door stands open');
  });

  const members = [], table2 = [], coarse = [], batches = []; let coarseN = 0;
  for (const b of W.batches.batches) {
    if (b.parent !== group) continue; const flock = !!b.flock, info = b._geometryInfo, byId = new Array(info.length), d = { flock, runs: b.runs, verts: b._maxVertexCount, idx: b._maxIndexCount, members: [members.length / MEMBER], parts: [table2.length / PART], more: [[], coarseN], box: b.boundingBox.isEmpty() ? null : [...b.boundingBox.min, ...b.boundingBox.max], name: b.name }; if (!d.box) throw new Error(`${b.name}: nobody in it`);
    b.recs.forEach((r, i) => { if (!r || r.instance !== i) throw new Error(`${b.name}: a gap in the members`); const id = b._instanceInfo[i].geometryIndex; byId[id] = flock ? r.card.geo : r.geo; members.push(recAt.get(r), id, r.batched ? 1 : 0, flock ? 0 : b.solo[i] ? 1 : 0); }); d.members.push(members.length / MEMBER);
    const own = b.geometry.attributes.hsMember?.array, index = b.geometry.index?.array; if (index && !(index instanceof Uint16Array)) throw new Error(`${b.name}: more corners than 16 bits count`);
    info.forEach((g, id) => { if (!byId[id]) throw new Error(`${b.name}: a shape without a thing`); table2.push(shapes.of(byId[id]), g.vertexStart, g.vertexCount, Math.max(g.indexStart, 0), Math.max(g.indexCount, 0), own ? own[g.vertexStart] : 0); }); d.parts.push(table2.length / PART); if (info.some((g) => g.reservedIndexCount !== g.indexCount)) d.room = info.map((g) => g.reservedIndexCount);
    if (flock) {
      d.slots = b.maxInstanceCount; d.bytes = b._multiDrawBytesPerElement; d.tail = b.tail; const list = [...b.shapes].sort((x, y) => x[1].id - y[1].id); d.shapes = list.map(([g, s]) => { if (s.nr !== s.id) throw new Error('shapes out of step'); return [shapes.of(g), s.radius, s.starts, s.counts, s.errors, s.things, s.only]; });
      for (const [, s] of list) for (let l = 1; l < s.starts.length; l++) { const from = s.starts[l] / d.bytes; d.more[0].push(from, s.counts[l]); coarse.push(index.slice(from, from + s.counts[l])); coarseN += s.counts[l]; }
    }
    batches.push(d);
  }
  if (shapes.l.length * 10 !== bounds.length) throw new Error('a batch draws a shape that no mesh has');
  const all = new Uint16Array(coarseN), own = new Uint8Array(ownBytes); { let o = 0; for (const c of coarse) { all.set(c, o); o += c.length; } } for (const [o, b] of owned) own.set(b, o); const { shapes: stored, ...data } = group.userData;
  return writeFrozen({ v: VERSION, room: room.id, key: H.keyOf(room.id), acc: parts.acc.length, bytes: H.fileOf(room.id).byteLength, group: { name: group.name, userData: stored ? { ...data, shapes: { ...stored, shapes: {} } } : data }, texts, materials: looks.l, names: names.l, groups: groups.l, rooms: rooms.l, batches, count: { nodes: n, records: recs.length, shapes: shapes.l.length, own: ownBytes } },
    { poses, bounds: new Float64Array(bounds), streams: new Float64Array(streams), records: N, parents, flags, meshes, looks: mats, shapes: new Int32Array(forms), chains: new Int32Array(chains), joints: new Int32Array(joints.map((j) => at.get(j.node))), members: new Int32Array(members), parts: new Int32Array(table2), coarse: all, own });
}

async function main() {
  const args = process.argv.slice(2), want = args.find((a) => !a.startsWith('--'))?.split(','), force = args.includes('--all') || !!want, H = await createHouse(), code = codeOf(), old = maybe('frozen/index.json') ?? { rooms: {} }, rooms = old.v === VERSION ? { ...old.rooms } : {}, ids = [...H.W.rooms.keys()]; if (H.tidy.level !== STANDARD) throw new Error('not the usual untidiness');
  const due = ids.filter((id) => (want ? want.includes(id) : force || rooms[id]?.key !== H.keyOf(id) || (rooms[id]?.code !== code && !args.includes('--quick')) || !fs.existsSync(path.join(OUT, rooms[id].file)))); if (args.includes('--check')) { const wrong = due.filter((id) => rooms[id]?.key !== H.keyOf(id) || !fs.existsSync(path.join(OUT, rooms[id].file))), old = due.filter((id) => !wrong.includes(id)); console.log([wrong.length ? `do not fit, the page builds them itself: ${wrong.join(', ')}` : 'every room fits and is taken', old.length ? `made with older code (still taken): ${old.length === ids.length ? 'all' : old.join(', ')}` : ''].filter(Boolean).join('; ')); process.exit(wrong.length ? 1 : 0); }
  fs.mkdirSync(OUT, { recursive: true }); for (const id of Object.keys(rooms)) if (!ids.includes(id)) delete rooms[id]; let bytes = 0, bad = 0;
  const save = () => { const t = path.join(OUT, `index.json.${process.pid}.tmp`); fs.writeFileSync(t, JSON.stringify({ v: VERSION, made: new Date().toISOString(), rooms }, null, 1)); fs.renameSync(t, path.join(OUT, 'index.json')); };
  for (const id of due) {
    const t = performance.now(); try {
      const made = await H.live(id), b = freeze(H, made, unpackRoom(H.fileOf(id), MeshoptDecoder)); H.remove(id); const z = zlib.gzipSync(new Uint8Array(b), { level: 7 }), file = `${id}.${crypto.createHash('sha1').update(new Uint8Array(b)).digest('hex').slice(0, 10)}.bin`; fs.writeFileSync(path.join(OUT, file), z); rooms[id] = { file, key: H.keyOf(id), code, bytes: z.length }; bytes += z.length; save(); console.log(`${id}: ${(b.byteLength / 1e6).toFixed(1)} MB, packed ${(z.length / 1e6).toFixed(2)}, ${Math.round(performance.now() - t)} ms`);
    } catch (e) { bad++; delete rooms[id]; save(); console.log(`${id}: NOT finished, the page builds it itself: ${e.stack}`); try { H.remove(id); } catch { /* it was not there */ } }
  }
  {          // one name for two things: whoever asks for it gets the first one, and what the house remembers of the one (a drawer that was left open) counts for the other too
    const at = new Map(); for (const [id, e] of Object.entries(rooms)) try { const f = readFrozen(bufferOf(zlib.gunzipSync(fs.readFileSync(path.join(OUT, e.file))))), P = f.lists.parents, all = f.head.texts.flatMap((t) => JSON.parse(t)).map(([, d]) => d?.id ?? null); all.forEach((x, i) => { if (!x) return; for (let p = P[i]; p >= 0; p = P[p]) if (all[p] === x) return; at.set(x, [...(at.get(x) ?? []), id]); }); } catch { /* being written just now */ }
    const two = [...at].filter(([, l]) => l.length > 1); if (two.length) console.log(`one name for two things: ${two.map(([x, l]) => `${x} (${l.join(', ')})`).join('; ')}`);
  }
  const keep = new Set(Object.values(rooms).map((r) => r.file)); for (const f of fs.readdirSync(OUT)) if (/^[a-z0-9_]+\.[0-9a-f]{10}\.bin$/.test(f) && !keep.has(f)) fs.rmSync(path.join(OUT, f)); console.log(`${due.length - bad} rooms finished, ${ids.length - due.length} as they were${due.length ? `, ${(bytes / 1e6).toFixed(1)} MB` : ''}${H.errors.length ? `; reports: ${[...new Set(H.errors)].slice(0, 5).join(' | ')}` : ''}`); process.exit(bad ? 1 : 0);
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
