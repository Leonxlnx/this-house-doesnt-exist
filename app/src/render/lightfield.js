// Where the light of a room comes from. The occlusion pass reads it, so that a mug on the counter gets its shadow on the side away
// from the window and not an even grey ring. One small 3D texture for the space the camera is in, made from the probe volumes of
// src/world (their linear terms); outdoors one direction from the sky.
import * as THREE from 'three';
import { OPEN } from './probes.js';
import { LOOK, PRESETS, without } from './config.js';
import { isExterior } from '../world/plan.js';
import { Fullscreen, fsMaterial } from './fullscreen.js';

const STEP = 0.6, MAX = [32, 10, 32];           // metres between texels, most texels per axis
export const STRONG = 0.7;                             // longest direction: a window lights a room from one side, but white walls send light from everywhere
const SOFTEST = 8;                              // frames between two updates while lamps or daylight change
const half = THREE.DataUtils.toHalfFloat;
const LUM = [0.2126, 0.7152, 0.0722], NONE = [];
const brightness = (sh, q) => sh[q * 3] * LUM[0] + sh[q * 3 + 1] * LUM[1] + sh[q * 3 + 2] * LUM[2];

/** Reads the constant and linear terms of a probe volume at a point: [x, y, z, constant], brightness of all three channels. */
function linearTerms(volume, x, y, z, out) {
  const [nx, ny, nz] = volume.count, o = volume.origin, s = volume.step, mix = volume.mix;
  const gx = Math.min(Math.max((x - o.x) / s.x, 0), nx - 1), gy = Math.min(Math.max((y - o.y) / s.y, 0), ny - 1), gz = Math.min(Math.max((z - o.z) / s.z, 0), nz - 1);
  const ax = Math.floor(gx), ay = Math.floor(gy), az = Math.floor(gz), fx = gx - ax, fy = gy - ay, fz = gz - az;
  out[0] = out[1] = out[2] = out[3] = 0;
  for (let k = 0; k < 8; k++) {
    const w = (k & 1 ? fx : 1 - fx) * (k & 2 ? fy : 1 - fy) * (k & 4 ? fz : 1 - fz);
    if (w < 1e-4) continue;
    const i = (Math.min(ax + (k & 1), nx - 1) + nx * (Math.min(ay + ((k >> 1) & 1), ny - 1) + ny * Math.min(az + (k >> 2), nz - 1))) * 27;
    for (let c = 0; c < 3; c++) { const l = w * LUM[c]; out[3] += l * mix[i + c]; out[1] += l * mix[i + 3 + c]; out[2] += l * mix[i + 6 + c]; out[0] += l * mix[i + 9 + c]; }
  }
  return out;
}

/** Constant term of a probe volume at the nearest point: colour of the light from all sides together. */
function meanLight(volume, p, out) {
  const [nx, ny, nz] = volume.count, o = volume.origin, s = volume.step, at = (v, n) => Math.min(Math.max(Math.round(v), 0), n - 1);
  const i = (at((p.x - o.x) / s.x, nx) + nx * (at((p.y - o.y) / s.y, ny) + ny * at((p.z - o.z) / s.z, nz))) * 27;
  for (let c = 0; c < 3; c++) out[c] = Math.max(volume.mix[i + c], 0);
  return out;
}

