// A visitor in the running house: walks with W A S D, looks with the mouse, clicks, holds, drags, scrolls, throws. Everything goes through the events of the page
// (pointermove, pointerdown, keydown), nothing is called behind the back of the app, except where a line of a story says so.
// After every step the house is checked with numbers: errors, things in walls or below the floor, things that fly, the person inside something, bodies, timers, memory.
//   node app/test/join/visits/run.mjs <story> [-v] [--only text] [--render]      one story = one process, see run.mjs
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { pathToFileURL } from 'node:url'; import { enableCompileCache } from 'node:module';
import { open, picture, breathe, problems } from '../env.mjs'; import { thinRooms } from './thin.mjs';

os.setPriority(0);                   // env.mjs goes below normal, for the video of 25 Dec. That is over (26 Dec 00:46), and below normal one visit got 1 s of processor time in 5 minutes. One process with one thread

const RAD = Math.PI / 180, clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
/** How much slower than alone the machine is: a fixed piece of work (0.10 s of processor time on the free machine). Full of other work the same visit costs two to four times the processor seconds. */
const slow = (() => { const u = process.cpuUsage(); let x = 0; for (let i = 1; i < 6e6; i++) x += Math.sqrt(i) * Math.sin(i); const d = process.cpuUsage(u); return x === 0 ? 1 : Math.min(1.7, Math.max(1, (d.user + d.system) / 1e6 / 0.1)); })();
const LIMIT = 57 * slow;             // seconds of processor time for the whole process (the clock on the wall says nothing here): a minute of the free machine, never more than 97 s. Then the remaining steps are left out
const stopped = () => fs.existsSync(path.join(PACK, '../STOP'));        // touch build/t/playtest/STOP ends a visit after its step, without killing anything
const cpu = () => { const u = process.cpuUsage(); return (u.user + u.system) / 1e6; };
const MEMORY = 1000;                 // megabytes
const PACK = path.resolve(import.meta.dirname, '../../../../build/t/playtest/app');

/** Starts the app with these rooms and gives back the visitor. */
export async function boot({ rooms, room, near = null, extra = '', render = false, say = console.log, verbose = false, only = null }) {
  const page = open(`rooms=${rooms.join(',')}&room=${room ?? rooms[0]}&no=frozen,image,quick${render ? '' : ',render'}${extra}`), one = path.join(PACK, 'app.mjs'), packed = !process.argv.includes('--src') && fs.existsSync(one);
  if (near && !process.argv.includes('--all')) thinRooms(near, say);
  const loose = []; process.on('unhandledRejection', (e) => loose.push(e?.stack ?? String(e))); process.on('uncaughtException', (e) => loose.push(e?.stack ?? String(e)));
  let src = (f) => import(`../../../src/${f}`); if (packed) { enableCompileCache(path.join(PACK, 'cache')); const i = JSON.parse(fs.readFileSync(path.join(PACK, 'app.json'), 'utf8')); say(`the app packed ${Math.round((Date.now() - i.made) / 60000)} minutes ago (pack.mjs), newest source of ${new Date(i.newest).toLocaleTimeString('de-DE')}`); const m = await import(pathToFileURL(one).href); src = async (f) => m.SRC[f]; } else { const { MeshoptDecoder } = await import('meshoptimizer/decoder'); MeshoptDecoder.useWorkers = () => {}; await src('main.js'); }
  const house = globalThis.__house; let done = false, rounds = 0; house.ready.then(() => { done = true; });
  while ((!done || [...house.sys.world.rooms.values()].some((r) => !r.ready)) && cpu() < LIMIT * 0.8 && !(++rounds % 50 === 0 && stopped())) { if (!render && house.sys.renderer) house.sys.renderer.render = () => {}; if (!done) picture(); else house.sys.paused = true; await breathe(); }       // paused: the work of loading is done in large portions, not in the few milliseconds a picture leaves
  house.sys.paused = false; house.sys.loop.stop(); const v = new Visitor({ house, page, say, verbose, only, loose, room: room ?? rooms[0] }); v.src = src; v.prof = process.argv.includes('--prof') ? process.argv[process.argv.indexOf('--prof') + 1] : null; v.later = process.argv.includes('--from') ? process.argv[process.argv.indexOf('--from') + 1] : null; v.without = process.argv.includes('--without') ? new RegExp(process.argv[process.argv.indexOf('--without') + 1]) : null; if (v.without) v.later ??= ''; v.missing = [...house.sys.world.rooms.values()].filter((r) => !r.ready).map((r) => r.id); await v.start(); return v;
}

