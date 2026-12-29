// Does it make sense while one plays? The real app, the real engine, the rooms exactly as they were assembled last (build/scene/*.json and .bin, not the older packed ones), no card, no browser.
// Takes away or opens what carries things and looks at the neighbourhood afterwards: what hangs in the air, what went into something, which door or drawer goes through a chair or a wall.
//   node app/test/sense.test.mjs                      made up cases: does the finder see what hangs, lies, leans and sticks in something (a few seconds)
//   node app/test/sense.test.mjs pack                 the app of now as one file (build/t/makes_sense/app), once after changes in app/src, else --src
//   node --max-old-space-size=900 app/test/sense.test.mjs f1_dining [--what glued,cords,sweep,once,carry,parts,doors,far,water,break] [--with other,rooms --all] [--mess 2] [--only 'part of an id'] [--share 1/3] [--limit 200]
// One room per run. Result: build/t/makes_sense/out/<room>.<what>.json and a list on the page, the silliest first.
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';

const ROOT = path.resolve(import.meta.dirname, '../..'), HOME = path.join(ROOT, 'build/t/makes_sense'), OUT = path.join(HOME, 'out');
const arg = (n, d = null) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1] ?? true; }, flag = (n) => process.argv.includes(`--${n}`);
const APP = path.join(HOME, 'app', arg('app', 'app.mjs'));          // --app app_fix.mjs: the same with patches that are not in yet
const HANG = 0.003;          // metres: farther above what is below it a thing hangs in the air
const IN = 0.006;            // metres: deeper in something than this can be seen
const mm = (x) => +(x * 1000).toFixed(1), xyz = (p) => `x ${p.x.toFixed(2)} y ${(-p.z).toFixed(2)} z ${p.y.toFixed(2)}`;

const solid = (c) => c.isValid() && !c.isSensor();
// ================================================================ the finder
/** THREE, phys: of the app or of the test kit. */
export function finder(THREE, phys) {
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), _m = new THREE.Matrix4();
  const id = (n) => { let own = ''; for (let o = n; o; o = o.parent) { if (o.userData?.id) return own ? `${o.userData.id}/${own}` : o.userData.id; own ||= o.name; } return n?.name || 'nothing'; };
  const pose = (r) => { if (r.body && !(r.joint && r.joint.mode === 'control')) { const t = r.body.translation(), q = r.body.rotation(); return [V(t.x, t.y, t.z), Q().set(q.x, q.y, q.z, q.w)]; } const p = V(), q = Q(); r.node.updateWorldMatrix(true, false); r.node.matrixWorld.decompose(p, q, V()); return [p, q]; };
  /** World box of a loose thing or a moving part: middle and half size. */
  function box(r) { const [p, q] = pose(r), bc = r.joint ? r.joint.bc : r.bc, bh = r.joint ? r.joint.bh : r.bh, e = _m.makeRotationFromQuaternion(q).elements, c = bc.clone().applyQuaternion(q).add(p); return { c, h: V(Math.abs(e[0]) * bh.x + Math.abs(e[4]) * bh.y + Math.abs(e[8]) * bh.z, Math.abs(e[1]) * bh.x + Math.abs(e[5]) * bh.y + Math.abs(e[9]) * bh.z, Math.abs(e[2]) * bh.x + Math.abs(e[6]) * bh.y + Math.abs(e[10]) * bh.z) }; }
  /** Everything within m of it: [{o, d (metres, below 0: inside), n (from it to the other)}], the deepest place per neighbour. */
  function contacts(r, m = 0.006, want = null) {
    const { c, h } = box(r), out = []; h.addScalar(m + 0.002);
    for (const o of phys.near(c, h)) { if (o === r || o.kind === 'player' || o.kind === 'pick' || (want && !want(o))) continue; let best = null, low = null; for (const a of r.colliders ?? []) if (solid(a)) for (const b of o.colliders ?? []) { if (!solid(b)) continue; const k = a.contactCollider(b, m); if (!k) continue; if (!best || k.distance < best.d) best = { o, d: k.distance, n: V(k.normal1.x, k.normal1.y, k.normal1.z), p: V(k.point1.x, k.point1.y, k.point1.z) }; if (k.normal1.y < -0.25 && (!low || k.distance < low)) low = k.distance; } if (best) { best.low = low; out.push(best); } }
    return out;
  }
  /** What does it lie on, stand on or lean on? {on: [records], side: [records that only touch it at the side], gap} */
  function rests(r) { const l = contacts(r, 0.008), on = l.filter((x) => x.low !== null && x.low < HANG), side = l.filter((x) => !on.includes(x) && x.d < HANG); return { on, side, all: l }; }
  /** Somebody holds it on purpose: a hook, a nail, a cord, a behaviour that carries it. */
  function bound(r) {
    const b = r.body, hs = r.hs ?? {}; if (r.held) return 'in the hand'; if (!b?.isValid?.()) return 'no body'; if (!b.isDynamic()) return 'not a loose body'; const i = b.effectiveInvMass(); if (b.isEnabled() && !i.x && !i.y && !i.z) return 'held by a behaviour'; if (b.gravityScale() < 0.2) return 'without weight';
    let n = 0; phys.world.impulseJoints?.forEach((j) => { if (j.body1()?.handle === b.handle || j.body2()?.handle === b.handle) n++; }); if (n) return 'on a cord or a hook'; if (hs.hang) return 'hangs on a hook'; return null;
  }
  /** Metres of air below its lowest point, straight down from nine places. */
  function air(r) { const { c, h } = box(r); let g = Infinity, on = null; for (const fx of [0, -0.7, 0.7]) for (const fz of [0, -0.7, 0.7]) { const top = c.y; const hit = phys.raycast(V(c.x + fx * h.x, top, c.z + fz * h.z), V(0, -1, 0), 4, { exclude: r.node }); if (hit && hit.distance - h.y < g) { g = hit.distance - h.y; on = hit.rec; } } return { gap: g, on }; }
  /** Null when all is well, else {why, gap, on}. Only for things at rest. */
  function hangs(r) {
    if (!r.body?.isValid?.()) return null; const b = r.body, l = b.linvel(); if (b.isEnabled() && !b.isSleeping() && Math.hypot(l.x, l.y, l.z) > 0.1) return { why: 'still moving', gap: 0, on: null, moving: true };
    const s = rests(r); if (s.on.length) return null; const by = bound(r); if (by) return null; const a = air(r); if (s.side.length) return a.gap > 0.01 ? { why: `only touches ${s.side.slice(0, 2).map((x) => id(x.o.node)).join(' and ')} at the side`, gap: a.gap, on: a.on, side: true } : null; if (a.gap < HANG) return null; return { why: b.isSleeping() ? 'asleep in the air' : b.isEnabled() ? 'awake in the air' : 'switched off in the air', gap: a.gap, on: a.on };
  }
  return { V, Q, id, pose, box, contacts, rests, bound, air, hangs };
}

