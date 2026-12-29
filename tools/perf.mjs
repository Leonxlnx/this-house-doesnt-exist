// The ruler: what one picture of the house costs, in numbers that do not depend on what else runs on this laptop.
//
//   node tools/perf.mjs                                          foyer, S05, S08, S09, S15, S04 on medium
//   node tools/perf.mjs --shots walk                             from the front door to the sofa, 160 pictures: the last number of 'one in 20' is what makes walking jerk
//   node tools/perf.mjs --shots S09 --quality medium,high        some places, several levels one after the other in the same page
//   node tools/perf.mjs --shots S05,S09 --ab "no=far"            the same places twice: as it is, then the page opened again with ?no=far
//   node tools/perf.mjs --shots S09 --ab "js: X.off = true | X.off = false"   a switch in the running page, A B A B at every place. In scope: house, sys, THREE
//   node tools/perf.mjs --shots S09 --ab "quality=low"           the other level against the first one
//   node tools/perf.mjs --shots S09 --ab frozen:before           the app as it was on 26 Dec 14:06, before the speed parts began, against the app of now: same minute, same assets
//   node tools/perf.mjs --shots S09 --frozen before              only the app of that time
//   node tools/perf.mjs --freeze name                            keeps app/src of now under that name for such comparisons (build/t/ruler/frozen/, about 20 s)
//   node tools/perf.mjs --shots tour --quality best --rooms all   a usual walk: foyer to living room, to the kitchen, up the stairs, out onto the patio, standing still, a drawer, something thrown. Every row says which
//                                                                single pictures took longest and what of them
//   node tools/perf.mjs --diff a.json b.json                     two results side by side (names in build/t/ruler/ are enough)
//   node tools/perf.mjs --table a.json                           the result once more, as rows for cook/lanes/E/SPEED.md
// More: --params "no=wear&time=evening" (added to the address), --rooms all | f1_living,ext_yard (instead of what can be seen), --pictures 40, --settle 60 (seconds at most), --pic 0 (no photo of the places beside the json),
//       --threads 1 (which threads of the browser use the processor), --draws 1 (list of every draw into the json, the most expensive ones printed), --label text, --timeout 600, --res 1920x1080,
//       --cpu 1 (which functions of the page the time goes to, by themselves; the whole profile lies beside the json)
//
// It opens the page once through the queue of tools/shot.mjs. At every place it waits until nothing is being built any more, then it drives the pictures itself: every picture is 1/60 s
// long (2 steps of physics) and the camera turns 6 degrees to both sides, the same angles in every run. So two runs show the same pictures, however slow the machine is.
//   calls    draw calls (one multi draw = 1), lines: single draws inside of them (the card process makes one of each), tris: triangles, gl: all calls to WebGL, KB sent to the card
//   page     ms of processor time of the page's own thread for one picture (trace, clock of the thread: waiting does not count), split into physics / update / late / render
//   cardproc ms of processor time of the one thread in the browser's card process that turns the calls into Direct3D, for one picture; all threads: with the driver and shaders that are being built
//   card     ms on the clock of the graphics card, median and best; other programs on the card make it longer: compare the best
//   yard     a fixed piece of arithmetic and jumps through 16 MB in the same thread, median of the run compared with the best they ever took here: x1.6 = the thread gets on 1.6 times slower than it can. "at x1" = page divided by it, a rough guess
//   live     real pictures a second and steps of physics per picture of the running house: worth nothing on a loaded machine
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { ROOT } from './slots.mjs';
import { URL_BASE } from './serve.mjs';

const SELF = fileURLToPath(import.meta.url), DIR = path.join(ROOT, 'build', 't', 'ruler'), YARD = path.join(DIR, 'yard.json');
const PLACES = ['foyer', 'S05', 'S08', 'S09', 'S15', 'S04'];
const OWN = { walk: { pos: [5.9, 0.9, 1.62], target: [6.6, 8, 1.4], fov: 76, room: 'f1_foyer', way: [[5.9, 0.9], [6.5, 4.6], [6.9, 6.2], [8.6, 7.0], [11.2, 7.6]] },
  foyer: { pos: [5.8, 1.4, 1.62], target: [6.6, 8, 1.4], fov: 76, room: 'f1_foyer' },
  // the tour. A third number in the way: height of the eye. ahead: one looks where one goes. The step is that of somebody who walks at 24 pictures a second
  go_living: { pos: [5.8, 1.0, 1.62], target: [5.8, 8, 1.4], fov: 76, room: 'f1_foyer', ahead: true, way: [[5.8, 1.0], [6.5, 4.6], [7.6, 6.4], [9.8, 6.8], [12.0, 7.0]] },
  go_kitchen: { pos: [11.0, 7.0, 1.62], target: [4, 7.0, 1.4], fov: 76, room: 'f1_living', ahead: true, way: [[11.0, 7.0], [8.4, 6.0], [5.6, 6.0], [4.7, 7.2], [4.7, 9.6]] },
  go_up: { pos: [6.2, 6.2, 1.62], target: [6.4, 0, 1.4], fov: 76, room: 'f1_foyer', ahead: true, way: [[6.2, 6.2], [6.9, 3.0], [8.2, 1.3, 2.9], [8.2, 4.2, 4.6], [7.4, 5.5, 5.0], [11.5, 5.6, 5.0]] },
  go_out: { pos: [7.4, 6.6, 1.62], target: [7.4, 16, 1.4], fov: 76, room: 'f1_dining', ahead: true, way: [[7.4, 6.6], [7.2, 11.0], [7.6, 13.2, 1.5], [6.4, 16.0, 1.4]] },
  stand: { pos: [9.75, 5.8, 1.55], target: [14.7, 10, 1.1], fov: 76, room: 'f1_living', still: true },
  drawer: { pos: [4.75, 9.2, 1.62], target: [2.9, 8.2, 0.7], fov: 76, room: 'f1_kitchen', still: true, does: 'drawer' },
  throw: { pos: [10.2, 6.2, 1.62], target: [14.7, 9, 1.1], fov: 76, room: 'f1_living', still: true, does: 'throw' } };
const TOUR = ['go_living', 'go_kitchen', 'go_up', 'go_out', 'stand', 'drawer', 'throw'];      // the place where the house opens, looking through the whole ground floor
/** What can be seen from the places (visibility.js, measured with all rooms loaded). Others: all rooms. */
const GROUND = ['f1_foyer', 'f1_kitchen', 'f1_dining', 'f1_living', 'f2_hall', 'ext_yard', 'ext_street', 'ext_house'];
const SEEN = { walk: GROUND, foyer: GROUND, S05: GROUND, S08: GROUND, S09: GROUND, S15: GROUND, S04: GROUND };

const num = (x, d = 1) => (x === null || x === undefined || Number.isNaN(x) ? '?' : (+x).toFixed(d)), sum = (o) => Object.values(o ?? {}).reduce((a, b) => a + b, 0);
const sorted = (a) => [...a].sort((x, y) => x - y), at = (a, k) => (a.length ? sorted(a)[Math.min(a.length - 1, Math.floor(a.length * k))] : null), mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : null);
const PARTS = ['physics', 'update', 'late', 'render', 'other'];

