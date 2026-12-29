// A small house for the tests of world/crowd.js: the real modules of the world and of physics, without a card and without a page.
// camera pictures are taken as lists: what would be sent to the card, with matrix, index range and the thing behind it.
// Imported by crowd.test.mjs; run on its own it only builds one room and says what is in it.
import * as THREE from 'three';
import { pathToFileURL } from 'node:url';
import { BOWL, PLATE, TUMBLER, door, drawer, kit, ok } from './physics.lib.mjs';
import { SETTINGS } from '../src/core/quality.js';
import { createMaterials } from '../src/world/materials.js';
import { createLights, ProbeVolume } from '../src/world/light.js';
import { createRecords } from '../src/world/records.js';
import { createBatches } from '../src/world/batches.js';
import { createVisibility } from '../src/world/visibility.js';
import { createOcclusion } from '../src/world/occlusion.js';
import { OUTSIDE, Plan } from '../src/world/plan.js';
import { createCrowd } from '../src/world/crowd.js';

const prop = (hs) => ({ prop: true, ...hs }), rnd = (n) => { let a = n * 7919 + 13; return () => ((a = (a * 16807) % 2147483647) / 2147483647); };
/** Rooms of 6 x 2.7 x 5 m in a row along x, a doorway between each two. */
export const ROOM = { w: 6, h: 2.7, d: 5, gap: 0.2 };
const x0 = (i) => i * (ROOM.w + ROOM.gap);

/**
 * o: rooms, extra (things on racks per room), crowd (false: only what the world had before), params, tumble; mess: wall cupboards and a junk drawer as in a
 * house where people live; more(h, group, i): what else a test wants in room i; real: {id: group}, finished rooms instead of these; defs: their materials.
 */