// ================================================================ made up cases
async function selftest() {
  const { house, suite } = await import('./interact.kit.mjs'), { test, ok, say, run } = suite();
  const prop = (mass = 0.3, more = {}) => ({ prop: true, mass, mat: 'wood', collider: 'box', ...more });
  test('lying, stacked, leaning, hung up, in the air, inside', async () => {
    const k = await house(); k.solid('floor', [6, 0.4, 6], [0, -0.2, 0]); k.solid('wall', [6, 2, 0.1], [0, 1, -1.05]); const lies = k.box('lies', [0.2, 0.1, 0.2], [1, 0.0502, 0], k.scene, prop()), top = k.box('top', [0.1, 0.05, 0.1], [1, 0.1254, 0], k.scene, prop()), hung = k.box('hung', [0.1, 0.1, 0.02], [-1, 1.2, -0.9], k.scene, prop()), air = k.box('air', [0.1, 0.1, 0.1], [0, 1, 0], k.scene, prop()), into = k.box('into', [0.2, 0.2, 0.2], [-2, 0.1002, 0], k.scene, prop(2)); k.build(); k.phys.settle(); k.phys.playing = true;
    const F = finder(k.THREE, k.phys), r = (n) => k.phys.recOf(n); r(hung).body.lockTranslations(true, false); r(hung).body.lockRotations(true, false); k.phys.place(air, F.V(0, 1.0, 0)); r(air).body.setEnabled(false);
    ok(!F.hangs(r(lies)), 'a box on the floor'); ok(!F.hangs(r(top)), 'a box on a box'); ok(!F.hangs(r(hung)), 'nailed to the wall'); const h = F.hangs(r(air)); ok(h && Math.abs(h.gap - 0.95) < 0.02, `in the air ${h?.gap} ${h?.why}`); ok(F.rests(r(top)).on[0].o === r(lies), 'what is it standing on'); ok(F.rests(r(lies)).on.length === 1, 'the upper one does not carry the lower one');
    k.phys.place(into, F.V(0, 0.1002, -0.96)); k.phys.world.propagateModifiedBodyPositionsToColliders?.(); const d = F.contacts(r(into)).find((x) => x.o.node.name === 'wall'); ok(d && Math.abs(d.d + 0.06) < 0.004, `60 mm in the wall: ${d?.d}`); say(`the wall is ${mm(-d.d)} mm in it, the air box ${mm(h.gap)} mm up`);
  });
  await run();
}

// ================================================================ the app as one file
async function pack() {
  const text = fs.readFileSync(path.join(import.meta.dirname, 'join/visits/pack.mjs'), 'utf8').replace(/build\/t\/playtest\/app'/, "build/t/makes_sense/app'").replace('const HERE = import.meta.dirname', `const HERE = ${JSON.stringify(path.join(import.meta.dirname, 'join/visits').replaceAll('\\', '/'))}`).replace("from 'rolldown'", `from ${JSON.stringify(pathToFileURL(path.join(ROOT, 'app/node_modules/rolldown/dist/index.mjs')).href)}`);
  fs.mkdirSync(HOME, { recursive: true }); const f = path.join(HOME, 'pack.mjs'); fs.writeFileSync(f, text); await import(pathToFileURL(f).href);
}

// ================================================================ the rooms as they were assembled last
/** build/scene/<room>.json and .bin -> what the app expects at /build/rooms/<room>.glb (nothing left out, nothing packed). */
export function glbOf(room) {
  const S = path.join(ROOT, 'build/scene'), d = JSON.parse(fs.readFileSync(path.join(S, `${room}.json`), 'utf8')), bin = fs.readFileSync(path.join(S, `${room}.bin`)), CT = { f32: 5126, u32: 5125, u16: 5123, u8: 5121, i16: 5122, i8: 5120 }, SIZE = { f32: 4, u32: 4, u16: 2, u8: 1, i16: 2, i8: 1 };
  const j = { asset: { version: '2.0' }, buffers: [{ byteLength: bin.length }], bufferViews: [], accessors: [], materials: [], meshes: [], nodes: [], scenes: [{ nodes: [] }], scene: 0 }, mats = new Map(), mat = (n) => { if (!mats.has(n)) { mats.set(n, j.materials.length); j.materials.push({ name: n }); } return mats.get(n); };
  const acc = (a, box) => { j.bufferViews.push({ buffer: 0, byteOffset: a.o, byteLength: a.n * a.w * SIZE[a.t] }); j.accessors.push({ bufferView: j.bufferViews.length - 1, componentType: CT[a.t], count: a.n, type: ['', 'SCALAR', 'VEC2', 'VEC3', 'VEC4'][a.w], ...(box ?? {}) }); return j.accessors.length - 1; };
  for (const m of d.meshes) j.meshes.push({ name: m.name, primitives: m.prims.map((p) => ({ attributes: { POSITION: acc(p.pos, { min: p.lo, max: p.hi }), ...(p.nrm ? { NORMAL: acc(p.nrm) } : {}), ...(p.uv ? { TEXCOORD_0: acc(p.uv) } : {}) }, indices: acc(p.idx), ...(p.mat === 'collider' ? {} : { material: mat(p.mat) }) })) });
  d.nodes.forEach((n, i) => { j.nodes.push({ name: n.name, ...(n.mesh !== undefined ? { mesh: n.mesh } : {}), ...(n.t ? { translation: n.t } : {}), ...(n.q ? { rotation: n.q } : {}), ...(n.s ? { scale: n.s } : {}), ...(n.extras ? { extras: n.extras } : {}) }); if (n.parent === undefined || n.parent === null || n.parent < 0) j.scenes[0].nodes.push(i); }); d.nodes.forEach((n, i) => { if (n.parent >= 0) (j.nodes[n.parent].children ??= []).push(i); });
  let t = Buffer.from(JSON.stringify(j)); if (t.length % 4) t = Buffer.concat([t, Buffer.alloc(4 - (t.length % 4), 32)]); const rest = bin.length % 4 ? Buffer.concat([bin, Buffer.alloc(4 - (bin.length % 4))]) : bin, h = Buffer.alloc(20), b = Buffer.alloc(8);
  h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + t.length + rest.length, 8); h.writeUInt32LE(t.length, 12); h.writeUInt32LE(0x4e4f534a, 16); b.writeUInt32LE(rest.length, 0); b.writeUInt32LE(0x004e4942, 4); return { bytes: Buffer.concat([h, t, b, rest]), doc: d, bin };
}

const cpu = () => { const u = process.cpuUsage(); return (u.user + u.system) / 1e6; };
/** Starts the app with these rooms. -> {house, sys, F, step, seconds, docs} */
export async function start(rooms) {
  const env = await import('./join/env.mjs'), os = await import('node:os'); os.setPriority(os.constants.priority.PRIORITY_NORMAL); const page = env.open(`rooms=${rooms.join(',')}&room=${rooms[0]}&no=render,audio&mess=${arg('mess', 2)}${arg('query') ? `&${arg('query')}` : ''}`), docs = new Map();
  const get = globalThis.fetch; globalThis.fetch = async (u, o) => { const m = /\/build\/rooms\/(\w+)\.glb(\.gz)?(\?|$)/.exec(String(u.url ?? u)); if (!m || flag('packed') || !fs.existsSync(path.join(ROOT, 'build/scene', `${m[1]}.bin`))) return get(u, o); const g = glbOf(m[1]); docs.set(m[1], g); return new Response(g.bytes, { status: 200 }); };
  const loose = []; process.on('unhandledRejection', (e) => loose.push(e?.stack ?? String(e))); process.on('uncaughtException', (e) => loose.push(e?.stack ?? String(e)));
  if (!flag('src') && fs.existsSync(APP)) await import(pathToFileURL(APP).href); else { const { MeshoptDecoder } = await import('meshoptimizer/decoder'); MeshoptDecoder.useWorkers = () => {}; await import('../src/main.js'); }
  const house = globalThis.__house; let done = false; house.ready.then(() => { done = true; }); const { sys } = house;
  while (!done || [...sys.world.rooms.values()].some((r) => !r.ready)) { if (sys.renderer) sys.renderer.render = () => {}; if (!done) env.picture(); else sys.paused = true; await env.breathe(); if (cpu() > 400) throw new Error('the rooms do not get ready'); }
  sys.paused = false; sys.loop.stop(); page.canvas.fire('pointerdown', { button: 0, pointerType: 'mouse', pointerId: 1 }); page.window.fire('pointerup', { button: 0, pointerType: 'mouse', pointerId: 1 });
  const seconds = async (s, each) => { const n = Math.max(1, Math.round(s * 30)); for (let i = 0; i < n; i++) { sys.loop.simulate(1 / 30); if (each?.(i) === true) return true; if (i % 8 === 7) await env.breathe(); } return false; };          // two steps a picture, as on a slow machine: half the work of the page
  await seconds(0.3); for (let i = 0; i < 40 && sys.physics.arriving.length; i++) await seconds(0.25); await seconds(1.5); return { house, sys, phys: sys.physics, F: finder(sys.THREE, sys.physics), seconds, docs, loose, page };
}

