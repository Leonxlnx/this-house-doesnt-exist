// Table and floor lamps: {"behavior":"lamp","group":"<light group>"} on the root (a prop), with a rotary part "switch" (min off, max on).
// A click anywhere on the lamp turns its little key, holding the button carries the lamp. All lamps of a group, and a wall switch that
// drives the same group, stay in step: whatever changes the light turns the keys along.
//
// The same file knows WHICH lamps the Calloways have on at what hour (PLAN, reasons in cook/lanes/D/evening.md): not all of them, one is always
// forgotten. Without it every lamp of the house would burn from sunset on. It runs once per house, carried by the node "lamp" of life_director.js or,
// with ?life=0, by the first lamp of a loaded room. A switch somebody pressed (group.manual) is never touched again.
//
// And it knows when a lamp is no longer where its light was baked: then its share of the light maps goes out and a small real light in the shade goes along.
//
// MACHINES is the same for what else somebody left on or drew: television, projector, radio, fans, the computer, a candle on the patio, a flashlight under a blanket, shades and drapes.
import { minutes as houseMinutes } from './kitchen_util.js';

const KEY_SPEED = 700;                       // degrees per second, a flick of the fingers

// ------------------------------------------------------------------ the lamps over a day
const at = (h, m = 0) => h * 60 + m, NEVER = [];
const DUSK = at(21, 8), DAWN = at(5, 26);    // July 11, 41 N 81 W: a photocell switches at about 20 lux, ten minutes after sunset (20:58) and as long before sunrise (6:01, civil twilight from 5:29)
/** Light group -> [from, to, level]: minutes since midnight (to may lie after midnight), level of the fader; the light goes with its square. Groups that are not here keep what they have: fridge, ovens, TV, fire, car, garage opener and arcade look after themselves. */
export const PLAN = {
  // ground floor. Dinner on the patio at 6:30, everybody upstairs from 8:05 (one game of pool, the vote, the film from 8:40 to 10:05), the parents go to bed at 11
  f1_kitchen_main: [[at(17, 40), at(19, 50), 1]],                                              // cooking, then the dishes
  f1_kitchen_accent: [[at(6, 50), at(7, 40), 1], [at(17, 30), at(22, 20), 1]],                   // pendants and strips: coffee at seven, and all evening
  hood_l: [[at(18), at(24 + 7, 30), 1]],                                                        // the night light of every kitchen
  f1_dining_main: NEVER, f1_dining_accent: [[at(19, 40), at(22, 15), 0.7]],                      // on the dimmer: half the light
  f1_living_main: NEVER, f1_living_accent: [[at(20), at(22, 25), 1]],                            // lamp beside the sofa
  f1_living_console: [[at(20), at(23, 10), 1]],                                                  // console until the last one goes up
  f1_living_lamp: [[at(20, 10), at(22, 25), 1]],                                                 // floor lamp behind the armchair: Nora read there until the film. Three lamps and no cans, that is a living room in the evening
  f1_foyer_main: [[at(20, 5), at(22, 10), 1]], f1_foyer_accent: NEVER,                           // the chandelier hangs on a rocker, no half light. Theo ran up to the film
  f1_foyer_lamp: [[at(20, 5), at(24 + 9, 40), 1]],                                               // the forgotten one: burns all night, still on at breakfast
  f1_study_main: NEVER, f1_study_accent: [[at(19, 45), at(21, 30), 1]],                          // the novel lies face down on the arm of the chair
  f1_mudhall_main: [[at(18, 20), at(19, 45), 1]], f1_laundry_main: NEVER,                        // in and out with plates
  f1_powder_main: NEVER, f1_powder_accent: [[at(20, 10), at(22, 40), 1]],                        // left on, door ajar
  // upstairs
  f2_hall_main: NEVER, f2_hall_accent: [[at(20, 5), at(22, 20), 1]], f2_hall_table: [[at(20, 5), at(23, 15), 1]],
  f2_primary_main: NEVER, f2_primary_bed_l: [[at(22, 15), at(23, 20), 1]],                       // Jess, two pages
  f2_primary_bed_r: [[at(20), at(21, 40), 1]], f2_primary_read: NEVER,                           // Mark changed his shirt
  f2_primary_bath_main: NEVER, f2_primary_bath_accent: [[at(6, 45), at(7, 20), 1], [at(22, 25), at(23), 1]], f2_closet_main: NEVER,
  f2_hallbath_main: NEVER, f2_hallbath_accent: [[at(20), at(20, 40), 1], [at(22, 5), at(22, 30), 1]],
  f2_kid_main: [[at(19, 50), at(22, 10), 1]], f2_kid_desk: NEVER, f2_kid_night: [[0, 1440, 0.4]],          // Theo leaves lights on; the night light since last night: 0.16 of its 35 lm are the 6 lm of a real one
  f2_guest_main: NEVER, f2_guest_bed: [[at(22, 10), at(23), 1]],                                 // Nora still reads
  f2_office_main: NEVER, f2_office_accent: NEVER,
  f3_loft_main: NEVER, f3_loft_accent: [[at(20, 5), at(20, 40), 1]],                             // one game of pool before the film starts
  // garage and outside
  garage_main: NEVER, garage_opener: NEVER, garage_accent: [[at(14, 30), at(19, 20), 1]],        // the tube over the bench: Mark was at the bike and got called away
  ext_house_main: [[at(20), at(24 + 5, 40), 1]],                                                 // porch: all night, like the whole street
  ext_house_accent: [[at(20), at(23, 5), 1]],                                                    // lanterns and the string over the patio, until bedtime
  ext_street_lamps: [[DUSK, at(24) + DAWN, 1]],
  street_homes: [[at(20), at(24 + 6, 30), 0.13]],                                                // which window is lit: life_windows.js. homes_glow has strength 1.6; 0.13 squared makes 0.027 = 70 cd/m2, a bright room behind a curtain, not a floodlight
};
/** The television runs from the end of the film until somebody notices: nobody watches. */
export const TELEVISION = [[at(22, 10), at(23, 40), 4]];                                          // last number: volume of 20

