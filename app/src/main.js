// Boot. Builds `sys`, starts the modules in order (a missing or broken one never stops the others), then runs the loop.
import * as THREE from 'three';
import { createErrors, guard } from './core/errors.js';
import { createEvents } from './core/events.js';
import { createState } from './core/state.js';
import { createQuality } from './core/quality.js';
import { createInput } from './core/input.js';
import { createLoop, H } from './core/loop.js';
import { createDebug } from './core/debug.js';
import { installStubs, isMissing } from './core/stubs.js';
import { axis, toThree, toBlender } from './core/axes.js';
import { createWorld } from './world/index.js';
import { createSmall } from './world/small.js';
import { createBreath } from './core/breath.js';
import { skyAtOnce } from './start/sky_at_once.js';
import { houseBlock } from './world/ready.js';

// Only files that exist end up in this map, so a module that is not written yet is simply absent.
const FILES = import.meta.glob(['./render/index.js', './physics/index.js', './interact/index.js', './fx/index.js', './audio/index.js', './ui/index.js']);
const MEMORY = import.meta.glob('./physics/image.js', { eager: true }), EARLY = import.meta.glob('./render/early.js', { eager: true });      // both may be missing
const MODULES = [['render', 'createRender'], ['physics', 'createPhysics'], ['interact', 'createInteract'], ['fx', 'createFx'], ['audio', 'createAudio'], ['ui', 'createUi']];
/** Keys a module may return instead of writing them into sys itself. */
const PROVIDES = { render: ['renderer'], physics: ['joints', 'player'], interact: ['grab', 'byBehavior'], fx: [], audio: [], ui: [] };

const params = new URLSearchParams(location.search), shot = params.get('shot') === '1', skip = (params.get('no') ?? '').split(',');
/** The start in short: whoever opens the house walks as soon as the room he stands in and what fills a good part of the picture is there. '?no=soon' waits for everything around, as before 26 Dec. Stills always do. */
const soon = !shot && !skip.includes('soon');
const MUST = 0.25, LONGEST = 30000;      // share of the picture from which a room comes before the others; ms the first picture waits for the others in it. The picture of the last visit stands there meanwhile, and that is better than a house with grey boxes in its doorways: with 4 s the kitchen, the study and the garden were still missing 25 s later (27 Dec 06:36)
const elsewhere = params.has('room') || (() => { try { return !!sessionStorage.getItem('house.back'); } catch { return false; } })();      // somebody comes back to where he stood (world/tidy.js): the kept picture shows another place
const small = shot ? null : createSmall({ bundle: !skip.includes('bundle') }).install(); small?.start();      // the small sizes of the pictures come in a few files, and the lists index.html has asked for already are handed over (world/small.js)
/** The first second (start/first.js): somebody walks in the small house already while this file puts the big one together. null: the start as it was, everything stands before the first picture. '?no=quick' */
if (!shot && !globalThis.__first && !skip.includes('quick')) try { await import('./start/first.js'); } catch (e) { console.warn(`[boot] first: ${e.message}`); }      // the finished program has it before this file
const F = shot ? null : globalThis.__first ?? null; if (!F) globalThis.__open?.();      // no small house: nothing has to wait for it (index.html, __held)
/** The change to the real house comes as soon as the room one stands in is the real one and answers. What else is in the picture stands there as the small house until its real room is there (render/waiting.js, instant.js on the canvas of the engine). Before: every room in the picture first, 7 to 60 s longer. The rule since 28 Dec 09:10, '?no=real' = as before */
const REAL = !!F && !skip.includes('real');
/** The physics comes beside the sky and the clock and out of its pieces, the files of the other rooms after those of the first one, and what waits for a slow card leaves its time to the others. '?no=overlap': one after the other, as until 28 Dec 10:30 */
const OVER = REAL && !skip.includes('overlap');
const errors = createErrors(), canvas = document.getElementById('view');