// ------------------------------------------------------------------ the light of a room, put together
// A lamp whose light was never baked had a small light of its own (world/light.js: 2 to 4 m far, four at a time) and nothing else: no wall gave any of it back, and a room with three lamps on was black beside
// them. And every lamp that was baked costs a picture more for every point of the room. So while lamps shine or it is dark a room gets ONE light map: daylight, the maps of its lamps and a fill, put together on
// the card when something has changed and not before. By day without lamps nothing of this happens. Out: ?no=lampfill, only the night ?no=nightin, only the dark halls by day ?no=dayin.
//   fill   what walls, ceiling and floor give back of a lamp is nearly even in a room with light paint: flux x reflectance / (surface x (1 - reflectance)). Where the daylight does not get to (under a sofa, in
//          a shelf, behind a door) this light does not get to either, so the daylight map says where it is weaker, softly: it saturates, or the window frames would glow at night
//   night  an eye that is used to the dark sees a room without a lamp by what little there is. LOOK.nightIn is that light, from dusk on; where lamps shine the eye is not used to the dark and there is less of it
//   next   a lamp whose light was not baked into the room next door shines there through the doorway all the same: the upper hall was black beside the lit wall of the foyer. Not through a door that is shut
//   dark   a hall without a window (mudroom hall: 1/60 of the living room) is brighter by day than its map: LOOK.dayIn. Its doors were shut when the light was computed
const REFLECT = 0.6, BEYOND = 0.5;              // share that a room gives back of all light | share of a lamp's own light that its small light brings nowhere: it ends after 2 to 4 m
const DUSK = 0.1, KEEP = 9;                     // daylight from which on the eye gets used to the dark, the evening has 0.145 | rooms that have their map put together at the same time, 4 to 16 MB each
const LOW = 0.3, MORE = 1.4;                    // the fill where no daylight gets to, and how much there is above that at most; 1 where the daylight is as on the average
const THROUGH = 3, MOST = 0.4;                  // light next door x area of the doorway x this / surface of the room: what comes in and what the walls make of it | and never more than this share
const LATE = 'lamps that are out';               // name of the black picture that stands in for the maps of the lamps until they are there (world/index.js): so long the room gets their usual light evenly, a switch must not wait for a file
//   edges  where there is no wall between two rooms their floor is one floor: the maps of such rooms are made in the same picture from the same numbers, and the even light gives way to the lamp maps in all of
//          them at the same time, over SLOW seconds. One after the other there was a straight edge across the oak between kitchen and dining room, the first thing one saw in the evening (28 Dec, 01:24)
const SLOW = 1.2, PATIENCE = 25;                 // seconds | so long the rooms without a wall between them wait for the lamp maps of the last one, then for nobody: a file may be broken
const FILL = '~fill', TURN = 0.5;               // name among the groups of a probe volume | how one-sided the fill is
const _sum = [0, 0, 0], lumOf = (c) => c[0] * LUM[0] + c[1] * LUM[1] + c[2] * LUM[2];
/** 0 by day and in the evening, 1 at night. In a straight line: together with the daylight that goes a room never gets brighter while night falls. */
export const darkness = (day) => Math.min(Math.max(1 - day / DUSK, 0), 1);
/** The share of the fill at a place, from its daylight and the usual one of the room. The same in the shader below. */
export const reaches = (l, mean) => LOW + (MORE * l) / (l + mean);
/** The light an eye finds in a room at night of its own, where lamps give so much: more lamp light never makes a room darker. */
export const ofItself = (night, lamps) => (night > 0 ? (night * night) / (night + lamps) : 0);
/** Light (irradiance / pi) that comes back from everywhere in a room of so many square metres, for lamps of so much flux together. */
export const givenBack = (flux, area) => (flux * (REFLECT + BEYOND)) / (Math.PI * area * (1 - REFLECT));

export class RoomLight {
  constructor(sys, { night = true, dark = true } = {}) {
    this.sys = sys; this.lights = sys.world.lights; this.night = night; this.dark = dark; this.rooms = new Map(); this.list = []; this.where = new WeakMap(); this.turn = 0; this.made = 0; this.held = 0;
    this.spaces = new Map(); this.fs = null; this.day = NaN; this.next = 0; this.level = (id) => { const g = this.lights.groups?.get(id); return g ? g.level * g.level * (g.home ?? 1) : 0; };
    const { lights } = this, { addRoom, removeRoom, update } = lights;
    lights.addRoom = (room, o) => (isExterior({ id: room }) ? addRoom.call(lights, room, o) : this.enter(room, o, addRoom.call(lights, room, o)));
    sys.canvas?.addEventListener?.('webglcontextrestored', () => { for (const e of this.rooms.values()) e.was.fill(0); });          // the card has forgotten what was put together
    // its small shader is ordered before a lamp needs it, not in the picture of the switch: at once when the house was left in the evening or at night, else when the house stands
    const order = () => { try { const m = this.pass(); this.fs.prepare(m); } catch { /* the first lamp does it */ } }, kept = sys.params?.get?.('time') ?? sys.state?.get?.('time', 'afternoon') ?? 'afternoon';
    if (kept === 'evening' || kept === 'night') order(); else sys.events?.on?.('ready', () => { if (!sys.shot) setTimeout(order, 9000); });
    if (removeRoom) lights.removeRoom = (room) => { const e = this.rooms.get(room); if (e) { this.release(e); this.rooms.delete(room); this.again(); } return removeRoom.call(lights, room); };
    if (update) lights.update = (dt) => { update.call(lights, dt); try { this.step(undefined, dt); } catch (x) { lights.update = (d) => update.call(lights, d); sys.report?.('render.lamps', x); } };      // before the picture, not in it
  }

