// Shared by the life_*.js files: who may happen when (class Life = sys.life), chance, places, far sounds. No default export: the registry skips this file.
// How to add something that happens by itself: write app/src/behaviors/life_<family>.js with `house: true` and call lifeOf(sys).act({...}) in setup.
import * as THREE from 'three';
import { minutes, hsOf, clamp, ease, lerp, smooth } from './kitchen_util.js';
export { THREE, minutes, hsOf, clamp, ease, lerp, smooth };

const NONE = [], _p = new THREE.Vector3(), _c = new THREE.Vector3();

// ------------------------------------------------------------------ chance and time

/** mulberry32: 0..1, the same row for the same seed. */
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const between = (r, a, b) => a + (b - a) * r();
/** Waiting times without a beat: most are short, some long (exponential), kept inside min..max. */
export const irregular = (r, mean, min, max) => clamp(-Math.log(1 - r() * 0.999) * mean, min, max);
export const isDay = (sys) => sys.timeOfDay !== 'evening' && sys.timeOfDay !== 'night';
export const isNight = (sys) => sys.timeOfDay === 'night';
/** Seconds since midnight in the house. The hours of `minutes` are whole minutes at the start, so its floor and the rest fit together. */
export const houseSeconds = (sys) => minutes(sys) * 60 + ((sys.time ?? 0) % 60);

// ------------------------------------------------------------------ places

/** Blender metres (x, y, z) as a point in three.js axes. */
export const B = (x, y, z, out = new THREE.Vector3()) => out.set(x, z, -y);
export const eye = (sys) => sys.camera?.position ?? _p.set(0, 0, 0);
/** Is the person outdoors? Without a plan of the house: no. */
export const outside = (sys) => (sys.world?.plan ? sys.world.roomAt(eye(sys)) === null : false);
export const seen = (sys, room) => sys.world?.visibility?.visibleRooms?.has?.(room) ?? false;
/**
 * A room next to the one with the person, not in view, on the same floor: where one hears something without seeing that nothing is there.
 * Writes a point on its floor to `out` and gives the id of the room, or null.
 */
export function nextRoom(sys, rand, out) {
  const plan = sys.world?.plan, here = sys.world?.current; if (!plan?.links || !here) return null; let pick = null, n = 0; const from = plan.rooms.get(here)?.boxes?.[0]; if (!from) return null;
  for (const p of plan.links.get(here) ?? NONE) {
    const first = p.a === here ? p.b : p.a; if (consider(first)) { n++; if (rand() < 1 / n) pick = first; }
    for (const q of plan.links.get(first) ?? NONE) { const far = q.a === first ? q.b : q.a; if (far !== here && consider(far)) { n++; if (rand() < 1 / n) pick = far; } }
  }
  function consider(id) { const r = plan.rooms.get(id)?.boxes?.[0]; return !!r && !/^(ext|out|garage)/.test(id) && !seen(sys, id) && Math.abs(r.min.y - from.min.y) < 1; }
  if (!pick) return null; const b = plan.rooms.get(pick).boxes[0]; b.getCenter(_c); out.set(lerp(b.min.x, b.max.x, 0.3 + 0.4 * rand()), b.min.y, lerp(b.min.z, b.max.z, 0.3 + 0.4 * rand())); return pick;
}
/** The things of the loaded rooms that fit `test` (a RegExp on id, asset, behaviour and name, or a function (entity) => boolean). Made again only when rooms came or went. */
export function things(sys, key, test) {
  const life = lifeOf(sys); let c = life.found.get(key); if (c && c.at === life.rooms) return c.list; if (!c) life.found.set(key, (c = { at: -1, list: [] })); c.at = life.rooms; c.list.length = 0;
  const fits = typeof test === 'function' ? test : (e) => test.test(`${e.id ?? ''} ${e.asset ?? ''} ${[].concat(e.hs?.behavior ?? NONE).join(' ')} ${e.hs?.name ?? ''}`);
  if (sys.world?.rooms?.values) { for (const r of sys.world.rooms.values()) for (const e of r.entities ?? NONE) if (e.node && fits(e)) c.list.push(e); }
  else sys.scene?.traverse?.((n) => { if (n.userData?.hs || n.userData?.id) { const e = { node: n, id: n.userData.id ?? n.name, asset: n.userData.asset, hs: hsOf(sys, n) }; if (fits(e)) c.list.push(e); } });
  return c.list;
}
/** Instances of a behaviour, never undefined. */
export const all = (sys, name) => sys.interact?.registry?.named?.(name) ?? sys.byBehavior?.(name) ?? NONE;