const sys = {
  THREE, RAPIER: null, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(48, 16 / 9, 0.03, 900), renderer: null,
  time: 0, dt: 0, frame: 0, fixedDt: H, paused: shot, shot, params, canvas, uiRoot: document.getElementById('ui'),
  report: errors.report, axes: { axis, toThree, toBlender },
  events: null, state: null, world: null, input: null,
  view: { fov: 76 },            // angle of the longer image side, degrees (about a 23 mm phone lens)
  timeOfDay: 'afternoon',
};
sys.events = createEvents(errors.report);
sys.state = createState({ persist: !shot });
createQuality(sys, params);
sys.breath = createBreath(); sys.breath.patient = !OVER; sys.breath.calm = () => sys.budget?.moving === false; sys.first = F; if (F) { F.bus.events = sys.events; F.walking.then((f) => { sys.breath.on = !!f; }); }
sys.scene.name = 'house'; sys.camera.name = 'camera'; sys.camera.position.set(0, 1.62, 0);
sys.scene.matrixWorldAutoUpdate = false;     // the loop updates it once per frame; extra render passes must not walk the graph again

/** Vertical field of view for an angle of the longer image side at the current aspect. */
sys.verticalFov = (long) => {
  const a = sys.camera.aspect, t = Math.tan(THREE.MathUtils.degToRad(long) / 2);
  return a >= 1 ? THREE.MathUtils.radToDeg(2 * Math.atan(t / a)) : long;
};
sys.setFov = (long) => { sys.view.fov = long; sys.camera.fov = sys.verticalFov(long); sys.camera.updateProjectionMatrix(); };
/** 'morning' | 'afternoon' | 'evening' | 'night' */
sys.setTime = (preset, seconds = 2) => {
  sys.timeOfDay = preset; sys.state.set('time', preset);
  sys.events.emit('time', { preset, seconds });
  const r = mods.render; guard(errors.report, 'render', r, r?.time ? 'time' : 'setTime')?.(preset, seconds);
};

const debug = createDebug(sys, { errors });
window.__house = debug.api;
/** Milliseconds since the page was opened, per step of the start. Shown by tools/shot.mjs. */
const times = (debug.api.boot = { ...(globalThis.__start?.t ?? null), modules: Math.round(performance.now()) }), mark = (k) => { times[k] = Math.round(performance.now()); };
const mods = {};
/** The finished physics of the house, for physics/image.js. block: it is here, or there is none. */
let got = null; const block = new Promise((ok) => { got = ok; }), finished = (bytes) => houseBlock(bytes).catch((e) => { console.info(`[boot] the finished physics: ${e.message}`); return null; }).finally(got);
if (REAL && !skip.includes('physics')) Object.values(MEMORY)[0]?.catchMemory?.(skip.includes('ready') || !OVER ? undefined : finished);          // the finished house begins to come before the engine of the physics is read: out of the pieces of build/ready, or by a worker that unpacks it

function resize() {
  const w = Math.max(1, innerWidth), h = Math.max(1, innerHeight), dpr = Math.min(devicePixelRatio || 1, sys.settings.dpr);
  sys.camera.aspect = w / h; sys.camera.fov = sys.verticalFov(sys.view.fov); sys.camera.updateProjectionMatrix();
  for (const [name, mod] of Object.entries(mods)) guard(errors.report, name, mod, 'resize')?.(w, h, dpr);
  sys.events.emit('resize', { w, h, dpr });
}

async function loadRapier() {
  const m = await import('@dimforge/rapier3d-compat'), R = m.default?.World ? m.default : m, code = await globalThis.__rapier, own = WebAssembly.instantiate;
  // index.html has had the browser translate the machine code since the first moment (the 3 MB lie in this module as text, and only here it could begin: 2 to 3 s in which the page had nothing to do), and at
  // the next visit the browser still has it. Only the very same bytes are exchanged, so another version of the package simply takes the way it always took. '?no=wasm'
  // The finished program (app/bundle.mjs) leaves the text out: there the bytes are none at all, and the file is the only source.
  WebAssembly.instantiate = async (what, imports) => {
    const none = what?.byteLength === 0; if (code && (none || what?.byteLength === code.bytes)) try { return await own.call(WebAssembly, code.module, imports); } catch (e) { console.info(`[boot] rapier: ${e.message}`); }
    return own.call(WebAssembly, none ? await fetch('/build/start/rapier.wasm', { cache: 'no-cache' }).then((r) => r.arrayBuffer()) : what, imports);
  };
  if (!REAL) Object.values(MEMORY)[0]?.catchMemory?.();          // the finished physics (physics/image.js) begins to come
  try { await R.init(); } finally { WebAssembly.instantiate = own; } sys.RAPIER = R; mark('rapier');
  try { const t = globalThis.__start?.tags?.['start/rapier.wasm']; if (t) localStorage.setItem('house.rapier', t); } catch { /* then it is asked for anew */ }
}