// ================================================================ in the page
/** Everything the page has to know. Wraps the hooks of the modules and the marks of the card timer once; each costs one test while nothing is measured. */
function install(options) {
  if (window.__perf) return true;
  const house = window.__house, sys = house.sys, R = sys.renderer, gl = R.getContext(), P = sys.render.parts, T = P.timer, loop = sys.loop, W = sys.world;
  const stack = ['other'], proto = WebGL2RenderingContext.prototype; let on = false, stamp = false, count = null, list = null;
  const say = () => { if (stamp) console.timeStamp(`hp ${stack[stack.length - 1]}`); };
  const enter = (n) => { stack.push(n); say(); }, leave = () => { stack.pop(); say(); };
  const wrap = (o, k, name) => {
    const old = o?.[k]; if (typeof old !== 'function') return;
    const own = function (...a) { if (!on) return old.apply(this, a); enter(name); try { return old.apply(this, a); } finally { leave(); } };
    try { o[k] = own; } catch { /* frozen: counted with what is around it */ }
  };
  // the order matters: a module is wrapped after its own parts
  wrap(sys.physics?.world, 'step', 'physics/rapier'); wrap(sys.player, 'fixed', 'physics/player'); wrap(sys.player, 'update', 'update/player');
  wrap(sys.interact?.registry, 'fixed', 'physics/behaviors'); wrap(sys.interact?.registry, 'update', 'update/behaviors');
  wrap(sys.scene, 'updateMatrixWorld', 'late/matrices');
  for (const [o, k, n] of [[W.lights, 'update', 'lights'], [W.records, 'update', 'records'], [W.batches, 'update', 'batches'], [W.distant, 'update', 'distant'], [W.occlusion, 'update', 'occlusion'], [W.visibility, 'apply', 'visibility'], [W.visibility, 'settle', 'visibility'], [W.screens, 'update', 'screens'], [W.work, 'frame', 'work'], [W.tucked, 'update', 'tucked'], [W.crowd, 'update', 'crowd']]) wrap(o, k, `late/${n}`);
  wrap(P.shadows, 'update', 'render/shadows'); wrap(P.temporal, 'drawVelocity', 'render/motion'); wrap(P.ground, 'update', 'render/ground'); wrap(P.outside, 'update', 'render/outside'); wrap(P.ssr, 'render', 'render/ssr');
  wrap(P.index, 'update', 'render/list'); wrap(P.index, 'see', 'render/list'); wrap(P.quick, 'step', 'render/quick'); wrap(P.waiting, 'draw', 'render/waiting');
  for (const m of ['physics', 'interact', 'fx', 'audio', 'ui', 'world']) for (const [k, part] of [['fixed', 'physics'], ['update', 'update'], ['late', 'late']]) if (sys[m]) wrap(sys[m], k, `${part}/${m}`);
  wrap(sys.render, 'late', 'late/render'); wrap(sys.render, 'update', 'update/render'); wrap(sys.render, 'render', 'render/setup');
  const mark = T.mark; T.mark = function (x) { if (on) { stack[stack.length - 1] = `render/${x}`; say(); } return mark.call(this, x); };

  // ---------------------------------------------------------------- calls to WebGL
  const bytes = (a) => { let n = 0; for (const x of a) if (x && x.byteLength && ArrayBuffer.isView(x)) n = Math.max(n, x.byteLength); return n; };
  const perElement = (mode, n) => (mode === 4 ? n / 3 : mode === 5 || mode === 6 ? Math.max(0, n - 2) : 0);
  const c = () => (count[stack[stack.length - 1]] ??= { calls: 0, lines: 0, tris: 0, gl: 0, bytes: 0, by: {} });
  const draws = {
    drawElements: (a) => [1, perElement(a[0], a[1])], drawArrays: (a) => [1, perElement(a[0], a[2])], drawRangeElements: (a) => [1, perElement(a[0], a[3])],
    drawElementsInstanced: (a) => [1, perElement(a[0], a[1]) * a[4]], drawArraysInstanced: (a) => [1, perElement(a[0], a[2]) * a[3]],
    multiDrawElementsWEBGL: (a) => { let n = 0, t = 0; for (let i = 0; i < a[6]; i++) if (a[1][a[2] + i] > 0) { n++; t += perElement(a[0], a[1][a[2] + i]); } return [n, t]; },
    multiDrawArraysWEBGL: (a) => { let n = 0, t = 0; for (let i = 0; i < a[5]; i++) if (a[3][a[4] + i] > 0) { n++; t += perElement(a[0], a[3][a[4] + i]); } return [n, t]; },
    multiDrawElementsInstancedWEBGL: (a) => { let n = 0, t = 0; for (let i = 0; i < a[8]; i++) if (a[1][a[2] + i] > 0 && a[6][a[7] + i] > 0) { n++; t += perElement(a[0], a[1][a[2] + i]) * a[6][a[7] + i]; } return [n, t]; },
  };
  const spy = (target, source, names) => { for (const k of names) { const v = source[k]; if (typeof v !== 'function') continue; const d = draws[k], load = /^(buffer(Sub)?Data|(compressed)?[tT]ex(Sub)?Image)/.test(k); target[k] = function (...a) {
    const n = c(); n.gl++; n.by[k] = (n.by[k] ?? 0) + 1; if (d) { const [l, t] = d(a); n.calls++; n.lines += l; n.tris += t; } else if (load) n.bytes += bytes(a); return v.apply(target, a); }; } };
  const glNames = []; for (const k of Object.getOwnPropertyNames(proto)) { let v; try { v = Object.getOwnPropertyDescriptor(proto, k).value; } catch { continue; } if (typeof v === 'function' && k !== 'constructor') glNames.push(k); }
  const multi = gl.getExtension('WEBGL_multi_draw'), multiNames = ['multiDrawElementsWEBGL', 'multiDrawArraysWEBGL', 'multiDrawElementsInstancedWEBGL', 'multiDrawArraysInstancedWEBGL'], multiProto = multi ? Object.fromEntries(multiNames.map((k) => [k, multi[k]])) : {};
  const watch = (yes) => { if (yes) { count = {}; spy(gl, proto, glNames.filter((k) => k !== 'getExtension')); if (multi) spy(multi, multiProto, multiNames); } else { for (const k of glNames) if (Object.hasOwn(gl, k)) delete gl[k]; if (multi) for (const k of multiNames) delete multi[k]; count = null; } };

  // ---------------------------------------------------------------- list of draws, one picture
  const rbd = R.renderBufferDirect;
  const listing = (yes) => { if (!yes) { R.renderBufferDirect = rbd; return; } list = []; R.renderBufferDirect = function (cam, scene, g, m, o, grp) {
    const r = o.hsRec; let k = 1, t = (g.index ? g.index.count : g.attributes.position?.count ?? 0) / 3; if (o.isBatchedMesh) { k = t = 0; for (let i = 0; i < o._multiDrawCount; i++) if (o._multiDrawCounts[i] > 0) { k++; t += o._multiDrawCounts[i] / 3; } } else if (o.isInstancedMesh) t *= o.count;
    list.push({ pass: stack[stack.length - 1], kind: o.flock ? 'flock' : o.isBatchedMesh ? 'batch' : o.isInstancedMesh ? 'instances' : 'single', name: r?.mesh?.userData?.name ?? o.userData?.name ?? o.name ?? '', up: o.parent?.userData?.name ?? o.parent?.name ?? '', room: r?.room ?? o.room ?? null, mat: m.name, type: m.userData?.hs?.type ?? m.type, clear: !!m.transparent, tris: Math.round(t), lines: k, dist: r ? +r.center.distanceTo(cam.position).toFixed(1) : null });
    return rbd.apply(this, arguments); }; };

  // ---------------------------------------------------------------- the pictures
  const SIDE = 6;                                            // degrees to both sides
  const angle = (i, n) => { const t = ((i + 0.5) / n) % 1; return SIDE * (t < 0.25 ? 4 * t : t < 0.75 ? 2 - 4 * t : 4 * t - 4); };
  /** Room photos for reflections are taken one view at a time for a while after somebody comes in: they are a cost of their own (--probes 1 leaves them in, a walk has them always). */
  const probes = P.probes, photo = probes?.update; let rest = true; if (photo) probes.update = function (c, faces, q) { return photo.call(this, c, on && rest ? 0 : faces, q); };
  let ahead = false, still = false, does = null, home = 0, spot = [0, 0]; const feet = () => { const p = sys.player?.position, c = sys.camera.position; if (p && way) p.set(c.x, c.y - 1.62, c.z); };      // the person comes along: what sleeps far from him wakes as when one walks (world/crowd.js)
  const heading = (t, n) => { const a = along(Math.max(0, t - 0.03)), b = along(Math.min(1, t + 0.06)), h = Math.atan2(b[1] - a[1], b[0] - a[0]) - home; return ((Math.atan2(Math.sin(h), Math.cos(h)) * 180) / Math.PI) + 14 * Math.sin(t * n * 0.045); };
  /** Something happens at picture i. Returns what it did, once. */
  const deeds = {
    drawer(i) { const l = sys.physics.list.filter((j) => j.closes && j.room === 'f1_kitchen' && j.mode === 'body').map((j) => [j, j.node.getWorldPosition(new sys.THREE.Vector3()).distanceTo(sys.camera.position)]).sort((a, b) => a[1] - b[1]).slice(0, 3); this.l ??= l.map((x) => x[0]); const j = this.l[Math.floor(i / 60) % 3]; if (i % 60 === 5) j.target(j.farValue * 0.95); if (i % 60 === 38) j.target(0); return this.l.map((x) => x.name).join(', '); },
    throw(i) { const T = sys.THREE, c = sys.camera.position, d = sys.camera.getWorldDirection(new T.Vector3()); this.l ??= sys.physics.props.filter((p) => p.body?.isValid?.() && p.body.isDynamic() && p.radius > 0.03 && p.radius < 0.25 && !p.held).map((p) => [p, p.p1.distanceTo(c)]).sort((a, b) => a[1] - b[1]).slice(0, 8).map((x) => x[0]);
      const k = Math.floor(i / 14); if (i % 14 === 3 && this.l[k]) { const p = this.l[k]; sys.crowd?.wake?.(p.node); p.body.setEnabled(true); p.body.setTranslation({ x: c.x + d.x * 0.6, y: c.y - 0.1, z: c.z + d.z * 0.6 }, true); p.body.setLinvel({ x: d.x * 6, y: 1.6, z: d.z * 6 }, true); p.body.setAngvel({ x: 3, y: 5, z: 1 }, true); sys.world.touch?.(p.node); } return this.l.map((p) => p.node.userData.id ?? p.node.name).join(', '); },
  };
  let way = null; const along = (t) => { let L = 0; const d = way.slice(1).map((p, i) => Math.hypot(p[0] - way[i][0], p[1] - way[i][1])); L = d.reduce((a, b) => a + b, 0) * t; let i = 0; while (i < d.length - 1 && L > d[i]) L -= d[i++]; const k = Math.min(1, L / d[i]), a = way[i], b = way[i + 1]; const z = (p) => p[2] ?? 1.62; return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, z(a) + (z(b) - z(a)) * k]; };
  let did = '';
  /** n pictures of 1/60 s, the house does not run by itself meanwhile. each(i) after every picture. */
  const drive = (n, each) => new Promise((ok, no) => {
    loop.stop(); on = true; let i = 0; const f = () => { try { if (ahead) { house.turn(heading(i / n, n), along(i / n)); feet(); } else if (way) house.turn(angle(i, n) * 3, along(i / n)); else house.turn(still ? 0 : angle(i, n)); if (does) did = deeds[does](i); if (stamp) console.timeStamp('hp frame'); loop.advance(1 / 60); if (stamp) console.timeStamp('hp end'); each?.(i); } catch (e) { on = false; loop.start(); no(e); return; } if (++i < n) requestAnimationFrame(f); else { on = false; house.turn(0); loop.start(); ok(); } };
    requestAnimationFrame(f);
  });
  // the yard stick: arithmetic of a fixed size, and a chain of jumps through 16 MB (what others do to the memory slows the page down more than what they do to the processor)
  const field = new Float64Array(1 << 15); let sink = 0;
  const chain = new Int32Array(1 << 22); { let x = 12345; const rnd = (k) => { x = (Math.imul(x, 1103515245) + 12345) >>> 0; return Math.floor((x / 4294967296) * k); }; for (let i = 0; i < chain.length; i++) chain[i] = i; for (let i = chain.length - 1; i > 0; i--) { const j = rnd(i), t = chain[i]; chain[i] = chain[j]; chain[j] = t; } }
  let link = 0; const chase = () => { let k = link; for (let i = 0; i < 8000; i++) k = chain[k]; link = k; };
  const yard = () => { let s = 0.5; for (let r = 0; r < 20; r++) for (let i = 0; i < field.length; i += 1) { s = s * 0.999 + field[(i * 7) & 32767] * 0.001; field[i] = s; } sink += s; };
  for (let i = 0; i < 40; i++) { yard(); chase(); }

  const state = () => {
    const progs = R.info.programs ?? [], Q = P.quick, wear = sys.wear?.state, why = [];
    if (W.work.waiting) why.push(`${W.work.waiting} jobs`); if (W.work.spare) why.push(`${W.work.spare} spare jobs`); const open = progs.filter((p) => p.isReady && !p.isReady()).length; if (open) why.push(`${open} shaders`);
    if (Q?.queue?.size) why.push(`${Q.queue.size} long shaders waiting`); if (sys.quality !== 'low' && wear && !wear.on) why.push('dust layer'); if (sys.render.missing?.length) why.push(`missing ${[...sys.render.missing].join(' ')}`);
    return why;
  };
  window.__perf = {
    set(o) { way = o.way ?? null; rest = !o.way && !o.probes; ahead = !!o.ahead; still = !!o.still; does = o.does ?? null; if (does) deeds[does].l = undefined; did = ''; const d = sys.camera.getWorldDirection(new sys.THREE.Vector3()); home = Math.atan2(-d.z, d.x); },
    get did() { return did; },
    run: (n) => drive(n),
    async settle(seconds) {
      const t0 = performance.now(); let calm = 0, why = []; house.play(); loop.start();
      while (performance.now() - t0 < seconds * 1000 && calm < 6) { const s = Math.sin(performance.now() / 1000 * 0.8) * SIDE; house.turn(s); await new Promise((r) => setTimeout(r, 300)); why = state(); calm = why.length ? 0 : calm + 1; }
      house.turn(0); return { seconds: +((performance.now() - t0) / 1000).toFixed(1), open: calm >= 6 ? [] : why };
    },
    async count(n) { const was = loop.frames; watch(true); const each = [], add = () => { let a = 0, b = 0; for (const k in count) { a += count[k].calls; b += count[k].tris; } const p = each.at(-1); each.push([a, b, a - (p?.[0] ?? 0), b - (p?.[1] ?? 0)]); }; try { await drive(n, add); } finally { var got = count; watch(false); } n = loop.frames - was; const out = {}; this.each = each.map((x) => [x[2], Math.round(x[3])]); for (const [k, v] of Object.entries(got)) { out[k] = { calls: v.calls / n, lines: v.lines / n, tris: v.tris / n, gl: v.gl / n, bytes: v.bytes / n }; if (v.gl / n >= 40) out[k].by = Object.fromEntries(Object.entries(v.by).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([a, b]) => [a, +(b / n).toFixed(1)])); } return out; },
    async list() { try { await drive(1, null); listing(true); await drive(1, null); } finally { listing(false); } const l = list; list = null; return l; },
    /** Pictures with marks for the trace, the yard stick before every fourth one, and the clock of the card per pass. */
    async trace(n) {
      sys.render.profile(true); stamp = true;
      try {
        await drive(2); T.hist = {}; T.low = {}; console.timeStamp('hp price'); for (let i = 0; i < 200; i++) console.timeStamp('hp p'); console.timeStamp('hp priceend');
        await drive(n, (i) => { if (i % 4 === 0) { console.timeStamp('hp yard'); yard(); console.timeStamp('hp yardend'); console.timeStamp('hp yard'); chase(); console.timeStamp('hp chaseend'); } }); stamp = false;
        for (let i = 0; i < 40 && T.pending.length; i++) { await new Promise((r) => setTimeout(r, 25)); T.poll(); } return JSON.parse(JSON.stringify(T.hist));
      } finally { stamp = false; sys.render.profile(false); }
    },
    each: [],
    async plain(n) { await drive(n); return n; },
    async live(seconds) {
      house.play(); const t0 = performance.now(), was = loop.frames, gaps = [], steps = []; let last = 0;
      await new Promise((ok) => { const f = (t) => { if (last) { gaps.push(t - last); steps.push(loop.steps); } last = t; house.turn(SIDE * Math.sin((t - t0) / 1000 * 0.7)); if (performance.now() - t0 < seconds * 1000) requestAnimationFrame(f); else ok(); }; requestAnimationFrame(f); });
      house.turn(0); gaps.sort((a, b) => a - b); const S = (performance.now() - t0) / 1000, F = loop.frames - was; return { fps: F / S, gap: [gaps[Math.floor(gaps.length * 0.1)], gaps[gaps.length >> 1], gaps[gaps.length - 1]], steps: steps.reduce((a, b) => a + b, 0) / Math.max(1, steps.length), wall: { ...loop.cpu } };
    },
    facts() {
      const s = house.stats(), m = performance.memory; return { quality: sys.quality, size: `${s['render.width']}x${s['render.height']}`, canvas: s['render.canvas'], scale: s['render.scale'], programs: s.programs, exposure: s['render.exposure'], brightness: s['render.brightness'], textures: s.textures, texturesMB: s.texturesMB, geometries: s.geometries, bodies: s.bodies, awake: (() => { let n = 0; sys.physics?.world?.bodies?.forEach?.((b) => { if (b.isDynamic() && b.isEnabled() && !b.isSleeping()) n++; }); return n; })(), entries: s['render.sceneEntries'], drawn: s['world.drawn'], probesOpen: (probes?.list ?? []).filter((p) => p.state < 2).length, heapMB: m ? Math.round(m.usedJSHeapSize / 1048576) : null, errors: house.errors.length, rooms: [...W.rooms.values()].filter((r) => r.loaded).map((r) => r.id), sees: [...(W.visibility?.visibleRooms ?? [])], outside: !!W.visibility?.visibleOutside, missing: [...(sys.render.missing ?? [])] };
    },
  };
  return !!options;
}