// ------------------------------------------------------------------ sound

/** A sound that is worth nothing when it fails. */
export function say(sys, name, at, gain = 0.5, rate = 1, db = undefined) { try { return sys.audio?.play?.(name, db === undefined ? { at, gain, rate } : { at, gain, rate, db }) ?? null; } catch { return null; } }
export function tone(sys, o) { try { return sys.audio?.tone?.(o) ?? null; } catch { return null; } }
/**
 * Level at one metre of something far away that shall arrive with `level` dB(A) at the ear in the open. The engine lets sounds fall more slowly
 * than nature (exponent 0.65), so the source has to be louder by the same share.
 */
export const farDb = (level, metres) => Math.min(104, level + (20 * Math.log10(Math.max(1, metres))) / 0.65);
/** An endless sound that exists only while its gain is above nothing. */
export class Voice {
  constructor(sys, name, at = null, db = undefined) { this.sys = sys; this.name = name; this.at = at; this.db = db; this.h = null; this.gain = 0; }
  set(gain, rate = 1) {
    if (!(gain > 0.004)) { if (this.h) this.stop(0.4); this.gain = 0; return; }
    this.gain = gain; if (!this.h) { try { this.h = this.sys.audio?.loop?.(this.name, this.db === undefined ? { at: this.at, gain, rate } : { at: this.at, gain, rate, db: this.db }) ?? null; } catch { this.h = null; } }
    if (this.h) { this.h.gain = gain; this.h.rate = rate; }
  }
  stop(fade = 0.4) { this.gain = 0; this.h?.stop?.(fade); this.h = null; }
}

/** Wings: the hum of the mains (120 Hz with three overtones) played faster is what a wing sounds like, and as a loop it follows the insect and the ear. A tone() is placed once. */
export const HUM = 120;
/** One bark: up in 60 ms, down in 100, with a puff of breath. size 1 = a dog of 25 kg, 0.6 = a terrier. db at one metre (a real one has 85 to 95). */
export function bark(sys, r, at, db = 82, size = 1, delay = 0) {
  const f = (400 + 90 * r()) / size, P = [1, 0.9, 0.85, 0.6, 0.45, 0.32, 0.2, 0.12]; tone(sys, { at, freq: f * 0.72, partials: P, db, gain: 0.5, attack: 0.008, hold: 0.04, decay: 0.03, glide: f * 0.42, cut: 3400, delay }); tone(sys, { at, freq: f * 1.12, partials: P, db, gain: 0.5, attack: 0.01, hold: 0.05 + 0.04 * r(), decay: 0.09, glide: -f * 0.5, cut: 3000, delay: delay + 0.055 }); if (!delay) say(sys, 'candle_out', at, 0.5, 0.75, db - 16);
}

// ------------------------------------------------------------------ things made here

