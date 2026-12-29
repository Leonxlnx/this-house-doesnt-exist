// How tidy is the house? Puts spec/tidy/<room>.json together into build/tidy.json, which is all the app reads (app/src/world/tidy.js).
//   node cook/tools/tidy.mjs [rooms] [--list [level]] [--plan] [--level 2] [--cut 1.35] [--was] [--dry]            what it means: spec/tidy/README.md
//   --new instead of rooms: only rooms that were assembled, or whose numbers were changed, since the last run: seconds instead of minutes. For after every assembly.
// One small process, no Blender, no browser. Who carries whom is worked out from the real triangles of build/scene/<room>.bin and kept in build/tidy/<room>.carry.json
// until the room is assembled again. Places in all lists are Blender metres.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), at = process.argv.indexOf('--scene'), ELSE = at < 0 ? null : path.resolve(process.argv.splice(at, 2)[1]);      // --scene <folder>: rooms from somewhere else (a rehearsal of the assembly), what is made lies beside them
const SCENE = ELSE ?? path.join(ROOT, 'build/scene'), SPEC = path.join(ROOT, 'spec/tidy'), OUT = ELSE ? path.join(ELSE, 'tidy') : path.join(ROOT, 'build/tidy'), FILE = ELSE ? path.join(ELSE, 'tidy', 'all_rooms.json') : path.join(ROOT, 'build/tidy.json');
const STANDARD = 2, MOST = 5, HEAVY = 3;                    // HEAVY as in blender/scene/assemble.py: such things have a soft shadow in the light map
const GAP = 0.006, SUNK = 0.008, THIN = 0.0025;             // metres: this far apart two things still touch, this far one may be pressed into the other; a sheet thinner than THIN carries nothing (what lay on it drops that far)
const DIRT = /(^|_)(traces?|marks?|spots?|dust|crumbs?|drips?|drops?|spill|stain|litter|damp|wet|chalk|clippings|husks|grains|crust|ring|flour)(_|\d|$)/;   // melted into the room and only dirt: what stands on it does not go with it
const VERSION = 9;                                          // of the search below: another number makes every room look again

const args = process.argv.slice(2), opt = (n) => { const i = args.indexOf(`--${n}`); return i < 0 ? null : args[i + 1] && !args[i + 1].startsWith('--') && /^[\d.]+$/.test(args[i + 1]) ? +args[i + 1] : true; };
const wanted = args.filter((a, i) => !a.startsWith('--') && !(i && args[i - 1].startsWith('--') && /^[\d.]+$/.test(a)));
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const store = (f, text) => { fs.mkdirSync(path.dirname(f), { recursive: true }); const t = `${f}.${process.pid}.tmp`; fs.writeFileSync(t, text); for (let i = 0; i < 20; i++) { try { fs.renameSync(t, f); return; } catch { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 100); } } fs.copyFileSync(t, f); fs.unlinkSync(t); };

// ------------------------------------------------------------------ the numbers people wrote
/** {ok, note, level(key), asked: every id and prefix that is named, wrong: messages} */
function spec(room) {
  const f = path.join(SPEC, `${room}.json`), s = { there: fs.existsSync(f), wrong: [], things: {}, groups: [], free: [], cords: {}, skins: {}, rest: 0, note: '' }; if (!s.there) return s;
  let d; try { d = read(f); } catch (e) { s.wrong.push(`the file cannot be read, everything stays: ${e.message}`); return s; }
  const num = (v, what) => { if (Number.isInteger(v) && v >= 0 && v <= MOST) return v; s.wrong.push(`${what}: ${JSON.stringify(v)} is no whole number from 0 to ${MOST}, counts as 0`); return 0; };
  s.note = d.note ?? ''; for (const k of Object.keys(d)) if (!['note', 'things', 'groups', 'free', 'cords', 'skins', 'rest'].includes(k)) s.wrong.push(`"${k}" means nothing here (note, things, groups, free, cords, skins, rest)`); if (Array.isArray(d.free)) s.free = d.free.map(String); else if (d.free !== undefined) s.wrong.push('"free" has to be a list of names');
  for (const [k, v] of Object.entries(d.things ?? {})) s.things[k] = num(v, k); for (const [k, v] of Object.entries(d.cords ?? {})) s.cords[k] = num(v, `cord of ${k}`);
  for (const [k, l] of Object.entries(d.skins ?? {})) { s.skins[k] = {}; for (const [m, v] of Object.entries(l ?? {})) s.skins[k][m] = num(v, `${m} of ${k}`); }
  for (const [k, v] of Object.entries(d.groups ?? {})) { if (!k.endsWith('*')) s.wrong.push(`group "${k}" has no star at its end, taken as if it had`); s.groups.push([k.replace(/\*+$/, ''), num(v, k)]); }
  s.groups.sort((a, b) => b[0].length - a[0].length); if (d.rest !== undefined) s.rest = num(d.rest, 'rest'); return s;
}
/** By its own name, by the name of what it is a part of (ls_shoes for ls_shoes/sneaker_0), by a group, or the rest. */
const levelOf = (s, key) => { if (Object.hasOwn(s.things, key)) return s.things[key]; const base = key.split('/')[0]; if (base !== key && Object.hasOwn(s.things, base)) return s.things[base]; for (const [p, n] of s.groups) if (key.startsWith(p)) return n; return s.rest; };