const HUSH = { play() {}, tone() {}, loop: () => null };
/** Does something to a behaviour without its clicks and beeps: it happened before anybody came in. */
const unheard = (t, f) => { const s = t.sys; t.sys = Object.create(s, { audio: { value: HUSH } }); try { f(); } finally { t.sys = s; } };
/** A shade or one panel of a drape: how far down or together, 0..1. Its place at four in the afternoon is the value 0. One that somebody moved stays where he left it. */
const cloth = (name, room, id, from, to, share) => ({
  name, room, id, at: [[from, to, share]], ready: (t) => !!t.joint, on: (t) => t.drawn !== undefined,
  start(t, s) { const j = t.joint; if (Math.abs(j.value) > 0.005) return; j.set(j.min + s * (j.max - j.min)); t.drawn = j.value; },
  stop(t) { if (Math.abs(t.joint.value - t.drawn) < 0.005) t.joint.set(0); t.drawn = undefined; },
});
/** A fan in the ceiling of a bathroom, as if it had been running for a while. */
const blower = { on: (t) => t.on, start(t) { t.run(1e6); t.was = true; t.k = 1; }, stop(t) { t.run(0); t.quiet = false; t.was = false; } };
/** What else is on: behaviour, room, id and is (all three optional: which one is meant), hours with a level like those of the lamps, and how it is started and stopped. */
export const MACHINES = [
  { name: 'tv', at: TELEVISION, on: (t) => t.on, start(t, v) { t.volume = Math.min(t.volume ?? v, v); t.power(true); t.t = 90; t.time = 640; if (t.shown) t.shown.channel = 0; }, stop(t) { t.power(false); } },          // on for a while: no start picture, no name of the station
  { // the loft: the menu with both films waits while they still play pool and argue, then Nora's film
    name: 'projector', at: [[at(20, 5), at(20, 40), 1], [at(20, 40), at(22, 5), 2]], ready: (t) => !!t.cloth()?.picture, on: (t) => t.on,
    start(t, v) { unheard(t, () => t.power(true)); t.fan ??= t.sys.audio?.loop?.('pc_fan', { at: t.node, gain: 0 }) ?? null; t.t = Math.max(t.t, 60); t.volume = 6; if (v > 1) { t.play('thief'); t.time = 900; } }, stop(t) { unheard(t, () => t.power(false)); },
  },
  { name: 'candle', room: 'ext_yard', id: /candle/, at: [[at(18, 40), at(21, 40), 1]], ready: (t) => !!t.wick, on: (t) => t.lit, start(t) { unheard(t, () => t.light(true)); }, stop(t) { unheard(t, () => t.light(false)); } },          // citronella on the patio table, since dinner
  { name: 'flashlight', room: 'f2_kid', at: [[at(22, 10), at(23, 5), 1]], ready: (t) => !!t.lens, on: (t) => t.on, start(t) { unheard(t, () => t.set(true)); }, stop(t) { unheard(t, () => t.set(false)); } },             // in the cave under the blanket, beside the book about bugs
  { name: 'garage_radio', room: 'garage', at: [[at(14, 30), at(19, 20), 1]], ready: (t) => t.link(), on: (t) => t.on, start(t) { unheard(t, () => t.set(true)); }, stop(t) { unheard(t, () => t.set(false)); } },            // the ball game, left on together with the tube over the bench
  // fans that nobody turned off: it was a hot day, and the one in a bathroom always runs on. The one over Nora's bed goes one step up for the night
  { name: 'exhaust_fan', room: 'f2_hallbath', at: [[at(20), at(20, 40), 1]], ...blower }, { name: 'exhaust_fan', room: 'f2_primary_bath', at: [[at(6, 45), at(7, 20), 1], [at(22, 25), at(23, 5), 1]], ...blower },
  { name: 'ceiling_fan', room: 'f2_guest', at: [[at(22), at(24 + 7, 45), 2]], on: (t) => t.nightly !== undefined && t.speed === t.nightly, start(t, v) { t.daily = t.speed; t.nightly = v; t.set(v); }, stop(t) { t.nightly = undefined; t.set(t.daily); } },
  // the computer of the office was never shut down: the bridge plan shines into an empty room, only the second screen is off (not locked: nobody should need a password to try it)
  { name: 'computer', room: 'f2_office', is: (t) => t.role === 'screen' && t.n === 1, at: [[at(18, 50), at(24 + 8, 10), 1]], on: (t) => t.on === false, start(t) { t.on = false; }, stop(t) { t.on = true; } },
  cloth('roller_shade', 'f3_loft', /loft_w_1/, at(20, 5), at(22, 20), 0.98), cloth('roller_shade', 'f3_loft', /loft_w_2/, at(20, 5), at(24 + 7, 40), 0.96),                                                      // the low sun falls on the screen: two are down, one was forgotten
  cloth('roller_shade', 'f2_kid', /kid_n_1/, at(20), at(24 + 7, 30), 0.93), cloth('roller_shade', 'f2_hallbath', /hallbath_n/, at(20), at(24 + 6, 40), 0.97), cloth('roller_shade', 'f2_primary_bath', /pbath_w/, at(21), at(24 + 6, 45), 0.97),          // Theo drew the one he can reach
  cloth('drape', 'f2_primary', /primary_w.*side-1/, at(21, 50), at(24 + 6, 50), 0.97), cloth('drape', 'f2_primary', /primary_w.*side1/, at(21, 50), at(24 + 6, 50), 0.81), cloth('drape', 'f2_primary', /primary_n/, at(21, 50), at(24 + 6, 50), 0.94),   // a hand's breadth stays open on the west side
  cloth('drape', 'f2_guest', /guest.*side1/, at(22), at(24 + 7, 45), 0.95), cloth('drape', 'f2_guest', /guest.*side-1/, at(22), at(24 + 7, 45), 0.62),
];
const NAMES = [...new Set(MACHINES.map((m) => m.name))], PATIENCE = 1200;                            // looks (about 20 s) until a machine that is never ready is left alone
/** The ids of a thing and of what it hangs on, and the side of a panel. */
const idsOf = (t) => { let s = ''; for (let n = t.node; n && !n.isScene; n = n.parent) if (n.userData?.id) s += `${n.userData.id} `; return t.side === undefined ? s : `${s}side${t.side}`; };
const machineOf = (name, t) => MACHINES.find((m) => m.name === name && (!m.room || m.room === t.room) && (!m.is || m.is(t)) && (!m.id || m.id.test(idsOf(t))));
/** Clock of the presets of src/render/config.js, and of hours the renderer may get later. */
export const HOUR = { dawn: at(7), morning: at(8, 24), afternoon: at(16, 7), dusk: at(21, 25), evening: at(20, 24), night: at(22, 38), late: at(3) };

