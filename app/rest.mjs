// The physics of the whole house as one finished block: builds every room once with the code of the app (tidied, moved), lets everything come to rest and writes down the memory of the engine as it is then.
// The page copies that block over the memory of its own engine (src/physics/image.js): all walls, doors and things are there, asleep where they lie, touching what they stand on. Nothing is made and nothing settles.
//   node app/rest.mjs                    after every pack, and whenever moves.json or tidy.json changed (2 to 4 minutes, under 1 GB). Does nothing when the block still fits; --all makes it anyway
//   node app/rest.mjs --rooms a,b        only these rooms, for a test. --out <folder>: somewhere else than build/rest
//   node app/rest.mjs --check            says which rooms the block does not fit any more
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url';
import * as THREE from 'three'; import RAPIER from '@dimforge/rapier3d-compat'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
import * as axes from './src/core/axes.js'; import { Physics } from './src/physics/index.js'; import { useMetres } from './src/physics/units.js'; import { drain } from './src/physics/steps.js';
import { FORMAT, engineOf, keysOf, partsOf, stampOf, wind } from './src/physics/image.js'; import { Tumble } from './src/behaviors/tumble.js'; import { createMoves } from './src/world/moves.js'; import { createTidy, STANDARD } from './src/world/tidy.js';
import { unpackRoom } from './src/world/packed.js'; import { buildRoom } from './src/world/roomfile.js';

const ROOT = fileURLToPath(new URL('../build/', import.meta.url)), arg = (n) => { const i = process.argv.indexOf('--' + n); return i < 0 ? null : process.argv[i + 1] ?? ''; }, has = (n) => process.argv.includes('--' + n);
const OUT = path.resolve(arg('out') ?? path.join(ROOT, 'rest')), read = (n) => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, n), 'utf8')); } catch { return null; } }, now = () => performance.now(), mb = (n) => (n / 1e6).toFixed(1) + ' MB', H = 1 / 60;
const manifest = read('manifest.json'), tidyFile = read('tidy.json'), movesFile = read('moves.json'), only = arg('rooms')?.split(','), rooms = manifest.rooms.filter((r) => r.glb && (!only || only.includes(r.id)));
const stamps = Object.fromEntries(rooms.map((r) => [r.id, stampOf(r.id, r.v, tidyFile, movesFile, STANDARD)]));
{ let old = null; try { old = JSON.parse(fs.readFileSync(path.join(OUT, 'house.json'), 'utf8')); } catch { /* none yet */ } const stale = !old || old.format !== FORMAT ? rooms.map((r) => r.id) : rooms.filter((r) => old.rooms[r.id]?.of !== stamps[r.id]).map((r) => r.id);
  if (has('check') || (!stale.length && !has('all'))) { console.log(stale.length ? `the block does not fit: ${stale.join(' ')}` : 'the block fits all rooms'); process.exit(0); } }

// ------------------------------------------------------------------------------------------------ a house without a page
let glue = null; { const own = WebAssembly.instantiate; WebAssembly.instantiate = async (...a) => { const r = await own.apply(WebAssembly, a); glue = (r.instance ?? r).exports; return r; }; await RAPIER.init(); WebAssembly.instantiate = own; } await MeshoptDecoder.ready; wind(RAPIER); const engine = engineOf(RAPIER), listeners = new Map(), nothing = () => {};
const sys = { THREE, RAPIER, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(65, 1.6, 0.02, 500), axes, time: 0, dt: H, frame: 0, quality: 'high', shot: false, params: new URLSearchParams('no=crowd'), state: new Map(),
  events: { on(n, f) { (listeners.get(n) ?? listeners.set(n, new Set()).get(n)).add(f); return () => listeners.get(n).delete(f); }, emit(n, d) { listeners.get(n)?.forEach((f) => f(d)); } },
  audio: { play: nothing, loop: () => ({ gain: 0, rate: 1, stop: nothing }), impact: nothing }, report: (w, e) => { console.log(`  ${w}: ${e?.message ?? e}`); } };
useMetres(RAPIER); const phys = (sys.physics = new Physics(sys)), w = phys.world, T = (sys.tumble = new Tumble(sys)); sys.joints = phys.joints;
const moves = createMoves(sys, movesFile), tidy = createTidy(sys); tidy.use(tidyFile); sys.camera.position.set(0, 1.65, 3);
// like world/crowd.js: every room has a fixed body of its own for its walls, and every knob on the house one for itself. Rapier wakes whatever touches a fixed body when anything on it comes or goes
let ground = null; const fixed = () => { const b = w.createRigidBody(RAPIER.RigidBodyDesc.fixed()); b.userData = null; return b; }, make = w.createCollider; w.createCollider = function (d, parent) { return make.call(this, d, parent === phys.ground ? (inRoom ? ground : fixed()) : parent); }; let inRoom = false;
for (const k of ['staticSteps', 'pickSteps']) { const plain = phys[k]; phys[k] = function* (...a) { const g = plain.apply(this, a); for (;;) { let r; inRoom = true; try { r = g.next(); } finally { inRoom = false; } if (r.done) return r.value; yield r.value; } }; }