/** Imports and creates one module. Returns null when it is missing or fails. */
async function start(name, fnName) {
  if (skip.includes(name)) return null;
  const load = FILES[`./${name}/index.js`]; if (!load) { console.info(`[boot] ${name}: not there yet`); return null; }
  try {
    const ns = await load(), make = ns[fnName] ?? ns.default;
    if (typeof make !== 'function') throw new Error(`${name}/index.js does not export ${fnName}`);
    const mod = (await make(sys)) ?? {};
    if (isMissing(sys[name])) sys[name] = mod;
    for (const k of PROVIDES[name]) if (mod[k] !== undefined && isMissing(sys[k])) sys[k] = mod[k];
    return mod;
  } catch (e) { errors.report(`${name} (start)`, e); return null; }
}

/** late: true: it does not get pictures and steps yet (loop.add later). breath: rooms that are there already are told to it in slices, and the promise that comes back is done when it knows them all. */
function register(name, mod, loop, late = false, breath = null) {
  if (!mod) return;
  mods[name] = mod; debug.setModule(name, mod); if (!late) loop.add(name, mod);
  const loaded = guard(errors.report, name, mod, 'roomLoaded'), gone = guard(errors.report, name, mod, 'roomUnloaded'), quality = guard(errors.report, name, mod, 'quality');
  let known = null; if (loaded && breath) { const there = []; let telling = true; sys.world.onRoom((room) => { if (telling) { there.push(room); return undefined; } return loaded(room); }); telling = false; known = (async () => { for (const room of there) { const g = loaded(room); if (typeof g?.next === 'function') while (!g.next().done) await breath(); await breath(); } })(); } else if (loaded) sys.world.onRoom(loaded);
  if (gone) sys.events.on('room:unload', gone);
  if (quality) sys.events.on('quality', ({ level, settings }) => quality(level, settings)); return known;
}

function loadingScreen() {
  const el = document.getElementById('load'), bar = el?.querySelector('b'), text = el?.querySelector('span'); if (!el || shot) { el?.remove(); return { tell() {}, done() {}, fail() {} }; }
  const tell = (part, label) => { bar.style.width = `${Math.round(part * 100)}%`; if (label) text.textContent = label; }, off = sys.events.on('load', ({ loaded, total, label }) => tell(loaded / Math.max(1, total), label));
  return {
    tell, done() { off(); el.classList.add('done'); setTimeout(() => el.remove(), 1200); },
    fail(message) { text.textContent = message; },
  };
}

// ---------------------------------------------------------------- the first rooms
/** {must, more}: rooms the first picture needs, and the others that are in it, the largest first. null: no plan (test house), or somebody starts outdoors: then world.loadStart() decides. */
function opening(world) {
  const home = params.get('room') ?? world.spawnPoint?.room, V = world.visibility; if (world.synthetic || !world.rooms.has(home) || world.rooms.get(home).exterior) return null;
  try { V.apply(sys.camera); } catch (e) { sys.report('first look', e); return null; }
  const part = [...V.rects].map(([id, r]) => [id, ((r[2] - r[0]) * (r[3] - r[1])) / 4]).filter(([id]) => id !== home).sort((p, q) => q[1] - p[1]), must = [home], more = [];
  for (const [id, share] of part) { if (world.rooms.has(id)) (share > MUST ? must : more).push(id); else if (id === 'outside') more.push(...['ext_house', 'ext_yard'].filter((r) => world.rooms.has(r))); }
  return { must, more };
}
/** Files of these rooms and the small pictures of their materials, asked for while the engine is still being put together: nothing of it is asked for twice (files.js, ahead). Resolves when all of it is there. */
const begun = new Set();        // rooms that are being loaded: their files are asked for already
function ahead(world, ids, row = false) {
  const { files, materials } = world; if (!files.ahead) return Promise.resolve(); let before = Promise.resolve();      // row: the files of all of them at once, their pictures one room after the other, so that those of the first come first
  return Promise.all(ids.map((id) => {
    const m = world.rooms.get(id)?.info; if (!m?.glb || begun.has(id) || walking) return null; for (const p of [m.lightmaps?.sky, ...Object.values(m.lightmaps?.groups ?? {})]) if (/\.bc6$/i.test(p ?? '')) files.ahead(p); if (m.probes) files.ahead(m.probes);
    const turn = before, mine = files.ahead(m.glb, 'room').then(async ({ parts }) => { if (row) await turn; return Promise.all((parts ? JSON.parse(parts.materials) : []).map((x) => { const n = (x.name ?? '').replace(/\.\d{3}$/, ''); return materials.has(n) ? materials.ready(n) : null; })); }).catch(() => { /* said when the room is built */ }); before = mine; return mine;
  }));
}
/** Loads them. Resolves when somebody can walk; what is in the picture and missing then stands there as a plain room for a moment (render/waiting.js) and comes next. */
async function firstRooms(world, list, screen, longest = LONGEST) {
  const de = document.documentElement.lang === 'de', all = [...list.must, ...list.more], total = all.length + 1; let done = 0; const one = (id) => { begun.add(id); return world.loadRoom(id).then(() => screen.tell(++done / total, de ? 'Die Räume werden eingerichtet' : 'Getting the rooms ready')); }; screen.tell(0.02, de ? 'Die Räume werden eingerichtet' : 'Getting the rooms ready');
  await Promise.all(list.must.map(one)); mark('must'); const wait = [...list.more], rest = Promise.all(Array.from({ length: sys.settings.parallelLoads }, async () => { while (wait.length && !walking) await one(wait.shift()); }));
  await Promise.race([rest, new Promise((ok) => setTimeout(ok, longest))]); mark('more');
  try { await sys.render?.parts?.quick?.settled(60000); } catch (e) { sys.report('shaders of the start', e); } mark('shaders');
}
let walking = false;