const made = new Map();
/** A plain material whose NAME is one of the house (materials/*.json): sys.world.adopt() swaps it for the real one with the light of the room. The colour is only for tests and for a missing name. */
export function matte(name, color = 0x888888, roughness = 0.6) { let m = made.get(name); if (!m) { m = new THREE.MeshStandardMaterial({ color, roughness }); m.name = name; made.set(name, m); } return m; }
/** Several small shapes as one, so an insect is one draw call. Position, normal and uv only. */
export function fuse(list) {
  const P = [], N = [], U = []; for (const g0 of list) { const g = g0.index ? g0.toNonIndexed() : g0, a = g.attributes; if (!a.normal) g.computeVertexNormals(); P.push(...a.position.array); N.push(...g.attributes.normal.array); if (a.uv) U.push(...a.uv.array); else for (let i = 0; i < a.position.count; i++) U.push(0, 0); g0.dispose(); if (g !== g0) g.dispose(); }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); o.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); return o;
}
/** Puts a node built by code into the scene, with light and shadow of the house. Physics is extra: sys.physics.adopt(node). */
export function show(sys, node) { sys.scene.add(node); node.updateWorldMatrix(true, true); try { sys.world?.adopt?.(node); } catch (e) { sys.report?.('life', e); } return node; }
export function hide(sys, node) { if (!node?.parent) return; try { if (sys.physics?.byNode?.has?.(node)) { sys.physics.remove(node); return; } sys.world?.release?.(node); } catch { /* it goes anyway */ } node.removeFromParent(); }

// ------------------------------------------------------------------ when

/**
 * The director's book. An act:
 *   id, family        never the same id twice in a row, never two of one family at the same time
 *   loud              0 nobody turns the head, 1 one hears it, 2 loud: only one of these at a time in the whole house
 *   every, first      [min, max] seconds between two of them, and before the first one
 *   when()            may it happen now (thing there, time of day, nobody in the way)? Called four times a second at most, keep it cheap
 *   start()           false = not after all
 *   update(dt, t)     while it happens, t = seconds since it started. true = over. Without update it is over at once
 *   stop(why)         clean up. Always called once: 'done', 'user', 'time', 'gone', 'error'
 *   max               seconds after which it is ended in any case (default 180)
 *   solo              true: may come again without something else in between (a drip is one long act, not many)
 */
export class Life {
  constructor(sys, seed = 20260418) {
    this.sys = sys; this.rand = rng(seed); this.acts = []; this.byId = new Map(); this.on = []; this.last = null; this.t = 0; this.look = 0; this.holder = null; this.hold = 0; this.passive = false;
    this.pause = between(this.rand, 6, 14);            // the first moment belongs to the visitor
    this.rooms = 0; this.found = new Map(); this.log = [];      // the last 24 starts: [seconds, id]
  }
  act(o) {
    const a = { family: o.id, loud: 0, every: [90, 240], first: null, max: 180, solo: false, ...o, due: 0, t: 0, live: false, bad: 0 }; const f = a.first ?? [a.every[0] * 0.3, a.every[1] * 0.7];
    a.due = this.t + between(this.rand, f[0], f[1]); this.drop(a.id); this.acts.push(a); this.byId.set(a.id, a); return a;
  }
  drop(id) { const a = this.byId.get(id); if (!a) return; this.stop(id, 'gone'); this.byId.delete(id); this.acts.splice(this.acts.indexOf(a), 1); }

  // ---------------------------------------------------------------- one loud thing at a time
  /** A machine that is about to get loud asks here. false: wait and ask again. */
  claim(id) { if (this.holder === null && this.hold <= 0) this.holder = id; return this.holder === id; }
  release(id) { if (this.holder === id) { this.holder = null; this.hold = between(this.rand, 4, 12); } }      // the ear needs a moment
  /** Somebody in the house made noise (rang the bell, runs the vacuum cleaner): nothing loud for a while. */
  hush(seconds) { this.hold = Math.max(this.hold, seconds); }