// ================================================================ what is tried
export class Try {
  constructor(a, room) {
    Object.assign(this, a, { room, list: [] }); const { F, phys } = this; this.group = this.sys.world.rooms.get(room).group; this.home = new Map(); for (const r of phys.props) if (r.body) this.home.set(r, F.pose(r)); this.broken = []; this.sys.events.on('break', (e) => this.broken.push(e.id));
    this.before = new Set(); for (const r of phys.props) { const h = F.hangs(r); if (h && !h.moving) { this.before.add(r); this.note('start', 'hangs at the start', r, h.why, h.gap); } }
  }
  /** how silly: size of the thing times how far it is off. */
  note(what, kind, r, text, far = 0.01) { if (flag('loud')) console.log(`   + ${kind}: ${this.F.id(r.node)} ${text}`); const { h, c } = this.F.box(r), size = Math.max(h.x, h.y, h.z) * 2; this.list.push({ what, kind, id: this.F.id(r.node), size: +size.toFixed(3), mm: mm(far), at: xyz(c), text, score: +(Math.min(size, 1.2) * (0.02 + Math.min(Math.abs(far), 0.5))).toFixed(5) }); }
  mine(n) { for (let o = n; o; o = o.parent) if (o === this.group) return true; return false; }
  top(n) { let t = n; for (let o = n; o && o !== this.group && o !== this.sys.scene; o = o.parent) if (o.userData?.id || o.parent === this.group) t = o; return t; }
  /** Stands the person where a hand reaches this place, on free floor, looking at it. */
  stand(c, r0 = 0.75, only = false) {
    const { phys, sys, F } = this, R = sys.RAPIER, floor = [6.49, 3.4, 0].find((f) => c.y > f - 0.15) ?? 0, cap = (this.cap ??= new R.Capsule(0.5, 0.2)); let good = null;
    for (const blind of [0.03, 0.25]) { if (good) break; for (const d of only ? [r0] : [r0, 0.95, 1.2, 1.5, 0.6]) { /* first where nothing of the house is in between: in front of the shelf, not beside it */ for (let i = 0; i < 16 && !good; i++) { const a = (i / 16) * Math.PI * 2, x = c.x + Math.sin(a) * d, z = c.z + Math.cos(a) * d, g = phys.raycast(F.V(x, Math.min(Math.max(c.y, floor) + 0.7, floor + 1.6), z), F.V(0, -1, 0), 4, { filter: (q) => q.kind === 'static' }); if (!g || g.normal.y < 0.8 || g.point.y > floor + 0.3 || c.y - g.point.y > 2.6 || c.y < g.point.y - 0.2) continue; if (phys.world.intersectionWithShape({ x, y: g.point.y + 1.0, z }, { x: 0, y: 0, z: 0, w: 1 }, cap, R.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, (k) => { const o = phys.recs.get(k.handle); return !!o && o.kind !== 'player' && o.kind !== 'pick'; })) continue; const eye = F.V(x, g.point.y + 1.68, z), dir = c.clone().sub(eye), see = phys.raycast(eye, dir, dir.length() - 0.02, { filter: (q) => q.kind === 'static' }); if (see && see.distance < dir.length() - blind) continue; good = [g.point, eye, dir]; } if (good) break; } }
    if (!good) return false; const [p, , d] = good; sys.player.teleport(p, Math.atan2(-d.x, -d.z), Math.atan2(d.y, Math.hypot(d.x, d.z))); return true;
  }
  around(r, more = 0.12) { const { c, h } = this.F.box(r); h.addScalar(more); return [...this.phys.near(c, h)].filter((o) => o !== r && o.kind === 'prop' && o.body); }
  /** Everything goes back where it was before this try. */
  async restore() {
    const { phys, sys, F } = this; if (sys.grab.held) sys.interact.hand.drop({ still: true }); let n = 0; for (const [r, [p, q]] of this.home) { if (!r.body?.isValid?.() || !phys.props.has(r)) { this.home.delete(r); continue; } const [a, b] = F.pose(r); if (a.distanceTo(p) > 0.003 || a.distanceTo(p) > 0.001 && Math.abs(b.dot(q)) < 0.9999 || Math.abs(b.dot(q)) < 0.9998) { phys.place(r.node, p.clone().setY(p.y + 0.0004), q); n++; } } await this.seconds(n ? 0.35 : 0.05); return n;
  }

  /** Opens what stands between the eye and the thing, and the drawer it lies in: nobody takes a plate through a closed door. -> [[joint, value before]] for shutWay(). */
  async openWay(r) {
    const { F, phys, sys } = this, done = [], open = async (j) => { if (!j || done.some((x) => x[0] === j) || j.parentJoint || /^(door_|garage_door|win_)/.test(F.id(j.node))) return; done.push([j, j.value]); j.unlock?.(); j.target(j.farValue); await this.seconds(1.9); };
    const chain = new Set(), go = (o, d) => { if (d > 6 || chain.has(o)) return; chain.add(o); for (const x of F.rests(o).on) if (x.o.kind === 'joint') chain.add(x.o); else if (x.o.kind === 'prop') go(x.o, d + 1); }; go(r, 0); const slide = [...chain].map((x) => x.joint).find((j) => j && j.kind === 'slide' && !j.parentJoint);
    for (let i = 0; i < 4; i++) { const { c } = F.box(r), eye = sys.camera.position.clone(), d = c.sub(eye), x = phys.raycast(eye, d, d.length() - 0.02, { filter: (q) => q.kind === 'joint' || q.kind === 'static' }); let j = x?.rec?.joint; if (!j || j === slide || (slide && j.kind === 'slide')) break; while (j.parentJoint) j = j.parentJoint; if (done.some((y) => y[0] === j)) break; await open(j); }
    if (slide) await open(slide); return done;
  }
  shutWay(done) { for (const [j, v] of done.reverse()) j.set(v); }