// ---------------------------------------------------------------- the picture behind the loading line
/**
 * What the house looks like from the start position is kept as a small picture, and index.html shows it at the next visit before anything of the program is there. Taken while nobody has moved
 * yet, twice: early, and when the large pictures are in. It is what this very browser has drawn last time, so it changes with the house.
 */
function keepStill(world) {
  const at = sys.camera.matrixWorld.elements.slice(), same = () => sys.camera.matrixWorld.elements.every((v, i) => Math.abs(v - at[i]) < 0.02), whole = () => !(sys.render?.missing?.length);
  const take = () => requestAnimationFrame(async () => {          // after the picture of this frame and before it is shown: the buffer still holds it. Everything else happens beside (start/still_worker.js)
    if (!same() || !whole() || document.hidden || sys.budget?.moving) return; try {
      const bitmap = await createImageBitmap(canvas), time = sys.timeOfDay, w = new Worker(new URL('./start/still_worker.js', import.meta.url), { type: 'module' }), end = setTimeout(() => w.terminate(), 30000);
      w.onmessage = ({ data }) => { clearTimeout(end); w.terminate(); if (data) try { localStorage.setItem('house.still', JSON.stringify({ time, data })); } catch { /* no room for it */ } }; w.onerror = () => { clearTimeout(end); w.terminate(); }; w.postMessage({ bitmap, width: 1280 }, [bitmap]);
    } catch { /* then the next visit shows the picture of the build */ }
  });
  for (const s of [3000, 9000, 20000]) setTimeout(take, s);
}