// ------------------------------------------------------------------------------------------------ the rooms, one after the other
const listed = {}, t0 = now(), slow = []; let count = 0;
phys.built = (root, room, walls, moving) => { listed[room] = { root, walls, moving, seats: phys.seats.filter((x) => x.room === room).map((x) => x.node) }; };
/** What the engine has given back is full of old numbers: it is filled with zeros, or the packed file would be twice as large. Everything that is free is taken once and given back. */
function sweep() { const { __wbindgen_export3: take, __wbindgen_export2: give, memory } = glue, held = []; let n = 0; for (const size of [1 << 20, 1 << 17, 1 << 14, 2048, 256, 64, 24]) for (let i = 0; i < 3e6; i++) { const before = memory.buffer.byteLength, p = take(size, 8); new Uint8Array(memory.buffer, p >>> 0, size).fill(0); held.push(p, size); n += size; if (memory.buffer.byteLength !== before) break; } for (let i = 0; i < held.length; i += 2) give(held[i], held[i + 1], 8); return n; }
for (const r of rooms) {
  const t = now(), b = fs.readFileSync(path.join(ROOT, r.glb)), parts = unpackRoom(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), MeshoptDecoder); ground = fixed();
  const g = drain(buildRoom(drain(tidy.thin(r.id, parts, r.v)))); g.name = r.id; g.userData.room = r.id; drain(tidy.clear(r.id, g, r.v) ?? [][Symbol.iterator]()); drain(moves.lay(g, { id: r.id, info: { v: r.v } }) ?? [][Symbol.iterator]()); g.updateMatrixWorld(true); sys.scene.add(g); const keys = keysOf(g);
  phys.playing = false; phys.addTree(g, r.id); const t1 = now(); phys.settle(); listed[r.id].keys = keys; listed[r.id].ground = ground;
  // what is left of the meshes is only needed for the soft tops of cushions, and those are made
  const seen = new Set(); g.traverse((n) => { if (n.isMesh) seen.add(n.geometry); }); for (const x of seen) { x.index = null; for (const k of Object.keys(x.attributes)) x.attributes[k] = new THREE.BufferAttribute(new Float32Array(3), 3); }
  count++; console.log(`${r.id.padEnd(16)} built ${((t1 - t) / 1000).toFixed(1)} s, settled ${((now() - t1) / 1000).toFixed(1)} s, ${listed[r.id].walls.length} fixed, ${listed[r.id].moving.length} moving, engine ${mb(engine.size())}, process ${mb(process.memoryUsage().rss)}`);
}
// ------------------------------------------------------------------------------------------------ all of it together until nothing moves
phys.playing = true; let steps = 0; const step = () => { T.fixed(H); phys.fixed(H); sys.time += H; T.update(H); phys.update(H, 1); steps++; }; for (; steps < 3600 && (steps < 60 || phys.awake); ) step();
w.forEachActiveRigidBody((b) => slow.push(b.userData?.node?.userData?.id ?? b.userData?.node?.name)); console.log(`${steps} steps until ${phys.awake ? phys.awake + ' still move: ' + slow.slice(0, 20).join(' ') : 'everything sleeps'}`);

// ------------------------------------------------------------------------------------------------ what the page makes itself, because more than a body belongs to it: cloth in links, balloons, darts that sit in their board (dart.js). What lies on them stays where it is (sitOut)
const left = [], cores = new Map(), its = (r) => listed[r.room]?.moving.find((x) => x.node === r.node), own = (r) => { left.push(r.node.userData.id ?? r.node.name); const x = its(r); if (x) x.own = true; };
for (const [r, x] of T.strips) { own(r); x.dispose(); } for (const r of [...phys.props]) if (r.hs.balloon || r.hs.stuck === true) { own(r); phys.dropProp(r); } for (const r of T.softs.keys()) if (r.body && r.colliders.length > 1) cores.set(r, r.colliders.at(-1));      // cores: the harder shape inside a cushion, tumble.js makes it and gets this one (image.js)
for (const x of T.hung.values()) { if (x.joint) w.removeImpulseJoint(x.joint, false); x.joint = null; if (x.pin?.isValid()) w.removeRigidBody(x.pin); x.pin = null; }      // the nails: the page hits them in again (tumble.js) without waking what hangs on them
for (const j of phys.list) if (j.body && j.mode === 'body') { j.was = j.braced; if (!j.braced) j.brace(true); }          // held like a wall until somebody uses it (Joint.wake): so nothing can swing before its room is there
for (let i = 0; i < 5; i++) { phys.sitOut([]); phys.queue.clear(); } let up = 0; w.forEachActiveRigidBody(() => up++); if (phys.firm?.on) { for (const p of phys.props) phys.firm.rests(p); phys.firm.dryUp(true); w.step(phys.queue); phys.firm.back(); w.step(phys.queue); for (let i = 0; i < 5; i++) phys.sitOut([]); phys.queue.clear(); up = 0; w.forEachActiveRigidBody(() => up++); }      // what lies there is a fixed body until somebody comes near it with something that moves (near.js)
console.log(`firm: ${phys.firm?.count} of ${phys.props.size}; made by the page itself: ${left.length} (${left.slice(0, 12).join(' ')}), awake ${up}`);