const within = (spans, m) => { for (const s of spans) if ((m >= s[0] && m < s[1]) || (m + 1440 >= s[0] && m + 1440 < s[1])) return s[2]; return 0; };
/** Level of a light group at a minute of the day, null for a group the plan does not know. */
export const levelAt = (id, minute) => (Object.hasOwn(PLAN, id) ? within(PLAN[id], minute) : null);
/** Minutes since midnight. The lamps are switched for the hour of the picture outside: they do not follow the running clock while the sun stands still. */
export const minuteOf = (sys) => HOUR[sys.timeOfDay] ?? houseMinutes(sys);

const TAKEN = 0.15 ** 2;                     // squared metres from its place at which a lamp is somewhere else
const TIPPED = 0.3;                          // less upright than at its place, 1 - cos: about 45 degrees
const up = (q) => 1 - 2 * (q.x * q.x + q.z * q.z);      // height of a turned unit pole
const PART = 0.25;                           // the light goes over in four parts, one per look: mixing the light of a room anew costs a millisecond

/** Keeps the untouched lamps of one house to the plan. */
export class Household {
  constructor(sys) {
    this.sys = sys; this.known = new Set(); this.carrier = null; this.seen = new Map(); this.taken = new Map(); this.turn = 0; this.at = -1; this.waits = 0; sys.lampPlan = (id) => levelAt(id, minuteOf(sys));          // for the first value of a group in world/light.js
    // registered after the one of world/light.js, which switches everything on after sunset: this one has the last word in the same moment
    sys.events?.on?.('time', (e) => { this.seen.clear(); this.known.clear(); this.at = -1; this.sweep(e?.seconds ?? 0); });
  }
  /** Every group that is new since the last look (a room was loaded), at once or fading. */
  sweep(seconds = 0) {
    const all = this.sys.lights?.groups, now = this.sys.interact?.registry?.version; if (now !== undefined && now === this.at && this.waits === 0 && (all?.size ?? 0) === this.known.size) return;          // nothing came or went, and every machine has been looked at
    const m = minuteOf(this.sys); this.at = now ?? -1; this.waits = 0; if (all?.size !== this.known.size) for (const [id, g] of all ?? []) { if (this.known.has(id)) continue; this.known.add(id); const l = levelAt(id, m); if (l !== null && !g.manual) g.set(l, seconds, 'plan'); }
    const reg = this.sys.interact?.registry; if (!reg?.named) return;
    for (const name of NAMES) for (const t of reg.named(name) ?? NEVER) {
      const n = this.seen.get(t) ?? 0; if (n === true) continue; if (t._on === false) { this.waits++; continue; } const x = machineOf(name, t); if (x?.ready && !x.ready(t) && n < PATIENCE) { this.seen.set(t, n + 1); this.waits++; continue; }
      this.seen.set(t, true); if (x && (!x.ready || n < PATIENCE)) this.watch(t, x, within(x.at, m));
    }
  }
  /** Looks after one lamp per picture: the light maps know it only where it stood. Needs Group.away of world/light.js; without it a carried lamp leaves its light behind. */
  carry() {
    const reg = this.sys.interact?.registry, a = reg?.named?.('lamp') ?? NEVER, b = reg?.named?.('lamp_study') ?? NEVER, n = a.length + b.length; if (!n) return;
    const i = this.turn++ % n, l = i < a.length ? a[i] : b[i - a.length]; if (l.id && l.node && l._on !== false) this.takeAlong(l.id, l.node);
  }
  takeAlong(id, node) {
    const g = this.sys.lights?.groups?.get(id); if (!g?.away) return; const r = this.sys.physics?.recOf?.(node); if (!r?.home || !r.p1) return;
    const gone = r.p1.distanceToSquared(r.home.p) > TAKEN || (r.q1 && up(r.home.q) - up(r.q1) > TIPPED); let t = this.taken.get(id); if (!gone && g.home === 1 && !t) return;
    if (gone && t?.node !== node) { t?.light?.remove(); if (!this.baked(id)) return; this.taken.set(id, (t = { node, light: this.lightOf(id, node) })); }          // a lamp without a map has its small light already
    const to = Math.min(Math.max(g.home + (gone ? -PART : PART), 0), 1); if (to !== g.home) { g.away(to); if (t?.light) t.light.level = 1 - to; }
    if (to === 1) { t?.light?.remove(); this.taken.delete(id); }
  }
  baked(id) { for (const c of this.sys.lights.rooms?.values() ?? []) if (c.groups?.includes(id) || c.volume?.groups?.has(id)) return true; return false; }
  /** One small light for all light empties of a lamp (bulb and glow of the shade), at the brightest one that has no direction. */
  lightOf(id, node) {
    let watts = 0, best = null, most = 0; node.traverse((n) => { const l = this.sys.hs(n).light; if (!l || typeof l !== 'object' || l.group !== id || l.type === 'spot') return; const w = l.watts ?? 5; watts += w; if (w > most) { most = w; best = [n, l]; } });
    return best && this.sys.lights.small?.(best[0], { type: 'point', watts, kelvin: best[1].kelvin ?? 2700, group: id, level: 0 });
  }
  /** Starts a machine, or stops it again when it was this plan that had started it (byPlan = its level). What somebody touched since stays as he left it. */
  watch(t, x, level) {
    if (t.byHand) return; const on = x.on(t); if (on !== !!t.byPlan) { t.byHand = !!t.byPlan; t.byPlan = 0; if (on || t.byHand) return; }
    if (level === (t.byPlan ?? 0)) return; if (level) x.start(t, level); else x.stop(t); t.byPlan = x.on(t) ? level : 0;
  }
}
const houses = new WeakMap();
export function household(sys) { let h = houses.get(sys); if (!h) houses.set(sys, (h = new Household(sys))); return h; }