// ---------------------------------------------------------------- the start behind somebody who walks already
/** Rooms that show in the camera as it is now and are not there yet: he walks on while the house is loading, and what he sees at the change need not be what he saw at the start. */
const tried = new Set();        // a room that does not come, whatever the reason, is waited for once
function unseen(world) {
  const l = new Set([world.roomAt(sys.camera.position)]); try { world.visibility.apply(sys.camera); for (const id of world.visibility.rects.keys()) for (const r of id === 'outside' ? ['ext_house', 'ext_yard'] : [id]) l.add(r); } catch (e) { sys.report('look round', e); }
  return [...l].filter((id) => world.rooms.has(id) && !world.rooms.get(id).loaded && !tried.has(id));
}
/** Pictures of the engine beneath the small house before that one leaves, and how long that may take at most (ms): then what is there has to do. */
const UNDER = 4, LAST = 2500, BEHIND = 180000;      // BEHIND: he walks in a complete house meanwhile, so nothing is worse than a change to grey boxes
const nap = (ms) => new Promise((ok) => { setTimeout(ok, ms); });
/** Has the engine taken its picture of the room he stands in, which everything shiny there mirrors (render/probes.js, six views in the first pictures)? Without it the front door was pale and the brass glowed for the first seconds after the change (28 Dec 09:17). At most SEEN ms are waited for it. */
const SEEN = 2000, photo = (world) => { const p = sys.render?.parts?.probes?.list?.find((x) => x.id === world.roomAt(sys.camera.position)); return !p || p.again || p.state === 2; };
/** The small house on the canvas of the engine, or null. */
const small2 = () => sys.render?.parts?.waiting?.small ?? null;
/** Rooms in the picture with nothing to show for them yet, neither the real one nor the small one. */
const bare = (world) => { const I = small2(); return unseen(world).filter((id) => !(I?.ready(id) && I.built('targets'))); };
/** The rooms one after the other: the one he stands in, then the nearest. here: that one is there. They go on until the rest of the house is asked for (walking). */
let last = false;               // everything that the change needs is there and it only waits for its first pictures: no other room begins now (a second at most)
function roomsBehind(world, first) {
  const one = (id) => { begun.add(id); return world.loadRoom(id).catch(() => null); }, here = one(first.must[0]).then(() => { mark('must'); });
  const wait = [...first.must.slice(1), ...first.more]; here.then(() => Promise.all(Array.from({ length: sys.settings.parallelLoads }, async () => { while (wait.length && !walking) { if (last) { await nap(30); continue; } let k = 0; for (let i = 1; i < wait.length; i++) if (sys.budget.near(wait[i]) < sys.budget.near(wait[k])) k = i; await one(wait.splice(k, 1)[0]); } }))).then(() => { mark('more'); }); return here;
}
/** E or a click before anything can answer is not lost: what he meant is used as soon as it can be, if he still stands and looks there. */
function keepPress(at) {
  let last = null; const on = (code) => { last = { code, t: performance.now(), at: at() }; }, key = (e) => { if (e.code === 'KeyE' && !e.repeat) on('KeyE'); }, click = (e) => { if (e.button === 0 && sys.input?.locked) on('Mouse0'); }; addEventListener('keydown', key, true); addEventListener('pointerdown', click, true);
  return () => { removeEventListener('keydown', key, true); removeEventListener('pointerdown', click, true); if (!last || performance.now() - last.t > 30000) return null; const a = last.at, b = at(); if (Math.hypot(a[0] - b[0], a[1] - b[1]) > 0.5 || a[2] * b[2] + a[3] * b[3] + a[4] * b[4] < 0.94) return null; sys.input.fake(last.code, true); setTimeout(() => sys.input.fake(last.code, false), 90); return last.code; };
}
/**
 * The person walks in the small house of the first second (start/first.js), over this canvas. Here the engine comes to life behind him, one slice after the other (core/breath.js):
 *   renderer and world -> the clock of the engine -> the physics takes over the person as soon as there is something to stand on -> hand and water -> the rooms of the picture ->
 *   their programs -> a few pictures beneath -> THE CHANGE: the small house fades out over the same view, everything can be used -> interface and sound -> the rest of the house.
 */
