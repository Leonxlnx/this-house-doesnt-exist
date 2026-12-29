// The world: reads build/manifest.json, streams rooms, gives every mesh its material and light, and keeps the picture small
// (rooms, doorways, batches, occlusion). Without a build it makes a small test house (synthetic.js). API: src/core/README.md section 3.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import HOUSE from '../../../spec/house.json';
import { toThree, boxToThree } from '../core/axes.js';
import { without } from '../render/config.js';
import { createFiles } from './files.js';
import { buildRoom } from './roomfile.js';
import { F, createFrozen, entitiesOf, thawGroup } from './frozen.js';
import { createTextures } from './textures.js';
import { createMends } from './mends.js';
import { createHung } from './hung.js';
import { paints } from './paints.js';
import { createMaterials } from './materials.js';
import { createLights, ProbeVolume } from './light.js';
import { createRecords } from './records.js';
import { createBatches } from './batches.js';
import { createVisibility } from './visibility.js';
import { createOcclusion } from './occlusion.js';
import { createScreens } from './screens.js';
import { createWork } from './work.js';
import { createWarmup } from './warmup.js';
import { createTucked } from './tucked.js';
import { createTidy } from './tidy.js';
import { createReady } from './ready.js';
import { createDistant } from './distant.js';
import { createUniformMemory } from './uniforms.js';
import { housePlan, planFromManifest, isExterior, OUTSIDE } from './plan.js';
import { standInLawn, LAWN } from './standin.js';
import { look, moved } from './pose.js';

const BASE = '/build/', NONE = Object.freeze({});