  // ---------------------------------------------------------------- the fixed drawing that lies on something that goes away
  async glued() {
    const { F, phys } = this, seen = new Map(), g = this.docs.get(this.room); if (!g) return; const kids = new Map(), hsOf = (n) => { const h = n.extras?.hs; return typeof h === 'string' ? JSON.parse(h) : h ?? {}; }; g.doc.nodes.forEach((n, i) => { if (n.parent >= 0) (kids.get(n.parent) ?? kids.set(n.parent, []).get(n.parent)).push(i); });
    const T = this.sys.THREE, W = [], world = (i) => { if (W[i]) return W[i]; const n = g.doc.nodes[i], m = new T.Matrix4().compose(F.V(...(n.t ?? [0, 0, 0])), F.Q().set(...(n.q ?? [0, 0, 0, 1])), F.V(...(n.s ?? [1, 1, 1]))); return (W[i] = n.parent >= 0 ? world(n.parent).clone().multiply(m) : m); };
    const free = (i) => { for (let k = i; k >= 0 && k !== undefined; k = g.doc.nodes[k].parent ?? -1) { const hs = hsOf(g.doc.nodes[k]); if (hs.prop || hs.joint || /^col_/.test(g.doc.nodes[k].name)) return false; } return true; }, idOf = (i) => { for (let k = i; k >= 0 && k !== undefined; k = g.doc.nodes[k].parent ?? -1) if (g.doc.nodes[k].extras?.id) return g.doc.nodes[k].extras.id; return null; };
    let islands = 0; g.doc.nodes.forEach((n, i) => {
      if (n.mesh === undefined || !free(i)) return; const M = world(i), own = idOf(i);
      for (const p of g.doc.meshes[n.mesh].prims) {
        const P = new Float32Array(g.bin.buffer.slice(g.bin.byteOffset + p.pos.o, g.bin.byteOffset + p.pos.o + p.pos.n * 12)), wide = p.idx.t === 'u32', I = new (wide ? Uint32Array : Uint16Array)(g.bin.buffer.slice(g.bin.byteOffset + p.idx.o, g.bin.byteOffset + p.idx.o + p.idx.n * (wide ? 4 : 2))), up = new Int32Array(p.pos.n).map((_, k) => k), find = (k) => { while (up[k] !== k) k = up[k] = up[up[k]]; return k; }, grid = new Map(), v = F.V(), X = new Float32Array(P.length);
        for (let k = 0; k < p.pos.n; k++) { v.set(P[3 * k], P[3 * k + 1], P[3 * k + 2]).applyMatrix4(M); X[3 * k] = v.x; X[3 * k + 1] = v.y; X[3 * k + 2] = v.z; const key = `${Math.round(v.x * 500)},${Math.round(v.y * 500)},${Math.round(v.z * 500)}`, o = grid.get(key); if (o === undefined) grid.set(key, k); else up[find(k)] = find(o); }
        for (let k = 0; k < I.length; k += 3) { const a = find(I[k]); up[find(I[k + 1])] = a; up[find(I[k + 2])] = a; } const parts = new Map(); const from = []; { let a = 0; for (const [name, c] of p.from ?? []) { from.push([a, a + c, name]); a += c; } } const tri = p.idx.n / 3, total = from.at(-1)?.[1] ?? 0;
        for (let k = 0; k < I.length; k++) { const c = I[k], r = find(c); let b = parts.get(r); if (!b) parts.set(r, (b = { lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9], tri: Math.floor(k / 3) })); for (let a = 0; a < 3; a++) { const x = X[3 * c + a]; if (x < b.lo[a]) b.lo[a] = x; if (x > b.hi[a]) b.hi[a] = x; } }
        for (const b of parts.values()) {
          const s = b.hi.map((x, a) => x - b.lo[a]); if (Math.max(...s) > 0.7) continue; islands++; let prop = 0, other = 0, on = null; for (const [fx, fz] of [[0.5, 0.5], [0.2, 0.5], [0.8, 0.5], [0.5, 0.2], [0.5, 0.8]]) { const h = phys.raycast(F.V(b.lo[0] + s[0] * fx, b.lo[1] + 0.003, b.lo[2] + s[2] * fz), F.V(0, -1, 0), 0.02); if (!h) continue; if ((h.rec.kind === 'prop' || (h.rec.kind === 'joint')) && this.F.id(h.rec.node).split('/')[0] !== own) { prop++; on = h.rec; } else other++; }
          if (prop < 2 || other > prop) continue; const name = own ?? (from.length && total === tri ? from.find(([a, z]) => b.tri >= a && b.tri < z)?.[2] : from.length === 1 ? from[0][2] : from.map((x) => x[2]).slice(0, 3).join('+')) ?? n.name, key = `${name}|${p.mat}|${F.id(on.node)}`; const e = seen.get(key) ?? seen.set(key, { n: 0, size: 0, at: b, on, name, mat: p.mat }).get(key); e.n++; e.size = Math.max(e.size, ...s);
        }
      }
    });
    for (const e of seen.values()) this.list.push({ what: 'glued', kind: 'part of the house lies on a thing that can go away', id: e.name, size: +e.size.toFixed(3), mm: 0, at: xyz(F.V(...e.at.lo)), text: `${e.n} piece${e.n > 1 ? 's' : ''} of ${e.mat} on ${F.id(e.on.node)} (${e.on.kind})`, score: +(e.size * 0.3).toFixed(5) }); return `${islands} islands of fixed triangles looked at, ${seen.size} kinds lie on something loose`;
  }

  // ---------------------------------------------------------------- lift what carries something
  async carry() {
    const { F, phys, sys } = this, all = [...phys.props].filter((r) => r.body && this.mine(r.node) && r.mass < 40 && !r.thing?.shut), over = new Map(); for (const r of all) { const s = F.rests(r); for (const x of [...s.on, ...s.side]) if (x.o.kind === 'prop') (over.get(x.o) ?? over.set(x.o, new Set()).get(x.o)).add(r); }
    const kinds = new Map(), every = +arg('same', 3), todo = this.pick([...over.keys()].filter((r) => r.node && this.mine(r.node)).sort((a, b) => over.get(b).size - over.get(a).size || b.radius - a.radius).filter((r) => { const k = `${r.hs?.name}|${Math.round(this.F.box(r).c.y * 2)}`, c = (kinds.get(k) ?? 0) + 1; kinds.set(k, c); return c <= every; })); let n = 0, late = 0, ways = 0;          // of one kind at one height only a few, those that carry most first
    for (const r of todo) {
      if (cpu() > this.limit) { this.cut = `${n} of ${todo.length}`; break; } if (!r.body?.isValid?.() || !phys.props.has(r)) continue; n++; this.stand(F.box(r).c); await this.seconds(0.12); const way = await this.openWay(r), { c } = F.box(r); if (way.length) { ways++; this.stand(c); await this.seconds(0.1); } const near = this.around(r), was = new Map(near.map((o) => [o, F.pose(o)])), held0 = r.node, b0 = this.broken.length; let ok = false;
      try { ok = sys.interact.hand.take(r, null); } catch (e) { this.note('carry', 'error', r, e.message); } if (!ok) { this.skipped = (this.skipped ?? 0) + 1; this.shutWay(way); await this.restore(); continue; } const load = new Set(sys.interact.hand.on);
      await this.seconds(1.0); const going = () => near.some((o) => o.node !== sys.grab.held && o.body?.isValid?.() && F.hangs(o)?.moving); for (let i = 0; i < 6 && going(); i++) await this.seconds(0.5); const hold = sys.grab.held === held0, my = F.box(r).c; for (const o of near) {
        if (o.node === sys.grab.held || !o.body?.isValid?.()) continue; const h = F.hangs(o), dy = was.get(o)[0].y - F.pose(o)[0].y; if (dy > 0.12 && !load.has(o)) this.note('carry', `fell down when ${F.id(r.node)} was taken`, o, `${mm(dy)} mm down`, dy); if (!h || this.before.has(o)) continue; if (h.moving) { late++; this.note('carry', `still moves four seconds after ${F.id(r.node)} was taken`, o, `${JSON.stringify(o.body.linvel())}`, 0.004); continue; } const w = was.get(o)[0].distanceTo(F.pose(o)[0]); this.note('carry', `hangs in the air after ${F.id(r.node)} was taken`, o, `${h.why}, moved ${mm(w)} mm`, h.gap);
      }
      if (hold) { const t = contactsDeep(F, r); for (const x of t) if (x.d < -0.012) this.note('carry', 'the thing in the hand is inside something', r, `${mm(-x.d)} mm in ${F.id(x.o.node)}`, -x.d); } else this.note('carry', 'does not stay in the hand', r, `lies ${mm(my.distanceTo(c))} mm away`, 0.05); if (this.broken.length > b0) this.note('carry', 'something broke when it was only lifted', r, this.broken.slice(b0).join(', '), 0.3);
      this.shutWay(way); await this.restore();
    }
    return `${over.size} things carry others, ${n} lifted (${ways} out of something that had to be opened), ${late} times something was still on its way after four seconds, ${this.skipped ?? 0} cannot be lifted`;
  }

  // ---------------------------------------------------------------- the whole way of every door, drawer and lid, without a step of the engine: what stands in it?
  async sweep() {
    const { F, phys } = this, W = phys.world, todo = this.pick(phys.list.filter((j) => (flag('all') || this.mine(j.node)) && !j.parentJoint && (j.kind === 'hinge' || j.kind === 'slide') && j.body && j.bh)); const kin = (j, out = []) => { out.push(j); for (const c of j.children) kin(c, out); return out; }; const STEPS = 12; let n = 0, bad = 0;
    const lay = (fam, j, q) => { j.q = q; for (const c of fam) { c.updateFrame(); if (c.body) c.writeBody(false); } W.propagateModifiedBodyPositionsToColliders(); };
    for (const r of todo) {
      if (cpu() > this.limit) { this.cut = `${n} of ${todo.length}`; break; } n++; const j = r, fam = kin(j), recs = new Set(fam.map((c) => c.rec)), q0 = j.q, v0 = j.v, to = j.farValue * j.unit, own = this.top(j.node), seen = new Map();
      const look = () => { const m = new Map(); for (const p of recs) for (const x of F.contacts(p, 0.0005, (o) => !recs.has(o) && (o.kind === 'static' || o.kind === 'joint' || (o.kind === 'prop' && o.mass > 4)))) { if (this.top(x.o.node) === own && x.o.kind !== 'joint') continue; const k = `${F.id(x.o.node)} (${x.o.kind})`, e = m.get(k); if (!e || e.d > x.d) m.set(k, { d: x.d, by: F.id(p.node), p: x.p }); } return m; };
      lay(fam, j, q0); const shut = look(); for (let i = 1; i <= STEPS; i++) { const q = q0 + ((to - q0) * i) / STEPS; lay(fam, j, q); for (const [k, x] of look()) { const by = -x.d - Math.max(0, -(shut.get(k)?.d ?? 0)); if (by < 0.004) continue; const e = seen.get(k); if (!e) seen.set(k, { from: q / j.unit, before: (q0 + ((to - q0) * (i - 1)) / STEPS) / j.unit, by, part: x.by, at: x.p }); else if (by > e.by) Object.assign(e, { by, part: x.by, at: x.p }); } }
      for (const [k, e] of seen) { let a = e.before * j.unit, b = e.from * j.unit; for (let i = 0; i < 6; i++) { const m = (a + b) / 2; lay(fam, j, m); const x = look().get(k), by = x ? -x.d - Math.max(0, -(shut.get(k)?.d ?? 0)) : 0; if (by > 0.001) b = m; else a = m; } e.free = a / j.unit; }
      lay(fam, j, q0); j.v = v0; if (seen.size) bad++; for (const [k, e] of seen) { const u = (v) => (j.angular ? `${v.toFixed(0)} deg` : `${mm(v)} mm`); this.note('sweep', 'its way goes through something', j.rec, `${mm(e.by)} mm in ${k} free up to ${j.angular ? `${e.free.toFixed(1)} deg` : u(e.free)}, goes to ${u(j.farValue)} (${e.part} at ${xyz(e.at)})`, e.by); }
    }
    return `${n} of ${todo.length} ways looked at, ${bad} go through something`;
  }

  // ---------------------------------------------------------------- all doors at once, then all drawers: what falls out, what hangs, which one does not shut again?
  async once() {
    const { F, phys } = this, SKIP = /^(door_|garage_door|window|win_)/, all = this.pick(phys.list.filter((j) => (flag('all') || this.mine(j.node)) && !j.parentJoint && !j.owner.body && (j.kind === 'hinge' || j.kind === 'slide') && j.body && !SKIP.test(F.id(j.node)))); let n = 0, wide = 0; const sum = [];
    for (const kind of ['hinge', 'slide']) {
      const l = all.filter((j) => j.kind === kind); if (!l.length) continue; const near = new Set(); for (const j of l) for (const o of this.around(j.rec, 0.35)) near.add(o); const was = new Map([...near].map((o) => [o, F.pose(o)[0].clone()])), v0 = new Map(l.map((j) => [j, j.value])), b0 = this.broken.length, c = new this.sys.THREE.Vector3(); for (const j of l) c.add(F.box(j.rec).c); this.stand(c.multiplyScalar(1 / l.length), 1.5); await this.seconds(0.1);
      for (const j of l) { n++; j.target(j.farValue); } await this.seconds(kind === 'hinge' ? 2.6 : 2); wide += l.filter((j) => j.turned > 0.8).length; await this.seconds(0.6); const fell = new Set();
      for (const o of near) { if (!o.body?.isValid?.()) continue; const h = F.hangs(o), a = was.get(o), p = F.pose(o)[0]; if (h && !h.moving && !this.before.has(o)) this.note('once', 'hangs in the air when all is open', o, `${h.why}, ${thingState(o)}`, h.gap); if (p.y < a.y - 0.12) { fell.add(o); this.note('once', 'fell out when it was opened', o, `${mm(a.y - p.y)} mm down to ${xyz(p)}, lies on ${F.id(F.rests(o).on[0]?.o.node)}`, a.y - p.y); } else if (kind === 'hinge' && p.distanceTo(a) > 0.02) this.note('once', 'tipped or slid when the door was opened', o, `${mm(p.distanceTo(a))} mm`, p.distanceTo(a)); }
      for (const j of l) j.target(v0.get(j)); await this.seconds(4.2); for (const j of l) { const off = Math.abs(j.value - v0.get(j)); if (off <= Math.abs(j.farValue - v0.get(j)) * 0.03) continue; const by = F.contacts(j.rec, 0.004, (o) => o.kind === 'prop' || o.kind === 'player' || o.kind === 'joint').map((x) => F.id(x.o.node)); this.note('once', 'does not shut again', j.rec, `stays ${j.angular ? `${off.toFixed(1)} deg` : `${mm(off)} mm`} open, at it: ${by.slice(0, 4).join(', ') || 'nothing'}`, 0.1); }
      for (const o of near) { if (!o.body?.isValid?.() || fell.has(o)) continue; const h = F.hangs(o); if (h && !h.moving && !this.before.has(o)) this.note('once', 'hangs in the air when all is shut again', o, `${h.why}, ${thingState(o)}`, h.gap); for (const x of contactsDeep(F, o)) if (x.d < -0.015 && x.o.kind !== 'prop') this.note('once', 'is inside something when all is shut again', o, `${mm(-x.d)} mm in ${F.id(x.o.node)}`, -x.d); }
      if (this.broken.length > b0) this.list.push({ what: 'once', kind: 'broke when it was opened or shut', id: this.broken.slice(b0).join(', '), size: 0.2, mm: 0, at: '', text: '', score: 0.1 }); for (const j of l) j.set(v0.get(j)); const back = await this.restore(); sum.push(`${l.length} ${kind === 'hinge' ? 'doors and lids' : 'drawers'}, ${near.size} things at them, ${back} had moved`);
    }
    return `${n} opened and shut at once, ${wide} went wide open: ${sum.join('; ')}`;
  }

  // ---------------------------------------------------------------- open everything that opens
  async parts() {
    const { F, phys, sys } = this, todo = this.pick(phys.list.filter((j) => this.mine(j.node) && !j.parentJoint && (j.kind === 'hinge' || j.kind === 'slide') && j.bh && Math.max(j.bh.x, j.bh.y, j.bh.z) > 0.04).sort((a, b) => b.bh.length() - a.bh.length()).map((j) => j.rec)); let n = 0, stuck = 0;
    const kin = (j, out = []) => { out.push(j.rec); for (const c of j.children) kin(c, out); return out; };
    for (const r of todo) {
      if (cpu() > this.limit) { this.cut = `${n} of ${todo.length}`; break; } const j = r.joint; if (!phys.list.includes(j)) continue; n++; const own = this.top(j.node), fam = kin(j), { c } = F.box(r), v0 = j.value, name = F.id(j.node), room = this.around(r, 0.3), was = new Map(room.map((o) => [o, F.pose(o)])), inside = new Set(room.filter((o) => { const s = F.rests(o); return s.on.some((x) => fam.includes(x.o)) || (o.body && s.on.some((x) => x.o.kind === 'prop' && F.rests(x.o).on.some((y) => fam.includes(y.o)))); })), b0 = this.broken.length;
      // what the part is already in while it is shut does not count
      const deep = () => { const m = new Map(); for (const p of fam) for (const x of F.contacts(p, 0.001, (o) => o.kind === 'static' || (o.kind === 'joint' && !fam.includes(o)) || (o.kind === 'prop' && o.mass > 0.6))) { const mate = this.top(x.o.node) === own; if (mate && x.o.kind !== 'joint') continue; const k = `${F.id(x.o.node)}|${x.o.kind}`; if (!m.has(k) || m.get(k).d > x.d) m.set(k, x); } return m; };
      const here = this.stand(c); await this.seconds(0.1); const shut = deep(), worst = new Map(); const look = () => { for (const [k, x] of deep()) { const d = -(x.d) + Math.min(0, shut.get(k)?.d ?? 0); if (x.d < 0 && d > IN && d > (worst.get(k)?.by ?? 0)) worst.set(k, { ...x, by: d, value: j.value }); } };
      if (j.locked) { const reg = sys.interact.registry; for (const i of reg.byNode.get(j.node) ?? []) { reg.touch?.(i); i.unit?.use?.(j); } await this.seconds(1.5); if (!j.locked && j.motor) { await this.seconds(1); } } j.unlock?.(); try { if (!j.motor) j.target(j.farValue); } catch (e) { this.note('parts', 'error', r, e.message); } let f = 0; const t = await this.seconds(3.2, () => { if (++f % 6 === 0 && worst.size < 6) look(); return f > 10 && !j.motor && Math.abs(j.v) < 1e-3; }); void t; await this.seconds(0.5); look(); if (j.open01 < 0.5 && Math.abs(j.turned) < 0.5) { stuck++; const h = []; for (const p of fam) for (const x of F.contacts(p, 0.004, (o) => o.kind !== 'static')) if (!fam.includes(x.o)) h.push(F.id(x.o.node)); this.note('parts', 'does not open', r, `stops at ${(j.turned * 100).toFixed(0)} %${j.locked ? ', locked' : ''}, touches ${[...new Set(h)].slice(0, 3).join(', ') || 'nothing'}`, 0.1); }
      for (const [k, x] of worst) this.note('parts', 'opened it goes through something', r, `${mm(x.by)} mm in ${k.replace('|', ' (')}) at ${j.angular ? `${x.value.toFixed(0)} degrees` : `${mm(x.value)} mm`}`, x.by);
      for (const o of room) { if (!o.body?.isValid?.()) continue; const h = F.hangs(o); if (h && !this.before.has(o)) { if (!h.moving) this.note('parts', `hangs in the air when ${name} is open`, o, `${h.why}, ${thingState(o)}`, h.gap); } if (inside.has(o)) { const [p] = F.pose(o), a = was.get(o)[0]; if (p.y < a.y - 0.12) this.note('parts', `fell out of ${name} when it was opened`, o, `${mm(a.y - p.y)} mm down`, a.y - p.y); } }
      if (this.broken.length > b0) this.note('parts', 'something broke when it was opened', r, this.broken.slice(b0).join(', '), 0.3); const open = new Map(room.map((o) => [o, o.body?.isValid?.() ? F.pose(o) : null])); void open;
      j.target(v0); f = 0; await this.seconds(3.2, () => ++f > 10 && !j.motor && Math.abs(j.v) < 1e-3); await this.seconds(0.4); if (here && Math.abs(j.value - v0) > Math.abs(j.farValue - v0) * 0.04) this.note('parts', 'does not shut again', r, `stays at ${(j.turned * 100).toFixed(0)} %`, 0.08);
      for (const o of inside) { if (!o.body?.isValid?.()) continue; const h = F.hangs(o); if (h && !h.moving && !this.before.has(o)) this.note('parts', `hangs in the air when ${name} is shut again`, o, h.why, h.gap); const l = contactsDeep(F, o); for (const x of l) if (x.d < -0.012 && !(was.has(o) && x.o.kind === 'prop')) this.note('parts', `is inside something when ${name} is shut again`, o, `${mm(-x.d)} mm in ${F.id(x.o.node)}`, -x.d); }
      j.set(v0); await this.restore();
    }
    return `${n} of ${todo.length} doors, drawers and lids opened and shut, ${stuck} do not open`;
  }
  // ---------------------------------------------------------------- cords of the house that end at a thing one can carry away
  async cords() {
    const { F, phys, sys } = this, T = sys.THREE, g = this.docs.get(this.room); if (!g) return; const nodes = g.doc.nodes, props = [...phys.props].filter((r) => r.body && this.mine(r.node)).map((r) => ({ r, inv: new T.Matrix4().compose(...F.pose(r), F.V(1, 1, 1)).invert(), bc: r.bc, bh: r.bh.clone().addScalar(0.004) })); const W = [], world = (i) => { if (W[i]) return W[i]; const n = nodes[i], m = new T.Matrix4().compose(F.V(...(n.t ?? [0, 0, 0])), F.Q().set(...(n.q ?? [0, 0, 0, 1])), F.V(...(n.s ?? [1, 1, 1]))); return (W[i] = n.parent >= 0 ? world(n.parent).clone().multiply(m) : m); }, name = (i) => { let own = ''; for (let k = i; k >= 0 && k !== undefined; k = nodes[k].parent ?? -1) { if (nodes[k].extras?.id) return own ? `${nodes[k].extras.id}/${own}` : nodes[k].extras.id; own ||= nodes[k].name; } return own; }, hsOf = (n) => { const h = n.extras?.hs; return typeof h === 'string' ? JSON.parse(h) : h ?? {}; };
    const loose = (i) => { for (let k = i; k >= 0 && k !== undefined; k = nodes[k].parent ?? -1) if (hsOf(nodes[k]).prop) return true; return false; }, WORD = /cord|cable|wire|plug|charger|lead|strap|hose|rope|string|chain/i; let looked = 0; const seen = new Map();
    nodes.forEach((n, i) => { if (n.mesh === undefined || loose(i)) return; const all = name(i), M = world(i); for (const p of g.doc.meshes[n.mesh].prims) { const parts = (p.from ?? []).map((x) => x[0]), hit = WORD.test(all) || WORD.test(p.mat) || parts.some((x) => WORD.test(x)); if (!hit) continue; looked++; const P = new Float32Array(g.bin.buffer.slice(g.bin.byteOffset + p.pos.o, g.bin.byteOffset + p.pos.o + p.pos.n * 12)), I = p.idx.t === 'u32' ? new Uint32Array(g.bin.buffer.slice(g.bin.byteOffset + p.idx.o, g.bin.byteOffset + p.idx.o + p.idx.n * 4)) : new Uint16Array(g.bin.buffer.slice(g.bin.byteOffset + p.idx.o, g.bin.byteOffset + p.idx.o + p.idx.n * 2)), own = parts.length ? new Int16Array(p.pos.n).fill(-1) : null; if (own) { let a = 0; p.from.forEach(([x, c], k) => { for (let q = a * 3; q < (a + c) * 3 && q < I.length; q++) own[I[q]] = k; a += c; }); }
      const v = F.V(), l = F.V(); for (let k = 0; k < p.pos.n; k++) { const who = own ? parts[own[k]] ?? all : all; if (own && !WORD.test(who) && !WORD.test(p.mat) && !WORD.test(all)) continue; v.set(P[3 * k], P[3 * k + 1], P[3 * k + 2]).applyMatrix4(M); for (const x of props) { l.copy(v).applyMatrix4(x.inv).sub(x.bc); if (Math.abs(l.x) > x.bh.x || Math.abs(l.y) > x.bh.y || Math.abs(l.z) > x.bh.z) continue; const key = `${who}|${F.id(x.r.node)}`, e = seen.get(key); if (e) e.n++; else seen.set(key, { n: 1, who, mat: p.mat, r: x.r, at: xyz(v) }); } } } });
    for (const e of seen.values()) this.note('cords', 'a fixed cord ends at a thing one can carry away', e.r, `${e.n} corners of ${e.who} (${e.mat}) at ${e.at}`, 0.05); return `${looked} drawings of cords looked at, ${seen.size} touch a loose thing`;
  }

  // ---------------------------------------------------------------- something thrown from far away at a heap that naps
  async far() {
    const { F, phys, sys } = this, balls = [...phys.props].filter((r) => r.body && this.mine(r.node) && r.mass > 0.03 && r.mass < 0.6 && Math.max(r.bh.x, r.bh.y, r.bh.z) < 0.13).sort((a, b) => (/ball/i.test(F.id(b.node)) ? 1 : 0) - (/ball/i.test(F.id(a.node)) ? 1 : 0) || b.mass - a.mass); if (!balls.length) return 'nothing to throw'; const ball = balls[0]; let n = 0, slept = 0, struck = 0; const heaps = this.pick([...phys.props].filter((r) => r.body && r !== ball && this.mine(r.node) && F.rests(r).on.some((x) => x.o.kind === 'prop'))).filter((_, i, l) => i % Math.ceil(l.length / 12) === 0);
    for (const r of heaps) {
      if (cpu() > this.limit) { this.cut = `${n} of ${heaps.length}`; break; } if (!r.body?.isValid?.()) continue; const { c } = F.box(r); let ok = false; for (const d of [5.5, 4.8, 4.2, 3.6, 3]) if ((ok = this.stand(c, d, true))) break; if (!ok) continue; n++; await this.seconds(0.3); for (let i = 0; i < 24 && !r.thing?.out; i++) { await new Promise((k) => setTimeout(k, 500)); await this.seconds(0.1); } const napped = !!r.thing?.out; if (napped) slept++;
      const from = sys.camera.position.clone().add(F.V(0, -0.15, 0)); if (!sys.interact.hand.take(ball, null)) { this.note('far', 'cannot be taken', ball, '', 0.01); continue; } await this.seconds(0.9); this.look(c); await this.seconds(0.1); const near = this.around(r, 0.5), was = new Map(near.concat(r).map((o) => [o, F.pose(o)[0]])); sys.interact.hand.toss(1, c.clone()); await this.seconds(3.5); void from; let moved = 0; for (const o of [...near, r]) { if (!o.body?.isValid?.() || o === ball) continue; const w = was.get(o).distanceTo(F.pose(o)[0]); if (w > 0.01) moved++; const h = F.hangs(o); if (h && !h.moving && !this.before.has(o)) this.note('far', `hangs in the air after something was thrown at ${F.id(r.node)}${napped ? ' that napped' : ''}`, o, `${h.why}, moved ${mm(w)} mm, ${thingState(o)}`, h.gap); }
      if (moved) struck++; const p = F.pose(ball)[0]; if (p.distanceTo(c) < 0.3) for (const x of contactsDeep(F, ball)) if (x.d < -0.01) this.note('far', 'what was thrown stays inside something', ball, `${mm(-x.d)} mm in ${F.id(x.o.node)}`, -x.d); await this.restore();
    }
    return `${F.id(ball.node)} thrown at ${n} heaps from afar, ${slept} of them napped, ${struck} times something was moved`;
  }
  look(c) { const { sys, F } = this, e = sys.camera.position, d = c.clone().sub(e); const p = sys.player; void F; if ('yaw' in p) { p.yaw = Math.atan2(-d.x, -d.z); p.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); } }

  // ---------------------------------------------------------------- break what breaks: do the pieces lie flat, does what stood on it fall?
  async break() {
    const { F, phys } = this, kinds = new Map(); for (const r of phys.props) if (r.body && this.mine(r.node) && !r.joint && (r.hs?.breakable || /glass|ceramic|porcelain/.test(r.mat ?? '')) && r.hs?.breakable !== false) { const k = r.hs.name ?? F.id(r.node); if (!kinds.has(k)) kinds.set(k, r); } const todo = this.pick([...kinds.values()]); let n = 0, all = 0, edge = 0; const ax = [F.V(1, 0, 0), F.V(0, 1, 0), F.V(0, 0, 1)];
    for (const r of todo.slice(0, +arg('most', 14))) {
      if (cpu() > this.limit) { this.cut = `${n} of ${todo.length}`; break; } n++; const { c } = F.box(r), name = F.id(r.node), near = this.around(r), old = new Set(phys.shards); this.stand(c, 1.1); await this.seconds(0.2); phys.breakNode(r.node, null, r.mass * 4); await this.seconds(4.5); const made = [...phys.shards].filter((s) => !old.has(s)); if (!made.length) this.note('break', 'does not break', r, r.mat, 0.01); this.home.delete(r);
      for (const s of made) { if (!s.body?.isValid?.()) continue; all++; const h = F.hangs(s); if (h && !h.moving) this.note('break', `a piece of ${name} hangs in the air`, s, h.why, h.gap); else if (h?.moving) this.note('break', `a piece of ${name} still moves`, s, '', 0.003); const b = [s.bh.x, s.bh.y, s.bh.z], thin = b.indexOf(Math.min(...b)), mid = [...b].sort((x, y) => x - y)[1]; if (b[thin] < mid * 0.35 && mid > 0.012) { const up = Math.abs(ax[thin].clone().applyQuaternion(F.pose(s)[1]).y); if (up < 0.35 && !F.contacts(s, 0.004).some((x) => Math.abs(x.n.y) < 0.6)) { edge++; this.note('break', `a piece of ${name} stands on its edge`, s, `${(Math.acos(up) * 57.3).toFixed(0)} degrees`, mid); } } for (const x of F.contacts(s, 0, (o) => o.kind !== 'shard')) if (x.d < -0.006) this.note('break', `a piece of ${name} is inside something`, s, `${mm(-x.d)} mm in ${F.id(x.o.node)}`, -x.d); }
      for (const o of near) { if (!o.body?.isValid?.()) continue; const h = F.hangs(o); if (h && !h.moving && !this.before.has(o)) this.note('break', `hangs in the air after ${name} broke`, o, `${h.why}, ${thingState(o)}`, h.gap); } await this.restore();
    }
    return `${n} of ${todo.length} kinds broken, ${all} pieces, ${edge} on their edge`;
  }

  // ---------------------------------------------------------------- turn on everything that gives water, flames or steam: where does it come out?
  async water() {
    const { F, phys, sys } = this, T = sys.THREE, reg = sys.interact.registry, fx = sys.fx, NAMES = ['faucet', 'shower', 'tub_filler', 'hose_bib', 'fridge', 'range', 'fireplace', 'fire_pit', 'grill', 'candle', 'kettle', 'coffee_machine', 'toaster', 'sprinkler', 'toilet', 'soap_pump']; const list = NAMES.flatMap((k) => reg.named(k).filter((i) => this.mine(i.node)).map((i) => [k, i])); let n = 0; const out = [];
    const corners = (node) => { const l = []; node.traverse((o) => { if (!o.isMesh || !o.geometry?.attributes?.position) return; o.updateWorldMatrix(true, false); const p = o.geometry.attributes.position; for (let i = 0; i < p.count; i++) l.push(new T.Vector3().fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld)); }); return l; };
    for (const [k, inst] of list) {
      if (cpu() > this.limit) { this.cut = `${n} of ${list.length}`; break; } n++; const node = inst.node, box = new T.Box3().setFromObject(node), c = box.getCenter(F.V()), old = new Set(fx.live); this.stand(c.clone().setY(Math.min(c.y, 1.4)), 0.8); await this.seconds(0.2); const js = phys.list.filter((j) => { for (let o = j.node; o; o = o.parent) if (o === node) return true; return false; }), was = js.map((j) => [j, j.value]);
      for (const j of js) { const m = j.node.name; if (/^(lever|handle_hot|handle_cold|knob|valve|switch|key|btn|button|paddle|flush|pump|ignit|tap)/.test(m) && !/temp|spray|divert/.test(m)) try { j.unlock?.(); j.target(j.farValue); } catch (e) { this.note('water', 'error', j.rec, e.message); } } if (!js.length || /fireplace|fire_pit|candle|kettle|toaster|coffee/.test(k)) try { inst.interact?.('use', { held: null, part: null, point: c.clone(), node }); } catch { /* wants more */ }
      await this.seconds(3); const live = [...fx.live].filter((e) => !old.has(e) && e.anchor); const pts = live.length ? corners(node) : [];
      for (const e of live) {
        const p = e.anchor.position, kind = e.constructor.name; let d = Infinity; for (const v of pts) d = Math.min(d, v.distanceTo(p)); const down = phys.raycast(p.clone().add(F.V(0, -0.004, 0)), F.V(0, -1, 0), 4, {}), at = down ? `${mm(down.distance)} mm above ${F.id(down.rec.node)}` : 'nothing below'; const dir = e.dir ? e.dir.clone().applyQuaternion(e.anchor.quaternion) : null, line = `${F.id(node)} (${k}): ${kind} ${JSON.stringify({ on: e.stream?.on ?? undefined, q: e.goal ?? e.level ?? e.rate })} at ${xyz(p)}, ${mm(d)} mm from its metal, ${dir ? `goes ${dir.toArray().map((x) => x.toFixed(2)).join(' ')}, ` : ''}${at}`; out.push(line);
        if (d > 0.03 && !/Plume|Fire/.test(kind)) this.list.push({ what: 'water', kind: 'comes out beside', id: F.id(node), size: 0.2, mm: mm(d), at: xyz(p), text: line, score: 0.02 + d }); if (/Tap/.test(kind) && dir && dir.y > -0.5) this.list.push({ what: 'water', kind: 'does not run down', id: F.id(node), size: 0.2, mm: 0, at: xyz(p), text: line, score: 0.05 }); if (/Tap|Spray/.test(kind) && (!down || down.distance < 0.02)) this.list.push({ what: 'water', kind: 'nothing under it or runs into something at once', id: F.id(node), size: 0.2, mm: mm(down?.distance ?? 9), at: xyz(p), text: line, score: 0.04 });
      }
      if (!live.length) out.push(`${F.id(node)} (${k}): nothing came, ${js.length} moving parts (${js.map((j) => j.node.name).slice(0, 6).join(', ')})`); for (const [j, v] of was) try { j.target(v); } catch { /* gone */ } if (/fireplace|fire_pit|candle/.test(k) && !js.length) try { inst.interact?.('use', { held: null, part: null, point: c.clone(), node }); } catch { /* wants more */ } await this.seconds(1);
    }
    for (const l of out) console.log(`   . ${l}`); return `${n} of ${list.length} turned on`;
  }

  // ---------------------------------------------------------------- a door that swings against the person
  async doors() {
    const { F, phys, sys } = this, todo = this.pick(phys.list.filter((j) => this.mine(j.node) && !j.parentJoint && j.kind === 'hinge' && j.bh && Math.max(j.bh.x, j.bh.z) > 0.25 && j.bh.y > 0.3).map((j) => j.rec)); let n = 0; const body = () => [...phys.recs.values()].find((o) => o.kind === 'player');
    for (const r of todo) {
      if (cpu() > this.limit) { this.cut = `${n} of ${todo.length}`; break; } const j = r.joint, v0 = j.value; j.unlock?.(); const { c: shut } = F.box(r); j.set(j.farValue * 0.45 + v0 * 0.55); await this.seconds(0.03); const { c: half } = F.box(r); j.set(v0); await this.seconds(0.05); const g = phys.raycast(F.V(half.x, Math.min(half.y, shut.y), half.z), F.V(0, -1, 0), 3, { filter: (q) => q.kind === 'static' }); if (!g) continue; n++; const feet = g.point.clone(); sys.player.teleport(feet, Math.atan2(half.x - shut.x, half.z - shut.z), 0); await this.seconds(0.2); let worst = 0; const me = body(), start = sys.player.position?.clone?.() ?? null; j.target(j.farValue);
      let f = 0; await this.seconds(3, () => { if (++f % 2) return false; for (const a of me?.colliders ?? []) for (const b of r.colliders ?? []) { if (!a.isValid() || !solid(b)) continue; const k = a.contactCollider(b, 0); if (k && -k.distance > worst) worst = -k.distance; } return f > 20 && !j.motor && Math.abs(j.v) < 1e-3; }); if (worst > 0.03) this.note('doors', 'goes through the person', r, `${mm(worst)} mm, at the end ${(j.turned * 100).toFixed(0)} % open${start && sys.player.position ? `, person pushed ${mm(sys.player.position.distanceTo(start))} mm` : ''}`, worst); j.set(v0); await this.restore();
    }
    return `${n} of ${todo.length} doors opened against the person${body() ? '' : ' (THE PERSON HAS NO BODY HERE)'}`;
  }
  pick(l) { const only = arg('only'), share = String(arg('share', '1/1')).split('/').map(Number); let x = l; if (only) x = x.filter((r) => new RegExp(only).test(this.F.id(r.node))); return share[1] > 1 ? x.filter((_, i) => i % share[1] === share[0] - 1) : x; }
}
const thingState = (r) => `${r.thing?.out ? 'napping' : r.body.isSleeping() ? 'asleep' : 'awake'}`;
const contactsDeep = (F, r) => F.contacts(r, 0, (o) => o.kind === 'static' || o.kind === 'joint' || o.kind === 'prop').filter((x) => x.d < 0);