// ------------------------------------------------------------------ one lamp
export default {
  name: 'lamp', house: true, still: true,
  setup(node, hs, sys) {
    this.sys = sys; this.id = hs.group ?? null; this.switch = null; this.key = null; this.moving = false; this.off = []; this.home = household(sys);
    if (this.id) node.traverse((n) => { if (!this.switch && sys.hs(n).part === 'switch') this.switch = n; });
    if (this.id) this.off.push(sys.events.on('light', (e) => { if (e.id === this.id) this.follow(e.level > 0); }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; if (this.home.carrier === this) this.home.carrier = null; },
  /** The joint exists as soon as physics has seen the room. */
  update() {
    this.home.carrier ??= this; if (this.home.carrier === this) { this.home.sweep(); this.home.carry(); }
    if (this.key || !this.switch || !this.id) return; const j = this.sys.joints.of(this.switch); if (!j) return;
    this.key = j; this.follow(this.group.on === true);
    this.off.push(j.on('change', () => { if (this.moving) return; const on = j.open01 > 0.5; if (on !== (this.group.on === true)) this.group.set(on ? 1 : 0); }));
  },
  get group() { return this.sys.lights.group(this.id); },
  /** The light changed: the key shows it, without switching again. */
  follow(on) {
    const j = this.key; if (!j || j.open01 > 0.5 === on) return;
    this.moving = true; j.set(on ? j.max : j.min); this.moving = false;
  },
  interact(kind, ev) {
    if (kind !== 'use' || !this.id || this.full(ev.held) || ev.part === 'switch') return false;
    if (this.key) this.key.target(this.key.open01 > 0.5 ? this.key.min : this.key.max, { speed: KEY_SPEED }); else this.group.toggle();
    return true;
  },
  /** Keys or a book in the hand leave a finger free for the little key; a full box or a thing for repairing lamps does not. */
  full(held) { if (!held) return false; const r = this.sys.physics?.recOf?.(held); return !r || r.mass > 1 || /bulb|shade/.test(r.hs?.name ?? ''); },
  prompt(ev) { return !this.id || this.full(ev?.held) ? null : this.group.on === true ? 'Turn off lamp' : 'Turn on lamp'; },
};