// ================================================================ the trace
async function traced(cdp, run) {
  await cdp.send('Tracing.start', { transferMode: 'ReturnAsStream', traceConfig: { recordMode: 'recordUntilFull', includedCategories: ['devtools.timeline', 'disabled-by-default-devtools.timeline'], excludedCategories: ['*'] } });
  let r, bad = null; try { r = await run(); } catch (e) { bad = e; }
  const done = new Promise((ok) => cdp.once('Tracing.tracingComplete', ok)); await cdp.send('Tracing.end'); const { stream } = await done, parts = [];
  for (;;) { const x = await cdp.send('IO.read', { handle: stream, size: 1 << 20 }); parts.push(x.base64Encoded ? Buffer.from(x.data, 'base64') : Buffer.from(x.data)); if (x.eof) break; } await cdp.send('IO.close', { handle: stream });
  if (bad) throw bad; const j = JSON.parse(Buffer.concat(parts).toString('utf8')); return { result: r, events: j.traceEvents ?? j };
}
/** The marks of the page, in order: processor time of the thread between two of them, added up by name and picture. */
function readTrace(events) {
  const marks = events.filter((e) => e.name === 'TimeStamp' && String(e.args?.data?.message ?? e.args?.data?.name ?? '').startsWith('hp ')).sort((a, b) => a.ts - b.ts);
  if (!marks.length) return { error: 'no marks in the trace' }; if (marks[0].tts === undefined) return { error: `marks without a clock of the thread: ${JSON.stringify(marks[0]).slice(0, 300)}` };
  const tid = marks[0].tid, pid = marks[0].pid, pictures = [], yard = [], chase = []; let now = null, name = null, last = null, end = null, first = null, from = 0, price = 0;
  for (const e of marks) {
    const n = String(e.args.data.message ?? e.args.data.name).slice(3), d = last === null ? 0 : (e.tts - last) / 1000;
    if (n === 'price') { from = e.tts; now = name = null; pictures.length = yard.length = chase.length = 0; first = e.ts; continue; } if (n === 'p') continue; if (n === 'priceend') { price = (e.tts - from) / 201000; continue; }
    if (n === 'yard') { last = e.tts; name = null; continue; } if (n === 'yardend' || n === 'chaseend') { (n === 'yardend' ? yard : chase).push(d); last = end = e.tts; name = null; continue; }
    if (now && name && n !== 'frame') now.by[name] = (now.by[name] ?? 0) + Math.max(0, d - price);
    if (n === 'frame') { if (now && end !== null) now.between = (e.tts - end) / 1000; now = { by: {}, wall: e.ts, between: null }; pictures.push(now); name = 'other/loop'; } else if (n === 'end') { end = e.tts; if (now) now.wall = (e.ts - now.wall) / 1000; name = null; } else name = n === 'other' ? 'other/loop' : n;
    last = e.tts;
  }
  // the thread of the card process that turns the calls into Direct3D
  const until = marks[marks.length - 1].ts, gpu = events.filter((e) => e.name === 'GPUTask' && e.tdur !== undefined && e.ts >= first && e.ts <= until), names = {};
  if (!gpu.length) for (const e of events) if (e.pid !== pid && e.tdur) names[e.name] = (names[e.name] ?? 0) + e.tdur / 1000;
  const gc = events.filter((e) => e.pid === pid && e.tid === tid && /GC/.test(e.name) && e.tdur && e.ts > first).reduce((s, e) => s + e.tdur / 1000, 0);
  const threads = {}; for (const e of events) if (e.ph === 'M' && e.name === 'thread_name') threads[`${e.pid}/${e.tid}`] = e.args.name;
  return { pid, threads, pictures, yard: [yard, chase], price, card: gpu.length ? gpu.reduce((s, e) => s + e.tdur / 1000, 0) / Math.max(1, pictures.length) : null, names, gc: gc / Math.max(1, pictures.length) };
}
function part(pictures) {
  const names = new Set(pictures.flatMap((p) => Object.keys(p.by))), by = {}; for (const n of names) by[n] = mean(pictures.map((p) => p.by[n] ?? 0));
  const whole = pictures.map((p) => sum(p.by) + (p.between ?? 0)), out = { page: at(whole, 0.5), best: at(whole, 0.1), worst: at(whole, 0.95), wall: at(pictures.map((p) => p.wall), 0.5), parts: {}, by };
  for (const k of PARTS) out.parts[k] = at(pictures.map((p) => Object.entries(p.by).reduce((s, [n, v]) => s + (n.startsWith(`${k}/`) ? v : 0), 0) + (k === 'other' ? p.between ?? 0 : 0)), 0.5);
  out.long = pictures.map((p, i) => [i, whole[i], Object.entries(p.by).concat([['between', p.between ?? 0]]).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(', ')]).sort((a, b) => b[1] - a[1]).slice(0, 6); out.of = pictures.length;
  return out;
}
/** Self time per function, ms per picture; and per file. */
export function byFunction(p, n) {
  const at = new Map(p.nodes.map((x) => [x.id, x])), self = new Map(); let total = 0; for (let i = 0; i < p.samples.length; i++) { const d = p.timeDeltas[i + 1] ?? 0, x = at.get(p.samples[i]); if (!x || d <= 0) continue; const c = x.callFrame, k = c.functionName === '(idle)' || c.functionName === '(program)' ? c.functionName : `${c.functionName || '?'} ${c.url.replace(/^.*\/(src|node_modules)\//, '').replace(/\?.*$/, '')}:${c.lineNumber + 1}`; self.set(k, (self.get(k) ?? 0) + d / 1000 / n); if (k !== '(idle)') total += d / 1000 / n; }
  const files = {}; for (const [k, v] of self) { const f = k.startsWith('(') ? k : k.replace(/^.* /, '').replace(/:\d+$/, ''); files[f] = (files[f] ?? 0) + v; } const top = (o, m) => [...o].sort((a, b) => b[1] - a[1]).slice(0, m).map(([k, v]) => [k, +v.toFixed(3)]);
  return { total: +total.toFixed(2), top: top(self, 45), files: top(Object.entries(files), 25) };
}
/** How much slower the thread is than the best that was ever seen here: arithmetic, memory, and both together. */
function yardOf([sums, jumps]) {
  if (!sums.length || !jumps.length) return null; let best = {}; try { best = JSON.parse(fs.readFileSync(YARD, 'utf8')); } catch { /* first run */ } const was = JSON.stringify(best);
  const x = (k, list) => { best[k] = Math.min(best[k] ?? Infinity, ...list); return at(list, 0.5) / best[k]; }, a = x('sums', sums), b = x('jumps', jumps); if (JSON.stringify(best) !== was) try { fs.mkdirSync(DIR, { recursive: true }); fs.writeFileSync(YARD, JSON.stringify(best)); } catch { /* somebody else writes it */ }
  return { ms: at(sums, 0.5), msJumps: at(jumps, 0.5), sums: a, jumps: b, x: Math.sqrt(a * b) };
}