  again() { this.list = [...this.rooms.values()]; this.spaces.clear(); for (const e of this.list) { e.p = null; e.line.clear(); } }
  /** A room has come in. c: its context (world/light.js); whatever is written into its numbers from now on goes through here. */
  enter(id, o, c) {
    const v = o?.volume ?? null, scale = o?.lm?.skyScale || 1, e = {
      id, c, v, mean: 0.004, k: [1, 1, 1], w: new Float64Array(12), n: c.groups?.length ?? 0, target: null, sky: null, lin: 1, fill: [0, 0, 0], is: new Float64Array(18), was: new Float64Array(18), still: 0, seen: 0, look: 0,
      p: null, sh: null, args: [this.lights.sky?.level ?? 1, this.lights.sky?.tint ?? [1, 1, 1], this.level], shown: [0, 0, 0], wait: 0, photo: -1, glow: 0, scale, four: null, shine: [], next: [0, 0, 0], dark: 0, coming: [0, 0, 0], late: false, here: 1, near: false, due: false, line: new Map(),
    };
    if (v?.sky?.length) { const a = []; for (let i = 0; i < v.sky.length; i += 27) a.push(Math.max(v.sky[i] * LUM[0] + v.sky[i + 1] * LUM[1] + v.sky[i + 2] * LUM[2], 0)); a.sort((x, y) => x - y); e.mean = Math.max(a[a.length >> 1], 1e-5); }
    for (const [g, sh] of v?.groups ?? NONE) { const n = sh.length / 27, c3 = [0, 0, 0]; for (let i = 0; i < sh.length; i += 27) for (let q = 0; q < 3; q++) c3[q] += Math.max(sh[i + q], 0) / n; e.shine.push([g, c3]); }      // what each lamp gives this room on the average
    this.rooms.set(id, e); this.again();
    const lm = c.lm; if (lm) {
      e.sky = lm.uLmSky.value; e.lin = lm.uLmLin.value.x; const K = lm.uLmSkyK.value, four = [lm.uLmLv, lm.uLmLw, lm.uLmLx].map((u) => u.value); e.k = [K.x, K.y, K.z];
      K.set = (x, y, z) => { e.k[0] = x; e.k[1] = y; e.k[2] = z; this.write(e); return K; };
      four.forEach((f, q) => { for (let i = 0; i < 4; i++) e.w[q * 4 + i] = f.getComponent(i); f.setComponent = (i, x) => { e.w[q * 4 + i] = x; f['xyzw'[i]] = e.target ? 0 : x; return f; }; }); e.four = four;
    }
    if (v?.combine) {
      const combine = v.combine; v.combine = (day, tint, level) => {
        e.args = [day, tint, level]; const n = this.byDay(e); if (!e.sh) { combine.call(v, day * n, tint, level); return; }
        v.groups.set(FILL, e.sh); try { combine.call(v, day * n, tint, (g) => (g === FILL ? 1 : level(g))); } finally { v.groups.delete(FILL); }
      }; if (this.byDay(e) !== 1) v.combine(...e.args);
    }
    this.write(e); return c;
  }
  /** How much brighter a room that is darker by day than LOOK.dayIn is shown. */
  byDay(e) { const d = LOOK.dayIn ?? 0; return this.dark && e.mean < d ? Math.min((d / e.mean) ** 0.8, 14) : 1; }
  /** Numbers of a room whose map is not put together (out of sight): daylight and lamp maps as ever, the night as more of the light from outdoors. */
  write(e) {
    const lm = e.c.lm; if (!lm) return; const K = lm.uLmSkyK.value; if (e.target) { K.x = K.y = K.z = 1; return; }
    const day = this.lights.sky?.level ?? 1, n = this.byDay(e) + (day > 0 && day < DUSK ? e.dark / (e.mean * day) : 0); K.x = e.k[0] * n; K.y = e.k[1] * n; K.z = e.k[2] * n;
  }
  release(e) {
    if (!e.target) return; e.target.dispose(); e.target = null; e.was.fill(0); this.held--; const lm = e.c.lm; lm.uLmSky.value = e.sky; lm.uLmLin.value.x = e.lin; for (let i = 0; i < 12; i++) e.four[i >> 2]['xyzw'[i & 3]] = e.w[i]; this.write(e);
  }

