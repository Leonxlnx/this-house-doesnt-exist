// Sound of the house: sys.audio. Everything with a name is in catalog.js, everything computed is in dsp/, how a sound reaches the ear is in
// engine/. README.md of this folder lists the names and the API for behaviours.
import { Bank } from './engine/bank.js';
import { Space } from './engine/space.js';
import { Mix, LoopVoice, levelGain, mapLevel } from './engine/voices.js';
import { Contacts } from './engine/contacts.js';
import { Ambience } from './engine/ambience.js';
import { Body } from './engine/body.js';
import { Jolts, JOLTS } from './engine/jolts.js';
import { mayRecast, recast } from './engine/recast.js';
import { Piano } from './engine/piano.js';
import { tone, noise } from './engine/build.js';
import { CATALOG, ALIASES, lookup, STEP_DB } from './catalog.js';
import { STEP_VARIANTS, FLOORS } from './dsp/steps.js';
import { SOUND, TAUS } from './dsp/impact.js';
import { clamp } from './dsp/core.js';

const STILL = 0.6, LONGEST = 7;                             // seconds, see device()
const inert = () => ({ gain: 0, rate: 1, playing: false, stop() {}, release() {}, setLevel() {} });

/** options are for tests: {context, worker, samples, urls}. */
export async function createAudio(sys, options = {}) {
  const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext, silent = !options.context && (!Ctx || (sys.shot && !sys.params?.has('sound')));
  if (silent) return mute();
  let samples = options.samples, urls = options.urls;
  if (!samples) { try { samples = { ...(await import('./samples.json')).default, ...(await import('./samples2.json')).default }; } catch { samples = {}; } }
  if (!urls) urls = import.meta.env?.PROD ? (await import('./urls.js')).URLS : Object.fromEntries(Object.values(samples).map(({ f }) => ['./samples/' + f, new URL('./samples/' + f, import.meta.url).href]));
  // Opening the sound device stands in front of the page for 50 to 450 ms, on a full machine up to 2.6 s, and no call beside the page avoids that (measured 28 Dec). So the context is made without a device
  // (2 ms) and gets the real one in the first moment in which nobody moves, see device(). A browser that does not know this opens it at once.
  const later = !options.context && typeof Ctx.prototype?.setSinkId === 'function', ctx = options.context ?? new Ctx({ sampleRate: 48000, latencyHint: 'interactive', ...(later ? { sinkId: { type: 'none' } } : {}) }), worker = options.worker !== undefined ? options.worker : () => new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
  const bank = new Bank(ctx, { samples, urls, worker, report: sys.report, busy: () => sys.world?.work?.waiting > 0 }), space = new Space(sys), mix = new Mix(ctx, space, sys.THREE, sys.report);
  const counts = {}; for (const key in samples) { const m = /^(once|step)\/([^/]+)\/\d+$/.exec(key); if (m) counts[`${m[1]}/${m[2]}`] = (counts[`${m[1]}/${m[2]}`] ?? 0) + 1; }
  const lastPick = new Map(), unknown = new Set(), forward = new sys.THREE.Vector3(), up = new sys.THREE.Vector3(), eye = new sys.THREE.Vector3();
  let running = ctx.state === 'running', prepared = 0, plan = null, solve = 0, pad = null, shaken = { t: -1, p: new sys.THREE.Vector3() };
  /** What is loose in a thing is asked for by the hand (use_rattle.js, use_keys.js) and by the landing (engine/things.js): one of them is enough. */
  const RATTLE = /^(cereal|grain|pill|screws|seeds|wood)_rattle$|^keys_jingle$/;

  /** A variant that was not played last time. */
  const pick = (key, n) => { if (n < 2) return 0; const last = lastPick.get(key) ?? -1; let i = (Math.random() * (n - 1)) | 0; if (i >= last && last >= 0) i++; i = Math.min(i, n - 1); lastPick.set(key, i); return i; };
  /** Of the takes of a sound the wanted one if it is there, otherwise any that is: another take in time is better than the right one a quarter of a second late, or none. */
  const there = (path, v, n) => { if (n < 2 || bank.has(path + v)) return v; for (let i = 1; i < n; i++) if (bank.has(path + ((v + i) % n))) return (v + i) % n; return v; };
  const variants = (s) => counts['once/' + s.name] ?? s.n;
  /** A sound that is only made on demand has its other takes made as soon as it is used once. */
  const ahead = (s, n) => { if (s.pr > 2 && n > 1) for (let v = 0; v < n; v++) bank.order(`once/${s.name}/${v}`, { k: 'once', name: s.name, v }, 0.8 + 0.1 * v); };
  /** What a call that borrows another sound really means (engine/recast.js). */
  const real = (name, o) => {
    if (!mayRecast(name)) return null; const s = lookup(name), e = mix.ear, p = mix.locate(o.at, eye), dx = p.x - e.x, dz = p.z - e.z, below = e.y - p.y, x = p.x, y = p.y, z = p.z;
    return recast(name, { gain: o.gain ?? s.at, rate: o.rate ?? 1, db: o.db, ear: Math.hypot(dx, below, dz), below, feet: Math.hypot(dx, dz) < 0.95 && below > 0.3 && below < 2.6, sole: Math.hypot(dx, dz) < 0.5 && below > 0.4 && Math.abs(y - (sys.player?.position?.y ?? e.y - 1.68)) < 0.14, out: space.here.open, kind: () => { let best = null, d0 = 1.2; for (const u of sys.panes?.units ?? []) { const c = u.centre; if (!c) continue; const d = Math.hypot(c.x - x, c.y - y, c.z - z); if (d < d0) { d0 = d; best = u.kind; } } return best; } });
  };
  const spec = (name) => { const s = lookup(name); if (!s && !unknown.has(name)) { unknown.add(name); console.warn(`[audio] nothing is called "${name}", see src/audio/README.md`); } return s; };

  const api = {
    ctx, mix, bank, space, unknown,
    /** Is there a sound of this name? */
    known: (name) => lookup(name) !== null,
    names: () => Object.keys(CATALOG),
    /** Plays a sound once. gain 1 is loud for that thing, 0.5 is normal. db (optional) = its level at one metre instead. */
    play(name, { at, gain, rate = 1, delay = 0, db } = {}) {
      const other = running ? real(name, { at, gain, rate, db }) : null; if (other) { if (!other.name) return inert(); name = other.name; gain = db === undefined ? other.gain : undefined; rate = other.rate; if (other.over && pad?.name === other.over && ctx.currentTime - pad.t < 0.03) pad.h.stop(0.002); }
      const s = spec(name); if (!s || !running) return inert(); if (s.kind === 'loop') { const l = api.loop(name, { at, gain, rate }); setTimeout(() => l.stop(0.3), 1500); return l; }
      const g = gain ?? s.at; if (!(g > 0)) return inert(); const L = db ?? s.db + clamp(20 * Math.log10(g / s.at), -40, 9), n = variants(s), want = pick(s.name, n), v = there(`once/${s.name}/`, want, n), h = inert(), t0 = ctx.currentTime, slack = 0.25 + delay, p = mix.locate(at, eye).clone(); let voice = null, over = false;
      if (RATTLE.test(s.name)) { if (t0 - shaken.t < 0.07 && shaken.p.distanceTo(p) < 0.4) return h; shaken.t = t0; shaken.p.copy(p); } if (s.name === 'sofa_sit') pad = { name: s.name, h, t: t0 };
      ahead(s, n); if (v !== want) bank.order(`once/${s.name}/${want}`, { k: 'once', name: s.name, v: want }, 0.9); h.stop = (fade) => { over = true; voice?.stop(fade); }; if (JOLTS[s.name]) jolts.from(s.name, p, L);
      bank.when(`once/${s.name}/${v}`, { k: 'once', name: s.name, v }, (b) => { if (over || ctx.currentTime - t0 > slack) return; voice = mix.playOnce(b, { at: p, gain: levelGain(L, b.laf), rate: rate * (0.985 + 0.03 * Math.random()), delay }); h.playing = !!voice; });
      return h;
    },
    /** Starts an endless sound. Write gain and rate of the handle whenever you like; it costs nothing while it cannot be heard. */
    loop(name, { at, gain, rate = 1, db } = {}) {
      const s = spec(name); if (!s) return inert(); const once = s.kind === 'once', key = once ? `once/${s.name}/0` : `loop/${s.name}`, job = once ? { k: 'once', name: s.name, v: 0 } : { k: 'loop', name: s.name };
      return new LoopVoice(mix, bank, s, { key, job, at, gain: gain ?? s.at, rate, db: db ?? s.db });
    },
    impact(a, b, impulse, position, info) { if (running) contacts.impact(a, b, impulse, position, info); },
    tone: (o) => (running ? tone(mix, o) : inert()),
    noise: (o) => noise(mix, bank, o),
    /** 0..1 */
    setVolume(v) { mix.setVolume(v); }, get volume() { return mix.volume; },
    /** One footstep, also for things that are not the player. */
    step(floor, { at, gain = 1, db } = {}) {
      const h = inert(); if (!running) return h; let voice = null, over = false; h.stop = (fade) => { over = true; voice?.stop(fade); }; const f = FLOORS[floor] ? floor : 'wood', n = counts['step/' + f] ?? STEP_VARIANTS, v = there(`step/${f}/`, pick('step/' + f, n), n), L = (db ?? STEP_DB[f] ?? 50) + clamp(20 * Math.log10(Math.max(0.05, gain)), -20, 9), t0 = ctx.currentTime, p = mix.locate(at, eye).clone();
      bank.when(`step/${f}/${v}`, { k: 'step', floor: f, v }, (b) => { if (!over && ctx.currentTime - t0 < 0.15) voice = mix.playOnce(b, { at: p, gain: levelGain(L, b.laf), rate: 0.96 + 0.08 * Math.random() }); }); return h;
    },
    resume() { if (ctx.state === 'suspended') ctx.resume().catch(() => {}); },
    stats: () => ({ state: ctx.state, voices: mix.once.size, loops: [...mix.loops].filter((l) => l.path).length, wanted: mix.loops.size, queue: bank.queue.length + bank.busy, made: bank.made, mb: Math.round(bank.bytes / 1e5) / 10, room: space.zone }),
  };
  const contacts = new Contacts(sys, mix, bank, api), ambience = new Ambience(mix, bank, CATALOG), piano = (api.piano = new Piano(mix, bank, samples)), body = new Body(sys, mix, space, api), jolts = new Jolts(sys, api); api.body = body; api.jolts = jolts; api.contacts = contacts; api.ambience = ambience;

  // ---------------------------------------------------------------- start: a page may only make sound after the first click or key
  const wake = () => { api.resume(); if (ctx.state === 'running') for (const n of ['pointerdown', 'keydown', 'touchend']) globalThis.removeEventListener?.(n, wake, true); };
  for (const n of ['pointerdown', 'keydown', 'touchend']) globalThis.addEventListener?.(n, wake, true); globalThis.document?.addEventListener('visibilitychange', () => { if (document.hidden) ctx.suspend?.(); else if (running) ctx.resume?.(); });

  /** Puts everything a visitor meets in the first minutes into the queue, most urgent first. Long loops wait until they are asked for. */
  function prepare(stage) {
    if (prepared >= stage) return; prepared = stage;
    if (stage === 1) { for (const f of ['wood', 'stone', 'carpet', 'tile', 'rug', 'stair']) for (let v = 0; v < (counts['step/' + f] ?? STEP_VARIANTS); v++) bank.order(`step/${f}/${v}`, { k: 'step', floor: f, v }, 0.2 + v * 0.05); }
    for (const name in CATALOG) { const s = { name, ...CATALOG[name] }; const later = s.pr > (s.kind === 'loop' ? 1 : 2); if (stage === 1 ? s.pr > 0 : later && s.kind === 'loop') continue; if (s.kind === 'loop') bank.order('loop/' + name, { k: 'loop', name }, s.pr + 0.6); else for (let v = 0; v < (later ? 1 : variants(s)); v++) bank.order(`once/${name}/${v}`, { k: 'once', name, v }, s.pr + 0.1 * v); }
    // of every material four hits come before everything that waits for the rooms: they stand for all others until those are made (contacts.js, kin)
    if (stage === 2) { for (const mat of Object.keys(SOUND)) for (const s of [1, 2, 0, 3]) for (let t = 0; t < TAUS.length; t++) for (let v = 0; v < 3; v++) bank.order(`impact/${mat}/${s}/${t}/${v}`, { k: 'impact', mat, s, t, v }, v === 0 && (s === 1 || s === 2) && (t === 1 || t === 2) ? 0.95 : 1.2 + v * 0.4 + s * 0.05); for (const f of ['concrete', 'grass', 'gravel', 'metal', 'deck', 'soil']) for (let v = 0; v < (counts['step/' + f] ?? STEP_VARIANTS); v++) bank.order(`step/${f}/${v}`, { k: 'step', floor: f, v }, 1.5); }
  }
  prepare(1); sys.events.on('ready', () => prepare(2));

  // ---------------------------------------------------------------- the house talks to us
  sys.events.on('volume', (v) => mix.setVolume(+v)); sys.events.on('time', ({ preset }) => ambience.time(preset));
  sys.events.on('room:unload', () => { space.linkedAt = -1; }); sys.events.on('play', (e) => { if (e?.on && e.notes) piano.prepare(0); });
  const nearPiano = () => space.roomAt(mix.ear) === 'f1_study' || space.zoneOf.get('f1_study') === space.zone;

  /** The sound device: opened while nobody moves (0.6 s), after 7 s at the latest. When there is none the house stays silent and asks again when one is plugged in. */
  let still = 0, silent_ = 0, asked = !later;
  function device(dt) {
    if (asked) return; still = sys.budget?.moving ? 0 : still + dt; silent_ += dt; if (ctx.state !== 'running' || (still < STILL && silent_ < LONGEST)) return; asked = true;
    ctx.setSinkId('').catch((e) => { console.info(`[audio] no device: ${e?.message ?? e}`); globalThis.navigator?.mediaDevices?.addEventListener?.('devicechange', () => { asked = false; }, { once: true }); });
  }

  /** Impulse response of the space the listener is in. */
  function room() { const z = space.here, key = `room/${z.id}`; bank.when(key, { k: 'room', size: z.size ?? [4, 2.7, 4], soft: z.soft, open: z.open }, (b) => { if (space.here === z) mix.setRoom(z.id, b.buffer); }, -0.5); }

  api.update = (dt) => {
    if (sys.world?.plan && sys.world.plan !== plan) { plan = sys.world.plan; space.build(plan); room(); }
    const cam = sys.camera; cam.getWorldPosition(mix.ear); if (space.listen(mix.ear) || !mix.room) room();
    if (ctx.state === 'running' && !running) { running = true; prepare(2); } if (!running || ctx.state !== 'running') return;
    solve -= dt; if (solve <= 0 || space.solvedAt < 0) { solve = 0.2; space.solve(sys.time); if (!piano.ready && nearPiano()) piano.prepare(1.1); }
    const l = ctx.listener, t = ctx.currentTime; cam.getWorldDirection(forward); up.set(0, 1, 0).applyQuaternion(cam.getWorldQuaternion(q)); const e = mix.ear;
    if (l.positionX) {
      if (ear.distanceToSquared(e) > 4e-6) { ear.copy(e); l.positionX.setTargetAtTime(e.x, t, 0.015); l.positionY.setTargetAtTime(e.y, t, 0.015); l.positionZ.setTargetAtTime(e.z, t, 0.015); }          // nine events a picture for somebody who stands still are nine too many
      if (nose.distanceToSquared(forward) > 1e-6) { nose.copy(forward); l.forwardX.setTargetAtTime(forward.x, t, 0.015); l.forwardY.setTargetAtTime(forward.y, t, 0.015); l.forwardZ.setTargetAtTime(forward.z, t, 0.015); l.upX.setTargetAtTime(up.x, t, 0.015); l.upY.setTargetAtTime(up.y, t, 0.015); l.upZ.setTargetAtTime(up.z, t, 0.015); }
    } else { l.setPosition(e.x, e.y, e.z); l.setOrientation(forward.x, forward.y, forward.z, up.x, up.y, up.z); }
    contacts.update(dt); body.update(dt); ambience.update(dt); mix.update(dt); device(dt);
  };
  const q = new sys.THREE.Quaternion(), ear = new sys.THREE.Vector3(1e9, 0, 0), nose = new sys.THREE.Vector3(9, 9, 9); mix.setVolume(sys.state?.get?.('volume', 1) ?? 1);
  return api;
}

/** Same shape, no sound: stills, tests, browsers without WebAudio. */
function mute() { return { ctx: null, known: (n) => lookup(n) !== null, names: () => Object.keys(CATALOG), play: inert, loop: inert, impact() {}, tone: inert, noise: inert, step: inert, setVolume() {}, volume: 1, resume() {}, piano: { note: inert, setPedal() {}, prepare() {} }, stats: () => ({ state: 'off' }) }; }
export { CATALOG, ALIASES, mapLevel };
export default createAudio;