// ------------------------------------------------------------------------------------------------ writing
const bodies = [], colliders = [], recs = [], recNo = new Map(), mats = [], kinds = ['static', 'joint', 'prop', 'pick'], roomIds = rooms.map((r) => r.id), matNo = (m) => { let i = mats.indexOf(m); if (i < 0) i = mats.push(m) - 1; return i; };
const note = (r) => { let i = recNo.get(r); if (i === undefined) { recNo.set(r, (i = recs.length)); recs.push(r); } return i; }; for (const r of phys.recs.values()) note(r); for (const p of phys.props) note(p);
const bodyNo = new Map(); w.bodies.forEach((b) => { bodyNo.set(b.handle, bodies.length); bodies.push(b); }); w.colliders.forEach((c) => colliders.push(c));
const placeNo = new Map(colliders.map((c, i) => [c.handle, i])), out = { format: FORMAT, engine: RAPIER.version(), made: new Date().toISOString(), level: tidy.level, standard: STANDARD, next: phys.nextId, ground: bodyNo.get(phys.ground.handle), firm: !!phys.firm?.on, mats, kinds, roomIds, rooms: {}, raw: {}, settled: steps };
for (const id of roomIds) {
  const L = listed[id], { parts, walls, seats, lost } = partsOf(L, { note, place: (c) => placeNo.get(c.handle), own: (x) => x.own, core: (r) => (cores.has(r) ? placeNo.get(cores.get(r).handle) : -1), phys }); if (lost.length) console.log(`  ${id}: no name for ${lost.length}: ${lost.slice(0, 5).join(' ')}`); out.rooms[id] = { of: stamps[id], ground: bodyNo.get(L.ground.handle), parts: JSON.stringify(parts), walls: JSON.stringify(walls), seats: JSON.stringify(seats), count: parts.length };
}
for (const [k, v] of Object.entries(w)) { const p = v?.raw?.__wbg_ptr; if (p) out.raw[k] = p; } out.queue = phys.queue.raw.__wbg_ptr;
const nb = bodies.length, nc = colliders.length, nr = recs.length, f64 = new Float64Array(nb + nc), i32 = new Int32Array(nb + nc * 2 + nr * 4); bodies.forEach((b, i) => { f64[i] = b.handle; i32[i] = b.userData ? recNo.get(b.userData) ?? -1 : -1; }); colliders.forEach((c, i) => { f64[nb + i] = c.handle; i32[nb + i * 2] = c.parent() ? bodyNo.get(c.parent().handle) : -1; i32[nb + i * 2 + 1] = recNo.get(phys.recs.get(c.handle)) ?? -1; });
recs.forEach((r, i) => { const o = nb + nc * 2 + i * 4; i32[o] = kinds.indexOf(r.kind); i32[o + 1] = roomIds.indexOf(r.room); i32[o + 2] = matNo(r.mat); i32[o + 3] = r.id ?? 0; }); out.counts = [nb, nc, nr];
const swept = sweep(); const mem = engine.copy(), tables = Buffer.concat([Buffer.from(f64.buffer), Buffer.from(i32.buffer)]); out.memory = mem.byteLength; out.tables = tables.byteLength; fs.mkdirSync(OUT, { recursive: true });
const put = (n, b) => { fs.writeFileSync(path.join(OUT, n + '.new'), b); fs.renameSync(path.join(OUT, n + '.new'), path.join(OUT, n)); }, block = Buffer.concat([tables, Buffer.alloc((4096 - (tables.byteLength % 4096)) % 4096), Buffer.from(mem.buffer, mem.byteOffset, mem.byteLength)]); out.start = block.byteLength - mem.byteLength;
out.bytes = block.byteLength; const text = JSON.stringify(out), zip = zlib.gzipSync(block, { level: 6 }); put('house.bin.gz', zip); put('house.json', text);
console.log(`${roomIds.length} rooms, ${nb} bodies, ${nc} colliders, ${phys.list.length} joints, ${phys.props.size} things: ${mb(block.byteLength)}, packed ${mb(zip.byteLength)}, ${mb(swept)} of it free, list ${mb(text.length)}, ${((now() - t0) / 1000).toFixed(0)} s`); process.exit(0);