  /** The rooms that share their light (no wall between them), their surface and what their lamps give. */
  space(id) {
    const all = OPEN.find((x) => x.includes(id)), key = all ? all[0] : id; let p = this.spaces.get(key); if (p) return p;
    const box = new THREE.Box3(), size = new THREE.Vector3(), rooms = []; let area = 0, mean = 0, n = 0;
    for (const r of all ?? [id]) { const e = this.rooms.get(r), b = this.sys.world.plan?.rooms?.get?.(r)?.boxes?.[0] ?? (e?.v?.step ? boxOf(e.v) : null); if (e) rooms.push(e); if (!e || !b) continue; b.getSize(size); area += 2 * size.x * size.z; box.union(b); mean += Math.log(e.mean); n++; }
    if (n) { box.getSize(size); area += 2 * Math.max(size.y - 0.5, 2) * (size.x + size.z); }
    p = { area: Math.max(area, 8), mean: n ? Math.exp(mean / n) : 0.004, rgb: [0, 0, 0], lamps: [], n: 0, rooms, waited: 0, fades: false }; this.spaces.set(key, p); return p;
  }
  /** The linen of a lamp shade was 7 stops brighter than the wall beside it and burnt out in every picture. A shade of 8 W gives 5 stops, that is LOOK.shade times what the materials say. */
  soften() { const k = LOOK.shade ?? 1; for (const m of this.sys.world.materials?.emitters ?? NONE) { const h = m.userData.hs; if (!h?.glow || h.shone === k) continue; m.emissiveIntensity *= k / (h.shone ?? 1); h.strength *= k / (h.shone ?? 1); h.shone = k; } }
  /** What shines and has no map of its own (those have no small light, see addEmpties in world/light.js). */
  count() {
    this.soften(); const { sys, spaces } = this, plan = sys.world.plan ?? sys.world; for (const p of spaces.values()) { p.rgb[0] = p.rgb[1] = p.rgb[2] = 0; p.n = 0; }
    for (const g of this.lights.groups?.values() ?? NONE) {
      if (!(g.level > 0)) continue; const l0 = g.level * g.level;
      for (const s of g.small) {
        const l = l0 * s.level; if (!(l > 0) || !(s.score > 0)) continue;
        let w = this.where.get(s); if (!w) { const t = sys.hs?.(s.node)?.light?.type; this.where.set(s, (w = { at: new THREE.Vector3(), room: null, look: 0, flux: s.cd * (s.kind === 'spot' ? 2 * Math.PI * (1 - Math.cos(s.angle)) : t === 'rect' ? 2 * Math.PI : 4 * Math.PI) })); }
        if (w.look-- <= 0) { w.look = 20; s.node.getWorldPosition(w.at); w.room = plan.roomAt?.(w.at) ?? null; } if (w.room === null || !this.rooms.has(w.room)) continue;
        const p = this.space(w.room), f = l * w.flux; p.rgb[0] += f * s.color.r; p.rgb[1] += f * s.color.g; p.rgb[2] += f * s.color.b; const q = (p.lamps[p.n] ??= [0, 0, 0, 0]); q[0] = w.at.x; q[1] = w.at.y; q[2] = w.at.z; q[3] = f; p.n++;
      }
    }
  }

  /** What the lamps of f give the floor at the line where it goes over into e without a wall: its own probes there, looking up. With less in e there was an edge across the oak at night (kitchen without a map of the lamps on the console: L* 45 beside 50). */
  atLine(e, f, p) {
    const key = `${f.id} ${p.id}`; let l = e.line.get(key); if (l) return l; e.line.set(key, (l = [])); if (!f.v?.groups || !p.points) return l;
    const { count: n, origin: o, step: s } = f.v, b = new THREE.Box3().setFromPoints(p.points), at = (x, a, d, m) => Math.min(Math.max(Math.round((x - a) / d), 0), m - 1), y = at(b.min.y + 0.2, o.y, s.y, n[1]);
    for (const [g, sh] of f.v.groups) {
      if (e.v?.groups?.has(g)) continue; const c = [0, 0, 0]; l.push([g, c]);
      for (let k = 1; k < 8; k++) { const i = (at(b.min.x + ((b.max.x - b.min.x) * k) / 8, o.x, s.x, n[0]) + n[0] * (y + n[1] * at(b.min.z + ((b.max.z - b.min.z) * k) / 8, o.z, s.z, n[2]))) * 27; for (let q = 0; q < 3; q++) c[q] += Math.max(sh[i + q] + sh[i + 3 + q] - sh[i + 18 + q] - sh[i + 24 + q], 0) / 7; }
    }
    return l;
  }
  /** What the lamps of the rooms next door send in, those without a map here. */
  nextDoor() {
    const L = this.sys.world.plan?.links; for (const e of this.list) {
      const o = e.next; o[0] = o[1] = o[2] = 0; if (!L) continue; const own = this.space(e.id);
      for (const p of L.get(e.id) ?? NONE) {
        if (p.closed) continue; const f = this.rooms.get(p.a === e.id ? p.b : p.a); if (!f) continue; const there = this.space(f.id), P = p.points, k = Math.min((THROUGH * (p.size ??= _corner.subVectors(P[1], P[0]).cross(_box.min.subVectors(P[2], P[0])).length())) / own.area, MOST);
        const open = there === own; for (const [g, c] of open ? this.atLine(e, f, p) : f.shine) { if (e.v?.groups?.has(g)) continue; const l = this.level(g) * (open ? 1 : k); if (l > 0) for (let i = 0; i < 3; i++) o[i] += c[i] * l; }
        if (there !== own && there.n) { const l = givenBack(1, there.area) * (LOOK.lampFill ?? 0) * k; for (let i = 0; i < 3; i++) o[i] += there.rgb[i] * l; }
      }
    }
  }