async function bootBehind() {
  // the programs of the first real picture are ordered before anything else of the engine is there: the driver builds them beside (render/early.js, build/start/shaders.json)
  Promise.resolve(globalThis.__shaders).then((list) => { const early = Object.values(EARLY)[0]?.early; if (!list || !early || sys.renderer) return; const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (gl) return early(gl, list); }).catch((e) => console.info(`[boot] early: ${e.message}`));
  const breath = sys.breath, step = async (n) => { mark(n); await breath(); }; installStubs(sys, THREE); breath.name('rapier');
  const rapier = skip.includes('physics') ? Promise.resolve() : loadRapier().catch((e) => errors.report('rapier', e)); FILES['./render/index.js']?.().catch(() => { /* said by start() */ });
  sys.input = F.input; breath.name('world'); const world = createWorld(sys); debug.setModule('world', world); world.files.start?.(); await breath();
  const loop = createLoop(sys, { input: sys.input, world, override: debug.override }); debug.attach(loop); sys.loop = loop;
  breath.name('render'); const render = await start('render', 'createRender'); if (!sys.renderer) throw new Error('no renderer'); if (sys.renderer.info) sys.renderer.info.autoReset = false; if (!navigator.webdriver && sys.renderer.debug) sys.renderer.debug.checkShaderErrors = false;
  register('render', render, loop, true); await step('render'); breath.name('world.init'); await breath.idle(); await world.init(); await step('world');
  const first = opening(world); if (!first) throw new Error('no plan'); const failed = (e) => sys.report('files ahead', e), theirs = [...first.must.slice(1), ...first.more];
  // what the first door needs comes alone: the room he stands in and the physics. The files of the other rooms follow as soon as both are here (or after 4 s): asked for at once, 60 MB and nine workers stood beside them in the same line, and the physics took 24 s (28 Dec 09:55)
  if (OVER) Promise.race([Promise.all([ahead(world, first.must.slice(0, 1)), block]), nap(4000)]).then(() => ahead(world, theirs, true)).catch(failed); else ahead(world, [...first.must, ...first.more], true).catch(failed);
  if (REAL) render?.parts?.waiting?.openSmall?.().catch((e) => sys.report('small rooms', e));
  const quiet = { tell() {} }, rooms = REAL ? roomsBehind(world, first) : firstRooms(world, first, quiet, BEHIND); rooms.catch(() => {});      // from here on they come, and everything below happens beside them
  // The physics has to wait for its engine and the finished house, and for nothing in the picture: until 28 Dec 10:30 it began behind the sky and the clock, 1.4 s later than it could on a half full machine and 9 s on a full one
  let ticks = null; const clock = new Promise((ok) => { ticks = ok; }), physics = (async () => {
    await rapier; if (!sys.RAPIER) return; if (!OVER) await clock; breath.name('physics'); const mod = await start('physics', 'createPhysics'); breath.name('physics, known'); await register('physics', mod, loop, true, breath); mark('physics'); await clock; await breath(); if (sys.physics?.image && sys.physics.stands?.(world.roomAt(sys.camera.position) ?? first.must[0])) take();
  })().catch((e) => errors.report('physics', e)).finally(got);
  addEventListener('resize', resize); sys.events.on('quality', resize); breath.name('resize'); await breath.idle(); resize(); breath.name('sky'); if (!skip.includes('skyfirst')) await Promise.race([skyAtOnce(sys, world, breath.idle).catch((e) => sys.report('sky at once', e)), new Promise((ok) => setTimeout(ok, 9000))]); mark('sky'); breath.name('time'); await breath.idle(); const left = sys.state.get('time', 'afternoon'); sys.setTime('afternoon', 0);      // left: the time of day of the last visit. The small house knows the afternoon only
  breath.name('clock'); await breath.idle();

  // the clock: the small house is drawn by the loop from here on, and the person walks in it until the physics has him
  let own = false, under = false; const press = REAL ? keepPress(() => { if (!own) { const p = F.pose, c = Math.cos(p.pitch); return [p.x, p.z, -Math.sin(p.yaw) * c, Math.sin(p.pitch), -Math.cos(p.yaw) * c]; } const { position: p, matrixWorld: { elements: m } } = sys.camera; return [p.x, p.z, -m[8], -m[9], -m[10]]; }) : null;
  loop.add('physics', { update(dt) { if (!own && !F.gone) F.walk(dt, sys.camera); } });
  const draw = guard(errors.report, 'render', render, 'render'), shown = { render(dt, alpha) { if (under) draw?.(dt, alpha); if (!F.gone) F.draw(sys.camera, own ? dt : 0); } }; loop.add('render', shown);
  F.follow(); loop.start(); mark('clock');
  const take = () => {          // the person of the engine stands where the other one stood, looks where he looked and keeps his pace
    if (own || !mods.physics || !sys.player?.teleport) return; const p = F.pose, v = F.velocity; own = true; sys.player.teleport(new THREE.Vector3(p.x, p.y, p.z), p.yaw, p.pitch); sys.player.velocity?.set?.(v.x, 0, v.z); loop.add('physics', mods.physics); F.handOver(sys.camera); mark('person');
  };
  ticks();
  // hand and water are made while the rooms come, so that every room tells them about itself in portions, and before anything loose moves: a picture on the wall hangs because its behaviour holds it
  // (without it it lay on the floor, 20:36). They get steps and keys with the change: before it nobody can see what he takes. Both are made before either of them runs: a mixer asks for the liquid in its bowl.
  const later = [], make = async (name, fn, wait = true) => { breath.name(name); await breath.idle(); const mod = await start(name, fn); mark(name); await breath(); if (!mod) return; breath.name(`${name}, known`); await register(name, mod, loop, wait, breath); if (wait) later.push([name, mod]); };
  const life = physics.then(async () => { await make('interact', 'createInteract'); await make('fx', 'createFx'); });

  await rooms; await life; if (!REAL) walking = true; mark('rooms'); last = OVER; setTimeout(() => { last = false; }, 2000);
  if (!mods.physics) { const { createFallbackPlayer } = await import('./core/fallback-player.js'); register('physics', createFallbackPlayer(sys), loop, true); }
  if (!own) { breath.name('settle'); await breath.idle(); sys.physics?.settle?.(); mark('settled'); await breath(); take(); }
  // the change: only when every room and every program of this picture is there (first_shaders says how many are missing), and never while the picture is standing still for something
  const until = performance.now() + BEHIND; loop.add('render', { ...only(render, ['fixed', 'update', 'late']), render: shown.render });
  for (let n = 0; REAL && n < 12 && performance.now() < until; n++) {          // the room he stands in now is the real one, and there is something to see of every other one
    const at = () => { const id = world.roomAt(sys.camera.position); return world.rooms.has(id) && !world.rooms.get(id).loaded && !tried.has(id) ? id : null; }; for (let id = at(); id; id = at()) { breath.name('the room he is in'); await world.loadRoom(id).catch(() => {}); tried.add(id); }
    mark('here'); for (const t = performance.now(); bare(world).length && performance.now() - t < 20000;) await nap(40); mark('small');
    for (const t = performance.now(); (sys.render?.pending?.() ?? 0) > 0 && performance.now() - t < 60000;) await breath.idle(); mark('programs');
    breath.name('first pictures'); await breath.idle(); under = true; const f = loop.frames; for (const t = performance.now(); (loop.frames < f + 3 || !photo(world)) && performance.now() - t < SEEN;) await breath.idle(); if (!at() && !bare(world).length) break; under = false;
  }
  for (let n = 0; !REAL && n < 12 && performance.now() < until; n++) {
    for (let l = unseen(world); l.length && performance.now() < until; l = unseen(world)) { breath.name('rooms he sees'); await Promise.all(l.slice(0, 2).map((id) => world.loadRoom(id).catch(() => {}).finally(() => tried.add(id)))); }
    const t0 = performance.now(); while ((sys.render?.pending?.() ?? 0) > 0 && performance.now() - t0 < 60000) await breath.idle(); mark('programs');
    breath.name('first pictures'); await breath.idle(); under = true; let good = 0; const ms = performance.now();
    while (performance.now() - ms < LAST && good < UNDER) { const f = loop.frames, t = performance.now(); await breath.idle(); if (loop.frames > f && performance.now() - t < 60 && !(sys.render?.missing?.length)) good++; }
    if (!unseen(world).length) break; under = false;
  }
  under = true; last = false;
  for (const [name, mod] of later) loop.add(name, mod); mark('change'); if (press) setTimeout(() => { times.pressed = press(); }, 250); await F.leave(); sys.first = null; mark('picture');
  await make('ui', 'createUi', false); F.quiet(); await make('audio', 'createAudio', false); if (sys.input.locked) guard(errors.report, 'ui', mods.ui, 'locked')?.(true);      // the mouse belonged to the house before they were there
  mark('engine'); resize(); breath.name('ready'); await breath.idle();
  // everybody is told now. The person stays where he is: the place of the start is his for this moment
  const s = world.spawnPoint, p = sys.player, v = p.velocity?.clone?.(); world.spawnPoint = { ...s, position: p.position.clone(), yaw: p.yaw ?? s.yaw, pitch: p.pitch ?? s.pitch }; try { sys.events.emit('ready', sys); } finally { world.spawnPoint = s; } if (v) p.velocity.copy(v);
  sys.events.emit('load', { loaded: 1, total: 1 }); if (!elsewhere) keepStill(world); debug.resolveReady(); world.files.hands = 1; mark('ready'); breath.name('rest'); walking = true; const rest = world.loadRest(); rest?.finally?.(() => { mark('whole'); F.hands?.forget?.(); });
  if (left !== 'afternoon' && !params.has('time')) { const V = world.visibility, here = () => [...V.rects.keys()].every((id) => (id === 'outside' ? ['ext_house', 'ext_yard'] : [id]).every((r) => !world.rooms.has(r) || world.rooms.get(r).loaded)); for (const t = performance.now(); REAL && !here() && performance.now() - t < 40000;) await nap(300); if (sys.timeOfDay === 'afternoon') sys.setTime(left, 4); }      // the small rooms know the afternoon only: the evening comes when what he sees is real
}
/** Some hooks of a module, with their this. */
const only = (mod, names) => Object.fromEntries(names.filter((n) => typeof mod?.[n] === 'function').map((n) => [n, mod[n].bind(mod)]));