export function createWorld(sys) {
  const cache = new WeakMap();
  /** Parsed hs object of a node. Broken JSON is reported once and treated as empty. */
  sys.hs = (node) => {
    const raw = node?.userData?.hs; if (!raw) return NONE; const old = cache.get(node); if (old && old.raw === raw) return old.hs; let hs = NONE;
    if (typeof raw === 'object') hs = raw; else { try { hs = JSON.parse(raw) ?? NONE; } catch (e) { sys.report(`hs of ${node.name}`, e); } }
    cache.set(node, { raw, hs }); return hs;
  };

  const off = without(sys), files = createFiles(sys, BASE), textures = createTextures(sys, BASE, files), materials = createMaterials(sys, textures), lights = createLights(sys, materials), visibility = createVisibility(sys), work = createWork(sys), warmup = createWarmup(sys, visibility), tidy = createTidy(sys), frozen = createFrozen(sys, BASE), ready = createReady(sys, BASE);
  let plan = null, manifest = null, loader = null, current = null, synthetic = null, spawnCount = 0, uniforms = () => {};
  const batches = createBatches(sys, { visibility, materials }), occlusion = createOcclusion(sys, { visibility });
  const records = createRecords(sys, { materials, lights, batches, occlusion, visibility, plan: () => plan, hsOf: sys.hs }), screens = createScreens(sys, { materials, records });
  visibility.link({ records, batches, occlusion });
  sys.scene.matrixAutoUpdate = false; visibility.install(sys.scene);

  let everything = false; const rooms = new Map(), jobs = new Map(), listeners = new Set(), byId = new Map(), templates = new Map(), doors = [];
  const W = {
    rooms, files, frozen, ready, materials, textures, visibility, lights, records, batches, occlusion, screens, work, tidy,
    toSun: toThree(HOUSE.sun.toSun).normalize(), spawnPoint: null, manifest: null, lampScale: 1, get current() { return current; }, get plan() { return plan; }, get synthetic() { return synthetic; },
    init, loadStart, loadRest, loadAll, loadAround, loadRoom, unloadRoom, late,
    onRoom(fn) { listeners.add(fn); for (const r of rooms.values()) if (r.loaded) for (const _ of tell(fn, r)); return () => listeners.delete(fn); },     // eslint-disable-line no-unused-vars
    roomAt: (p) => plan?.roomAt(p, 0.35) ?? null,
    find, spawn, adopt, release: (node) => records.remove(node), touch: records.touch,
    /** What the uniforms of a pass cost (uniforms.js): shaders that got the common ones, changes of material that did not send them again. */
    uniformStats: () => uniforms.stats?.() ?? null,
    stats: () => ({ rooms: [...rooms.values()].filter((r) => r.loaded).length, records: records.byMesh.size, ...visibility.stats, ...batches.stats(), ...W.distant?.stats(), ...occlusion.stats(), ...materials.stats(), tidy: tidy.stats }),
  };
  sys.world = W; sys.find = (id) => byId.get(id) ?? null;

  // ---------------------------------------------------------------- start
  const json = async (path, optional = false) => {
    const r = await fetch(BASE + path, { cache: 'no-cache' }); if (r.ok) return r.json(); if (optional && r.status === 404) return null; throw new Error(`${path}: ${r.status}`);
  };
  async function init() {
    if (import.meta.env.PROD) sys.renderer.debug.checkShaderErrors = false;      // reading the logs of a shader stops the page; the dev server keeps them
    textures.init(sys.renderer); visibility.learnFrustum(sys.renderer); uniforms = createUniformMemory(sys.renderer, sys);
    loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(textures.ktx2());
    if (!sys.params.has('synthetic')) { files.start(); frozen.list(); try { manifest = await json('manifest.json', true); } catch (e) { sys.report('manifest', e); } }
    let mess = null; if (manifest && !tidy.stats.off) { try { tidy.use((mess = await json('tidy.json', true))); } catch (e) { sys.report('tidy.json', e); } }          // how tidy it is: what is left out (?mess=0..5, ?no=tidy)
    files.zip = manifest?.zip; if (manifest?.rooms?.length) spareLamps(); if (frozen.on && manifest?.rooms?.length) await finished(mess);
     if (manifest?.sky?.full && (sys.shot || off.has('smallsky'))) manifest.sky.hdr = manifest.sky.full;      // stills, and ?no=smallsky: the photo itself, as before
    if (!manifest?.rooms?.length) { const { createSynthetic } = await import('./synthetic.js'); synthetic = createSynthetic(sys); manifest = synthetic.manifest; plan = synthetic.plan; materials.define(synthetic.materials); if (synthetic.toSun) W.toSun.copy(synthetic.toSun); } else {
      try { const table = (await json(manifest.materials ?? 'materials.json')) ?? {}; if (sys.params.get('film') === '1') for (const [k, d] of Object.entries((await json('materials_film.json', true)) ?? {})) if (table[k]) Object.assign(table[k], d);          // ?film=1: the sheets of pictures as large as a 4K camera needs (cook/film/art/film_table.mjs)
        materials.define(table); materials.define(paints(sys, table)); } catch (e) { sys.report('materials.json', e); }      // paints.js: calmer wall paint
      if (manifest.sky?.toSun) toThree(manifest.sky.toSun, W.toSun).normalize();
    }
    W.lampScale = manifest.lampScale ?? 1; materials.define({ default: { type: 'standard', color: [0.8, 0.79, 0.77], rough: 0.6 } }); W.manifest = manifest;
    const only = sys.params.get('rooms')?.split(',');
    for (const m of manifest.rooms) {
      if (only && !only.includes(m.id)) continue;
      // loaded: in the scene, ready: every module knows it
      const r = { id: m.id, level: m.level, aabb: m.aabb ? (m.aabb.isBox3 ? m.aabb : boxToThree(m.aabb)) : new THREE.Box3(), group: null, entities: [], colliders: [], loaded: false, ready: false, hooks: [], exterior: isExterior(m), info: m }; rooms.set(m.id, r); if (r.exterior) visibility.exteriorRooms.add(m.id);
    }
    if (!plan) { const known = new Set(HOUSE.rooms.map((r) => r.id)); plan = manifest.rooms.some((r) => known.has(r.id)) ? housePlan(HOUSE) : planFromManifest([...rooms.values()].map((r) => ({ ...r.info, aabb: r.aabb }))); }
    visibility.link({ plan }); setSky(manifest.sky); W.spawnPoint = spawnFrom(manifest.spawn); const back = tidy.back(); if (back && !sys.shot) W.spawnPoint = { ...back, room: plan.roomAt(back.position.clone().setY(back.position.y + 0.8), 0.5) ?? W.spawnPoint.room };
    sys.camera.position.copy(W.spawnPoint.position); sys.camera.position.y += 1.62; sys.camera.rotation.set(W.spawnPoint.pitch, W.spawnPoint.yaw, 0, 'YXZ');
    await import('./pictures.js').then((m) => { W.pictures = m.createPictures(sys); }).catch((e) => sys.report('pictures', e));      // HOOK pictures: small sizes first, the large ones while one walks (?pictures=full loads all at once)
    await import('./crowd.js').then((m) => m.createCrowd(sys)).catch((e) => sys.report('crowd', e));      // HOOK crowd: thousands of small things (?crowd=0 leaves it out)
    W.distant = createDistant(sys, W, warmup); visibility.link({ distant: W.distant });      // what stands farther away: many materials in one call (?no=far)
    if (!off.has('tucked')) W.tucked = createTucked(sys);      // furniture behind shut fronts is not drawn (?no=tucked draws it)
  }
  /** For a file that is not of pack.mjs. Its two workers are made for that one only: 28 Dec two of the 13 workers of every start were these, and nobody ever asked them. */
  let foreigners = false; const foreign = () => { if (!foreigners) { foreigners = true; MeshoptDecoder.useWorkers?.(2); } return loader; };
  /** Rooms that are laid out already (frozen.js): whoever asks for the file of such a room early gets the finished one on its way instead, with the names of its materials. */
  async function finished(mess) {
    frozen.use(sys.moves ? await sys.moves.file : null, mess, tidy.level); const plain = files.ahead, by = new Map(manifest.rooms.map((m) => [m.glb, m]));
    files.ahead = (path, what) => { const m = what === 'room' ? by.get(path) : null; if (!m) return plain(path, what); return frozen.ahead(m, files.zip).then((f) => (f ? { parts: { materials: JSON.stringify(f.head.names.map((name) => ({ name }))) } } : plain(path, what))); };
  }
  // Light maps of lamps that are out: 47 of the 85 MB of light maps, and 36 of the first 44 (kitchen, living room, dining room, foyer, study). By day nobody sees them. Such a room stands without them, they
  // come when the whole house is there, for the room somebody stands in as soon as the engine draws, or at once when somebody reaches for the switch. Whoever left in the evening gets them right after each room: the
  // start is in the afternoon then, and 4 s after the change the lamps go on by themselves (main.js). ?no=lamplater: with the room, as before. Stills wait for them.
  const unlit = new Map(), dusk = (sys.state?.get?.('time', 'afternoon') ?? 'afternoon') !== 'afternoon';          // unlit: room id -> {room, group, gids, on}
  const shines = (id) => { const g = lights.group(id); return g.level > 0 || g.goal > 0; }, canSpare = (m) => { const l = Object.keys(m.lightmaps?.groups ?? {}); return l.length > 0 && !sys.shot && !off.has('lamplater') && !l.some(shines); };
  /** Whoever asks for the files of the first rooms early leaves those out as well. */
  function spareLamps() { const plain = files.ahead, by = new Map(); for (const m of manifest.rooms) for (const p of Object.values(m.lightmaps?.groups ?? {})) by.set(p, m); files.ahead = (path, what) => (by.has(path) && canSpare(by.get(path)) ? Promise.resolve(null) : plain(path, what)); }
  /** What stands in for them meanwhile: black, nobody asks for it while the lamps are out. */
  function noLamps() { const t = new THREE.DataArrayTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1); t.format = THREE.RGBAFormat; t.userData.linear = true; t.name = 'lamps that are out'; t.needsUpdate = true; return t; }
  async function lampMaps(l) {
    if (l.on) return; l.on = true; const { room, gids } = l, B = sys.budget, there = () => (room.group === l.group && lights.rooms.get(room.id)?.lm?.uLmGrp) || null;
    try {
      const t = await textures.lightmapArray(gids.map((g) => room.info.lightmaps.groups[g])); if (!there()) { t.dispose(); return; }
      if (B?.send) await B.send(t, { name: 'light map', rank: () => (gids.some(shines) ? -1 : B.near(room.id) + 2) }); else sys.renderer?.initTexture?.(t);
      const u = there(); if (!u) { t.dispose(); return; } const old = u.value, e = sys.render?.parts?.field?.lamps?.rooms?.get(room.id); u.value = t; lights.rooms.get(room.id).lm.uLmLin.value.y = t.userData.linear ? 1 : 0; old?.dispose(); if (e?.was) e.was.fill(0);          // the light of the room that was put together without them (render/lightfield.js) is made again
    } catch (e) { sys.report(`room ${room.id}, light maps of its lamps`, e); } finally { if (unlit.get(room.id) === l) unlit.delete(room.id); }
  }
  sys.events.on('light', ({ id, level }) => { if (level > 0) for (const l of [...unlit.values()]) if (l.gids.includes(id)) lampMaps(l); });
  const hereToo = () => { const l = unlit.get(current); if (l && !l.on && sys.loop?.frames > 0) lampMaps(l); };          // its switches are the ones one can reach
  sys.events.on('loaded', async () => { everything = true; const far = (l) => sys.budget?.near?.(l.room.id) ?? 0; for (;;) { let next = null; for (const l of unlit.values()) if (!l.on && (!next || far(l) < far(next))) next = l; if (!next) return; await lampMaps(next); } });
  /** Sky light for things outdoors that have no probes: file (sky.sh, Blender axes, radiance) or a clear-day estimate. */
  function setSky(sky) {
    const one = (v) => new ProbeVolume({ origin: [0, 0, 0], step: 1, count: [1, 1, 1], sh: v, axes: sky?.sh ? 'blender' : 'three', kind: 'radiance' });
    let sh = sky?.sh; if (!sh) { sh = new Array(27).fill(0); const up = [0.62, 0.86, 1.25], down = [0.42, 0.42, 0.38]; for (let c = 0; c < 3; c++) { sh[c] = (up[c] + down[c]) * 1.7725; sh[3 + c] = (up[c] - down[c]) * 1.5; } }
    try { materials.setSky(one(sh).sky); } catch (e) { sys.report('sky', e); }
  }
  function spawnFrom(s) {
    const pos = s?.position ?? s?.pos ?? [5.8, 1.4, 0], position = toThree(pos); let yaw = 0, pitch = 0;
    if (s?.target) { const d = toThree(s.target).sub(position); if (s.target[2] === undefined || s.eye) d.y -= 1.62; yaw = Math.atan2(-d.x, -d.z); pitch = s.pitch ?? 0; } else if (typeof s?.yaw === 'number') yaw = THREE.MathUtils.degToRad(s.yaw);     // degrees counter-clockwise from north, like Blender
    return { position, yaw, pitch, room: s?.room ?? plan.roomAt(position.clone().setY(position.y + 0.8), 0.5) };
  }

  // ---------------------------------------------------------------- rooms
  function loadRoom(id) {
    let j = jobs.get(id); if (j) return j; const room = rooms.get(id); if (!room) return Promise.resolve(null);
    j = build(room).catch((e) => { sys.report(`room ${id}`, e); return null; }); jobs.set(id, j); return j;
  }
  async function build(room) {
    const m = room.info, t0 = performance.now(), done = synthetic ? null : await frozen.take(m, files.zip); if (!done) return make(room, t0, null);
    // laid out already. If anything goes wrong with it, the room is taken out again and built from its file
    try { return await make(room, t0, done); } catch (e) { sys.report(`room ${room.id}, finished`, e); frozen.stats.failed.push(`${room.id}: ${e.message}`); try { withdraw(room, done); } catch (x) { sys.report(`room ${room.id}, taking it out`, x); } return make(room, t0, null); }
  }
  function withdraw(room, done) { const g = room.group ?? done.group; batches.remove(room); occlusion.remove(room); if (g) { lights.dropEmpties(g); g.removeFromParent(); records.remove(g); for (const e of room.entities) if (e.id && byId.get(e.id) === e.node) byId.delete(e.id); } lights.removeRoom(room.id); room.entities = []; room.colliders = []; room.records = null; room.loaded = false; room.group = null; }
  /** done: from frozen.js, or null: from the file of the room. */
  async function make(room, t0, done) {
    const m = room.info, seen = () => inView(room.id), longest = (room.longest = {}), when = (room.when = {}), lap = (k) => (v) => { when[k] = Math.round(performance.now() - t0); return v; }, note = (k) => (ms) => { longest[k] = +ms.toFixed(1); }; let group, volume = null, lm = null, late = false; lap('taken')();
    if (synthetic) ({ group, volume, lm } = await synthetic.build(room.id)); else {
      const S = m.lmScale ?? {}, hdr = (p) => /\.bc6$/i.test(p ?? ''), scaleOf = (g) => (hdr(m.lightmaps.groups[g]) ? 1 : S.groups?.[g] ?? S[g] ?? S.sky ?? 8), gids = Object.keys(m.lightmaps?.groups ?? {}).slice(0, 12); late = canSpare(m);          // MAX_GROUPS of shader.js
      const part = (what, p) => p.catch((e) => { sys.report(`room ${room.id}, ${what}`, e); return null; });
      // read beside the page and built in portions (files.js, roomfile.js); a file that is not of pack.mjs goes through GLTFLoader
      const read = done ? work.run(thawGroup(done), seen, note('read'), 'room read') : files.room(m.glb).then((f) => (f.parts ? work.run(tidied(room.id, f.parts, m.v), seen, note('read'), 'room read') : foreign().parseAsync(f.bytes, BASE + m.glb.replace(/[^/]*$/, '')).then((g) => g.scene)));
      const [scene, sky, groupTex, probes] = await Promise.all([
        read.then(lap('read')), m.lightmaps?.sky ? part('sky lightmap', textures.lightmap(m.lightmaps.sky)).then(lap('sky')) : null,
        late ? noLamps() : gids.length ? part('group lightmaps', textures.lightmapArray(gids.map((g) => m.lightmaps.groups[g]))).then(lap('lamps')) : null, m.probes ? part('probes', files.json(m.probes)).then(lap('probes')) : null,
      ]);
      group = scene; if (!done) await work.run(tidy.clear(room.id, group, m.v), seen, note('clear'), 'room clear'); if (sky) lm = { sky, skyScale: hdr(m.lightmaps.sky) ? 1 : S.sky ?? 8, groups: groupTex ? gids : [], groupTex, scales: gids.map(scaleOf) };
      if (probes) { try { volume = new ProbeVolume(probes); } catch (e) { sys.report(`room ${room.id}, probes`, e); } }
      if (!volume && !room.exterior) volume = dimVolume(room);
      if (room.id === 'ext_yard' && !manifest.rooms.some((r) => r.ground) && materials.has(LAWN)) group.add(...standInLawn(HOUSE));
    }
    group.name = room.id; group.userData.room = room.id; room.group = group;
    // names of the materials in use, so that nothing appears with a white stand-in
    const names = new Set(done?.head.names); if (!done) group.traverse((n) => { if (n.isMesh) { n.userData.fromFile = !synthetic; for (const x of [].concat(n.material)) if (x?.name) names.add(x.name.replace(/\.\d{3}$/, '')); } });
    const sets = await Promise.all([...names].map((n) => (materials.has(n) ? materials.ready(n) : null))), loaded = performance.now(); lap('pictures')();
    await Promise.all([toCard(room, [lm?.sky, lm?.groupTex]), small(sets.flatMap((s) => Object.values(s ?? {})))]); lap('card')();
    await work.run(prepare(room, { done, lm, volume }), seen, note('prepare'), 'room prepare'); const own = performance.now(); unlit.delete(room.id); if (late && lm) { const l = { room, group, gids: lm.groups, on: false }; unlit.set(room.id, l); if (everything || dusk || l.gids.some(shines)) lampMaps(l); }
    await warmup.shaders(group, work, seen, note('shaders')); const built = performance.now();
    room.frozen = done ? { key: done.key } : null; await work.run(show(room), seen, note('show'), 'room show'); const t = performance.now();          // room.longest: longest piece of work in each step, ms
    room.ms = Math.round(t - t0); room.steps = { files: Math.round(loaded - t0), prepare: Math.round(own - loaded), shaders: Math.round(built - own), show: Math.round(t - built) };
    room.ready = room.loaded; sys.events.emit('room', room); return room;
  }
  /** The room as its file has it, without the things that are not there at the chosen level (tidy.js). */
  function* tidied(id, parts, v) { return yield* buildRoom(yield* tidy.thin(id, parts, v)); }
  /** Its pictures, in rows of at most 0.5 MB (budget.js), what somebody sees soonest first. Beside the jobs: a room that waits for the card holds up no other one. */
  async function toCard(room, pictures) {
    const r = sys.renderer, B = sys.budget; if (!r?.initTexture) return; const list = [...new Set(pictures)].filter((t) => t?.isTexture), bad = (t) => (e) => sys.report(`texture ${t.name}`, e);
    if (B?.send) await Promise.all(list.map((t) => B.send(t, { name: 'light map', rank: () => B.near(room.id) }).catch(bad(t)))); else await work.run((function* () { for (const t of list) { try { r.initTexture(t); } catch (e) { bad(t)(e); } yield; } })());
  }
  /**
   * The pictures of its materials, 256 points wide at this time: each in one piece and with the sizes it has at that moment. Never in rows: while one waits its large sizes may come in (pictures.js), and then
   * the rows of the small one were written over a corner of the large one on the card (seen 28 Dec, 00:33: 47 calls that the card refused, those of the tiny sizes, the others it took).
   */
  async function small(pictures) {
    const r = sys.renderer, B = sys.budget, nap = (ms) => new Promise((ok) => { setTimeout(ok, ms); }), bytes = (t) => { let n = 0; for (const m of t.mipmaps?.length ? t.mipmaps : [t.image]) n += m?.data?.byteLength ?? 0; return n; }; if (!r?.initTexture) return; let begun = performance.now();
    for (const t of new Set(pictures)) {
      if (!t?.isTexture || (r.properties && r.properties.get(t).__version === t.version)) continue; if (B?.room && !sys.shot) { let from = performance.now(); while (!(B.left() > 0 && B.room(bytes(t)))) { await nap(4); begun = performance.now(); if (begun - from > 100) { from = begun; B.fresh?.(); } } }          // fresh: when nobody else counts the pictures
      const t0 = performance.now(); try { r.initTexture(t); } catch (e) { sys.report(`texture ${t.name}`, e); } const now = performance.now(); B?.spend?.('small pictures', now - t0); if (now - begun > 6 && !sys.shot) { await nap(0); begun = performance.now(); }
    }
  }
  /** Light, records and batches of a room that is not in the scene yet. */
  function* prepare(room, { done, lm, volume }) {
    const group = room.group;
    lights.addRoom(room.id, { lm, volume }); if (done) { yield* takeOver(room, done, [...(lm?.groups ?? []), ...(volume?.groups.keys() ?? [])]); return; } yield* index(room); room.records = yield* records.fill(group, room);
    lights.addEmpties(group, [...(lm?.groups ?? []), ...(volume?.groups.keys() ?? [])], sys.hs); freeze(group); yield;
    yield* batches.build(room, room.records); occlusion.build(room, room.records);
  }
  /** The same for a room that is laid out already: nothing is worked out, everything is taken from its lists. baked: light groups that a light map or the probes have. */
  function* takeOver(room, done, baked) {
    const { nodes, lists: { flags } } = done, lamps = []; for (let i = 0; i < flags.length; i++) if (flags[i] & F.LIGHT) lamps.push(nodes[i]); room.group.matrixAutoUpdate = false;
    yield* entitiesOf(done, room, sys.hs, note); room.records = yield* records.thaw(done, room); yield; lights.addEmpties({ traverse: (fn) => lamps.forEach(fn) }, baked, sys.hs); yield; yield* batches.thaw(room, done, room.records); let k = 0;
    for (const { kind, radius, mesh: { geometry: g } } of room.records) { if (kind === 'static' || radius > 0.9) continue; void g.index; void g.boundingBox; if (++k % 80 === 0) yield; }          // what the next line looks at, made in portions
    yield; occlusion.build(room, room.records); if (done.again) frozen.stats.again.push(`${room.id}: ${done.again} things, ${[...new Set(done.odd)].join()}`); done.release();
  }
  /** The finished room comes into the scene, then the other modules get to know it. */
  function* show(room) {
    // where everything stands is worked out before the room hangs in the scene, then its root is marked as done: or the first frame would go through all of it at once (pose.js)
    const g = room.group; let n = 0; g.updateMatrix(); g.matrixWorld.copy(g.matrix); if (!room.frozen) for (const c of g.children) { c.updateMatrixWorld(true); if (++n % 40 === 0) yield; }
    sys.scene.add(g); if (g.hsPose) { g.hsParent = sys.scene; g.hsStale = false; g.hsShown = g.visible; } g.matrixWorldNeedsUpdate = false; link(); room.loaded = true; yield;
    yield* records.retint(room.id, !room.frozen); room.hooks = []; for (const fn of [...listeners]) { if (!room.loaded) return; yield* tell(fn, room); yield; }
  }
  /** One module gets to know a room. Its hook may be a generator too, then its work is spread over several pictures. room.hooks: longest piece of each, ms. */
  function* tell(fn, room) {
    let longest = 0, t = performance.now(); const lap = () => { longest = Math.max(longest, performance.now() - t); };
    try { const g = fn(room); if (typeof g?.next === 'function') for (;;) { const done = g.next().done; lap(); if (done) break; yield; t = performance.now(); } } catch (e) { sys.report(`room ${room.id}, hook`, e); }
    lap(); room.hooks?.push(Math.round(longest));
  }
  /** A room that is not baked yet: even, dim light instead of the open sky, as much as the middle of the baked rooms has (irradiance / pi 0.004 to 0.012
      on 25 Dec, this gives 0.009). More of it shows at once: a room next door seen through a doorway burns out to white. */
  function dimVolume(room) {
    const sh = new Array(27).fill(0), sky = manifest.sky?.sh ?? [1, 1.15, 1.35]; for (let c = 0; c < 3; c++) sh[c] = 0.018 * sky[c] + 0.01 * sky[1];
    return new ProbeVolume({ origin: room.aabb.getCenter(new THREE.Vector3()).toArray(), step: 1, count: [1, 1, 1], sh, axes: 'three', kind: 'radiance' });
  }
  /** Colliders and nodes that nobody addresses (no id, hs or asset) never move inside their parent: no matrix work for them. */
  function freeze(group) {
    group.traverse((n) => { if ((n.userData.id || n.userData.hs || n.userData.asset) && !/^col_/.test(n.userData.name ?? n.name)) return; n.updateMatrix(); n.matrixAutoUpdate = false; });
  }
  function* index(room) {
    room.entities = []; room.colliders = [];
    for (const child of room.group.children) { indexTree(child, room); yield; }
  }
  function indexTree(root, room) {
    root.traverse((n) => {
      const u = n.userData, name = u.name ?? n.name; if (/^col_/.test(name)) { room.colliders.push(n); n.visible = false; return; }
      if (!u.id && !u.hs && !u.asset) return; room.entities.push({ node: n, id: u.id ?? null, asset: u.asset ?? null, hs: sys.hs(n), room });
      call(n);
    });
  }
  /** Of a finished room: two things of one name are said by app/freeze.mjs. Here each such line cost 40 ms, the stack of an error in a program of 5 MB. */
  const note = (n) => call(n, true);
  /** Notes under which name a thing is found. */
  function call(n, known = false) {
    const u = n.userData; if (u.id) {
      const old = byId.get(u.id);              // a frame and its moving leaf may share an id: the part with a function wins
      if (!old || old === n || (under(n, old) && u.hs && !old.userData.hs)) byId.set(u.id, n); else if (!known && !under(n, old)) sys.report('ids', new Error(`two things are called "${u.id}"`));
    }
    if (u.asset && !templates.has(u.asset)) templates.set(u.asset, n);
  }
  /** Finds the moving leaves of the doors that can close a doorway. */
  function link() {
    doors.length = 0; if (!plan) return; const wanted = new Map();
    for (const p of plan.portals) { p.body = p.home = null; p.closed = false; const n = p.solid && p.door ? byId.get(p.door) : null; if (n) wanted.set(n, { p, leaves: [] }); }
    for (const j of records.joints.values()) if ((j.hs.joint === 'hinge' || j.hs.joint === 'slide') && j.hs.feel !== 'lever_handle') for (let o = j.node; o; o = o.parent) wanted.get(o)?.leaves.push(j);
    // everything of the door (leaf, frame, handles) hangs in the room it opens into. visibility.js draws it also when that room is not in view
    for (const [n, d] of wanted) if (d.leaves.length) {
      const p = d.p, body = []; n.traverse((o) => { if (o.hsRec) body.push(o.hsRec); });
      if (body.some((r) => r.type === 'glass')) { p.solid = false; continue; }      // the side door of the garage has a window: shut, one still sees the yard through it
      doors.push(d); p.home = homeOf(n); p.body = body;
    }
  }
  const homeOf = (n) => { for (let o = n; o; o = o.parent) if (o.userData.room) return o.userData.room; return OUTSIDE; };
  const under = (n, root) => { for (let o = n; o; o = o.parent) if (o === root) return true; return false; };
  function unloadRoom(id) {
    const r = rooms.get(id); if (!r?.loaded) return; sys.events.emit('room:unload', r); batches.remove(r); occlusion.remove(r); lights.dropEmpties(r.group); r.group.removeFromParent(); records.remove(r.group, (gen) => { work.idle(gen).catch((e) => sys.report(`room ${id}, leaving`, e)); }); lights.removeRoom(id);
    const geos = new Set(); for (const e of r.entities) if (e.id && byId.get(e.id) === e.node) byId.delete(e.id); r.group.traverse((n) => { if (n.isMesh) geos.add(n.geometry); }); r.entities = []; r.colliders = []; r.records = null; r.loaded = r.ready = false; r.group = null; jobs.delete(id); link();
    // what nobody sees any more may take its time: thousands of buffers of the card, and the light at the doorways of the neighbours
    work.idle((function* () { let n = 0; for (const g of geos) { g.dispose(); if (++n % 30 === 0) yield; } yield* records.retint(id); })()).catch((e) => sys.report(`room ${id}, leaving`, e));
  }

  // ---------------------------------------------------------------- order of loading
  /** next( list ): takes the room out of the list that comes next. Without it one after the other. */
  async function run(ids, label, next = (list) => list.shift()) {
    const list = ids.filter((i) => rooms.has(i) && !rooms.get(i).ready); let done = 0; const total = list.length; if (label) sys.events.emit('load', { loaded: 0, total, label });
    await Promise.all(Array.from({ length: Math.min(sys.settings.parallelLoads, total) }, async () => { while (list.length) { await loadRoom(next(list)); done++; if (label) sys.events.emit('load', { loaded: done, total, label }); } }));
  }
  const exterior = () => [...rooms.values()].filter((r) => r.exterior).map((r) => r.id);
  /** The room, what is seen from it, and the outdoors. */
  const near = (id, depth = 2) => { const out = new Set(id ? [id] : []); let edge = [...out]; for (let d = 0; d < depth; d++) { const n = []; for (const r of edge) for (const p of plan.links.get(r) ?? []) { const o = p.a === r ? p.b : p.a; if (o !== OUTSIDE && !out.has(o)) { out.add(o); n.push(o); } } edge = n; } return [...[...out].filter((r) => rooms.has(r)), ...exterior()]; };
  /** In the picture as it is now (rooms through doorways and windows, the garden with its street through any of them). */
  const inView = (id) => visibility.rects.has(id) || (!!rooms.get(id)?.exterior && visibility.rects.has(OUTSIDE));
  /** Not needed for the first step: the street behind the garden, and the other storeys. What is in sight from the start all the same (the landing above the foyer) is asked for by render/waiting.js, which looks round once. ?no=later: everything at once, as before. */
  const canWait = (id, home) => { const r = rooms.get(id), h = rooms.get(home); return !!h && !h.exterior && (r.exterior ? id === 'ext_street' : r.level !== h.level); };
  async function loadStart() {
    const id = sys.params.get('room') ?? W.spawnPoint.room, all = near(id, 1), list = sys.shot || off.has('later') ? all : all.filter((r) => !canWait(r, id));
    try { visibility.apply(sys.camera); } catch (e) { sys.report('first look', e); }          // the doorways alone: rooms in the picture come first, and with them their light maps
    await run(list.length ? list : [...rooms.keys()], globalThis.document?.documentElement?.lang === 'de' ? 'Die Räume werden eingerichtet' : 'Getting the rooms ready', nearest);          // index.html sets the language of the last visit, long before src/ui is there
    try { await sys.render?.parts?.quick?.settled(60000); } catch (e) { sys.report('shaders of the start', e); }          // ordered when the page was opened: the passes of the picture, the sky, the short shaders. The first picture must not stand still for one of them
  }
  /** Seen from here first, then the fewest doors away from where the person is by now: somebody may be up the stairs while the garage is still under way. */
  function nearest(list) {
    if (sys.budget?.near) { let i = 0; for (let k = 1; k < list.length; k++) if (sys.budget.near(list[k]) < sys.budget.near(list[i])) i = k; return list.splice(i, 1)[0]; }          // here, in the picture, where he is going, next door, farther
    let i = list.findIndex(inView); if (i < 0) { const order = plan.around(current && current !== OUTSIDE ? current : W.spawnPoint.room), rank = (id) => { const k = order.indexOf(id); return k < 0 ? 1e6 : k; }; i = 0; for (let k = 1; k < list.length; k++) if (rank(list[k]) < rank(list[i])) i = k; }
    return list.splice(i, 1)[0];
  }
  async function loadRest() { if (sys.shot) return; sharpSky().catch((e) => sys.report('sky in full size', e)); await run([...plan.around(W.spawnPoint.room), ...rooms.keys()].filter((v, i, a) => a.indexOf(v) === i), null, nearest); ready.clear(); sys.events.emit('loaded'); }
  /** The sky in its full size takes the place of the small one: 3.7 MB, and as blocks for the card 8 MB there instead of 64. Same light in every direction (tools/web_files.mjs), so nothing else has to know. */
  async function sharpSky() {
    const s = manifest?.sky, sky = sys.render?.parts?.sky; if (!s?.large || s.hdr === s.full || !sky?.uniforms?.uA || !textures.blocks) return;
    const t = await textures.lightmap(s.large); t.wrapS = THREE.RepeatWrapping; for (let i = 0; i < 50 && !sky.photo; i++) await new Promise((ok) => { setTimeout(ok, 200); });
    if (!sky.photo) { t.dispose(); return; }          // the small one did not come: then it is the computed sky for now
    await work.run((function* () { if (sys.budget?.sending) yield* sys.budget.sending(t, { name: 'sky' }); else { sys.renderer.initTexture?.(t); yield; } const old = sky.photo; sky.photo = t; for (const u of [sky.uniforms.uA, sky.uniforms.uB]) if (u.value === old) u.value = t; old.dispose(); })());
  }
  async function loadAll() { await run([...rooms.keys()]); }
  async function loadAround(p, room) { const id = room ?? plan.roomAt(p, 0.5); await run(id ? near(id, 3) : [...rooms.keys()]); }

  // ---------------------------------------------------------------- things
  function find(q) {
    const hit = byId.get(q); if (hit) return hit; const [a, ...rest] = String(q).split('/'), root = rest.length ? byId.get(a) : null, part = rest.join('/');
    const match = (n, s) => { const hs = sys.hs(n); return n.userData.name === s || n.name === s || hs.name === s || hs.id === s; }; let out = null;
    if (root) { root.traverse((n) => { if (!out && match(n, part)) out = n; }); return out; }
    for (const r of rooms.values()) for (const e of r.entities) if (match(e.node, q)) return e.node; return null;
  }
  /** A new copy of an asset that is loaded somewhere. It stands at the origin of its parent; use sys.physics.spawn to get a solid one. */
  function spawn(assetId, parent = sys.scene) {
    const t = templates.get(assetId) ?? byId.get(assetId); if (!t) return null; const n = t.clone(true); n.userData.id = `${assetId}#${++spawnCount}`; n.visible = true; n.position.set(0, 0, 0); n.quaternion.identity();
    n.traverse((c) => { delete c.userData.batched; if (c.userData.tuck) c.visible = true; }); byId.set(n.userData.id, n); parent.add(n); records.add(n, null, { loose: true }); return n;
  }
  function adopt(node) { records.add(node, null, { loose: true }); return node; }

  // ---------------------------------------------------------------- frame
  let before = new Set();
  function late(dt) {
    visibility.settle(sys.scene); lights.update(dt); W.tucked?.update(); records.update(); batches.update(); W.distant?.update(); for (const d of doors) d.p.closed = d.leaves.every((j) => j.gap < 0.006);
    occlusion.update(); visibility.apply(sys.camera); wakeUp(); screens.update(); work.frame(); uniforms(); if (!sys.shot) look(sys.camera.position, sys);
    if (visibility.cameraRoom !== current) { const from = current; current = visibility.cameraRoom; sys.events.emit('player:room', { room: current, from }); }
    if (unlit.size) hereToo();
  }
  /** Rooms that were out of sight have slept (pose.js): what moved in there in the last frames counts from the first picture on. */
  function wakeUp() {
    let woke = false; for (const id of visibility.visibleRooms) if (!before.has(id)) { const r = rooms.get(id); if (r?.loaded) { r.group.updateMatrixWorld(); woke = true; } }
    if (woke && moved.size) { records.update(); visibility.apply(sys.camera); }
    const now = visibility.visibleRooms; let same = now.size === before.size; if (same) for (const id of now) if (!before.has(id)) { same = false; break; } if (!same) before = new Set(now);
  }
  createMends(sys, W); createHung(sys, W);          // things whose file is not right (mends.js), before anybody else gets to know the room
  sys.events.on('quality', () => { textures.quality(materials.each); });      // the shaders are the same on every level: numbers and sizes change (render/index.js, setQuality)
  return W;
}