  /** How much of the lamp maps of a room is there: 0 while they are on their way, then up to 1, in rooms without a wall between them together. */
  arrive(p, dt, now) {
    let late = false, ready = false; p.fades = false; for (const e of p.rooms) { e.late = e.c.lm?.uLmGrp?.value?.name === LATE; if (e.late) late = true; else if (e.here === 0) ready = true; }
    p.waited = late && ready ? p.waited + dt : 0;
    for (const e of p.rooms) { if (e.late) e.here = 0; else if (e.here < 1 && (e.here > 0 || !late || p.waited > PATIENCE || now)) { e.here = now ? 1 : Math.min(1, Math.max(e.here, 0.001) + Math.min(dt, 0.1) / SLOW); p.fades = true; } }
  }
  /** Once per picture, before it. now: all at once (stills). */
  step(now = this.sys.shot, dt = 0) {
    const { lights, sys } = this, day = lights.sky?.level ?? 1, tint = lights.sky?.tint, dusk = this.night ? (LOOK.nightIn ?? 0) * darkness(day) : 0, V = sys.world.visibility; if (this.turn++ % 3 === 0 || now) { this.count(); this.nextDoor(); }
    const turns = Math.abs(day - this.day) > 1e-3 * day; this.day = day;          // evening comes: small steps then, or one sees them
    for (const e of this.list) e.p ??= this.space(e.id); for (const p of this.spaces.values()) this.arrive(p, dt, now);
    let mixes = now ? Infinity : 1;
    for (let j = 0; j < this.list.length; j++) {
      const e = this.list[j], p = e.p, g = givenBack(1, p.area) * (LOOK.lampFill ?? 0), f = e.fill, T = tint ? lumOf(tint) || 1 : 1; let lit = 0; for (let i = 0; i < 3; i++) f[i] = p.rgb[i] * g + e.next[i]; if (dusk > 0) { lit = lumOf(f); for (const [q, c] of e.shine) lit += lumOf(c) * this.level(q); }
      { const o = e.coming, k = 1 - e.here; o[0] = o[1] = o[2] = 0; if (k > 0) for (const [q, c] of e.shine) { const l = this.level(q) * k; if (l > 0) for (let i = 0; i < 3; i++) o[i] += c[i] * l; } }
      const dark = ofItself(dusk, lit), moved = Math.abs(dark - e.dark) > 1e-3 * dark; e.dark = dark; if (moved && !e.target) this.write(e); if (dark > 0) for (let i = 0; i < 3; i++) f[i] += (tint ? Math.sqrt(tint[i] / T) : 1) * dark;      // half as blue as the light from outdoors: the walls of the house are warm
      if (e.photo > 0 && (now || --e.photo === 0)) { e.photo = -1; sys.render?.parts?.probes?.invalidate([e.id]); }                    // floors and pictures mirror the room as it is now
      const near = (e.near = !V?.visibleRooms || V.cameraRoom === e.id || V.visibleRooms.has(e.id)); if (near) e.seen = this.turn; else e.look = 999;
      if (mixes > 0 && e.v && this.mix(e, p, near, now)) mixes--;
    }
    // the even light is the same on both sides of a line without a wall, with what comes in from next door
    for (const p of this.spaces.values()) if (p.rooms.length > 1) { let n = 0; _sum[0] = _sum[1] = _sum[2] = 0; for (const e of p.rooms) if (e.here < 1 && e.shine.length) { n++; for (let i = 0; i < 3; i++) _sum[i] += e.coming[i] + e.next[i] * (1 - e.here); } if (n) for (const e of p.rooms) if (e.here < 1) for (let i = 0; i < 3; i++) e.coming[i] = _sum[i] / n - e.next[i] * (1 - e.here); }
    const sets = [...this.spaces.values()], n = sets.length; let left = now ? Infinity : 2, first = this.next;
    for (let j = 0; j < n; j++) {
      const p = sets[(first + j) % n]; let due = false; for (const e of p.rooms) { e.due = e.near && !!e.c.lm && this.wants(e, turns || p.fades); if (e.due) due = true; }
      if (!due || left <= 0) continue; let made = 0; for (const e of p.rooms) if (e.near && e.c.lm && (e.due || e.target) && this.compose(e, p)) made++;
      if (made) { left--; this.next = (first + j + 1) % n; }
    }
  }
  /** The fill in the probes of a room: for what stands loose. About a millisecond, so at most one room per picture and never for the flicker of a television. */
  mix(e, p, near, now) {
    if (e.wait > 0 && !now) { e.wait--; return false; } const f = e.fill, o = e.shown, a = lumOf(f), d = Math.max(Math.abs(f[0] - o[0]), Math.abs(f[1] - o[1]), Math.abs(f[2] - o[2])); if (d <= (near ? 0.06 : 0.25) * Math.max(a, lumOf(o)) + 1e-7) return false;
    const { v } = e; if (!v.sky?.length || !e.args) return false; const [nx, ny, nz] = v.count, S = v.step, O = v.origin;
    if (!(a > 0)) e.sh = null; else {
      const sh = (e.sh ??= new Float32Array(v.sky.length)), own = Math.max(1 - e.dark / a, 0) * TURN; let i = 0;
      for (let z = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, i += 27) {
        const k = reaches(Math.max(v.sky[i] * LUM[0] + v.sky[i + 1] * LUM[1] + v.sky[i + 2] * LUM[2], 0), p.mean); let X = 0, Y = 0, Z = 0, W = 0;
        for (let q = 0; q < p.n; q++) { const L = p.lamps[q], a0 = L[0] - O.x - x * S.x, b0 = L[1] - O.y - y * S.y, c0 = L[2] - O.z - z * S.z, d2 = a0 * a0 + b0 * b0 + c0 * c0 + 0.3, h = L[3] / d2, r = h / Math.sqrt(d2); X += a0 * r; Y += b0 * r; Z += c0 * r; W += h; }
        const m = W > 0 ? own / W : 0; for (let c = 0; c < 3; c++) { const l = f[c] * k; sh[i + c] = l; sh[i + 3 + c] = l * Y * m; sh[i + 6 + c] = l * Z * m; sh[i + 9 + c] = l * X * m; }
      }
    }
    if (Math.abs(a - e.glow) > 0.3 * Math.max(a, e.glow)) { e.glow = a; e.photo = 40; }
    o[0] = f[0]; o[1] = f[1]; o[2] = f[2]; e.wait = 8; v.combine(...e.args);
    return true;
  }
  /** Does the map of a room have to be made (again)? What it is made of is in e.is afterwards. soon: evening comes or the lamp maps do. */
  wants(e, soon) {
    const { fill: f, w, k, is, was, here } = e; let lamps = 0; for (let i = 0; i < e.n; i++) if (w[i] > 0) lamps++;
    if (!lamps && !(lumOf(f) > 1e-7)) { if (e.target && ++e.still > 60) this.release(e); if (!e.target) return false; } else e.still = 0;
    const n = this.byDay(e); for (let i = 0; i < 3; i++) { is[i] = k[i] * n; is[3 + i] = f[i] + e.coming[i]; } for (let i = 0; i < 12; i++) is[6 + i] = w[i] * here;
    e.look++; if (!e.target) return true;
    let d = 0; for (let i = 0; i < 18; i++) d = Math.max(d, Math.abs(is[i] - was[i]) / (Math.max(Math.abs(is[i]), Math.abs(was[i])) + (i < 3 ? 1e-6 : i < 6 ? 1e-7 : 1e-4)));
    return d >= 1e-4 && (!!this.sys.shot || e.look >= (d < 0.02 ? 60 : soon ? 2 : d < 0.25 ? 24 : d < 0.6 ? 4 : 1));       // small steps (a television) are gathered
  }
  /** Puts the map of a room together from e.is. True when it was made. */
  compose(e, p) {
    const { is, was } = e;
    const r = this.sys.renderer; if (!r?.initRenderTarget || !e.sky?.image) return false; const { lm } = e.c, { width, height } = e.sky.image;
    if (!e.target) {
      if (this.held >= KEEP) { let old = null; for (const x of this.list) if (x.target && (!old || x.seen < old.seen)) old = x; if (old && old.seen < this.turn) this.release(old); }
      e.target = new THREE.WebGLRenderTarget(width, height, { type: THREE.UnsignedInt101111Type ?? THREE.HalfFloatType, format: THREE.UnsignedInt101111Type ? THREE.RGBFormat : THREE.RGBAFormat, depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping, colorSpace: THREE.NoColorSpace });
      e.target.texture.name = `light of ${e.id}`; this.held++;
    }
    const m = this.pass(), u = m.uniforms; u.uSky.value = e.sky; u.uGrp.value = lm.uLmGrp?.value ?? this.none; u.uLin.value.set(e.lin, lm.uLmLin.value.y); u.uK.value.set(is[0], is[1], is[2]); u.uFill.value.set(is[3], is[4], is[5]); u.uMean.value = p.mean / e.scale;
    let c = 0; for (let i = 0; i < e.n; i++) if (is[6 + i] > 0) u.uW.value[c++].set(is[6 + i], i); u.uN.value = c;
    const old = r.getRenderTarget(); this.fs.render(m, e.target); r.setRenderTarget(old); was.set(is); e.look = 0; this.made++;
    lm.uLmSky.value = e.target.texture; lm.uLmLin.value.x = 1; for (const q of e.four) q.x = q.y = q.z = q.w = 0; this.write(e); return true;
  }
  pass() {
    if (this.material) return this.material; this.fs = new Fullscreen(this.sys.renderer); this.fs.direct = false; this.none = new THREE.DataArrayTexture(new Uint8Array(4), 1, 1, 1); this.none.needsUpdate = true;
    return (this.material = fsMaterial('light of a room', /* glsl */`
      uniform sampler2D uSky; uniform sampler2DArray uGrp; uniform vec3 uK, uFill; uniform vec2 uLin, uW[ 12 ]; uniform int uN; uniform float uMean;
      void main() {
        ivec2 at = ivec2( gl_FragCoord.xy ); vec3 t = texelFetch( uSky, at, 0 ).rgb, s = mix( t * t, t, uLin.x ); float l = max( dot( s, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.0 );
        vec3 c = s * uK + uFill * ( ${LOW.toFixed(3)} + ${MORE.toFixed(3)} * l / ( l + uMean ) );
        for ( int i = 0; i < uN; i ++ ) { t = texelFetch( uGrp, ivec3( at, int( uW[ i ].y ) ), 0 ).rgb; c += mix( t * t, t, uLin.y ) * uW[ i ].x; }
        o0 = vec4( max( c, 0.0 ), 1.0 );
      }`, { uSky: { value: null }, uGrp: { value: null }, uK: { value: new THREE.Vector3() }, uFill: { value: new THREE.Vector3() }, uLin: { value: new THREE.Vector2() }, uW: { value: Array.from({ length: 12 }, () => new THREE.Vector2()) }, uN: { value: 0 }, uMean: { value: 1 } }));
  }
  stats() { let on = 0; for (const e of this.list) if (e.target) on++; return { maps: on, made: this.made }; }
}