async function boot() {
  if (F && (await F.walking)) { document.getElementById('load')?.classList.add('done'); return bootBehind(); }
  const screen = loadingScreen();
  installStubs(sys, THREE);
  if (soon) for (const [name] of MODULES) if (!skip.includes(name)) FILES[`./${name}/index.js`]?.().catch(() => { /* said by start() */ });      // all of them are fetched at once and not one after the other
  const rapier = skip.includes('physics') ? Promise.resolve() : loadRapier().catch((e) => errors.report('rapier', e));

  // The world object exists first (materials take patches, visibility takes hooks); it needs the renderer only when it starts loading.
  sys.input = createInput(sys, canvas);
  const world = createWorld(sys); debug.setModule('world', world); if (soon && !params.has('synthetic')) world.files.start?.();      // its workers are there by the time the first room is asked for
  const loop = createLoop(sys, { input: sys.input, world, override: debug.override });
  debug.attach(loop); sys.loop = loop;

  let render = await start('render', 'createRender');
  if (!sys.renderer) {
    const { createFallbackRender } = await import('./core/fallback-render.js');
    render = createFallbackRender(sys); sys.render = render;
  }
  if (sys.renderer.info) sys.renderer.info.autoReset = false;
  if (!navigator.webdriver && !shot && sys.renderer.debug) sys.renderer.debug.checkShaderErrors = false;      // reading the log of a shader stops the page. Tests in a driven browser read them
  register('render', render, loop);
  mark('render'); await world.init(); mark('world'); const first = soon ? opening(world) : null; if (first) ahead(world, first.must).then(() => ahead(world, first.more)).catch((e) => sys.report('files ahead', e));      // what the first picture cannot do without comes first
  await rapier;
  for (const [name, fn] of MODULES.slice(1)) {
    if (name === 'physics' && !sys.RAPIER) continue;
    register(name, await start(name, fn), loop); mark(name);
  }
  // 200 sounds are fetched and computed beside the page as soon as audio is there, on processors that the first rooms need. Nothing can be heard before the first click: they wait for the picture
  const sounds = first && !skip.includes('early') ? sys.audio?.bank : null; if (sounds?.pump) sounds.pump = () => {};
  if (!mods.physics) {
    const { createFallbackPlayer } = await import('./core/fallback-player.js');
    register('physics', createFallbackPlayer(sys), loop);
  }
  mark('engine'); addEventListener('resize', resize); sys.events.on('quality', resize); resize();
  sys.setTime(params.get('time') ?? sys.state.get('time', 'afternoon'), 0);

  if (first) await firstRooms(world, first, screen); else await world.loadStart();                 // the first room and what can be seen from it
  walking = true; mark('rooms'); sys.physics?.settle?.(); mark('settled');                 // everything loose comes to rest while the loading picture is still there. The event 'ready' would do it too, but by then that picture fades out
  if (!shot) loop.start();
  else { loop.simulate(0); loop.start(); } // paused: the loop only idles until __house.play()
  sys.events.emit('ready', sys);
  if (first) { sys.events.emit('load', { loaded: 1, total: 1 }); await drawn(loop); if (!elsewhere) keepStill(world); }      // 'load': the large pictures may come now (world/pictures.js). The loading picture stays until there is another one
  mark('picture'); screen.done(); debug.resolveReady(); if (first) world.files.hands = 1; if (sounds?.pump) { delete sounds.pump; sounds.pump(); }
  world.loadRest();                        // the rest of the house, in the background, the nearest first
}
/** Until two pictures have been drawn, or for ten seconds. */
const drawn = (loop) => new Promise((ok) => { const t0 = performance.now(), look = () => (loop.frames > 1 || performance.now() - t0 > 10000 ? ok() : setTimeout(look, 15)); look(); });

boot().catch((e) => {
  errors.report('boot', e);
  const s = document.querySelector('#load span'); if (s) s.textContent = `This did not start: ${e?.message ?? e}`;
  debug.resolveReady();                    // tests still get the API and can read the errors
});