async function room(name) {
  const t0 = cpu(), a = await start([name, ...String(arg('with', '')).split(',').filter(Boolean)]), t = new Try(a, name), ready = cpu(); t.limit = ready + +arg('limit', 200); const S = a.sys.crowd?.stats?.() ?? {}; console.log(`${name}: ${[...a.phys.props].length} loose things, ${a.phys.list.length} moving parts at untidiness ${arg('mess', 2)}, ready after ${(ready - t0).toFixed(0)} s of processor time, crowd ${JSON.stringify(S).slice(0, 160)}, errors ${a.house.errors.length}`);
  const file = path.join(OUT, `${name}.${String(arg('what', 'all')).replaceAll(',', '_')}${arg('share') ? `.${arg('share').replace('/', 'of')}` : ''}.json`); fs.mkdirSync(OUT, { recursive: true }); let told = 0;
  for (const w of String(arg('what', 'glued,carry,parts')).split(',')) {          // the limit counts for each of them
    if (typeof t[w] !== 'function') continue; const c = cpu(); let line = ''; t.limit = c + +arg('limit', 200); try { line = await t[w](); } catch (e) { line = `BROKE: ${e.stack.split('\n').slice(0, 4).join(' ')}`; } console.log(`-- ${w}: ${line}${t.cut ? `, STOPPED by the limit at ${t.cut}` : ''} (${(cpu() - c).toFixed(0)} s)`); t.cut = null;
    const l = t.list.slice(told).sort((x, y) => y.score - x.score), by = new Map(); told = t.list.length; fs.writeFileSync(file, JSON.stringify(t.list, null, 1));
    for (const x of l) { const k = x.kind.replace(/ (after|when|out of) \S+ (was taken|is open|is shut again|when it was opened|broke)/, ' $1 .. $2').replace(/a piece of \S+/, 'a piece'); (by.get(k) ?? by.set(k, []).get(k)).push(x); } for (const [k, m] of by) { console.log(`   ${m.length} x ${k}`); for (const x of m.slice(0, +arg('lines', 25))) console.log(`      ${x.id} (${x.size} m, ${x.at}) ${x.mm} mm: ${x.kind === k ? '' : `[${x.kind}] `}${x.text}`); }
  }
  for (const e of a.house.errors.slice(0, 8)) console.log(`error ${e.count}x ${e.where}: ${e.message}`); for (const e of a.loose.slice(0, 4)) console.log('loose', e.split('\n').slice(0, 2).join(' ')); process.exit(0);
}

const what = process.argv[2]; if (path.resolve(process.argv[1] ?? '') === path.resolve(import.meta.filename)) { if (what === 'pack') await pack(); else if (what && !what.startsWith('--')) await room(what); else await selftest(); }