const AHEAD = [0, 1.2, 2.4, 3.6], _rgb = [0, 0, 0], _point = new THREE.Vector3();     // metres in front of the camera
const _corner = new THREE.Vector3(), _box = new THREE.Box3();
/** Box around a probe volume (shared object, copy it). */
const boxOf = (v) => _box.set(v.origin, _corner.set(v.count[0] - 1, v.count[1] - 1, v.count[2] - 1).multiply(v.step).add(v.origin));

export class LightField {
  constructor(sys) {
    this.sys = sys; const off = without(sys); this.lamps = sys.world?.lights?.addRoom && !off.has('lampfill') ? new RoomLight(sys, { night: !off.has('nightin'), dark: !off.has('dayin') }) : null;
    this.key = 0; this.wait = 0; this.stamp = -1;            // which volumes, frames to wait, their versions
    this.list = []; this.alone = [null];
    this.seen = new THREE.Matrix4(); this.seenKey = NaN; this.seenStamp = NaN;       // camera and volumes of the last measure()
    this.data = new Uint16Array(4);
    this.light = new THREE.Vector4(1, 1, 1, 0);             // colour of the light around the camera, w = 1 when it is known
    this.level = 0;                                         // its brightness (irradiance / pi), 0 = unknown
    this.uniforms = {
      uDirTex: { value: this.make(1, 1, 1) }, uDirO: { value: new THREE.Vector3() }, uDirI: { value: new THREE.Vector3() }, uDirN: { value: new THREE.Vector3(1, 1, 1) },
      uDirOut: { value: new THREE.Vector4(0, 0.5, 0, 0) },            // direction outdoors, w = 1 when there is a room texture
    };
  }