  // ---------------------------------------------------------------- the clock of the house
  update(dt) {                                       // an act may stop another one while it runs, so a place in `on` can be empty
    if (!(dt > 0) || this.passive) return; this.t += dt; this.hold -= dt; this.pause -= dt;
    for (let i = this.on.length - 1; i >= 0; i--) { const a = this.on[i]; if (!a) continue; a.t += dt; let over = a.t > a.max || !a.update; if (!over) { try { over = a.update(dt, a.t) === true; } catch (e) { this.fail(a, e); continue; } } if (over && a.live) this.end(a, 'done'); }
    if ((this.look -= dt) > 0) return; this.look = 0.25; if (this.pause > 0) return; const a = this.choose(); if (a) this.start(a);
  }
  /** Could it start now, apart from its waiting time? */
  free(a) {
    if (a.live || (a.loud >= 2 && (this.holder !== null || this.hold > 0))) return false; for (let i = 0; i < this.on.length; i++) if (this.on[i].family === a.family) return false;
    return this.can(a);
  }
  can(a) { try { return a.when ? a.when() === true : true; } catch (e) { this.fail(a, e); return false; } }
  /** One of those that are due, by lot. The one that came last waits until something else has happened, unless there is nothing else in this house: then it comes after twice its time. */
  choose() {
    let pick = null, n = 0, again = null;
    for (let i = this.acts.length - 1; i >= 0; i--) { const a = this.acts[i]; if (a.due > this.t) continue; if (a.id === this.last && !a.solo) { again = a; continue; } if (!this.free(a)) continue; n++; if (this.rand() < 1 / n) pick = a; }
    if (pick || !again || this.t - again.due < again.every[0] || this.others(again)) return pick; return this.free(again) ? again : null;
  }
  others(but) { for (let i = this.acts.length - 1; i >= 0; i--) { const a = this.acts[i]; if (a !== but && (a.live || this.can(a))) return true; } return false; }
  start(a) {
    if (a.live) return false; if (a.loud >= 2 && !this.claim(a.id)) return false; let ok = true; a.t = 0; a.live = true; this.on.push(a);
    try { ok = a.start?.() !== false; } catch (e) { this.fail(a, e); return false; }
    if (!ok) { a.live = false; this.on.splice(this.on.indexOf(a), 1); if (this.holder === a.id) this.holder = null; a.due = this.t + between(this.rand, 12, 40); return false; }
    this.last = a.id; this.pause = a.loud ? 3 + irregular(this.rand, 13, 1, 55) : 2 + irregular(this.rand, 9, 1, 40);           // what one hardly notices may be followed sooner
    if (this.log.length > 23) this.log.shift(); this.log.push([Math.round(this.t * 10) / 10, a.id]); return true;
  }
  end(a, why) {
    if (!a.live) return; a.live = false; const i = this.on.indexOf(a); if (i >= 0) this.on.splice(i, 1); this.release(a.id); a.due = this.t + between(this.rand, a.every[0], a.every[1]) * lerp(0.8, 1.25, this.rand());
    try { a.stop?.(why); } catch (e) { this.sys.report?.(`life ${a.id} (stop)`, e); }
  }
  fail(a, e) { this.sys.report?.(`life ${a.id}`, e); a.bad++; this.end(a, 'error'); if (a.bad >= 3 && this.byId.get(a.id) === a) { this.byId.delete(a.id); this.acts.splice(this.acts.indexOf(a), 1); } }

  // ---------------------------------------------------------------- by hand and from other behaviours
  /** Now, whatever its waiting time says. false: it cannot. */
  play(id) { const a = this.byId.get(id); if (!a || a.live || !this.can(a)) return false; if (this.holder === null) this.hold = 0; return this.start(a); }
  stop(id, why = 'user') { const a = this.byId.get(id); if (a?.live) this.end(a, why); }
  stopAll(why = 'user') { for (let i = this.on.length - 1; i >= 0; i--) this.end(this.on[i], why); }
  is(id) { return this.byId.get(id)?.live ?? false; }
  list() { return this.acts.map((a) => ({ id: a.id, now: a.live, in: Math.round(a.due - this.t) })); }
}
/** The one of this house. */
export const lifeOf = (sys) => (sys.life ??= new Life(sys));
/** What every family has to undo: `this.off` holds functions. */
export function undo(list) { for (const f of list) { try { f(); } catch { /* already gone */ } } list.length = 0; }