/** The number of something that is melted into the room: only when it is named itself, or by a group that is more than the beginning of everything. */
const nameOf = (s, key) => { if (Object.hasOwn(s.things, key)) return s.things[key]; for (const [p, n] of s.groups) if (p.length > 2 && key.startsWith(p)) return n; return 0; };

// ------------------------------------------------------------------ the room as it was assembled
const turn = (q, v) => { const [x, y, z, w] = q, [a, b, c] = v, tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx]; };
const times = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];

class Room {
  constructor(id) {
    this.id = id; this.file = path.join(SCENE, `${id}.json`); this.there = fs.existsSync(this.file); this.things = []; this.fixed = new Set(); if (!this.there) return;
    const d = (this.doc = read(this.file)); this.aabb = d.aabb; this.floor = d.aabb[0][2] + 0.3; const N = d.nodes; this.at = N.map(() => null); const of = (this.of = N.map(() => null)), names = N.map(() => '');
    N.forEach((n, i) => {
      const p = n.parent !== undefined ? this.at[n.parent] : null, t = n.t ?? [0, 0, 0], q = n.q ?? [0, 0, 0, 1], s = n.s ?? [1, 1, 1];
      this.at[i] = p ? { t: turn(p.q, t.map((v, k) => v * p.s[k])).map((v, k) => v + p.t[k]), q: times(p.q, q), s: s.map((v, k) => v * p.s[k]) } : { t, q, s };
      const e = n.extras ?? {}; (this.owner ??= [])[i] = e.id ?? (n.parent !== undefined ? this.owner[n.parent] : ''); let hs = {}; try { hs = e.hs ? JSON.parse(e.hs) : {}; } catch { /* the assembly reports it */ }
      const up = n.parent !== undefined ? of[n.parent] : null, base = n.parent !== undefined ? names[n.parent] : ''; names[i] = e.id ?? base; if (/^col_/.test(n.name) && !e.id) { of[i] = up; return; }
      if (hs.prop) { const th = { key: e.id ?? (base ? `${base}/${n.name}` : n.name), node: i, asset: e.asset ?? '', name: hs.name ?? n.name, mass: hs.mass ?? 1, mat: hs.mat ?? '', behavior: hs.behavior ?? '', hang: !!hs.hang, up, meshes: [], q: this.at[i].q, t: this.at[i].t }; this.things.push(th); of[i] = th; } else { of[i] = up; if (e.id && !up) this.fixed.add(e.id); }
      if (of[i] && n.mesh !== undefined) of[i].meshes.push(i);
    });
    for (const m of d.meshes) for (const p of m.prims) for (const w of p.from ?? []) this.fixed.add(w[0]);
    const seen = new Map(); for (const t of this.things) { const k = seen.get(t.key) ?? 0; seen.set(t.key, k + 1); if (k) t.twin = true; }      // two loose parts of one name in one thing: they share the number
    const st = fs.statSync(this.file); this.stamp = `${VERSION} ${st.size} ${Math.round(st.mtimeMs)} ${d.hash}`;
  }
  /** Read in one go and shut at once: Windows does not let the assembly replace a file that somebody has open (26 Dec, 19:37 and 21:18: dining room and study were lost that way). */
  bytes(d) { const all = (this.bin ??= fs.readFileSync(path.join(SCENE, `${this.id}.bin`))), b = new ArrayBuffer(d.n * d.w * 4); if (d.o + b.byteLength > all.byteLength) throw new Error('the .bin does not belong to the .json'); new Uint8Array(b).set(all.subarray(d.o, d.o + b.byteLength)); return d.t === 'u32' ? new Uint32Array(b) : new Float32Array(b); }
  /** Corners in Blender axes and triangles of one node. */
  *shapes(i) {
    const n = this.doc.nodes[i], w = this.at[i]; if (n.mesh === undefined) return; const X = turn(w.q, [w.s[0], 0, 0]), Y = turn(w.q, [0, w.s[1], 0]), Z = turn(w.q, [0, 0, w.s[2]]);
    for (const p of this.doc.meshes[n.mesh].prims) {
      if (p.mat === 'collider') continue; const P = this.bytes(p.pos), I = this.bytes(p.idx);
      for (let k = 0; k < P.length; k += 3) { const a = P[k], b = P[k + 1], c = P[k + 2]; P[k] = X[0] * a + Y[0] * b + Z[0] * c + w.t[0]; P[k + 1] = -(X[2] * a + Y[2] * b + Z[2] * c + w.t[2]); P[k + 2] = X[1] * a + Y[1] * b + Z[1] * c + w.t[1]; }
      yield { P, I, mat: p.mat, from: p.from };
    }
  }
  /** The materials of a thing that has nodes of its own, without those of things that stand in it. */
  skins(id) { const out = new Set(); this.doc.nodes.forEach((n, i) => { if (this.owner[i] === id && n.mesh !== undefined) for (const p of this.doc.meshes[n.mesh].prims) if (!p.from) out.add(p.mat); }); return out; }
  close() { this.bin = undefined; }
}