  make(nx, ny, nz) {
    this.data = new Uint16Array(nx * ny * nz * 4);
    const t = new THREE.Data3DTexture(this.data, nx, ny, nz);
    t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType; t.colorSpace = THREE.NoColorSpace; t.minFilter = t.magFilter = THREE.LinearFilter;
    t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.name = 'light direction'; t.needsUpdate = true;
    return t;
  }

  /** sky: 9 rgb terms of the sky light (irradiance / pi) or null. now = true: do not wait (stills). */
  update(camera, sky, now = false) {
    if (now) this.lamps?.step(true);
    { const w = this.sys.render?.parts?.post?.meter?.uniforms?.uWhite?.value, c = LOOK.whiteCool ?? 0.9; if (w) w.y = c + ((LOOK.whiteCoolNight ?? c) - c) * darkness(this.sys.world?.lights?.sky?.level ?? 1); }      // moonlight stays blue: the night outdoors was grey. post.js reads LOOK.whiteCool once and never again
    const { sys, list, uniforms: u } = this, rooms = sys.lights && sys.lights.rooms, id = rooms && sys.world.roomAt ? sys.world.roomAt(camera.position) : null;
    if (sky) this.put(u.uDirOut.value, brightness(sky, 3), brightness(sky, 1), brightness(sky, 2), brightness(sky, 0));
    list.length = 0; this.alone[0] = id;
    let key = 0, stamp = 0;
    for (const r of id ? OPEN.find((s) => s.includes(id)) || this.alone : NONE) {
      const c = rooms.get(r), v = c && c.volume;
      if (v && v.mix) { list.push(v); key = key * 4099 + v.texture.id; stamp += v.texture.version; }
    }
    u.uDirOut.value.w = list.length ? 1 : 0;
    // nobody moved and the light is the same: so is what was measured
    if (key !== this.seenKey || stamp !== this.seenStamp || !this.seen.equals(camera.matrixWorld)) { this.seenKey = key; this.seenStamp = stamp; this.seen.copy(camera.matrixWorld); this.measure(camera); }
    if (!list.length) { this.key = 0; return false; }
    if (this.wait > 0) this.wait--;
    if (key === this.key && (stamp === this.stamp || (this.wait > 0 && !now))) return false;
    if (key !== this.key) this.layOut(list);
    this.key = key; this.stamp = stamp; this.wait = SOFTEST;
    this.fill(list);
    return true;
  }