/** Where the processor time of one step goes: --prof "part of a step". -> function that stops it and gives the list, by module and by function (own time, and with everything it calls). */
async function profile() {
  const { Session } = await import('node:inspector/promises'), s = new Session(); s.connect(); await s.post('Profiler.enable'); await s.post('Profiler.setSamplingInterval', { interval: 2000 }); await s.post('Profiler.start');
  return async (seconds) => {
    const { profile: p } = await s.post('Profiler.stop'); s.disconnect(); const regions = []; if (fs.existsSync(path.join(PACK, 'app.mjs'))) fs.readFileSync(path.join(PACK, 'app.mjs'), 'utf8').split('\n').forEach((l, i) => { const m = /^\/\/#region (\S+)/.exec(l); if (m) regions.push([i, m[1]]); });
    const file = (c) => { if (/app\.mjs$/.test(c.url)) { let r = '?'; for (const [i, n] of regions) { if (i > c.lineNumber) break; r = n; } return r.replace(/^.*?(src\/|node_modules\/)/, ''); } return c.url.split('/').slice(-2).join('/') || '(engine)'; }, by = new Map(p.nodes.map((n) => [n.id, n])), all = p.nodes.reduce((a, n) => a + n.hitCount, 0) || 1, mods = new Map(), own = new Map(), whole = new Map();
    const name = (n) => `${n.callFrame.functionName || '(nameless)'} ${file(n.callFrame)}:${n.callFrame.lineNumber + 1}`, add = (m, k, x) => m.set(k, (m.get(k) ?? 0) + x); const down = (n, over) => { const k = name(n); let sum = n.hitCount; add(mods, file(n.callFrame), n.hitCount); add(own, k, n.hitCount); const again = over.has(k); if (!again) over.add(k); for (const c of n.children ?? []) sum += down(by.get(c), over); if (!again) { over.delete(k); add(whole, k, sum); } return sum; }; down(p.nodes[0], new Set());
    const top = (m, k) => [...m].sort((a, b) => b[1] - a[1]).slice(0, k).map(([n, x]) => `     ${((x / all) * 100).toFixed(1).padStart(5)} %  ${n}`).join('\n'); return `   ${((all * 2) / 1000).toFixed(1)} s of samples for ${fmt(seconds)} s of the house\n   by module\n${top(mods, 18)}\n   by function, own time\n${top(own, 24)}\n   with what they call\n${top(whole, 40)}`;
  };
}

export class Visitor {
  constructor({ house, page, say, verbose, only, loose, room }) {
    Object.assign(this, { house, page, say, verbose, only, loose, room }); const { sys } = house; this.sys = sys; this.THREE = sys.THREE; this.V = (x, y, z) => new sys.THREE.Vector3(x, y, z);
    this.phys = sys.physics; this.p = sys.player; this.rows = []; this.sounds = []; this.happened = []; this.stands = new Map(); this.reals = []; this.boxes = []; this.walked = 0; this.jumps = 0; this.t0 = performance.now(); this.mouse = { x: 640, y: 360 }; this.after = [];
    // who asks for a sound, a loop, an impact. The app goes on using its own
    const a = sys.audio, s = this.sounds; for (const k of ['play', 'loop', 'tone', 'noise']) if (typeof a[k] === 'function') { const f = a[k]; a[k] = (n, ...r) => { s.push([k, typeof n === 'string' ? n : k, sys.time]); return f.call(a, n, ...r); }; }
    if (a.impact) { const f = a.impact; a.impact = (x, y, j, at, ...r) => { s.push(['impact', `${x}+${y}`, sys.time, j]); return f.call(a, x, y, j, at, ...r); }; }
    const em = sys.events.emit; sys.events.emit = (n, d) => { if (n === 'lost') { const r = this.rec(d.node), on = new Set(); for (const c of r.colliders) this.phys.world.contactPairsWith(c, (o) => { const x = this.phys.recs.get(o.handle); if (x) on.add(this.id(x.node)); }); d.how = `at ${xy(r.p1)} z ${fmt(r.p1.y)}, the hand is ${fmt(sys.interact.hand?.pos?.distanceTo?.(r.p1) ?? -1)} m away at ${this.here()}, it touches ${[...on].slice(0, 4).join(', ') || 'nothing'}`; } if (n !== 'footstep' && n !== 'dent') this.happened.push([n, d, sys.time]); return em.call(sys.events, n, d); };
    const find = sys.find; sys.find = (id) => this.stands.get(id) ?? find(id);
  }
  async start() {
    // the first click walks in, as in the browser
    this.page.canvas.fire('pointerdown', { button: 0, pointerType: 'mouse', pointerId: 1 }); this.page.window.fire('pointerup', { button: 0, pointerType: 'mouse', pointerId: 1 }); await this.frames(4); if (!this.sys.input.locked) this.say('NOTE the mouse was not taken by the house'); await this.home(); await this.until(() => !this.phys.arriving.length, 8); await this.frames(30); this.base = this.measure(); this.kinds0 = this.kinds(); this.known = new Set(this.phys.props); this.depths = this.scanDepth(true);
  }

  /** One room alone has no floor under the front door, where everybody begins: then he starts in the middle of that room. */
  async home() {
    const p = this.p.position, m = { f1_study: [2.3, 2.4, 0], f1_foyer: [5.8, 1.6, 0], f1_kitchen: [4.8, 8.2, 0], f1_dining: [6.5, 7, 0], f1_living: [12.9, 8.9, 0], f1_mudhall: [12.8, 3.6, 0], f1_powder: [10.5, 1.4, 0], f1_laundry: [13.8, 1.4, 0], garage: [20.6, 5.6, -0.4], ext_house: [5.8, -0.9, 0] }[this.room] ?? null; if (this.phys.raycast(this.V(p.x, p.y + 0.6, p.z), this.V(0, -1, 0), 1.6, { filter: (r) => r.kind === 'static' })) return; const r = m; if (!r) return;
    for (let k = 0; k < 90; k++) { const a = k * 2.4, d = 0.09 * Math.sqrt(k) * 2, x = r[0] + Math.cos(a) * d, z = -r[1] + Math.sin(a) * d, g = this.phys.raycast(this.V(x, r[2] + 0.8, z), this.V(0, -1, 0), 1.6, { filter: (q) => q.kind === 'static' })?.point.y; if (g !== undefined && Math.abs(g - r[2]) < 0.2 && this.free(x, g, z)) { this.p.teleport(this.V(x, g, z)); await this.frames(6); return; } }
  }

  // ================================================================ time
  /** n pictures of 1/60 s, without drawing. each(i) may return true to stop. */
  async frames(n, each) { for (let i = 0; i < n; i++) { this.sys.loop.simulate(1 / 60); if (this.sys.world.current === undefined) break; if (this.watch) this.watch(); if (each?.(i) === true) return true; if (i % 12 === 11) await breathe(); } return false; }
  seconds(s, each) { return this.frames(Math.round(s * 60), each); }
  /** Until fn() is true, at most s seconds. -> did it happen */
  until(fn, s = 3) { return this.frames(Math.round(s * 60), () => !!fn()); }
  get used() { return cpu(); }
  get limit() { return LIMIT; }

  // ================================================================ the steps of a story
  need(c, m) { if (!c) throw new Error(typeof m === 'function' ? m() : m); }
  near(a, b, tol, m) { if (!(Math.abs(a - b) <= tol)) throw new Error(`${m}: ${fmt(a)} instead of ${fmt(b)}`); }
  /** One action from start to end. fn returns a short line. Everything the house does wrong meanwhile counts against it. */
  async step(name, fn, { allow = null } = {}) {
    if (this.only && !name.includes(this.only)) return null; if (this.without?.test(name)) return null; if (this.later && !this.begun) { if (!name.includes(this.later)) return null; this.begun = true; } if (this.used > LIMIT || stopped()) { this.rows.push({ name, state: 'not reached', why: this.used > LIMIT ? 'time is up' : 'stopped from outside' }); return null; }
    const before = new Map(this.house.errors.map((e) => [e, e.count])), L = this.loose.length; this.mark(); this.allow = allow; this.warn = []; let line = '', why = null; const t = cpu();
    const prof = this.prof !== null && name.includes(this.prof) ? await profile() : null, sim = this.sys.time;
    this.watching(); try { line = (await fn()) ?? ''; } catch (e) { why = e instanceof TypeError || e instanceof ReferenceError || this.verbose ? `${e.message} ${String(e.stack).split('\n').slice(1, 4).map((x) => x.trim()).join(' < ')}` : e.message; } this.watch = null;
    await this.letGo(); if (prof) this.say(await prof(this.sys.time - sim)); const bad = this.health(); for (const e of this.events('lost')) if (!allow?.test('lost')) bad.push(`the hand lost ${this.id(e?.node)}${e?.how ? ` (${e.how})` : ''}`); for (const e of this.house.errors) if (e.count !== before.get(e)) bad.push(`error ${e.where}: ${e.message} ${this.verbose ? e.stack.split('\n').slice(1, 4).join(' ') : e.stack.split('\n')[1]?.trim() ?? ''}`); for (const u of this.loose.slice(L)) bad.push(`unhandled ${u.split('\n').slice(0, 2).join(' ')}`);
    const row = { name, state: why ? 'failed' : bad.length ? 'works, but' : 'works', why: [why, ...bad].filter(Boolean).join(' | '), line: String(line), warn: this.warn, s: +(cpu() - t).toFixed(1) }; this.rows.push(row);
    this.say(`${why ? 'FAIL ' : bad.length ? 'BUT  ' : 'ok   '} ${name} (${row.s} s) ${row.line}${why ? `\n      ${why}` : ''}${bad.map((b) => `\n      ${b}`).join('')}${this.warn.map((b) => `\n      note: ${b}`).join('')}`); return !why;
  }
  mark() { this.from = { s: this.sounds.length, e: this.happened.length }; }
  /** Is this lamp group on? */
  lit(group) { return this.sys.lights.group(group).level > 0.02; }
  /** How often a sound was asked for since the step began. */
  heard(name) { let n = 0; for (let i = this.from.s; i < this.sounds.length; i++) if (name instanceof RegExp ? name.test(this.sounds[i][1]) : this.sounds[i][1] === name) n++; return n; }
  events(name) { return this.happened.slice(this.from.e).filter((e) => e[0] === name).map((e) => e[1]); }
  soundList() { const m = new Map(); for (const s of this.sounds.slice(this.from.s)) m.set(s[1], (m.get(s[1]) ?? 0) + 1); return [...m].map(([k, n]) => (n > 1 ? `${k} x${n}` : k)).join(', '); }
  note(s) { this.warn.push(s); }

  // ================================================================ things
  get(q) { if (q?.isObject3D) return q; const n = this.sys.find(q) ?? this.sys.world.find(q); if (!n) throw new Error(`there is no "${q}" in these rooms`); return n; }
  /**
   * The real thing when the built rooms have it: by its id, else by its behaviour, else its stand-in from make(). The stories call it `id` in every case. -> true when it is real.
   * near: [x, y] of the plans, the nearest of several.
   */
  real(id, make = null, behaviour = null, { near = null, test = null } = {}) {
    let n = null; try { n = this.sys.find(id) ?? this.sys.world.find(id) ?? null; } catch { n = null; } const named = n && this.id(n) !== id ? n : null; if (named && behaviour) n = null;       // the house also finds things by their name ("mug"): the one that is asked for goes first
    if (!n && behaviour) { let l = (typeof behaviour === 'string' ? this.sys.byBehavior(behaviour).map((b) => b.node) : this.props(behaviour).map((r) => r.node)).filter((x) => x?.parent && (!test || test(x))); if (near) { const d = (x) => { const a = this.at(x); return Math.hypot(a.x - near[0], a.z + near[1]); }; l = l.sort((a, b) => d(a) - d(b)); } n = l[0] ?? named; if (n) this.stands.set(id, n); }
    if (n) { this.reals.push(this.id(n) === id ? id : `${id} = ${this.id(n)}`); return true; } this.boxes.push(id); if (make) make(); return false;
  }
  has(q) { try { return !!(this.sys.find(q) ?? this.sys.world.find(q)); } catch { return false; } }
  /** Part of a thing by the name of its part, its node or its hs name. */
  part(root, name) { let f = null; this.get(root).traverse((n) => { if (f || n.name.startsWith('col_')) return; const hs = this.sys.hs(n); if (hs.part === name || n.userData?.name === name || n.name === name || hs.name === name) f = n; }); if (!f) throw new Error(`${this.id(root)} has no part "${name}"`); return f; }
  id(q) { if (!q) return 'nothing'; const n = q.isObject3D ? q : this.get(q); return n.userData?.id ?? n.name ?? n.type; }
  rec(q) { return this.phys.recOf(this.get(q)); }
  joint(q, name) { const n = name ? this.part(q, name) : this.get(q); let j = this.phys.jointOf(n); if (!j) n.traverse((c) => { j ??= this.phys.jointOf(c); }); if (!j) throw new Error(`${this.id(n)} has no joint`); return j; }
  one(behaviour, node = null) { const l = this.sys.byBehavior(behaviour); const b = node ? l.find((i) => { for (let n = i.node; n; n = n.parent) if (n === this.get(node)) return true; return false; }) : l[0]; if (!b) throw new Error(`no behaviour "${behaviour}"${node ? ` on ${this.id(node)}` : ''}`); return b; }
  /** Middle of a thing in the world. */
  at(q) { const n = this.get(q), r = this.phys.byNode.get(n); if (r?.kind === 'prop' && r.body) { const t = r.body.translation(), o = r.body.rotation(); return r.bc.clone().applyQuaternion(new this.THREE.Quaternion(o.x, o.y, o.z, o.w)).add(t); } const b = this.box(n); return b.isEmpty() ? n.getWorldPosition(this.V(0, 0, 0)) : b.getCenter(this.V(0, 0, 0)); }
  /** Lowest point of a loose thing (box around it). */
  bottom(q) { return this.box(this.get(q)).min.y; }
  box(q) { const b = new this.THREE.Box3(), g = new this.THREE.Box3(), n = this.get(q); n.updateWorldMatrix(true, true); n.traverse((m) => { if (!m.isMesh || m.name.startsWith('col_') || (m.userData?.name ?? '').startsWith('col_')) return; m.geometry.boundingBox ?? m.geometry.computeBoundingBox(); b.union(g.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld)); }); return b; }
  props(re) { return [...this.phys.props].filter((r) => r.body && r.node.parent && re.test(`${r.node.userData?.id ?? ''} ${r.hs?.name ?? ''} ${r.node.userData?.asset ?? ''}`)); }
  /** Height of the table, counter or shelf at a place of the plans, looking down from `from`. */
  surface(x, y, from = 1.35) { const h = this.phys.raycast(this.V(x, from, -y), this.V(0, -1, 0), 3, { filter: (r) => r.kind === 'static' || r.kind === 'joint' }); return h ? h.point.y : 0; }
  /** A free place on a table or a counter near a wish, for something w x d metres wide: [x, y, height] in the plans. */
  spot(x, y, w = 0.1, d = w, from = 1.35) {
    const R = this.sys.RAPIER, h0 = this.surface(x, y, from), s = new R.Cuboid(w / 2 + 0.01, 0.04, d / 2 + 0.01);
    for (let r = 0; r < 0.62; r += 0.05) for (let i = 0; i < (r ? 16 : 1); i++) { const a = (i / 16) * Math.PI * 2, X = x + Math.cos(a) * r, Y = y + Math.sin(a) * r; if ([[0, 0], [1, 1], [1, -1], [-1, 1], [-1, -1]].some(([p, q]) => Math.abs(this.surface(X + (p * w) / 2, Y + (q * d) / 2, from) - h0) > 0.004)) continue; if (this.phys.world.intersectionWithShape({ x: X, y: h0 + 0.046, z: -Y }, { x: 0, y: 0, z: 0, w: 1 }, s, R.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, (c) => this.phys.recs.get(c.handle)?.kind !== 'player')) continue; return [X, Y, h0]; }
    throw new Error(`no free place of ${w} x ${d} m near x ${x} y ${y}`);
  }
  /** Is it on this support, not beside, below or in it? up: how far its lowest point may be above it. */
  liesOn(q, y, up = 0.03, what = 'it') { const b = this.bottom(q); this.need(b > y - 0.012 && b < y + up, `${what} (${this.id(q)}) has its underside at ${fmt(b)}, the support is at ${fmt(y)}`); return b - y; }
  /** Height of its lowest point above whatever is below it: more than a few mm and it floats. */
  float(q) { const b = this.box(q), c = b.getCenter(this.V(0, 0, 0)); let g = Infinity; for (const [fx, fz] of [[0.5, 0.5], [0.15, 0.15], [0.85, 0.15], [0.15, 0.85], [0.85, 0.85]]) { const h = this.phys.raycast(this.V(b.min.x + (b.max.x - b.min.x) * fx, b.min.y + 0.004, b.min.z + (b.max.z - b.min.z) * fz), this.V(0, -1, 0), 3, { exclude: this.get(q) }); if (h) g = Math.min(g, h.distance - 0.004); } void c; return g; }
  /** Height of the floor (or whatever carries) under a place. */
  floor(p, from = 1.2) { return this.phys.raycast(this.V(p.x, p.y + from, p.z), this.V(0, -1, 0), 6, { filter: (r) => r.kind === 'static' })?.point.y ?? null; }

  // ================================================================ eyes
  get eye() { return this.sys.camera.position; }
  /** Moves the mouse until the picture's middle is at a point. */
  async look(to, frames = 40) {
    const k = 0.0021 * this.p.sensitivity, point = to.isVector3 ? to : this.at(to), d = this.V(0, 0, 0);
    for (let i = 0; i < frames; i++) {
      d.copy(point).sub(this.p.eye); const yaw = Math.atan2(-d.x, -d.z), pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)), ey = Math.atan2(Math.sin(yaw - this.p.yaw), Math.cos(yaw - this.p.yaw)), ep = pitch - this.p.pitch; if (Math.hypot(ey, ep) < 0.002) break;
      const top = this.turning; this.move(clamp(-ey / k * (Math.abs(ey) > 0.05 ? 0.6 : 1), -top, top), clamp(-ep / k * (Math.abs(ep) > 0.05 ? 0.6 : 1), -top, top)); await this.frames(1);
    }
    await this.frames(5);              // the hand with the phone lags a little behind the head
    d.copy(point).sub(this.eye).normalize(); const f = this.sys.camera.getWorldDirection(this.V(0, 0, 0)); return Math.acos(clamp(f.dot(d), -1, 1)) / RAD;
  }
  /** Mouse pixels per picture he turns at most: half a turn in 0.3 s with empty hands, in 0.55 s with something in them. */
  get turning() { return this.held && this.rec(this.held)?.mass > 0.8 ? 46 : 96; }
  /** Mouse pixels: right and down. */
  move(dx, dy) { this.page.window.fire('pointermove', { pointerType: 'mouse', pointerId: 1, movementX: dx, movementY: dy, clientX: this.mouse.x, clientY: this.mouse.y }); }
  get target() { return this.sys.grab.target; }
  get held() { return this.sys.grab.held; }
  get prompt() { return this.sys.interact.prompt; }
  /** Does a hit record mean this node? */
  means(rec, node) { if (!rec) return false; if (under(rec.node, node)) return true; const j = rec.joint; return !!j && (under(j.node, node) || (j.parentJoint && j.feel.name === 'lever_handle' && j.parentJoint.node === node)); }
  /** Points on a thing, its middle first. */
  points(q) { const n = this.get(q), b = this.box(n), c = this.at(n), l = [c]; if (b.isEmpty()) return l; const s = b.getSize(this.V(0, 0, 0)); for (const f of [0.55, 0.88]) for (const x of [0, 1, -1]) for (const y of [0, 1, -1]) for (const z of [0, 1, -1]) if (x || y || z) l.push(b.getCenter(this.V(0, 0, 0)).add(this.V((x * f * s.x) / 2, (y * f * s.y) / 2, (z * f * s.z) / 2))); return l; }
  /** A point of the thing that can be seen from there, or null. */
  seen(eye, q, max = 2) { const n = this.get(q), held = this.held; for (const p of this.points(n)) { const d = p.clone().sub(eye), l = d.length(); if (l > max + 0.4 || l < 0.05) continue; const h = this.phys.raycast(eye, d, max, { sensors: true, exclude: held ? [held] : undefined }); if (h && this.means(h.rec, n)) return h.point.clone().addScaledVector(d.normalize(), 0.002); } return null; }
  /** Bare floor that far from his feet, in front of him if possible: to drop or throw something on. */
  bare(d = 1.3, r = 0.3) { const p = this.p.position, f = this.p.forward(this.V(0, 0, 0)), a0 = Math.atan2(f.x, f.z); for (let i = 0; i < 24; i++) { const a = a0 + ((i & 1 ? -1 : 1) * Math.ceil(i / 2) * Math.PI) / 12, x = p.x + Math.sin(a) * d, z = p.z + Math.cos(a) * d, g = this.ground(x, p.y, z); if (g === null || !this.free(x, g, z, r)) continue; const q = this.V(x, g, z), e = this.p.eye, h = this.phys.raycast(e, q.clone().sub(e), d + 3, { exclude: this.held ? [this.held] : undefined }); if (h && h.point.distanceTo(q) < 0.12) return q; } throw new Error(`no bare floor ${d} m around ${this.here()}`); }
  /** Takes something out of the way and puts it on a free place near a point of the plans. */
  async aside(q, x, y, w = 0.2, d = w) { const n = await this.take(q); await this.put(this.V(...(([a, b, h]) => [a, h, -b])(this.spot(x, y, w, d)))); return this.id(n); }
  /** How many of nine points on it can be seen from there. */
  sight(eye, n, max) { let k = 0; for (const p of this.points(n).slice(0, 27).filter((_, i) => i % 3 === 0)) { const d = p.clone().sub(eye); const h = this.phys.raycast(eye, d, max, { sensors: true, exclude: this.held ? [this.held] : undefined }); if (h && this.means(h.rec, n)) k++; } return k; }
  /** Looks at a thing until it is what a click would use. */
  async aim(q, o = {}) { try { return await this.aim1(q, o); } catch (e) { if (this.p.crouch > 0.5 || o.duck === false || this.p.seated) throw e; this.key('KeyC', true); await this.seconds(0.7); try { const t = await this.aim1(q, o); this.note(`has to duck to point at ${this.id(this.get(q))}`); return t; } catch { this.key('KeyC', false); await this.seconds(0.6); throw e; } } }
  async aim1(q, { point = null, max = 2.1 } = {}) {
    const n = this.get(q); let tried = 0; for (const p of [point, this.seen(this.eye, n, max), ...this.points(n)]) { if (!p || ++tried > 18) continue; await this.look(p, tried > 1 ? 14 : 40); await this.frames(2); if (this.target && (under(this.target.node, n) || this.means(this.target.rec, n) || (this.target.joint && under(this.target.joint.node, n)))) return this.target; if (point) break; }
    const t = this.target, s = this.sys.grab.surface; throw new Error(`cannot point at ${this.id(n)}: in front is ${t ? `${this.id(t.node)} (${t.kind})` : `nothing to use, ${s.rec ? this.id(s.rec.node) : 'air'} ${fmt(s.distance)} m away`}, it is ${fmt(this.at(n).distanceTo(this.eye))} m away`);
  }

  // ================================================================ feet
  key(code, on = true) { this.page.window.fire(on ? 'keydown' : 'keyup', { code, key: code.replace(/^Key/, '').toLowerCase(), target: null }); }
  async tap(code, s = 0.08) { this.key(code, true); await this.seconds(s); this.key(code, false); await this.frames(2); }
  /** Can a person stand there? y: height of the floor. */
  free(x, y, z, r = 0.24, tall = 1.75, own = null) { const R = this.sys.RAPIER, st = 0.27, key = `${r},${tall}`, s = ((this.shapes ??= new Map()).get(key) ?? this.shapes.set(key, new R.Capsule(Math.max((tall - st) / 2 - r, 0.01), r)).get(key)); return !this.phys.world.intersectionWithShape({ x, y: y + (tall + st) / 2, z }, { x: 0, y: 0, z: 0, w: 1 }, s, R.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, (c) => { const o = this.phys.recs.get(c.handle); return !!o && o !== own && o.kind !== 'player' && (o.kind === 'static' || o.kind === 'joint' || (o.kind === 'prop' && !o.held && o.mass > 1.2)); }); }
  /** Ground for a foot near a height, or null. A foot is 28 cm long: it steps over a crack of less than 16 cm. */
  ground(x, y, z, high = false) { let h = this.under(x, y, z); if (h === null || high) for (const [a, b] of [[0, 0.08], [0, -0.08], [0.08, 0], [-0.08, 0]]) { const o = this.under(x + a, y, z + b); if (o !== null && (h === null || o > h)) h = o; } return h; }
  under(x, y, z) { const h = this.phys.raycast(this.V(x, y + 0.7, z), this.V(0, -1, 0), 1.6, { filter: (r) => r.kind === 'static' }); return h && h.normal.y > 0.8 && Math.abs(h.point.y - y) < 0.32 ? h.point.y : null; }
  /** A way over the floor in cells of 14 cm (A*), as corner points, or null. */
  way(to, { reach = 0.15, most = 26000, level = false } = {}) {        // level: the height of the goal counts too, it may lie on another storey
    const C = 0.14, a = this.p.position, sx = a.x, sz = a.z, k = (i, j, y) => (i * 4096 + j) * 16 + clamp(Math.floor((y + 3) / 1.6), 0, 15), cells = new Map(), cell = (i, j, y) => { const key = k(i + 2048, j + 2048, y); let c = cells.get(key); if (c === undefined) { const x = sx + i * C, z = sz + j * C, rad = Math.hypot(i, j) * C < 0.45 ? 0.2 : 0.25; let g = this.ground(x, y, z), ok = g !== null && this.free(x, g, z, rad); if (!ok && g !== null) { const up = this.ground(x, y, z, true); if (up > g + 0.02 && this.free(x, up, z, rad)) { g = up; ok = true; } } c = ok ? { i, j, x, z, y: g, g: Infinity, from: null, done: false } : null; cells.set(key, c); } return c; };
    const start = { i: 0, j: 0, x: sx, z: sz, y: a.y, g: 0, from: null, done: false }; cells.set(k(2048, 2048, a.y), start); const h = (c) => Math.hypot(c.x - to.x, c.z - to.z), open_ = [[h(start), start]]; let n = 0, best = null;
    while (open_.length && n++ < most) {
      const c = pop(open_)[1]; if (c.done) continue; c.done = true; if (!best || h(c) + Math.abs(c.y - to.y) < best.d) best = { d: h(c) + Math.abs(c.y - to.y), at: this.V(c.x, c.y, c.z) }; if (h(c) <= reach + C * 0.75 && (!level || Math.abs(c.y - to.y) < 0.3)) { const l = []; for (let x = c; x; x = x.from) l.push(this.V(x.x, x.y, x.z)); l.reverse(); return this.straight(l); }
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const o = cell(c.i + di, c.j + dj, c.y); if (!o || o.done) continue; if (di && dj && (!cell(c.i + di, c.j, c.y) || !cell(c.i, c.j + dj, c.y))) continue; const g = c.g + Math.hypot(di, dj) * C; if (g < o.g - 1e-6) { o.g = g; o.from = c; push(open_, [g + h(o), o]); } }
    }
    this.end = best ? `${xy(best.at)} z ${fmt(best.at.y)} after ${n} places, then in the way: ${this.inWay(best.at, to)}` : 'nowhere'; return null;
  }
  /** What stands between two places for somebody of this width. */
  inWay(a, b, rad = 0.25) { const R = this.sys.RAPIER, n = Math.max(2, Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / 0.1)), out = new Map(); for (let i = 1; i <= n && i < 26; i++) { const x = a.x + ((b.x - a.x) * i) / n, z = a.z + ((b.z - a.z) * i) / n, g = this.ground(x, a.y, z); if (g === null) { const k = `no floor at ${xy({ x, z })}`; if (![...out.keys()].some((q) => q.startsWith('no floor'))) out.set(k, 1); continue; } this.phys.world.intersectionsWithShape({ x, y: g + 1.01, z }, { x: 0, y: 0, z: 0, w: 1 }, new R.Capsule(0.74 - rad, rad), (c) => { const o = this.phys.recs.get(c.handle); if (o && o.kind !== 'player' && (o.kind !== 'prop' || o.mass > 1.2)) { const k = `${this.id(o.node)} (${o.kind})`; if (!out.has(k)) out.set(k, xy({ x, z })); } return true; }, R.QueryFilterFlags.EXCLUDE_SENSORS); } return [...out].slice(0, 5).map(([k, w]) => (w === 1 ? k : `${k} at ${w}`)).join(', ') || 'nothing on the straight line'; }
  /** Leaves out the points between which one can walk straight. */
  straight(l) { const out = [l[0]]; let i = 0; while (i < l.length - 1) { let j = Math.min(l.length - 1, i + 24); for (; j > i + 1; j--) { const a = l[i], b = l[j], n = Math.ceil(a.distanceTo(b) / 0.1); let ok = true; for (let s = 1; s < n && ok; s++) { const x = a.x + ((b.x - a.x) * s) / n, z = a.z + ((b.z - a.z) * s) / n, y = this.ground(x, a.y + ((b.y - a.y) * s) / n, z); ok = y !== null && this.free(x, y, z, 0.25); } if (ok) break; } out.push(l[j]); i = j; } return out; }
  /** Walks to a place with W and the mouse. -> metres that are missing at the end */
  async walk(to, { reach = 0.15, fast = false, keep = false, level = false } = {}) {
    const goal = to.isVector3 ? to : this.at(to), l = this.way(goal, { reach, level }); if (!l) throw new Error(`no way on foot from ${this.here()} to ${xy(goal)}${level ? ` z ${fmt(goal.y)}` : ''}, he gets to ${this.end}`);
    if (fast) this.key('ShiftLeft'); let stuck = 0;
    for (let i = 1; i < l.length; i++) {
      const p = l[i], last = i === l.length - 1, far = Math.hypot(p.x - this.p.position.x, p.z - this.p.position.z), most = Math.round((far / 0.9 + 1.6) * 60); let n = 0, slow = 0, a = this.p.position.clone();
      while (n++ < most) {
        const dx = p.x - this.p.position.x, dz = p.z - this.p.position.z, d = Math.hypot(dx, dz); if (d < (last ? Math.max(0.07, reach * 0.6) : 0.12)) break; const yaw = Math.atan2(-dx, -dz), e = Math.atan2(Math.sin(yaw - this.p.yaw), Math.cos(yaw - this.p.yaw)), ep = -0.12 - this.p.pitch, k = 0.0021 * this.p.sensitivity;
        this.move(clamp((-e / k) * 0.6, -this.turning, this.turning), clamp(-ep / k, -60, 60) * 0.3); this.key('KeyW', Math.abs(e) < 0.6); await this.frames(1); if (n % 30 === 0) { slow = this.p.position.distanceTo(a) < 0.08 ? slow + 1 : 0; a.copy(this.p.position); if (slow > 2) break; }
      }
      const d = Math.hypot(p.x - this.p.position.x, p.z - this.p.position.z); this.walked += Math.max(0, far - d); if (d > 0.4) { stuck = d; break; }
    }
    if (!keep) { this.key('KeyW', false); this.key('ShiftLeft', false); await this.frames(14); } if (stuck) { const f = this.p.forward(this.V(0, 0, 0)).setY(0), w = this.phys.raycast(this.p.position.clone().setY(this.p.position.y + 0.5), f, 0.8); throw new Error(`stuck at ${this.here()} on the way to ${xy(goal)}, ${fmt(stuck)} m before a corner, in front: ${w ? `${this.id(w.node)} (${w.rec.kind})` : 'nothing'}`); }
    return Math.hypot(goal.x - this.p.position.x, goal.z - this.p.position.z);
  }
  here() { return `${xy(this.p.position)} z ${fmt(this.p.position.y)}`; }
  /** Puts the person somewhere, for the places a walk is not the point of. Counted. */
  async jumpTo(p, yaw = null, pitch = 0) { this.jumps++; const n = this.held; this.p.teleport(p.clone(), yaw, pitch); if (n) { const r = this.rec(n), e = this.p.eye.clone(), d = this.p.forward(this.V(0, 0, 0)).multiplyScalar(0.45); this.phys.place(n, e.add(d), r.body.rotation()); } await this.frames(n ? 30 : 4); }
  /**
   * In front of a thing, near enough to use it, with free sight. On foot when there is a way.
   * from: direction the person should stand in, seen from the thing (three axes).
   */
  async approach(q, o = {}) { if (this.sys.input.down('KeyC')) { this.key('KeyC', false); await this.seconds(0.6); } try { return await this.approach1(q, o); } catch (e) { if (o.eye || !/nobody can stand/.test(e.message)) throw e; const f = await this.approach1(q, { ...o, eye: 1.0 }).catch(() => { throw e; }); this.key('KeyC', true); await this.seconds(0.7); this.note(`${this.id(this.get(q))} can only be seen ducking`); return f; } }
  async approach1(q, { from = null, dist = [0.62, 0.78, 0.5, 0.95, 1.15, 1.4], eye = 1.68, feet = null, foot = true, max = 2 } = {}) {
    const n = this.get(q), c = this.at(n), y0 = feet ?? this.level(c), no = { ground: 0, full: 0, behind: new Map() }, prefer = from ? Math.atan2(from.x, from.z) : Math.atan2(this.p.position.x - c.x, this.p.position.z - c.z), found = [];
    for (const d of dist) for (let i = 0; i < 24; i++) { const a = prefer + ((i & 1 ? -1 : 1) * Math.ceil(i / 2) * Math.PI) / 12, x = c.x + Math.sin(a) * d, z = c.z + Math.cos(a) * d, g = this.ground(x, y0, z); if (g === null) { no.ground++; continue; } if (!this.free(x, g, z)) { no.full++; continue; } const e = this.V(x, g + eye, z); if (e.distanceTo(c) > max + 0.6 || !this.seen(e, n, max)) { const h = this.phys.raycast(e, c.clone().sub(e), max, { sensors: true, exclude: this.held ? [this.held] : undefined }), w = h ? `${this.id(h.rec.node)} (${h.rec.kind})` : 'too far'; no.behind.set(w, (no.behind.get(w) ?? 0) + 1); continue; } const f = this.V(x, g, z); f.good = this.sight(e, n, max); found.push(f); if (found.length > 9) break; }
    found.sort((a, b) => Math.min(b.good, 5) - Math.min(a.good, 5));             // where most of it can be seen, not only its last corner
    if (!found.length) throw new Error(`nobody can stand where ${this.id(n)} can be seen and reached (${xy(c)} z ${fmt(c.y)}): ${no.ground} places without floor, ${no.full} not free, he is at ${this.here()}, hidden behind ${[...no.behind].map(([k, x]) => `${k} x${x}`).join(', ') || 'nothing'}`); let why = null;
    if (Math.hypot(found[0].x - this.p.position.x, found[0].z - this.p.position.z) < 0.12 && Math.abs(found[0].y - this.p.position.y) < 0.1 && this.seen(this.eye, n, max)) return found[0];
    if (foot && Math.abs(found[0].y - this.p.position.y) < 0.35) { for (const f of [found[0], found[1], found[4] ?? found[2]].filter(Boolean)) { try { await this.walk(f, { reach: 0.1 }); if (eye < 1.5 || this.seen(this.eye, n, max)) return f; why = `from ${this.here()} it cannot be seen`; } catch (e) { why = e.message; } } } if (why) this.note(`not on foot to ${this.id(n)}: ${why}`); await this.jumpTo(found[0]); return found[0];
  }
  /** Height of the floor from which one would use something: the storeys, the garage lies 40 cm lower. The feet decide nothing: he may just stand on a chair. */
  level(c) { const out = c.x < -0.15 || c.x > 25.2 || c.z > 0.15 || -c.z > (c.x > 16.05 ? 8.6 : 11.95); if (out && c.y < 3) { const h = []; for (let i = 0; i < 8; i++) { const g = this.phys.raycast(this.V(c.x + Math.cos(i * 0.785) * 1.0, c.y + 0.3, c.z + Math.sin(i * 0.785) * 1.0), this.V(0, -1, 0), 4, { filter: (r) => r.kind === 'static' }); if (g) h.push(g.point.y); } if (h.length) return h.sort((x, y) => x - y)[h.length >> 1]; }
    const L = c.x > 16.05 && -c.z < 8.45 ? [-0.4, 3.4, 6.49] : [0, 3.4, 6.49]; let y = L[0]; for (const x of L) if (x <= c.y + 0.12) y = x; return y; }

  // ================================================================ hands
  button(i, on) { if (on) this.page.canvas.fire('pointerdown', { button: i, pointerType: 'mouse', pointerId: 1 }); else this.page.window.fire('pointerup', { button: i, pointerType: 'mouse', pointerId: 1 }); }
  async press(i = 0, s = 0.08) { this.button(i, true); await this.seconds(s); this.button(i, false); await this.frames(2); }
  /** Stands in front of a seat (its node) so that a click would sit down on it, looking at the cushion. -> the prompt */
  async atSeat(node) {
    const s = node.getWorldPosition(this.V(0, 0, 0)), f = this.V(0, 0, 1).transformDirection(node.matrixWorld), a0 = Math.atan2(f.x, f.z), y0 = this.level(s); let places = 0; const far = [];
    for (const d of [0.72, 0.9, 0.6, 1.1, 1.3]) for (const a of [0, 0.3, -0.3, 0.6, -0.6, 0.95, -0.95, 1.4, -1.4, 2, -2, 2.6, -2.6, 3.14]) { const x = s.x + Math.sin(a0 + a) * d, z = s.z + Math.cos(a0 + a) * d, g = this.ground(x, y0, z); if (g !== null && this.free(x, g, z)) far.push(this.V(x, g, z)); }
    for (const p of far.slice(0, 7)) {
      places++; try { await this.walk(p, { reach: 0.1 }); } catch (e) { this.sat ??= new Set(); if (!this.sat.has(node)) this.note(`not on foot: ${e.message}`); this.sat.add(node); await this.jumpTo(p); }
      const side = this.V(f.z, 0, -f.x); for (const [along, across, up] of [[0.05, 0, 0.05], [0.18, 0, 0.04], [0.2, 0.16, 0.04], [0.2, -0.16, 0.04], [0, 0.18, 0.05], [0, -0.18, 0.05], [-0.15, 0, 0.3]]) { await this.look(s.clone().setY(s.y + up).addScaledVector(f, along).addScaledVector(side, across), 14); await this.frames(3); if (this.target?.seat === node) return this.prompt; }
    }
    const t = this.target; throw new Error(`no place from which a click means this seat (${xy(s)} z ${fmt(s.y)}, ${places} places tried), in front: ${t ? `${this.id(t.node)} (${t.kind}${t.seat ? `, seat ${this.id(t.seat)}` : ''})` : 'nothing'}`);
  }
  /** Up from a seat: forwards for a moment, as anybody tries first, then the jump key. -> which key it took */
  async getUp() { if (!this.p.seated) return 'was not sitting'; for (const [c, s] of [['KeyW', 0.8], ['Space', 0.1], ['KeyS', 0.8], ['KeyD', 0.8], ['KeyA', 0.8]]) { await this.tap(c, s); if (await this.until(() => !this.p.seated && !this.p.seats.active, 2)) { await this.seconds(0.3); return c; } } throw new Error(`cannot get up from ${this.id(this.p.seated === true ? null : this.p.seated?.node ?? null)} at ${this.here()}`); }
  /** Goes there, looks at it and clicks. */
  async click(q, o = {}) { if (o.go !== false) await this.approach(q, o); const t = await this.aim(q, o); await this.press(0, o.time ?? 0.08); return t; }
  /** E instead of the mouse. */
  async use(q, o = {}) { if (o.go !== false) await this.approach(q, o); await this.aim(q, o); await this.tap('KeyE'); }
  /** Holds the left button on a thing and moves the mouse: pixels to the right and down over so many seconds. */
  async drag(q, dx, dy, s = 0.5, o = {}) { if (o.go !== false) await this.approach(q, o); await this.aim(q, o); const n = Math.round(s * 60); this.button(0, true); await this.frames(3); for (let i = 0; i < n; i++) { this.move(dx / n, dy / n); await this.frames(1, o.each); } if (o.still) await this.seconds(o.still); this.button(0, false); await this.frames(2); }
  async hold(q, s = 0.5, o = {}) { if (o.go !== false) await this.approach(q, o); await this.aim(q, o); this.button(0, true); await this.seconds(s, o.each); this.button(0, false); await this.frames(2); }
  /** Takes a thing: click, or hold when it is something that can also be used. */
  async take(q, o = {}) {
    const n = this.get(q); if (this.held === n) return n; if (this.held) { this.note(`put ${this.id(this.held)} on the floor first`); await this.drop(); } if (o.go !== false) await this.approach(q, o); await this.aim(q, o); await this.press(0, 0.08); await this.seconds(0.15); if (this.held !== n && !this.held) { await this.aim(q, o); this.button(0, true); await this.seconds(0.4); if (this.held === n) { this.note(`${this.id(n)} has to be held to be picked up, letting go drops it`); this.carrying = true; } else this.button(0, false); }
    this.need(this.held === n, `${this.id(n)} did not come into the hand (hand: ${this.held ? this.id(this.held) : 'empty'}, prompt "${this.prompt}")`); await this.seconds(0.6); return n;
  }
  /** What was dropped on the way is picked up again, with a note. */
  async again(q, o = {}) { const n = this.get(q); if (this.held === n) return n; if (this.held) await this.drop(); this.note(`had to pick up ${this.id(n)} again at ${xy(this.at(n))} z ${fmt(this.at(n).y)}`); return this.take(n, o); }
  /** Lets go of what is in the hand onto the floor in front of the feet. */
  async drop() { if (!this.held) return; const f = this.p.forward(this.V(0, 0, 0)).setY(0).normalize(), p = this.p.position.clone().addScaledVector(f, 0.7); p.y = this.floor(p) ?? p.y; await this.look(p); await this.press(0, 0.08); await this.until(() => !this.held, 2); await this.seconds(0.4); }
  /** Looks at a place and puts down what is in the hand. */
  async put(point, o = {}) { const n = this.held; this.need(n, 'nothing in the hand to put down'); const p = point.isVector3 ? point : this.top(point); await this.look(p); await this.press(0, 0.08); await this.until(() => !this.held, 2); this.need(!this.held, `${this.id(n)} is still in the hand`); await this.seconds(o.rest ?? 0.8); return this.at(n).distanceTo(p); }
  /** Middle of the upper face of a thing. */
  top(q) { const b = this.box(q); return this.V((b.min.x + b.max.x) / 2, b.max.y, (b.min.z + b.max.z) / 2); }
  /** Right button: hold it that long and let go. wind: seconds of winding up, 0.83 is full strength. */
  async throwAt(point, wind = 0.85) { const n = this.held; this.need(n, 'nothing in the hand to throw'); const p = point.isVector3 ? point : this.at(point); await this.look(p); this.button(2, true); await this.seconds(wind); this.button(2, false); await this.until(() => !this.held, 0.5); this.need(!this.held, `${this.id(n)} is still in the hand`); return n; }
  async right(s = 0.08) { this.button(2, true); await this.seconds(s); this.button(2, false); await this.frames(2); }
  async wheel(n) { for (let i = 0; i < Math.abs(n); i++) { this.page.canvas.fire('wheel', { deltaY: n > 0 ? -100 : 100, deltaMode: 0 }); await this.frames(4); } }
  /** Nothing stays pressed between two steps. */
  async letGo() { for (const i of [0, 2]) if (this.sys.input.down(`Mouse${i}`)) this.button(i, false); for (const c of ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyC', 'KeyE', 'KeyR', 'KeyB', 'Space', 'ShiftLeft']) if (this.sys.input.down(c)) this.key(c, false); this.carrying = false; await this.frames(3); }
  /** 0..1 how far something stands open. Doors were exported as they stand (min -86, max 22: closed is the lower end, not 0), so the way from `home` says nothing about them. */
  gap(j) { return j.closes ? j.open01 : j.turned; }
  shutAt(j) { return (j.closes ? j.lo : j.home) / j.unit; }
  wideAt(j) { return (j.closes ? j.hi : j.farValue * j.unit) / j.unit; }
  /** Opens or closes something by clicking and waits. */
  async open(q, o = {}) { const j = this.joint(q), to = o.to ?? 0.6; if (this.gap(j) > to) { this.note(`${this.id(q)} stands open already (${fmt(j.value)})`); return j; } const a = this.gap(j); await this.click(q, o); await this.until(() => this.gap(j) > to, o.wait ?? 3); if (a > 0.03 && this.gap(j) < 0.03) { this.note(`${this.id(q)} stood ajar (${fmt(a * 100)} %), the first click shut it`); await this.click(q, o); await this.until(() => this.gap(j) > to, o.wait ?? 3); } await this.until(() => !j.motor && Math.abs(j.v) < 0.02, 2.5); this.need(this.gap(j) > to, `${this.id(q)} opened only to ${fmt(this.gap(j))} of its way (at ${fmt(j.value)}, prompt "${this.prompt}", ${j.locked ? `locked: ${j.lockReason}` : 'not locked'}, motor ${j.motor ? 'on' : 'off'}, he stands at ${this.here()}, it touches ${this.touching(j.node) || 'nothing'})`); return j; }
  /** What the body of a node touches now. */
  touching(n) { const r = this.phys.recOf?.(n) ?? this.phys.byNode.get(n), on = new Set(); for (const c of r?.colliders ?? []) if (c.isValid()) this.phys.world.contactPairsWith(c, (o) => { const x = this.phys.recs.get(o.handle); if (x && x !== r) on.add(`${this.id(x.node)} (${x.kind})`); else if (!x) on.add('him'); }); return [...on].slice(0, 6).join(', '); }
  async close(q, o = {}) { const j = this.joint(q); await this.click(q, o); await this.until(() => this.gap(j) < 0.02, o.wait ?? 4); await this.until(() => !j.motor && Math.abs(j.v) < 0.005 && (!j.feel.latch || j.latched), 2); this.need(this.gap(j) < 0.04, `${this.id(q)} did not close: ${fmt(j.value)} (closed is ${fmt(this.shutAt(j))})`); return j; }

  // ================================================================ what is wrong in the house
  watching() {
    // fastest thing, highest thing, and the person, while a step runs
    const w = (this.seenW = { fast: 0, fastId: '', jerk: 0, eye: this.eye.clone() }); this.watch = () => { for (const r of this.phys.active) if (r.awake && r.speed > w.fast && !r.held) { w.fast = r.speed; w.fastId = this.id(r.node); } const d = this.eye.distanceTo(w.eye); if (d > w.jerk && !this.p.jumped) w.jerk = d; w.eye.copy(this.eye); };
  }
  /** Depth of every touch between loose things and the house. */
  scanDepth(all = false) {
    const out = new Map(), { world, recs } = this.phys; for (const r of this.phys.props) { if (!r.body || !r.body.isEnabled?.()) continue; if (!all && !r.moved && r.quiet && !r.awake) continue; let deep = 0, who = null; for (const c of r.colliders) { if (!c.isValid()) continue; world.contactPairsWith(c, (o) => { const x = recs.get(o.handle); if (!x || x === r || x.held || r.held || x.kind === 'player') return; world.contactPair(c, o, (m) => { for (let i = 0; i < m.numContacts(); i++) { const d = -m.contactDist(i); if (d > deep) { deep = d; who = x; } } }); }); } if (deep > 0.004) out.set(r, { deep, who }); } return out;
  }
  /** What the bodies of the physics are: things, parts on joints (they get a body when they are touched), walls, others. */
  kinds() { const m = {}; this.phys.world.bodies.forEach((b) => { const u = b.userData, k = u?.kind ?? (b.isFixed() ? 'fixed without owner' : b.isKinematic() ? 'kinematic without owner' : 'loose without owner'); m[k] = (m[k] ?? 0) + 1; }); return m; }
  measure() { return { bodies: this.phys.world.bodies.len(), colliders: this.phys.world.colliders.len(), timers: this.sys.interact.timers.length, behaviours: this.sys.interact.registry.list.length, children: this.sys.scene.children.length }; }
  /** Things that a person would find odd. */
  health() {
    const bad = [], say = (s) => { if (!this.allow || !this.allow.test(s)) bad.push(s); }, p = this.p, inside = [];
    for (const r of [...this.phys.props, ...this.phys.shards]) {
      if (!r.body) continue; const t = r.body.translation(), v = r.body.linvel(), id = this.id(r.node); if (![t.x, t.y, t.z].every(Number.isFinite)) { say(`${id} is nowhere (NaN)`); continue; } if (this.lostBefore?.has(r)) continue;
      const room = this.sys.world.roomAt({ x: t.x, y: t.y + 0.05, z: t.z }), a = this.at2(r); if (!r.held && a.y < -0.12 && a.x > 0.2 && a.x < 15.8 && a.z < -0.2 && a.z > -11.6 && !(a.x > 16)) { say(`${id} is below the ground floor (${xy(a)} z ${fmt(a.y)})`); (this.lostBefore ??= new Set()).add(r); } else if (a.y < -1.6) { say(`${id} has fallen out of the world (${xy(a)} z ${fmt(a.y)})`); (this.lostBefore ??= new Set()).add(r); } void room; if (Math.hypot(v.x, v.y, v.z) > 6 && !r.held) say(`${id} still flies at ${fmt(Math.hypot(v.x, v.y, v.z))} m/s`);
    }
    const now = this.scanDepth(); for (const [r, d] of now) { const was = this.depths?.get(r)?.deep ?? 0; if (d.deep > Math.max(/fabric|foam/.test(`${r.mat} ${d.who.mat}`) ? 0.026 : 0.012, was + 0.008) && !(this.told ??= new Set()).has(r)) { this.told.add(r); inside.push(`${this.id(r.node)} is ${fmt(d.deep * 1000)} mm inside ${this.id(d.who.node)} (${d.who.kind})`); } } for (const s of inside.slice(0, 4)) say(s); if (inside.length > 4) say(`and ${inside.length - 4} more things inside others`);
    if (![p.position.x, p.position.y, p.position.z].every(Number.isFinite)) say('the person is nowhere (NaN)'); else if (!p.seated && !p.legs.climb && !p.seats.active) { const R = this.sys.RAPIER, tall = 1.75 + (1.12 - 1.75) * p.crouch, s = new R.Capsule(Math.max((tall - 0.35) / 2 - 0.12, 0.01), 0.12); const c = this.phys.world.intersectionWithShape({ x: p.position.x, y: p.position.y + (tall + 0.35) / 2 - 0.03, z: p.position.z }, { x: 0, y: 0, z: 0, w: 1 }, s, R.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, (c) => { const o = this.phys.recs.get(c.handle); return !!o && o.kind !== 'player' && !o.held && o.kind !== 'shard' && o.joint?.mode !== 'control' && (o.kind !== 'prop' || o.mass > 3); }), who = c && this.phys.recs.get(c.handle); if (who) say(`the person stands inside ${this.id(who.node)} (${who.kind}) at ${this.here()}`); }
    if (this.seenW && this.seenW.fast > 16) say(`${this.seenW.fastId} was as fast as ${fmt(this.seenW.fast)} m/s`); const mb = process.memoryUsage().rss / 1e6; if (mb > MEMORY) this.note(`${mb.toFixed(0)} MB of memory`); return bad;
  }
  at2(r) { const t = r.body.translation(), o = r.body.rotation(); return r.bc.clone().applyQuaternion(new this.THREE.Quaternion(o.x, o.y, o.z, o.w)).add(t); }

  // ================================================================ stand-ins: furniture the built rooms do not have yet
  /** A small builder with the calls of app/test/kitchen.kit.mjs, but into the running house. */
  get kit() {
    if (this._kit) return this._kit; const { THREE, sys } = this, roots = [], store = this.stands, k = (this._kit = { THREE, sys, scene: sys.scene });
    k.box = (name, size, at, parent = sys.scene, hs = null) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...size), sys.world.materials.has('default') ? sys.world.materials.get('default', { mode: 'env' }) : new THREE.MeshStandardMaterial()); m.name = name; m.position.set(...at); m.userData = { name }; if (hs) Object.assign(m.userData, { id: hs.id ?? name, hs: JSON.stringify(hs) }); if (name.startsWith('col_')) m.visible = false; parent.add(m); if (parent === sys.scene) roots.push(m); if (m.userData.id) store.set(m.userData.id, m); return m; };
    k.node = (name, at, parent = sys.scene, hs = null) => { const o = new THREE.Object3D(); o.name = name; o.position.set(...at); o.userData = { name }; if (hs) { Object.assign(o.userData, { id: hs.id ?? name, hs: JSON.stringify(hs) }); if (parent === sys.scene) store.set(o.userData.id, o); } parent.add(o); if (parent === sys.scene) roots.push(o); return o; };
    k.part = (parent, part, at, hs = {}, size = null, shift = [0, 0, 0]) => { const n = k.node(part, at, parent, { part, ...hs, id: `${parent.userData?.id ?? parent.name}/${part}` }); if (size) { k.box(`${part}_mesh`, size, shift, n); k.box(`col_${part}`, size, shift, n); } return n; };
    k.prop = (name, size, at, hs = {}) => { const n = k.node(name, at, sys.scene, { prop: true, mass: 0.4, mat: 'ceramic', ...hs }); k.box(`${name}_mesh`, size, [0, size[1] / 2, 0], n); k.box(`col_${name}`, size, [0, size[1] / 2, 0], n); return n; };
    /** Fixed furniture: a block one can see, stand at and put things on. */
    k.solid = (name, size, at, mat = 'wood') => { const n = k.node(name, at, sys.scene, { mat, id: name }); k.box(`${name}_mesh`, size, [0, 0, 0], n); k.box(`col_${name}`, size, [0, 0, 0], n); return n; };
    /** All that was made since the last call becomes part of the house. */
    k.build = async (room = 'visit') => { const l = roots.splice(0); for (const n of l) { n.updateWorldMatrix(true, true); sys.world.adopt(n); this.phys.addTree(n, room); } for (const n of l) sys.interact.registry.addTree(n, room); await this.until(() => !this.phys.arriving.length, 10); if (this.phys.arriving.length) this.say(`NOTE ${this.phys.arriving.length} groups of things have not joined after 10 s, ${this.phys.awake} are awake`); await this.seconds(0.8); this.base = this.measure(); return l; };
    return k;
  }

  // ================================================================ the end
  async finish(name) {
    if (this.used < LIMIT + 1) await this.seconds(2); const m = this.measure(), g = [], b = this.base; for (const k of ['timers', 'children']) if (m[k] > b[k] + (k === 'timers' ? 12 : 400)) g.push(`${k} ${b[k]} -> ${m[k]}`);
    const n = (s) => this.rows.filter((r) => r.state === s).length; this.say(`\n${name}: ${this.rows.length} actions, ${n('works')} work, ${n('works, but')} work with a remark, ${n('failed')} failed, ${n('not reached')} not reached. Walked ${this.walked.toFixed(1)} m, put somewhere ${this.jumps} times`);
    this.say(`bodies ${b.bodies} -> ${m.bodies}, colliders ${b.colliders} -> ${m.colliders}, things in the scene ${b.children} -> ${m.children}, timers ${b.timers} -> ${m.timers}${g.length ? `  GROWS: ${g.join(', ')}` : ''}; ${(process.memoryUsage().rss / 1e6).toFixed(0)} MB, ${this.used.toFixed(0)} s, simulated ${this.sys.time.toFixed(0)} s`);
    if (Math.abs(m.bodies - b.bodies) > 5) { const x = this.kinds(), y = this.kinds0; this.say(`bodies by kind: ${[...new Set([...Object.keys(x), ...Object.keys(y)])].map((k) => `${k} ${y[k] ?? 0} -> ${x[k] ?? 0}`).join(', ')}`); }
    const now = [...this.phys.props, ...this.phys.shards].filter((r) => !this.known.has(r)); if (now.length) this.say(`new since the start: ${now.slice(0, 14).map((r) => `${this.id(r.node)}${r.kind === 'shard' ? ' (shard)' : ''} at ${xy(r.p1)} z ${fmt(r.p1.y)}`).join(', ')}${now.length > 14 ? ` and ${now.length - 14} more` : ''}`);
    if (this.boxes.length || this.reals.length) this.say(`${this.reals.length} real things${this.reals.length ? ` (${this.reals.join(', ')})` : ''}, ${this.boxes.length} stand-ins${this.boxes.length ? ` (${this.boxes.join(', ')})` : ''}`);
    const sheet = [...problems].filter(([k]) => !/^console\.error \| \[|^draw \|/.test(k)); if (this.verbose || sheet.length) this.say(`notes of the page: ${sheet.length}${sheet.slice(0, this.verbose ? 40 : 6).map(([k, c]) => `\n   ${c}x ${k.slice(0, 220)}`).join('')}`);
    return { story: name, rows: this.rows, missing: this.missing, reals: this.reals, boxes: this.boxes, walked: this.walked, jumps: this.jumps, mb: Math.round(process.memoryUsage().rss / 1e6), seconds: Math.round(this.used), simulated: Math.round(this.sys.time), before: b, after: m };
  }
}

const under = (n, root) => { for (let o = n; o; o = o.parent) if (o === root) return true; return false; };
export const fmt = (x) => (typeof x === 'number' ? (Math.abs(x) >= 100 ? x.toFixed(0) : Math.abs(x) >= 1 ? x.toFixed(2) : x.toFixed(3)) : String(x));
/** Place in the axes of the plans (Blender: x east, y north). */
export const xy = (p) => `x ${p.x.toFixed(2)} y ${(-p.z).toFixed(2)}`;
/** A place given as in the plans: x, y, height -> three. */
export const place = (THREE, x, y, z = 0) => new THREE.Vector3(x, z, -y);
function push(h, x) { let i = h.push(x) - 1; while (i) { const p = (i - 1) >> 1; if (h[p][0] <= x[0]) break; h[i] = h[p]; i = p; } h[i] = x; }
function pop(h) { const top = h[0], x = h.pop(), n = h.length; if (n) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && h[c + 1][0] < h[c][0]) c++; if (h[c][0] >= x[0]) break; h[i] = h[c]; i = c; } h[i] = x; } return top; }