// ================================================================ what is printed
const kilo = (x) => (x >= 1e6 ? `${(x / 1e6).toFixed(2)} M` : x >= 1e4 ? `${(x / 1000).toFixed(0)} k` : num(x, 0));
function totals(c) { const t = { calls: 0, lines: 0, tris: 0, gl: 0, bytes: 0 }; for (const v of Object.values(c ?? {})) for (const k in t) t[k] += v[k]; return t; }
function line(r) {
  const t = r.total, p = r.time?.parts ?? {}, c = r.card;
  return `${r.name.padEnd(18)} calls ${num(t.calls, 0).padStart(4)} | lines ${kilo(t.lines).padStart(5)} | tris ${kilo(t.tris)} | gl ${kilo(t.gl)} | sent ${num(t.bytes / 1024, 0)} KB | page ${num(r.time?.page)} ms (best ${num(r.time?.best)}; physics ${num(p.physics)}, update ${num(p.update)}, late ${num(p.late)}, render ${num(p.render)}, other ${num(p.other)}) at x1 ${num(r.time?.page / (r.yard?.x ?? 1))} | cardproc ${num(r.proc?.main)} (all threads ${num(r.proc?.card)}) ms | card ${num(c?.whole?.[0])} best ${num(c?.whole?.[1])} ms | yard x${num(r.yard?.x, 2)} (sums ${num(r.yard?.sums, 2)}, jumps ${num(r.yard?.jumps, 2)}) | live (loaded machine) ${num(r.live?.fps)}/s, ${num(r.live?.steps)} steps | heap ${r.facts.heapMB} MB, pictures ${num(r.facts.texturesMB, 0)} MB${r.facts.brightness * r.facts.exposure < 0.02 ? ' | THE PICTURE IS BLACK' : ''}${r.settled.open.length ? ` | NOT SETTLED: ${r.settled.open.join(', ')}` : ''}`;
}
function more(r) {
  const top = (o, f, n = 9, d = 1) => Object.entries(o ?? {}).map(([k, v]) => [k, f(v)]).filter((x) => x[1] >= (d ? 0.05 : 0.5)).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => `${k.replace('render/', '')} ${num(v, d)}`).join(', ');
  return [`    calls by pass: ${top(r.count, (v) => v.calls, 14, 0)}`, `    tris by pass (thousands): ${top(r.count, (v) => v.tris / 1000, 8, 0)}`, `    page ms (one in 20 takes ${num(r.time?.worst)} or more): ${top(r.time?.by, (v) => v, 24)}; rubbish collection ${num(r.time?.gc)}`, `    card ms (median): ${Object.entries(r.card ?? {}).filter(([k]) => k !== 'whole').map(([k, v]) => `${k} ${num(v[0])}`).join(', ')}`];
}
const COLUMNS = [['calls', (r) => r.total.calls, 0], ['lines', (r) => r.total.lines, 0], ['tris (k)', (r) => r.total.tris / 1000, 0], ['gl calls', (r) => r.total.gl, 0], ['KB sent', (r) => r.total.bytes / 1024, 0], ['page ms', (r) => r.time?.page, 1], ['physics', (r) => r.time?.parts.physics, 1], ['update', (r) => r.time?.parts.update, 1], ['late', (r) => r.time?.parts.late, 1], ['render', (r) => r.time?.parts.render, 1], ['other', (r) => r.time?.parts.other, 1], ['page at x1', (r) => (r.time ? r.time.page / (r.yard?.x ?? 1) : null), 1], ['cardproc ms', (r) => r.proc?.main ?? r.proc?.card, 1], ['card ms best', (r) => r.card?.whole?.[1], 1], ['yard x', (r) => r.yard?.x, 2], ['live/s', (r) => r.live?.fps, 1]];
function table(rows) { return [`| place | ${COLUMNS.map((c) => c[0]).join(' | ')} |`, `|---|${COLUMNS.map(() => '---').join('|')}|`, ...rows.map((r) => `| ${r.name} | ${COLUMNS.map(([, f, d]) => num(f(r), d)).join(' | ')} |`)].join('\n'); }
/** b against a, place by place. */
function against(a, b, label = '') {
  const cell = (x, y, d) => { if (x === null || x === undefined || y === null || y === undefined) return '?'; const p = x ? ((y - x) / Math.abs(x)) * 100 : 0; return `${num(x, d)} -> ${num(y, d)}${Math.abs(p) >= 1 ? ` (${p > 0 ? '+' : ''}${p.toFixed(0)} %)` : ''}`; };
  return `${label}${COLUMNS.map(([n, f, d]) => `${n} ${cell(f(a), f(b), d)}`).join(' | ')}`;
}
const open = (f) => { for (const x of [f, path.resolve(ROOT, f), path.join(DIR, f), path.join(DIR, `${f}.json`)]) if (fs.existsSync(x) && fs.statSync(x).isFile()) return JSON.parse(fs.readFileSync(x, 'utf8')); throw new Error(`no result "${f}"`); };