  /** The same on the CPU: direction the light comes from at a point, world axes, its length says how one-sided it is. */
  direction(p, out) {
    const { list, uniforms: u } = this; let best = null, near = Infinity;
    for (const v of list) { const d = boxOf(v).distanceToPoint(p); if (d < near) { near = d; best = v; } }
    if (!best || near > 1.6) return out.copy(u.uDirOut.value);
    this.put(out, ...linearTerms(best, p.x, p.y, p.z, [0, 0, 0, 0]));
    return out;
  }

  /** Colour of the light where the camera is and in front of it: what a white wall there would look like. The white balance uses it. */
  measure(camera) {
    const { list, light } = this, e = camera.matrixWorld.elements;
    let sum = 0, n = 0;
    light.set(0, 0, 0, 0); this.level = 0;
    if (!list.length) return;
    for (const ahead of AHEAD) {
      _point.set(e[12] - e[8] * ahead, e[13] - e[9] * ahead * 0.5, e[14] - e[10] * ahead);
      for (const v of list) if (boxOf(v).distanceToPoint(_point) < 0.6) { const c = meanLight(v, _point, _rgb), k = 1 / (c[0] + c[1] + c[2] + 1e-9); for (let i = 0; i < 3; i++) light.setComponent(i, light.getComponent(i) + c[i] * k); light.w = 1; sum += Math.log2(c[0] * LUM[0] + c[1] * LUM[1] + c[2] * LUM[2] + 1e-6); n++; break; }
    }
    if (n) this.level = 2 ** (sum / n);
  }

  layOut(list) {
    const box = new THREE.Box3(), n = [0, 0, 0], u = this.uniforms;
    for (const v of list) box.union(boxOf(v));
    const size = box.getSize(new THREE.Vector3()).toArray();
    for (let i = 0; i < 3; i++) n[i] = Math.min(MAX[i], Math.max(2, Math.round(size[i] / STEP) + 1));
    u.uDirTex.value.dispose(); u.uDirTex.value = this.make(...n);
    u.uDirO.value.copy(box.min); u.uDirN.value.set(...n);
    u.uDirI.value.set(...n.map((c, i) => (c - 1) / Math.max(size[i], 0.01)));
  }

  fill(list) {
    const u = this.uniforms, o = u.uDirO.value, inv = u.uDirI.value, [nx, ny, nz] = u.uDirN.value.toArray(), t = [0, 0, 0, 0], d = new THREE.Vector4(), p = new THREE.Vector3();
    const boxes = list.map((v) => boxOf(v).clone());
    let i = 0;
    for (let z = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, i += 4) {
      p.set(o.x + x / inv.x, o.y + y / inv.y, o.z + z / inv.z);
      let best = 0, near = Infinity;
      for (let k = 0; k < boxes.length; k++) { const q = boxes[k].distanceToPoint(p); if (q < near) { near = q; best = k; } }
      linearTerms(list[best], p.x, p.y, p.z, t);
      this.put(d, t[0], t[1], t[2], t[3]);
      this.data[i] = half(d.x); this.data[i + 1] = half(d.y); this.data[i + 2] = half(d.z); this.data[i + 3] = half(1);
    }
    u.uDirTex.value.needsUpdate = true;
  }

  /** Irradiance terms to a direction whose length says how one-sided the light is: radiance(w) = mean * (1 + dot(d, w)). */
  put(out, x, y, z, c) {
    const k = c > 1e-7 ? 1.5 / c : 0, l = Math.hypot(x, y, z) * k, s = l > 1e-6 ? (k * STRONG * (1 - Math.exp(-l / STRONG))) / l : 0;
    out.x = x * s; out.y = y * s; out.z = z * s;
  }
}