export async function house({ rooms: count = 2, extra = 0, crowd = true, params = '', tumble = false, detail = false, playing = true, mess = false, more = null, real = null, defs: own = {} } = {}) {
  if (real) count = 0;
  const k = await kit(), { sys, scene, phys } = k, hsOf = (n) => { const h = n?.userData?.hs; return !h ? {} : typeof h === 'string' ? JSON.parse(h) : h; };
  Object.assign(sys, { canvas: { width: 1600, height: 900 }, settings: { ...SETTINGS.high }, params: new URLSearchParams(params), timeOfDay: 'afternoon', hs: hsOf, shot: false }); const old = sys.state.get.bind(sys.state); sys.state.get = (key, def) => (sys.state.has(key) ? old(key) : def);
  const tex = () => new THREE.Texture(), textures = { white: tex(), flat: tex(), whiteLinear: tex(), black: tex() }, materials = createMaterials(sys, textures), lights = createLights(sys, materials), visibility = createVisibility(sys);
  const defs = { default: { color: [0.8, 0.8, 0.8] }, glass: { type: 'glass', color: [1, 1, 1] }, wall: { color: [0.9, 0.9, 0.9] }, oak: { color: [0.6, 0.5, 0.4] }, cabinetry_white: { color: [0.86, 0.85, 0.82] }, cabinetry_nickel: { color: [0.6, 0.58, 0.55], metal: 1 }, ...own }; for (let i = 0; i < 12; i++) defs[`paint_${i}`] = { color: [0.1 + i * 0.07, 0.5, 0.4], rough: 0.3 + i * 0.05 }; materials.define(defs); const flat = {}; for (const n of Object.keys(defs)) flat[n] = Object.assign(new THREE.MeshStandardMaterial(), { name: n });
  const planRooms = new Map(), portals = []; for (let i = 0; i < count; i++) { planRooms.set('r' + i, { id: 'r' + i, level: 'f1', boxes: [new THREE.Box3(new THREE.Vector3(x0(i), 0, -ROOM.d / 2), new THREE.Vector3(x0(i) + ROOM.w, ROOM.h, ROOM.d / 2))] }); if (i) { const x = x0(i) - ROOM.gap / 2; portals.push({ id: `p${i}`, a: `r${i - 1}`, b: `r${i}`, points: [[x, 0, 0.6], [x, 0, 1.5], [x, 2, 1.5], [x, 2, 0.6]].map((p) => new THREE.Vector3(...p)) }); } }
  for (const [id, g] of Object.entries(real ?? {})) planRooms.set(id, { id, level: 'f1', boxes: [new THREE.Box3().setFromObject(g)] });
  const plan = new Plan(planRooms, portals), batches = createBatches(sys, { visibility, materials }), occlusion = createOcclusion(sys, { visibility }), records = createRecords(sys, { materials, lights, batches, occlusion, visibility, plan: () => plan, hsOf });
  visibility.link({ plan, records, batches, occlusion }); scene.matrixAutoUpdate = false; visibility.install(scene); visibility.mainFrustum = new THREE.Frustum(); sys.camera.position.set(3, 1.6, 2);
  const listeners = [], W = { rooms: new Map(), materials, lights, visibility, records, batches, occlusion, get plan() { return plan; }, onRoom: (f) => { listeners.push(f); return () => {}; }, roomAt: (p) => plan.roomAt(p, 0.35), adopt: (n) => { records.add(n, null, { loose: true }); return n; }, release: (n) => records.remove(n), touch: records.touch };
  sys.world = W; const C = crowd ? createCrowd(sys, W) : null; if (C) { C.lens.exact = !detail; if (!detail) Object.defineProperty(C.lens, 'exact', { get: () => true, set() {} }); } W.onRoom((r) => phys.build(r.group, r.id)); if (tumble) { const { Tumble } = await import('../src/behaviors/tumble.js'); sys.tumble = new Tumble(sys); }
  sys.player = phys.player; phys.player.enabled = false; phys.player.position.set(3, 0, 1.5); phys.playing = playing;

  // ---------------------------------------------------------------- things
  const lathe = (p, n) => new THREE.LatheGeometry(p.map(([x, y]) => new THREE.Vector2(x, y)), n), shape = { plate: lathe(PLATE, 48), bowl: lathe(BOWL, 48), tumbler: lathe(TUMBLER, 40), box: new THREE.BoxGeometry(0.06, 0.09, 0.04), book: new THREE.BoxGeometry(0.15, 0.03, 0.21), can: new THREE.CylinderGeometry(0.033, 0.033, 0.11, 40, 6), spoon: new THREE.BoxGeometry(0.02, 0.008, 0.16), ball: new THREE.SphereGeometry(0.035, 32, 20),
    // what ends up in the third drawer from the left: a battery (AA, 14.5 x 50.5 mm), a pencil stub, matches, a key, a roll of tape, kitchen scissors, a die
    battery: new THREE.CylinderGeometry(0.00725, 0.00725, 0.0505, 20, 6).rotateX(Math.PI / 2), pencil: new THREE.CylinderGeometry(0.0037, 0.0037, 0.11, 6, 4).rotateX(Math.PI / 2), match: new THREE.BoxGeometry(0.053, 0.015, 0.036), key: new THREE.BoxGeometry(0.023, 0.0022, 0.055), tape: new THREE.CylinderGeometry(0.034, 0.034, 0.019, 32, 2), scissors: new THREE.BoxGeometry(0.075, 0.009, 0.19), die: new THREE.BoxGeometry(0.016, 0.016, 0.016) };
  const stand = { plate: 0, bowl: 0, tumbler: 0, box: 0.045, book: 0.015, can: 0.055, spoon: 0.004, ball: 0.035, battery: 0.00725, pencil: 0.0037, match: 0.0075, key: 0.0011, tape: 0.0095, scissors: 0.0045, die: 0.008 }, square = ['box', 'book', 'spoon', 'match', 'key', 'scissors', 'die'];
  function thing(g, name, kind, mat, at, turn = 0, hs = {}) { const m = new THREE.Mesh(shape[kind], flat[mat]); m.name = name; m.position.set(at[0], at[1] + stand[kind], at[2]); m.rotation.y = turn; m.userData = { id: name, fromFile: true, hs: JSON.stringify(prop({ mass: 0.2, mat: 'ceramic', collider: square.includes(kind) ? 'box' : 'hull', ...hs })) }; g.add(m); return m; }
  const solid = (g, name, size, at, mat = 'oak') => { const m = new THREE.Mesh(new THREE.BoxGeometry(...size), flat[mat]); m.name = name; m.position.set(...at); m.userData = { id: name, fromFile: true }; g.add(m); const c = new THREE.Mesh(new THREE.BoxGeometry(...size), flat.default); c.name = 'col_' + name; c.position.set(...at); c.visible = false; g.add(c); return m; };

  /** One door of a wall cupboard, hinged at x, reaching to side (1: to the right). what: panel, glass (a frame with a pane), slats. Named like the cabinets of the real kitchen. */
  function leaf(K, name, [x, y, z], w, h, side, what, hs = {}) {
    const d = K.node(name, [x, y, z], K.scene, { joint: 'hinge', axis: side > 0 ? '-z' : 'z', min: 0, max: 105, name, feel: 'cabinet_soft', ...hs }), put = (n, size, at, mat) => { const m = K.box(n, size, [side * at[0], at[1], at[2]], d); m.material = flat[mat]; m.userData.fromFile = true; const c = K.box('col_' + n, size, [side * at[0], at[1], at[2]], d); c.visible = false; };
    if (what === 'panel') put('panel', [w, h, 0.02], [w / 2, h / 2, 0.01], 'cabinetry_white');
    else {
      const f = 0.055; for (const [n, size, at] of [['left', [f, h, 0.02], [f / 2, h / 2, 0.01]], ['right', [f, h, 0.02], [w - f / 2, h / 2, 0.01]], ['low', [w - 2 * f, f, 0.02], [w / 2, f / 2, 0.01]], ['high', [w - 2 * f, f, 0.02], [w / 2, h - f / 2, 0.01]]]) put(n, size, at, 'cabinetry_white');
      if (what === 'glass') put('pane', [w - 2 * f, h - 2 * f, 0.004], [w / 2, h / 2, 0.01], 'glass'); else for (let y0 = f + 0.02, n = 0; y0 < h - f - 0.02; y0 += 0.05, n++) put('slat' + n, [w - 2 * f, 0.034, 0.008], [w / 2, y0 + 0.01, 0.01], 'cabinetry_white');
    }
    put('pull', [0.012, 0.13, 0.03], [w - 0.035, 0.12, 0.035], 'cabinetry_nickel'); return d;
  }
  /** Four wall cupboards over the counter. A: two doors, full, nothing in it stands in line. B: a glass door. C: slats. D: its door stands open a hand's breadth since breakfast. */
  function cupboards(g, id, X, K, paint) {
    const y = 1.45, h = 0.7, z = -2.18, t = 0.018, wood = 'cabinetry_white'; let n = 0;
    for (const [name, x, w, doors, what] of [['A', X + 0.7, 0.8, 2, 'panel'], ['B', X + 1.55, 0.45, 1, 'glass'], ['C', X + 2.05, 0.45, 1, 'slats'], ['D', X + 2.55, 0.45, 1, 'panel']]) {
      for (const [k, size, at] of [['l', [t, h, 0.32], [x + t / 2, y + h / 2, z - 0.16]], ['r', [t, h, 0.32], [x + w - t / 2, y + h / 2, z - 0.16]], ['b', [w, t, 0.32], [x + w / 2, y + t / 2, z - 0.16]], ['t', [w, t, 0.32], [x + w / 2, y + h - t / 2, z - 0.16]], ['s', [w - 2 * t, t, 0.28], [x + w / 2, y + 0.35, z - 0.18]]]) solid(g, `${id}_${name}board_${k}`, size, at, wood);
      if (doors === 2) { leaf(K, `${id}_${name}left`, [x + 0.0015, y, z + 0.001], w / 2 - 0.003, h, 1, what); leaf(K, `${id}_${name}right`, [x + w - 0.0015, y, z + 0.001], w / 2 - 0.003, h, -1, what); } else leaf(K, `${id}_${name}door`, [x + 0.0015, y, z + 0.001], w - 0.003, h, 1, what, name === 'D' ? { start: 24 } : {});
      const low = y + t + 0.0002, high = y + 0.35 + t / 2 + 0.0002, put = (kind, dx, yy, dz, turn, hs) => thing(g, `${id}_${name}_${n++}`, kind, kind === 'tumbler' ? 'glass' : kind === 'plate' || kind === 'bowl' ? 'paint_1' : paint(), [x + dx, yy, z - dz], turn, hs);
      if (name === 'A') {
        for (let p = 0; p < 5; p++) put('plate', 0.19 + 0.003 * (p % 3), low + p * 0.0097, 0.158 + 0.002 * (p % 2), p * 2.3, { mass: 0.45 }); put('bowl', 0.46, low, 0.13, 0.4, { mass: 0.5 }); put('can', 0.6, low, 0.25, 1); put('can', 0.67, low, 0.21, 2.2); put('can', 0.7, low, 0.06, 0.3); put('tumbler', 0.72, low, 0.15, 0, { mat: 'glass', mass: 0.28 });
        put('box', 0.08, high, 0.2, 0.12); put('box', 0.15, high, 0.19, -0.05); put('box', 0.29, high, 0.23, 0.5); put('book', 0.5, high, 0.18, 0.2, { mass: 0.4 }); put('can', 0.52, high + 0.0302, 0.2, 0); put('can', 0.72, high, 0.1, 0);
      } else if (name === 'B') { for (const [dx, dz] of [[0.09, 0.09], [0.18, 0.12], [0.3, 0.2], [0.36, 0.08]]) put('tumbler', dx, low, dz, dx * 40, { mat: 'glass', mass: 0.28 }); put('bowl', 0.2, high, 0.15, 1, { mass: 0.5 }); }
      else if (name === 'C') { put('book', 0.15, low, 0.16, 0.3, { mass: 0.4 }); put('book', 0.16, low + 0.0302, 0.17, -0.2, { mass: 0.4 }); put('can', 0.35, low, 0.1, 0); put('box', 0.2, high, 0.2, 0.9); }
      else { put('can', 0.1, low, 0.1, 0); put('can', 0.18, low, 0.17, 1.4); put('box', 0.33, low, 0.12, 0.3); put('spoon', 0.2, high, 0.15, 0.7, { mass: 0.05, mat: 'metal' }); }
    }
  }
  /** Twenty-eight odd things that somebody threw into a drawer, in three layers above each other; they find their places themselves. */
  function junk(g, id, at, r, paint) {
    const kinds = ['pencil', 'battery', 'scissors', 'key', 'match', 'tape', 'battery', 'die', 'pencil', 'key']; let n = 0;
    for (const [layer, count] of [[0, 10], [1, 10], [2, 8]]) for (let c = 0; c < count; c++) { const kind = kinds[(c + layer * 3) % kinds.length], long = kind === 'scissors' || kind === 'pencil'; thing(g, `${id}_d3_${n++}`, kind, paint(), [at[0] - 0.2 + (c % 5) * 0.1 + 0.008 * (r() - 0.5), at[1] + 0.0112 + layer * 0.026, at[2] - 0.13 - Math.floor(c / 5) * 0.22 + 0.01 * (r() - 0.5)], long ? 0.25 * (r() - 0.5) : r() * 6, { mass: kind === 'scissors' ? 0.12 : 0.02, mat: ['battery', 'key', 'scissors'].includes(kind) ? 'metal' : 'plastic' }); }
  }

  function furnish(i) {
    const id = 'r' + i, g = new THREE.Group(), X = x0(i), mid = X + ROOM.w / 2, r = rnd(i + 1), K = { ...k, scene: g }; g.name = id; g.userData.room = id; let n = 0; const paint = () => `paint_${Math.floor(r() * 12)}`;
    solid(g, id + '_floor', [ROOM.w + ROOM.gap, 0.2, ROOM.d], [mid, -0.1, 0], 'wall'); solid(g, id + '_back', [ROOM.w, ROOM.h, 0.1], [mid, ROOM.h / 2, -ROOM.d / 2 - 0.05], 'wall'); solid(g, id + '_ceiling', [ROOM.w, 0.1, ROOM.d], [mid, ROOM.h + 0.05, 0], 'wall'); if (i) for (const [z, d] of [[-0.95, 3.1], [2, 1]]) solid(g, `${id}_side${z}`, [0.1, ROOM.h, d], [X - ROOM.gap / 2, ROOM.h / 2, z], 'wall');
    solid(g, id + '_table', [1.6, 0.04, 0.9], [mid, 0.73, 0.4]);
    for (let p = 0; p < 6; p++) thing(g, `${id}_plate${p}`, 'plate', 'paint_1', [mid - 0.4, 0.7502 + p * 0.0097, 0.4], r() * 6, { mass: 0.45 }); thing(g, id + '_bowl', 'bowl', 'paint_1', [mid + 0.3, 0.7502, 0.3], 0, { mass: 0.5 }); for (let t = 0; t < 3; t++) thing(g, `${id}_glass${t}`, 'tumbler', 'glass', [mid + 0.05 + t * 0.09, 0.7502, 0.6 + 0.02 * r()], r() * 6, { mat: 'glass', mass: 0.28 }); thing(g, id + '_ball', 'ball', 'paint_3', [mid + 0.6, 0.7502, 0.2], 0.3, { mat: 'rubber', mass: 0.06 });
    // a run of drawers below a counter: top, bottom, back, and boards between them
    solid(g, id + '_counter', [2.6, 0.03, 0.62], [X + 1.9, 0.9, -2.2]); solid(g, id + '_base', [2.6, 0.02, 0.62], [X + 1.9, 0.66, -2.2]); solid(g, id + '_rear', [2.6, 0.24, 0.02], [X + 1.9, 0.78, -2.46 - 0.05]); for (let d = 0; d <= 4; d++) solid(g, `${id}_board${d}`, [0.02, 0.24, 0.62], [X + 0.7 + d * 0.62 - 0.02, 0.78, -2.2]);
    for (let d = 0; d < 4; d++) { const at = [X + 0.99 + d * 0.62, 0.69, -1.93], D = drawer(K, { id: `${id}_drawer${d}` }, at, `${id}_drawer${d}`); D.traverse((m) => { if (m.isMesh) { m.material = flat.oak; m.userData.fromFile = true; } }); if (mess && d === 3) junk(g, id, at, r, paint); else for (let s = 0; s < 10; s++) thing(g, `${id}_d${d}_${s}`, s % 5 === 4 ? 'can' : 'spoon', paint(), [at[0] - 0.225 + (s % 5) * 0.105, at[1] + 0.0102, at[2] - 0.12 - Math.floor(s / 5) * 0.22], s % 5 === 4 ? 0 : 0.1 * (r() - 0.5), { mass: 0.05, mat: 'metal' }); }
    // an open shelf, and racks for as many things as a test wants
    solid(g, id + '_shelf', [1.8, 0.03, 0.3], [X + 4.6, 1.3, -2.3]); for (let b = 0; b < 8; b++) thing(g, `${id}_book${b}`, 'book', b < 4 ? 'paint_5' : paint(), [X + 4 + (b % 4) * 0.22, 1.3152 + Math.floor(b / 4) * 0.0302, -2.3], 0.15 * (r() - 0.5), { mat: 'paper', mass: 0.4 });
    const kinds = ['box', 'can', 'ball', 'bowl', 'plate', 'tumbler'], per = 32, step = 0.17; for (let e = 0; e < extra; e += 1) { const row = Math.floor(e / per), lane = row % 3, h = Math.floor(row / 3); if (e % per === 0) solid(g, `${id}_rack${row}`, [per * step, 0.02, 0.28], [mid, 0.12 + h * 0.24, 1.2 + lane * 0.42]); const kind = kinds[(e + row) % kinds.length], w = kind === 'plate' ? 'can' : kind === 'bowl' ? 'box' : kind; thing(g, `${id}_x${e}`, w, paint(), [mid - (per * step) / 2 + step * (0.5 + (e % per)), 0.1302 + h * 0.24, 1.2 + lane * 0.42 + 0.03 * (r() - 0.5)], r() * 6, w === 'ball' ? { mat: 'rubber', mass: 0.06 } : {}); n++; }
    if (mess) cupboards(g, id, X, K, paint); more?.({ ...k, thing, solid, leaf, shape, stand, flat, K, X }, g, i); return g;
  }
  const pieces = [];      // ms of every piece of batches.build()
  function* timed(g) { for (;;) { const t = performance.now(), r = g.next(); pieces.push(performance.now() - t); if (r.done) return; yield; } }
  function* build(room) {
    const c = room.aabb.getCenter(new THREE.Vector3()); room.group = real?.[room.id] ?? furnish(+room.id.slice(1)); lights.addRoom(room.id, { lm: null, volume: new ProbeVolume({ axes: 'three', origin: c.toArray(), step: 1, count: [1, 1, 1], sh: new Array(27).fill(0.2), kind: 'radiance' }) }); yield;
    room.records = yield* records.fill(room.group, room); yield* timed(batches.build(room, room.records)); occlusion.build(room, room.records); scene.add(room.group); room.group.updateMatrixWorld(true); room.loaded = true; yield; yield* records.retint(room.id); for (const f of listeners) { const g = f(room); if (typeof g?.next === 'function') yield* g; yield; }
  }
  /** each(n): called after every piece of the loading. */
  function load(id, each) { const room = W.rooms.get(id) ?? { id, level: 'f1', aabb: planRooms.get(id).boxes[0], exterior: false }; W.rooms.set(id, room); let n = 0; for (const _ of build(room)) each?.(n++); }      // eslint-disable-line no-unused-vars
  function unload(id) { const r = W.rooms.get(id); phys.removeRoom(id); batches.remove(r); occlusion.remove(r); records.remove(r.group); r.group.removeFromParent(); lights.removeRoom(id); r.loaded = false; r.group = null; for (const _ of records.retint(id)); W.rooms.delete(id); }      // eslint-disable-line no-unused-vars

  // ---------------------------------------------------------------- a picture
  function late() { scene.updateMatrixWorld(); sys.camera.updateMatrixWorld(); records.update(); batches.update(); occlusion.update(); visibility.apply(sys.camera); }
  /** Seconds of play: steps, pictures. each(t) before every picture. */
  function play(s, each) { const n = Math.round(s * 60); for (let i = 0; i < n; i++) { each?.(i / 60); sys.tumble?.fixed(1 / 120); phys.fixed(1 / 120); sys.tumble?.fixed(1 / 120); phys.fixed(1 / 120); phys.update(1 / 60, 1); sys.tumble?.update(1 / 60); late(); sys.time += 1 / 60; } }
  const wait = (ms) => new Promise((f) => setTimeout(f, ms));
  /** What the renderer would send for this camera: name -> {matrix, count, by}. Fails when something is sent twice. */
  function picture(camera = sys.camera, main = true) {
    const out = new Map(), calls = { n: 0, tris: 0 }, put = (m, matrix, count, by) => { const id = m.userData.id ?? `${m.parent?.userData.id}/${m.name}`; ok(!out.has(id), `${id} is drawn twice (${out.get(id)?.by}, ${by})`); out.set(id, { mesh: m, matrix, count, by }); calls.tris += count / 3; };
    camera.updateMatrixWorld(); const f = main ? visibility.mainFrustum : new THREE.Frustum(); f.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth);
    if (main) scene.onBeforeRender({ shadowMap: { enabled: false } }); const seen = new Set();
    const visit = (o) => {
      if (!o.visible) return; ok(!seen.has(o), `${o.name} is visited twice`); seen.add(o);
      if (o.isBatchedMesh) { if (o.intersectsFrustum(f)) { o.onBeforeRender(null, scene, camera); let any = false; const g = o.geometry, ids = o._indirectTexture.image.data, bytes = g.index ? g.index.array.BYTES_PER_ELEMENT : 1; for (let i = 0; i < o._multiDrawCount; i++) if (o._multiDrawCounts[i] > 0) { any = true; for (const [k, start, count] of stretch(o, ids[i], o._multiDrawStarts[i] / bytes, o._multiDrawCounts[i])) { const r = o.recs[k]; if (r.batched && !(main && (r.far || (r.culled && o.runs)))) put(r.mesh, o.getMatrixAt(k, new THREE.Matrix4()), count, { batch: o, start }); } } if (any) calls.n++; } }
      else if (o.isMesh && o.intersectsFrustum(f)) { calls.n++; put(o, o.matrixWorld.clone(), o.geometry.index?.count ?? o.geometry.attributes.position.count, 'self'); }
      for (const c of o.children) visit(c);
    };
    for (const o of [...scene.children]) visit(o); if (main) scene.onAfterRender(); out.calls = calls.n; out.tris = calls.tris; return out;
  }
  /** Who is in one line of the list of a batch? The member of that line, or, when its corners carry the number of their member (hsMember), everybody whose corners lie in the stretch: [member, first, count]. */
  function stretch(o, id, from, count) {
    const m = o.geometry.attributes.hsMember, ix = o.geometry.index; if (!m) return [[id, from, count]]; const at = (i) => m.array[ix ? ix.array[i] : i]; if (!(at(from) > 1.5)) return [[id, from, count]]; const out = [];
    for (let i = from, k = -1; i < from + count; i++) { const n = at(i) - 2; if (n !== k) { k = n; out.push([k, i, 0]); } out[out.length - 1][2]++; } return out.filter(([k]) => o.recs[k]);
  }
  /** Corner positions of everything a picture entry draws, in the order of its indices. */
  function corners(e) { const g = e.by === 'self' ? e.mesh.geometry : e.by.batch.geometry, p = g.attributes.position, s = e.by === 'self' ? 0 : e.by.start, a = new Float32Array(e.count * 3); for (let i = 0; i < e.count; i++) { const v = g.index ? g.index.array[s + i] : s + i; a[i * 3] = p.getX(v); a[i * 3 + 1] = p.getY(v); a[i * 3 + 2] = p.getZ(v); } return a; }
  const look = (from, to) => { sys.camera.position.set(...from); sys.camera.lookAt(...to); sys.camera.updateMatrixWorld(); };
  const find = (id) => { let n = null; scene.traverse((o) => { if (o.userData.id === id) n = o; }); return n; };
  return { ...k, W, C, pieces, load, unload, late, play, wait, picture, corners, look, find, thing, solid, shape, flat, plan, rec: (id) => phys.byNode.get(find(id)), OUTSIDE };
}
export { door };

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) { const h = await house({ rooms: 1, mess: true }); h.load('r0'); h.late(); const p = h.picture(); console.log(`one room: ${h.W.records.byMesh.size} meshes, ${h.phys.props.size} things, ${p.calls} calls for ${p.size} drawn`, h.C.stats(), h.problems); process.exit(0); }