/** The real shape of a loose thing: its box, its corners, and a grid of its triangles to ask how high it is at a place. */
function measure(room, t) {
  const parts = t.parts ?? t.meshes.flatMap((i) => [...room.shapes(i)]), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let n = 0, m = 0; for (const s of parts) { n += s.P.length; m += s.I.length; }
  const P = new Float32Array(n), I = new Uint32Array(m); n = m = 0; for (const s of parts) { P.set(s.P, n); for (let k = 0; k < s.I.length; k++) I[m + k] = s.I[k] + n / 3; n += s.P.length; m += s.I.length; }
  for (let k = 0; k < P.length; k++) { const a = k % 3; if (P[k] < lo[a]) lo[a] = P[k]; if (P[k] > hi[a]) hi[a] = P[k]; }
  if (!n) { const b = [t.t[0], -t.t[2], t.t[1]]; for (let a = 0; a < 3; a++) lo[a] = hi[a] = b[a]; } t.lo = lo; t.hi = hi; t.P = P; t.I = I; t.grid = null;
}
const CELLS = 24;
function gridOf(t) {
  if (t.grid) return t.grid; const sx = (t.hi[0] - t.lo[0]) / CELLS || 1, sy = (t.hi[1] - t.lo[1]) / CELLS || 1, cells = Array.from({ length: CELLS * CELLS }, () => []), { P, I } = t, c = (v, o, s) => Math.min(CELLS - 1, Math.max(0, Math.floor((v - o) / s)));
  for (let k = 0; k < I.length; k += 3) {
    const a = I[k] * 3, b = I[k + 1] * 3, d = I[k + 2] * 3, x0 = c(Math.min(P[a], P[b], P[d]), t.lo[0], sx), x1 = c(Math.max(P[a], P[b], P[d]), t.lo[0], sx), y0 = c(Math.min(P[a + 1], P[b + 1], P[d + 1]), t.lo[1], sy), y1 = c(Math.max(P[a + 1], P[b + 1], P[d + 1]), t.lo[1], sy);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) cells[y * CELLS + x].push(k);
  }
  return (t.grid = { sx, sy, cells });
}
/** Heights of the surfaces of t at (x, y). */
function* heights(t, x, y) {
  if (x < t.lo[0] || x > t.hi[0] || y < t.lo[1] || y > t.hi[1]) return; const g = gridOf(t), { P, I } = t;
  for (const k of g.cells[Math.min(CELLS - 1, Math.floor((y - t.lo[1]) / g.sy)) * CELLS + Math.min(CELLS - 1, Math.floor((x - t.lo[0]) / g.sx))]) {
    const a = I[k] * 3, b = I[k + 1] * 3, c = I[k + 2] * 3, x1 = P[b] - P[a], y1 = P[b + 1] - P[a + 1], x2 = P[c] - P[a], y2 = P[c + 1] - P[a + 1], det = x1 * y2 - x2 * y1; if (Math.abs(det) < 1e-12) continue;
    const px = x - P[a], py = y - P[a + 1], u = (px * y2 - x2 * py) / det, v = (x1 * py - px * y1) / det; if (u < -0.01 || v < -0.01 || u + v > 1.01) continue;
    yield P[a + 2] + u * (P[b + 2] - P[a + 2]) + v * (P[c + 2] - P[a + 2]);
  }
}
/** The surface of t nearest below z + SUNK at (x, y), or null. */
function under(t, x, y, z) { let best = null; for (const h of heights(t, x, y)) if (h <= z + SUNK && (best === null || h > best)) best = h; return best; }
function lowest(t, x, y) { let best = null; for (const h of heights(t, x, y)) if (best === null || h < best) best = h; return best; }
/** Points to ask with, [x, y, z] each. low: its underside in 9 x 9 places (corners alone miss the middle of a book), as far as it is near the ground; any: some of all corners (for what is hung over something). */
function feelers(t) {
  const { P, lo, hi } = t, n = P.length / 3, low = [], any = []; for (let i = 0, step = Math.max(1, Math.floor(n / 240)); i < n; i += step) any.push([P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]);
  for (let y = 0; y < 9; y++) for (let x = 0; x < 9; x++) { const at = [lo[0] + ((x + 0.5) / 9) * (hi[0] - lo[0]), lo[1] + ((y + 0.5) / 9) * (hi[1] - lo[1])], z = lowest(t, ...at); if (z !== null && z < lo[2] + 0.012) low.push([...at, z]); }
  if (low.length < 8) for (let i = 0; i < n; i++) if (P[i * 3 + 2] < lo[2] + 0.004 && low.length < 40) low.push([P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]); return { low, any };
}
/** Things that were melted into the room and are asked to go all the same: their triangles in the big meshes of the room (from: [[id, how many triangles], ...] in order), and their own node. */
function* melted(room, key) {
  for (const [i, n] of room.doc.nodes.entries()) { if (n.mesh === undefined) continue; const prims = room.doc.meshes[n.mesh].prims; if (!prims.some((p) => p.from?.some((w) => w[0] === key))) continue; for (const s of room.shapes(i)) { let at = 0; for (const [id, count] of s.from ?? []) { if (id === key) yield { ...s, node: n.name, first: at * 3, count: count * 3 }; at += count; } } }
}
/** Boxes around the triangles of a thing in one mesh, as small as needed so that nothing else of that mesh lies in them. [boxes in three axes, triangles of others that go with it] */
function boxesOf(s, asked) {
  const { P, I, first, count } = s, own = [], others = [], stay = new Set(), tri = (k) => { const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let c = 0; c < 3; c++) for (let a = 0; a < 3; a++) { const v = P[I[k + c] * 3 + a]; if (v < b[a]) b[a] = v; if (v > b[a + 3]) b[a + 3] = v; } return b; };
  { let k = 0; for (const [id, n] of s.from) for (let e = k + n * 3; k < e; k += 3) { const t = tri(k); if (k >= first && k < first + count) own.push(t); else { others.push(t); if (!asked.has(id)) stay.add(t); } } } const E = 0.002, around = (l) => l.reduce((b, t) => b.map((v, a) => (a < 3 ? Math.min(v, t[a]) : Math.max(v, t[a]))), [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]), within = (t, b) => t[0] > b[0] - E && t[1] > b[1] - E && t[2] > b[2] - E && t[3] < b[3] + E && t[4] < b[4] + E && t[5] < b[5] + E, touch = (t, b) => t[0] < b[3] + E && t[1] < b[4] + E && t[2] < b[5] + E && t[3] > b[0] - E && t[4] > b[1] - E && t[5] > b[2] - E;
  const out = []; let took = 0; const split = (l, near, deep) => {
    const b = around(l), close = near.filter((t) => touch(t, b)), bad = close.filter((t) => within(t, b)); if (!bad.length || deep > 9 || l.length < 2) { out.push(b); took += bad.filter((t) => stay.has(t)).length; return; }
    const a = [0, 1, 2].reduce((m, k) => (b[k + 3] - b[k] > b[m + 3] - b[m] ? k : m), 0); l.sort((x, y) => x[a] + x[a + 3] - y[a] - y[a + 3]); const h = l.length >> 1; split(l.slice(0, h), close, deep + 1); split(l.slice(h), close, deep + 1);
  }; split(own, others, 0); const r = (v) => +v.toFixed(4); return [out.flatMap((b) => [r(b[0]), r(b[2]), r(-b[4]), r(b[3]), r(b[5]), r(-b[1])]), took];
}
/** Does a sit on the rim of b, as a lid on its jar? Asked from below: the upper edge of b touches a. The rim is too thin for the feelers of a. */
function onRim(a, b) {
  if (a.hi[2] < b.hi[2] || a.lo[2] < b.lo[2] + THIN) return false; const { P } = b, top = []; for (let i = 0; i < P.length; i += 3) if (P[i + 2] > b.hi[2] - 0.003) top.push(i); if (top.length < 3) return false;
  const step = Math.max(1, Math.floor(top.length / 60)); let n = 0, m = 0; for (let k = 0; k < top.length; k += step) { const i = top[k]; n++; for (const h of heights(a, P[i], P[i + 1])) if (h > P[i + 2] - SUNK && h < P[i + 2] + GAP) { m++; break; } } return m >= n * 0.5;
}
/** For every loose thing: what it stands on, lies in, hangs over or leans against. [[key, how], ...] */
function carriers(room, asked) {
  const f = path.join(OUT, `${room.id}.carry.json`); let fresh = []; try { const c = read(f); if (c.stamp === room.stamp && asked.every((k) => c.cuts[k])) return c; fresh = c.stamp === room.stamp ? c.fresh ?? [] : room.things.map((t) => t.key).filter((k) => !c.box[k]); } catch { /* first time */ }
  const cuts = {}, all = new Set(asked), solid = asked.map((key) => { const t = { key, fixed: true, mat: '', meshes: [], q: [0, 0, 0, 1], t: [0, 0, 0], up: null, parts: [] }; cuts[key] = {}; for (const s of melted(room, key)) { cuts[key][s.node] = boxesOf(s, all); t.parts.push({ P: s.P, I: s.I.slice(s.first, s.first + s.count) }); } return t; });
  const T = [...room.things, ...solid]; for (const t of T) measure(room, t); const out = {}, info = {}, leans = new Map(), apart = (a, b) => a !== b && a.up !== b && b.up !== a && !(a.up && a.up === b.up) && !(a.fixed && b.key.startsWith(`${a.key}/`)) && !(b.fixed && a.key.startsWith(`${b.key}/`));
  for (const a of room.things) {
    const got = new Map(), { low, any } = feelers(a); info[a.key] = [...a.lo, ...a.hi].map((v) => +v.toFixed(3)); if (!a.P.length) continue;
    const near = T.filter((b) => apart(a, b) && b.P.length && b.lo[0] < a.hi[0] + 0.005 && b.hi[0] > a.lo[0] - 0.005 && b.lo[1] < a.hi[1] + 0.005 && b.hi[1] > a.lo[1] - 0.005 && b.lo[2] < a.hi[2] + 0.005 && b.hi[2] > a.lo[2] - 0.06);
    const count = (b, list, gap) => { let n = 0; for (const [x, y, z] of list) { const h = under(b, x, y, z); if (h !== null && h > z - gap && h - b.lo[2] > THIN) n++; } return n / (list.length || 1); };
    for (const b of near) { const foot = count(b, low, GAP); if (foot >= 0.25 && a.lo[2] > b.lo[2] + 0.001) got.set(b.key, 'on'); else if (/fabric|paper|rubber/.test(a.mat) && a.hi[2] > b.hi[2] - 0.01 && a.lo[2] < b.hi[2] - 0.02 && count(b, any, GAP) > 0.04) got.set(b.key, 'over'); }
    if (!got.size) { let best = null, gap = 0.06; const c = [(a.lo[0] + a.hi[0]) / 2, (a.lo[1] + a.hi[1]) / 2]; for (const b of near) if (c[0] > b.lo[0] && c[0] < b.hi[0] && c[1] > b.lo[1] && c[1] < b.hi[1] && a.lo[2] > b.lo[2] + THIN && a.lo[2] < b.hi[2] + 0.003) { for (const g of [0.015, 0.03, 0.06]) if (g < gap && count(b, low, g) >= 0.3) { gap = g; best = b; break; } } if (best) got.set(best.key, 'in'); else for (const b of near) if (c[0] > b.lo[0] && c[0] < b.hi[0] && c[1] > b.lo[1] && c[1] < b.hi[1] && onRim(a, b)) { got.set(b.key, 'on the rim of'); break; } }
    if (!got.size) {
      // none of its axes upright: it leans. What it touches on the side it falls to holds it
      const up = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].map((v) => Math.abs(turn(a.q, v)[1])), tilt = (Math.acos(Math.min(1, Math.max(...up))) * 180) / Math.PI;
      if (tilt > 3) {
        const base = [0, 0]; for (const [x, y] of low) { base[0] += x / low.length; base[1] += y / low.length; } const way = [(a.lo[0] + a.hi[0]) / 2 - base[0], (a.lo[1] + a.hi[1]) / 2 - base[1]], tall = a.hi[2] - a.lo[2];
        if (tall > 0.05 && Math.hypot(...way) > 0.004) for (const b of near) if (!b.fixed && b.hi[2] > a.lo[2] + 0.25 * tall && b.lo[2] < a.lo[2] + 0.6 * tall && ((b.lo[0] + b.hi[0]) / 2 - base[0]) * way[0] + ((b.lo[1] + b.hi[1]) / 2 - base[1]) * way[1] > 0) { got.set(b.key, 'against'); leans.set(`${a.key} ${b.key}`, ((b.lo[0] + b.hi[0] - a.lo[0] - a.hi[0]) * way[0] + (b.lo[1] + b.hi[1] - a.lo[1] - a.hi[1]) * way[1]) / Math.hypot(...way)); }
      }
    }
    if (got.size) out[a.key] = [...got];
  }
  for (const [k, l] of Object.entries(out)) { out[k] = l.filter(([b, how]) => !(how === 'against' && leans.has(`${b} ${k}`) && (leans.get(`${k} ${b}`) ?? 0) < leans.get(`${b} ${k}`))); if (!out[k].length) delete out[k]; }      // two that lean on each other: the one behind holds the one in front, not the other way round
  for (const [k, l] of Object.entries(out)) { out[k] = l.filter(([b, how]) => how !== 'over' || !(out[b] ?? []).some(([x, h]) => x === k && h !== 'over')); if (!out[k].length) delete out[k]; }      // what lies in a bag does not hold the bag
  room.close(); const c = { stamp: room.stamp, carried: out, box: info, cuts, fresh }; store(f, JSON.stringify(c)); return c;
}