// ================================================================ the run, called by tools/shot.mjs
export default async function perf(x) {
  const { page, house, evaluate, log, args } = x, t0 = Date.now(), budget = (+args.timeout || 600) * 1000 - 25000, left = () => budget - (Date.now() - t0);
  const M = Math.max(12, +args.pictures || 40), places = String(args.shots ?? PLACES.join(',')).split(',').filter(Boolean).flatMap((p) => (p === 'tour' ? TOUR : [p])), levels = String(args.levels ?? '').split(',').filter(Boolean), ab = args.ab ? String(args.ab).trim() : '';
  let known = {}; try { const j = JSON.parse(fs.readFileSync(path.join(ROOT, 'cook/shots.json'), 'utf8')); known = Object.fromEntries((j.shots ?? j).map?.((s) => [s.id, s]) ?? Object.entries(j.shots ?? j)); } catch (e) { log(`cook/shots.json: ${e.message}`); }
  const file = path.join(DIR, `${args.stamp ?? new Date().toISOString().replace(/[-:]/g, '').slice(4, 13)}.json`), out = { at: new Date().toISOString(), label: args.label ?? '', params: args.params, ab, res: args.res, pictures: M, rows: [] };
  const keep = () => { fs.mkdirSync(DIR, { recursive: true }); fs.writeFileSync(file, JSON.stringify(out, (k, v) => (typeof v === 'number' && !Number.isInteger(v) ? +v.toFixed(3) : v), 1)); };
  const cdp = await page.context().newCDPSession(page), br = await page.context().browser().newBrowserCDPSession();
  const clock = async () => { const { processInfo } = await br.send('SystemInfo.getProcessInfo'), o = { card: 0, page: 0 }; for (const p of processInfo) { if (p.type === 'GPU') o.card += p.cpuTime * 1000; if (p.type === 'renderer') o.page += p.cpuTime * 1000; } return o; };
  const js = (code) => evaluate(`${code}; return 1`);

  /** Processor time of every thread of the page and of the card process while the house runs by itself, ms per picture. Windows knows the times, the trace the names. */
  async function byThread(T) {
    const { processInfo } = await br.send('SystemInfo.getProcessInfo'), card = processInfo.find((p) => p.type === 'GPU')?.id, who = [T.pid, card].join(',');
    const ps = `$o = { foreach ($p in ${who}) { foreach ($t in (Get-Process -Id $p).Threads) { try { [string]$p + '/' + $t.Id + ' ' + $t.TotalProcessorTime.TotalMilliseconds } catch {} } } }; $w = [Diagnostics.Stopwatch]::StartNew(); & $o; 'then'; $ms = $w.ElapsedMilliseconds; Start-Sleep -Seconds 6; & $o; 'end ' + ($w.ElapsedMilliseconds - $ms)`;
    const text = await new Promise((ok) => { let out = ''; const c = spawn('pwsh', ['-NoProfile', '-NonInteractive', '-Command', ps], { windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'] }); c.stdout.on('data', (d) => { out += d; }); c.on('error', () => ok('')); const k = setTimeout(() => c.kill(), 90000); c.on('exit', () => { clearTimeout(k); ok(out); }); });
    const live = await page.evaluate(() => window.__house.stats().fps), [a, b] = text.split(/\bthen\b/), read = (x) => new Map([...(x ?? '').matchAll(/^(\d+\/\d+) ([\d.,]+)/gm)].map((m) => [m[1], +m[2].replace(',', '.')])), A = read(a), B = read(b), sec = +(/end (\d+)/.exec(b ?? '')?.[1] ?? 0) / 1000; if (!sec) return null;
    const list = [...B].map(([k, v]) => ({ of: k.startsWith(`${T.pid}/`) ? 'page' : 'card', name: T.threads[k] ?? 'no name', id: k, share: (v - (A.get(k) ?? 0)) / sec / 10 })).filter((t) => t.share > 1).sort((x, y) => y.share - x.share); return { fps: live, list };
  }

  /** Which functions the page spends its time in, by themselves (samples of the clock: on a full machine waiting is spread over all of them evenly). */
  async function profile(name, n) {
    await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 250 }); await cdp.send('Profiler.start'); await page.evaluate((k) => window.__perf.run(k), n); const { profile: p } = await cdp.send('Profiler.stop'); await cdp.send('Profiler.disable');
    const f = file.replace(/\.json$/, `_${name.replace(/[^\w]+/g, '_')}.cpuprofile`); fs.writeFileSync(f, JSON.stringify(p)); return { file: path.basename(f), n, ...byFunction(p, n) };
  }
  /** One place as it is now. */
  async function measure(name, seconds) {
    const id = name.split(' ')[0], o = OWN[id] ?? {}, walks = !!o.way || !!o.does, N = o.ahead ? 5 * M : o.does ? 180 : walks ? 4 * M : M;
    const settled = await page.evaluate((s) => window.__perf.settle(s), seconds);
    const count = await page.evaluate((n) => window.__perf.count(n), o.ahead ? N : walks ? M : 12), r = { name, settled, count, total: totals(count) }; r.each = await page.evaluate(() => window.__perf.each); { const c = r.each.map((e) => e[0]), t = r.each.map((e) => e[1]); r.spread = { calls: [at(c, 0.5), at(c, 0.95), at(c, 0.999)], tris: [at(t, 0.5), at(t, 0.95), at(t, 0.999)] }; }
    let a, b; const t = await traced(cdp, async () => { await page.evaluate(() => window.__perf.plain(4)); a = await clock(); const h = await page.evaluate((n) => window.__perf.trace(n), N); b = await clock(); return h; }), T = readTrace(t.events);
    if (T.error) { r.time = null; r.note = T.error; log(`  ${T.error}`); } else { r.time = { ...part(T.pictures), gc: T.gc, price: T.price }; r.yard = yardOf(T.yard); }
    r.proc = { main: T.card, names: T.names, card: (b.card - a.card) / (N + 2), page: (b.page - a.page) / (N + 2) }; r.card = {}; for (const [k, v] of Object.entries(t.result)) if (v.length) r.card[k] = [at(v, 0.5), at(v, 0.05)];
    r.live = await page.evaluate((s) => window.__perf.live(s), 3); r.facts = await page.evaluate(() => window.__perf.facts());
    if (args.threads && !T.error) r.threads = await byThread(T);
    if (args.cpu) r.cpu = await profile(name, Math.min(N, 120)); if (o.does) r.did = await page.evaluate(() => window.__perf.did);
    if (args.draws) r.draws = await page.evaluate(() => window.__perf.list());
    if (args.pic !== '0') { r.pic = file.replace(/\.json$/, `_${name.replace(/[^\w]+/g, '_')}.jpg`); await x.save(r.pic); }
    return r;
  }
  const show = (r) => { log(line(r)); for (const l of more(r)) log(l); if (r.spread) log(`    calls median ${r.spread.calls.map((v) => num(v, 0)).join(' / 95 % ')} most, triangles ${r.spread.tris.map((v) => kilo(v)).join(' / ')}${r.did ? `; ${r.did}` : ''}`); if (r.time?.long) log(`    longest of ${r.time.of}: ${r.time.long.map((l) => `#${l[0]} ${num(l[1])} ms (${l[2]})`).join(' | ')}`); if (r.cpu) { log(`    profile, ms of the clock per picture (${r.cpu.total} in all): ${r.cpu.top.slice(0, 40).map((x) => `${x[0]} ${num(x[1], 2)}`).join(' | ')}`); log(`    by file: ${r.cpu.files.map((x) => `${x[0]} ${num(x[1], 2)}`).join(' | ')}`); } if (r.threads) log(`    threads, share of one processor core in %, running house: ${r.threads.list.slice(0, 16).map((t) => `${t.of} ${t.name} ${num(t.share, 0)}`).join(', ')}`); if (r.draws) { const by = {}; for (const d of r.draws) { const k = `${d.pass.replace('render/', '')} ${d.kind} ${d.mat || d.type}`; (by[k] ??= { n: 0, tris: 0, who: new Set() }).n++; by[k].tris += d.tris; if (by[k].who.size < 3) by[k].who.add(`${d.up}/${d.name}`); } log('    draws, most first:'); for (const [k, v] of Object.entries(by).sort((a, b) => b[1].n - a[1].n || b[1].tris - a[1].tris).slice(0, 25)) log(`      ${v.n} x ${k}, ${v.tris} triangles, ${[...v.who].join(' ; ').slice(0, 160)}`); } };
  const go = async (id) => { const v = OWN[id] ?? known[id]; if (!v) throw new Error(`no place "${id}"`); await page.evaluate(() => { window.__house.turn(0); }); if (v.time) await house('time', args.time ?? v.time, 0); const r = await house('view', { pos: v.pos, target: v.target, fov: v.fov, room: v.room }); await page.evaluate((o) => window.__perf.set(o), { way: v.way ?? null, probes: args.probes === '1', ahead: v.ahead, still: v.still, does: v.does }); return r; };
  const ready = async () => { await page.evaluate(install, true); await page.evaluate(() => { window.__house.play(); }); };
  /** The same number of points in every run: the start value of the level, no matter how slow the machine is. */
  const hold = () => evaluate('sys.render.quality(sys.quality); const s = sys.render.stats().scale; sys.render.debugScale(s); return s');
  async function round(tag, visit) {
    for (const id of places) {
      if (left() < 45000) { log(`  no time left for ${id}: --timeout ${args.timeout ?? 600}`); out.cut = true; break; }
      await go(id); await visit(id, `${id} ${tag}`); keep();
    }
  }
  const patience = Math.max(5, +args.settle || 60), live = /^js:/i.test(ab) ? ab.slice(3).split('|').map((s) => s.trim()) : null;
  await ready(); const first = await evaluate('return sys.quality'); await hold();
  if (live) {
    // a switch in the running page: A B A B, the better half of each
    await round(first, async (id, name) => {
      const got = { a: [], b: [] }; for (let i = 0; i < 2; i++) { got.a.push(await measure(name, i ? 8 : patience)); await js(live[0]); got.b.push(await measure(`${name} B`, 15)); await js(live[1] ?? ''); }
      for (const k of ['a', 'b']) { const [p, q] = got[k], r = (p.time?.page ?? 1e9) / (p.yard?.x ?? 1) <= (q.time?.page ?? 1e9) / (q.yard?.x ?? 1) ? p : q; r.ab = k; got[k] = r; out.rows.push(r); show(r); }
      log(against(got.a, got.b, '    A -> B: '));
    });
  } else {
    await round(first, async (id, name) => { const r = await measure(name, patience); out.rows.push(r); show(r); });
    for (const l of levels) { if (l === first || out.cut) continue; await js(`sys.setQuality('${l}')`); await hold(); await round(l, async (id, name) => { const r = await measure(name, patience); out.rows.push(r); show(r); }); }
    if (ab) {
      const base = [...out.rows].filter((r) => r.name.endsWith(` ${first}`)), q = new URLSearchParams(args.params ?? ''); let tag = first;
      if (/^quality=\w+$/.test(ab)) { tag = ab.split('=')[1]; await js(`sys.setQuality('${tag}')`); await hold(); } else {
        const frozen = /^frozen:([\w-]+)$/.exec(ab)?.[1], address = frozen ? `/build/t/ruler/frozen/${frozen}/dist/index.html` : '/'; if (frozen) await page.route(/\/build\/[^?]*\.(html|css)(\?|$)/, async (r) => { const y = await r.fetch(), e = new URL(r.request().url()).pathname.split('.').pop(); await r.fulfill({ response: y, headers: { ...y.headers(), 'content-type': e === 'css' ? 'text/css' : 'text/html; charset=utf-8' } }); });
        if (!frozen) for (const [k, v] of new URLSearchParams(ab)) q.set(k, k === 'no' && q.get('no') ? `${q.get('no')},${v}` : v); q.set('quality', q.get('quality') ?? first); tag = `${q.get('quality')} ${ab}`;
        log(`opens the page again: ${address}?${q}`); await page.goto(`${URL_BASE}${address}?${q}`, { waitUntil: 'domcontentloaded', timeout: left() }); await page.waitForFunction(() => !!window.__house, null, { timeout: left(), polling: 300 }); await page.evaluate(() => window.__house.ready.then(() => true)); await ready(); await hold();
      }
      await round(tag, async (id, name) => { const r = await measure(name, patience); r.ab = 'b'; out.rows.push(r); show(r); const a = base.find((y) => y.name === `${id} ${first}`); if (a) log(against(a, r, '    A -> B: ')); });
    }
  }
  keep(); log(`\n${table(out.rows)}\n`); log(`result: ${path.relative(ROOT, file).replace(/\\/g, '/')}`); await page.evaluate(() => { window.__house.sys.render.debugScale(null); });
}

// ================================================================ the app of another day
/** A copy of app/src (or of the src/ of another folder) as a finished page under build/, so that later changes of others do not reach it. */
async function freeze(name, archive = null) {
  const dir = path.join(DIR, 'frozen', name), app = path.join(dir, 'app'), live = path.join(ROOT, 'app'), t0 = Date.now(); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(app, { recursive: true });
  // archive: a folder with src/ in it
  fs.cpSync(archive ? path.join(path.resolve(ROOT, archive), 'src') : path.join(live, 'src'), path.join(app, 'src'), { recursive: true }); if (archive) fs.copyFileSync(path.join(live, 'src/core/debug.js'), path.join(app, 'src/core/debug.js'));
  fs.copyFileSync(path.join(live, 'index.html'), path.join(app, 'index.html')); fs.cpSync(path.join(ROOT, 'spec'), path.join(dir, 'spec'), { recursive: true, filter: (x) => !path.extname(x) || /\.json$/.test(x) });
  const { build } = await import(pathToFileURL(path.join(live, 'node_modules/vite/dist/node/index.js')).href), from = path.join(live, 'src/main.js');
  const packages = { name: 'packages of the house', enforce: 'pre', async resolveId(id, by, o) { return by && !/^[./\0]|^\w:|^virtual:/.test(id) && !by.includes('node_modules') ? this.resolve(id, from, { ...o, skipSelf: true }) : null; } };
  await build({ configFile: false, root: app, base: `/build/t/ruler/frozen/${name}/dist/`, publicDir: false, logLevel: 'warn', plugins: [packages], resolve: { dedupe: ['three'] }, worker: { plugins: () => [packages] }, build: { target: 'es2022', outDir: path.join(dir, 'dist'), emptyOutDir: true, minify: false, sourcemap: false, chunkSizeWarningLimit: 9000 } });
  console.log(`[perf] frozen as "${name}" in ${((Date.now() - t0) / 1000).toFixed(0)} s: --ab frozen:${name}`);
}

// ================================================================ called by hand
async function main(argv) {
  if (argv.includes('--help')) { console.log(fs.readFileSync(SELF, 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); return 0; }
  const z = argv.indexOf('--freeze'); if (z >= 0) { await freeze(argv[z + 1], argv[z + 2]); return 0; }
  const d = argv.indexOf('--diff'); if (d >= 0) {
    const [a, b] = [open(argv[d + 1]), open(argv[d + 2])]; if (a.params !== b.params) console.log(`different address: "${a.params}" and "${b.params}"`);
    let n = 0; for (const r of a.rows) { const s = b.rows.find((y) => y.name === r.name && (y.ab ?? 'a') === (r.ab ?? 'a')); if (!s) continue; n++; console.log(against(r, s, `${r.name}${r.ab === 'b' ? ' (B)' : ''}: `)); } if (!n) console.log('no place in common'); return 0;
  }
  const t = argv.indexOf('--table'); if (t >= 0) { console.log(table(open(argv[t + 1]).rows)); return 0; }
  const o = {}; for (let i = 0; i < argv.length; i++) { const a = argv[i]; if (!a.startsWith('--')) throw new Error(`unexpected "${a}"`); const eq = a.indexOf('='); if (eq > 0) o[a.slice(2, eq)] = a.slice(eq + 1); else o[a.slice(2)] = argv[++i] ?? ''; }
  const places = (o.shots ??= PLACES.join(',')).split(','), levels = (o.quality ?? 'medium').split(','), q = new URLSearchParams(o.params ?? ''); o.quality = levels[0]; if (levels.length > 1) o.levels = levels.slice(1).join(',');
  if (!q.has('shot')) q.set('shot', '0'); q.set('no', [q.get('no'), 'audio,ui'].filter(Boolean).join(',')); if (o.rooms !== 'all' && !q.has('rooms')) { const list = o.rooms ? o.rooms.split(',') : places.every((p) => SEEN[p]) ? [...new Set(places.flatMap((p) => SEEN[p]))] : null; if (list) q.set('rooms', list.join(',')); }
  if (o.frozen) { o.page = `/build/t/ruler/frozen/${o.frozen}/dist/index.html`; delete o.frozen; }
  delete o.rooms; o.params = decodeURIComponent(q.toString()); o.res ??= '1920x1080'; o.start ??= '900'; o.timeout ??= '600'; o.stamp ??= new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(5, 19).replace(/[-:]/g, '').replace('T', '_');
  const list = [path.join(ROOT, 'tools', 'shot.mjs'), '--script', 'tools/perf.mjs']; for (const [k, v] of Object.entries(o)) list.push(`--${k}`, String(v));
  const c = spawn(process.execPath, list, { cwd: ROOT, stdio: 'inherit', windowsHide: true }); return new Promise((ok) => c.on('exit', (code) => ok(code ?? 1)));
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main(process.argv.slice(2)).then((c) => { process.exitCode = c; }, (e) => { console.error(`[perf] ${e.message}`); process.exitCode = 2; });