// ------------------------------------------------------------------ which ids does the code ask for by name?
let words = null;
function askedFor(id) {
  if (!words) { words = new Map(); const dir = path.join(ROOT, 'app/src'); for (const f of fs.readdirSync(dir, { recursive: true })) { const name = String(f); if (!name.endsWith('.js') || /[\\/]lang[\\/]/.test(name)) continue; for (const m of fs.readFileSync(path.join(dir, name), 'utf8').matchAll(/['"`]([a-z][\w/]{2,60})['"`]/g)) { let s = words.get(m[1]); if (!s) words.set(m[1], (s = new Set())); s.add(path.basename(name)); } } }
  return words.get(id);
}

// ------------------------------------------------------------------ one room
function work(id, { full, list, plan }) {
  const s = spec(id), room = new Room(id), say = [], T = room.things, made = { things: {} };
  if (!room.there || !T.length) {
    if (s.there) { for (const [k, v] of Object.entries(s.things)) if (v) made.things[k] = v; made.groups = s.groups.filter((g) => g[1] || s.rest || s.groups.some((o) => o !== g && g[0].startsWith(o[0]))); if (s.rest) made.rest = s.rest; for (const [k, v] of Object.entries(s.things)) if (!v && (s.rest || s.groups.some((g) => g[1] && k.startsWith(g[0])))) made.things[k] = 0; }
    return { id, made: s.there ? { ...made, raw: true } : null, line: `${id.padEnd(17)}no loose things in build/scene yet${s.there ? ': the numbers are handed on as they are, run this again when the room is assembled' : ''}`, say: s.wrong };
  }
  const keys = new Set(T.map((t) => t.key)), named = [...room.fixed].filter((k) => !keys.has(k) && k !== 'shell' && nameOf(s, k)), need = full || s.there, c = need ? carriers(room, named) : { carried: {}, box: {}, cuts: {} }, own = new Map([...T.map((t) => [t.key, levelOf(s, t.key)]), ...named.map((k) => [k, nameOf(s, k)])]), eff = new Map(own), why = new Map();
  for (let again = true, i = 0; again && i < 60; i++) { again = false; for (const t of T) { const up = s.free.includes(t.key) ? [] : (c.carried[t.key] ?? []).filter(([k]) => !(c.cuts[k] && DIRT.test(k))); if (t.up) up.push([t.up.key, 'part of']); else if (own.has(t.key.split('/')[0]) && t.key.includes('/')) up.push([t.key.split('/')[0], 'part of']); for (const [k, how] of up) { const v = eff.get(k) ?? 0; if (v > eff.get(t.key)) { eff.set(t.key, v); why.set(t.key, [how, k]); again = true; } } } }
  for (const [k, v] of eff) if (v && keys.has(k)) made.things[k] = v;
  for (const k of named) { (made.fixed ??= {})[k] = eff.get(k); for (const [mesh, [boxes, took]] of Object.entries(c.cuts[k])) { ((made.cuts ??= {})[mesh] ??= []).push([eff.get(k), boxes]); if (took) say.push(`takes ${took} triangles of something else with it: ${k}`); } }
  made.all = T.length; made.v = room.doc.hash;                                  // v: the app cuts melted things out only of the assembly these boxes were measured in
  for (const [k, v] of Object.entries(s.cords)) { if (!keys.has(k)) say.push(`does not exist: ${k} (cord)`); else if (v) (made.cords ??= {})[k] = v; }
  for (const [k, l] of Object.entries(s.skins)) { const has = room.skins(k); for (const [m, v] of Object.entries(l)) { const hit = [...has].filter((x) => (m.endsWith('*') ? x.startsWith(m.slice(0, -1)) : x === m)); if (!hit.length) say.push(`does not exist: ${m} (material of ${k})`); else if (v) for (const x of hit) ((made.skins ??= {})[k] ??= {})[x] = v; } }
  { let hide = []; try { hide = read(path.join(ROOT, 'spec/moves', `${id}.json`)).hide ?? []; } catch { /* no such file: nothing is hidden */ } const away = new Set(hide); for (const t of T) if (eff.get(t.key) <= STANDARD && !away.has(t.key)) for (const [k, how] of c.carried[t.key] ?? []) if (away.has(k) && !s.free.includes(t.key)) say.push(`in the air: ${t.key} stands ${how} ${k}, which spec/moves hides`); }
  const count = Array.from({ length: MOST + 1 }, (_, l) => T.filter((t) => eff.get(t.key) <= l).length), n = (k) => T.find((t) => t.key === k);
  for (const w of s.wrong) say.push(w);
  { const l = s.there ? (c.fresh ?? []).filter((k) => !Object.hasOwn(s.things, k) && !Object.hasOwn(s.things, k.split('/')[0]) && !s.groups.some(([p]) => k.startsWith(p))) : []; if (l.length) say.push(`new in this assembly, nobody has given it a number, so it is there from ${s.rest} on: ${l.join(', ')}`); }
  for (const k of Object.keys(s.things)) if (!keys.has(k) && !room.fixed.has(k) && ![...keys].some((x) => x.startsWith(`${k}/`))) say.push(`does not exist: ${k}`);
  for (const [p] of s.groups) if (![...keys, ...room.fixed].some((k) => k.startsWith(p))) say.push(`does not exist: ${p}*`); for (const k of s.free) if (!keys.has(k)) say.push(`does not exist: ${k} (free)`);
  if (named.length) say.push(`melted into the room, cut out by the app (what they left in the light map stays until the next light calculation): ${named.map((k) => `${k} ${eff.get(k)}`).join(', ')}`);
  for (const [k, [how, by]] of why) say.push(`goes with: ${k} (${own.get(k)} becomes ${eff.get(k)}) ${how} ${by}`);
  for (const t of T) if (eff.get(t.key) > STANDARD) { const a = askedFor(t.key); if (a) say.push(`asked for by name: ${t.key} (${eff.get(t.key)}) in ${[...a].slice(0, 3).join(', ')}`); if (t.mass >= HEAVY) say.push(`shadow stays: ${t.key} (${t.mass} kg)`); }
  const sum = `${id.padEnd(17)}${String(T.length).padStart(5)} loose things, there at 0..5: ${count.join(' ')}   standard (${STANDARD}): ${count[STANDARD]}${s.there ? '' : '   (no file: everything stays)'}${s.wrong.length ? `   ${s.wrong.length} MISTAKES` : ''}`;
  if (list) {
    const top = list === true ? MOST : list; say.push('', `number  id | asset | name | kg | x y z (lowest point) | w d h cm | carried by`);
    for (const t of [...T].sort((a, b) => a.key.localeCompare(b.key))) { const l = eff.get(t.key), b = c.box[t.key]; if (l > top) continue; say.push(`${l}${l !== own.get(t.key) ? `(${own.get(t.key)})` : ''}  ${t.key} | ${t.asset} | ${t.name} | ${t.mass} | ${((b[0] + b[3]) / 2).toFixed(2)} ${((b[1] + b[4]) / 2).toFixed(2)} ${b[2].toFixed(2)} | ${[0, 1, 2].map((k) => Math.round((b[k + 3] - b[k]) * 100)).join(' ')} | ${(c.carried[t.key] ?? []).map(([k, h]) => `${h} ${k}`).join(', ')}${t.behavior ? ` [${t.behavior}]` : ''}`); }
  }
  return { id, made: s.there ? made : { things: {}, all: T.length }, line: sum, say, room, eff, thing: n, count };
}

// ------------------------------------------------------------------ from above
/** Which triangles of a big mesh belong to things that are gone. */
function cutOf(from, eff, level) { if (!from.some(([id]) => eff.get(id) > level)) return null; const out = new Uint8Array(from.reduce((n, w) => n + w[1], 0)); let at = 0; for (const [id, n] of from) { if (eff.get(id) > level) out.fill(1, at, at + n); at += n; } return out; }
async function draw({ id, room, eff }, level, cut, was) {
  const sharp = createRequire(path.join(ROOT, 'app/package.json'))('sharp'), [lo, hi] = room.aabb, out = /^ext/.test(id), scale = Math.min(150, 1500 / Math.max(hi[0] - lo[0], hi[1] - lo[1])), W = Math.ceil((hi[0] - lo[0]) * scale), H = Math.ceil((hi[1] - lo[1]) * scale), top = out ? 1e9 : room.floor + cut;
  const Z = new Float32Array(W * H).fill(-1e9), whose = new Int32Array(W * H).fill(-1), shade = new Uint8Array(W * H), gone = new Float32Array(W * H).fill(-1e9), T = room.things, nr = new Map(T.map((t, i) => [t, i]));
  room.doc.nodes.forEach((n, i) => {
    if (n.mesh === undefined || /^col_/.test(n.name)) return; const t = room.of[i], left = t && eff.get(t.key) > level, melt = n.mesh !== undefined && room.doc.meshes[n.mesh].prims.some((p) => p.from) ? cutOf(room.doc.meshes[n.mesh].prims[0].from, eff, level) : null; if (left && !was) return; const mine = t ? nr.get(t) : -1;
    for (const { P, I, mat } of room.shapes(i)) {
      if (/glass|water|shadow|blocker/.test(mat)) continue;
      for (let k = 0; k < I.length; k += 3) {
        if (melt && melt[k / 3]) continue; const a = I[k] * 3, b = I[k + 1] * 3, c = I[k + 2] * 3; if (Math.max(P[a + 2], P[b + 2], P[c + 2]) > top) continue; const ax = (P[a] - lo[0]) * scale, ay = (hi[1] - P[a + 1]) * scale, bx = (P[b] - lo[0]) * scale, by = (hi[1] - P[b + 1]) * scale, cx = (P[c] - lo[0]) * scale, cy = (hi[1] - P[c + 1]) * scale, det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(det) < 1e-9) continue;
        const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1, tone = Math.max(0, Math.min(255, 120 + 100 * Math.abs(nz / l) + (30 * (nx - ny)) / l));
        for (let y = Math.max(0, Math.floor(Math.min(ay, by, cy))); y <= Math.min(H - 1, Math.max(ay, by, cy)); y++) for (let x = Math.max(0, Math.floor(Math.min(ax, bx, cx))); x <= Math.min(W - 1, Math.max(ax, bx, cx)); x++) {
          const px = x + 0.5 - ax, py = y + 0.5 - ay, u = (px * (cy - ay) - (cx - ax) * py) / det, v = ((bx - ax) * py - px * (by - ay)) / det; if (u < 0 || v < 0 || u + v > 1) continue; const z = P[a + 2] + u * uz + v * vz, o = y * W + x;
          if (left) { if (z > gone[o]) gone[o] = z; } else if (z > Z[o]) { Z[o] = z; whose[o] = mine; shade[o] = tone; }
        }
      }
    }
  });
  room.close(); const colours = [[236, 200, 120], [150, 205, 140], [120, 180, 235], [240, 150, 90], [235, 100, 100], [200, 100, 220]], pic = Buffer.alloc(W * H * 3), seen = new Map();
  for (let o = 0; o < W * H; o++) {
    const w = whose[o], dark = Z[o] < -1e8 ? 0 : (shade[o] / 255) * (0.55 + 0.45 * Math.min(1, Math.max(0, (Z[o] - room.floor) / (out ? 3 : cut)))), c = w >= 0 ? colours[eff.get(T[w].key)] : [225, 225, 225]; const red = gone[o] > Z[o] && gone[o] > -1e8 && ((o % W) + Math.floor(o / W)) % 6 < 2;
    for (let k = 0; k < 3; k++) pic[o * 3 + k] = red ? [220, 40, 40][k] : c[k] * dark; if (w >= 0) { const s = seen.get(w) ?? [0, 0, 0]; s[0]++; s[1] += o % W; s[2] += Math.floor(o / W); seen.set(w, s); }
  }
  const esc = (s) => s.replace(/[<&>]/g, ''), left = [...seen].filter(([, s]) => s[0] > 12).sort((a, b) => b[1][0] - a[1][0]), labels = left.slice(0, out ? 120 : 170).map(([w, s]) => `<text x="${(s[1] / s[0]).toFixed(0)}" y="${(s[2] / s[0] + 3).toFixed(0)}">${esc(T[w].key)}</text>`).join('');
  const bar = `<svg width="${W}" height="${H + 26}" xmlns="http://www.w3.org/2000/svg"><style>text{font:9px sans-serif;fill:#fff;stroke:#000;stroke-width:2px;paint-order:stroke;text-anchor:middle} .t{font-size:13px;text-anchor:start}</style>${labels}<text class="t" x="6" y="${H + 18}">${id}, level ${level}: ${T.filter((t) => eff.get(t.key) <= level).length} of ${T.length} loose things, ${left.length} of them seen from above${out ? '' : `, cut at ${cut} m`}. North is up. ${colours.map((c, i) => `<tspan style="fill:rgb(${c})">${i}</tspan>`).join(' ')}${was ? ' <tspan style="fill:#e33">gone</tspan>' : ''}</text></svg>`;
  const f = path.join(OUT, `${id}${level === STANDARD ? '' : `_${level}`}.png`); fs.mkdirSync(OUT, { recursive: true }); await sharp({ create: { width: W, height: H + 26, channels: 3, background: '#202020' } }).composite([{ input: pic, raw: { width: W, height: H, channels: 3 }, left: 0, top: 0 }, { input: Buffer.from(bar), left: 0, top: 0 }]).png().toFile(f); return path.relative(ROOT, f).replace(/\\/g, '/');
}

// ------------------------------------------------------------------
const all = [...new Set([...(fs.existsSync(SCENE) ? fs.readdirSync(SCENE) : []).filter((f) => /^[a-z]\w+\.json$/.test(f)).map((f) => f.slice(0, -5)), ...(fs.existsSync(SPEC) ? fs.readdirSync(SPEC) : []).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5))])].sort();
for (const w of wanted) if (!all.includes(w)) { console.log(`${w}: no such room. There are: ${all.join(' ')}`); process.exit(2); }
/** Changes when a room was assembled anew, or somebody wrote other numbers. Asks only for the date of the files. */
const signOf = (id) => [VERSION, ...[path.join(SCENE, `${id}.json`), path.join(SPEC, `${id}.json`), path.join(ROOT, 'spec/moves', `${id}.json`)].map((f) => { try { const s = fs.statSync(f); return `${s.size}.${Math.round(s.mtimeMs)}`; } catch { return '-'; } })].join(' ');
const fresh = (id) => { try { return read(path.join(OUT, `${id}.json`)).sign === signOf(id); } catch { return false; } };
const homes = new Map(); const some = wanted.length ? wanted : opt('new') ? all.filter((id) => !fresh(id)) : all, list = opt('list'), plan = !!opt('plan'), dry = !!opt('dry'), level = typeof opt('level') === 'number' ? opt('level') : STANDARD, cut = typeof opt('cut') === 'number' ? opt('cut') : 1.35; let bad = 0;
if (opt('new')) console.log(some.length ? `new or changed: ${some.join(' ')}` : 'nothing new');
for (const id of some) {
  const sign = signOf(id); let r; try { r = work(id, { full: wanted.length > 0, list, plan }); } catch (e) { console.log(`${id.padEnd(17)}COULD NOT BE READ (just being assembled?): ${e.message}. Its last numbers stay.`); bad = 1; continue; }
  if (r.room) for (const n of r.room.doc.nodes) if (n.extras?.id && n.parent === undefined) homes.set(n.extras.id, [...(homes.get(n.extras.id) ?? []), id]);
  console.log(r.line); const lost = opt('new') ? r.say.filter((x) => /^does not exist/.test(x)) : []; if (lost.length) console.log(`   ${lost.length} names are not in the layout any more (harmless; all of them: node cook/tools/tidy.mjs ${id})`);
  const loud = wanted.length ? r.say : r.say.filter((x) => !lost.includes(x)).filter((x) => /^does not exist|^in the air|^new in this|no whole number|cannot be read|means nothing/.test(x)); for (const x of loud) console.log(`   ${x}`); if (loud.some((x) => !opt('new') || !/^new in this/.test(x))) bad = 1;
  if (!dry && r.made) store(path.join(OUT, `${id}.json`), JSON.stringify({ ...r.made, sign })); if (plan && r.room) console.log(`   ${await draw(r, level, cut, !!opt('was'))}`);
}
if (!dry) {
  // Between the assembly and the pack step the app still has the room from before: then its old numbers stay beside the new ones, and the app takes those that fit (v).
  let was = {}, packed = new Map(); try { was = read(FILE).rooms ?? {}; } catch { /* first time */ } try { packed = new Map(read(path.join(ROOT, 'build/manifest.json')).rooms.map((r) => [r.id, r.v])); } catch { /* nothing packed */ }
  const before = (id, v) => { const p = packed.get(id); if (!p || !v || v === p) return null; for (const r of [was[id], was[id]?.before]) if (r?.v === p) { const { before: b, ...old } = r; void b; return old; } console.log(`${id}: the app still has an older assembly and nothing is known about it: until pack.mjs has run, things may be there that should be away`); return null; };
  const rooms = {}; for (const id of all) { try { const { sign, ...m } = read(path.join(OUT, `${id}.json`)); void sign; if (Object.keys(m.things).length || m.groups?.length || m.rest || m.cuts || m.cords || m.skins) { rooms[id] = m; const b = before(id, m.v); if (b) rooms[id] = { ...m, before: b }; } } catch { /* nothing known: everything stays */ } }
  store(FILE, `${JSON.stringify({ about: 'made by cook/tools/tidy.mjs from spec/tidy, read by app/src/world/tidy.js: from which untidiness level on a loose thing is there, 0 is left out', standard: STANDARD, rooms })}\n`);
}
for (const [k, l] of homes) if (l.length > 1) console.log(`one id in several rooms, the app finds only the first: ${k} in ${l.join(', ')}`);
if (opt('time')) console.log(`${Math.round(process.cpuUsage().user / 1000)} ms of the processor, ${Math.round(process.memoryUsage().rss / 1e6)} MB`);
process.exitCode = bad && wanted.length === 0 ? 1 : 0;
