// What sits inside another thing, what hangs in the air, what stands badly, what has no fixing: found in the real triangles of build/scene/<room>. And the cure without
// a new assembly: spec/moves/<room>.json becomes build/moves.json, which the app lays over the room (app/src/world/moves.js). How to use it: spec/moves/README.md
//   node cook/tools/clash.mjs <room> [--all] [--level 2] [--raw] [--dry] [--top 40] [--show id[,id]] [--plan] [--id part of a name]
//   node cook/tools/clash.mjs --moves          only puts all spec/moves together        --test   the made up cases        --all   the table of all rooms from what was found last
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { Soup, contacts, crossing, touching, WAYS } from './clash_core.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), SCENE = path.join(ROOT, 'build/scene'), SPEC = path.join(ROOT, 'spec/moves'), KEPT = path.join(ROOT, 'build/t/clash'), FILE = path.join(ROOT, 'build/moves.json');
const MM = 0.003, HEAVY = 3, SHADOW = 0.05;                 // metres: from here on it counts; kg: from here on the shadow is in the light map, and how far such a thing may be moved all the same
const args = process.argv.slice(2), VALUED = new Set(['level', 'top', 'show', 'id', 'mm', 'scene', 'spec']), opt = {}, wanted = [];
for (let i = 0; i < args.length; i++) { const a = args[i]; if (!a.startsWith('--')) { wanted.push(a); continue; } const k = a.slice(2); opt[k] = VALUED.has(k) ? args[++i] : true; }
/** --scene <folder>: rooms from somewhere else (a rehearsal of the assembly). What is found lies beside them, build/moves.json stays as it is. */
if (opt.scene) opt.dry = true;
const OUT = opt.scene ? path.join(path.resolve(opt.scene), 'clash') : KEPT;
const TIDY = opt.scene ? path.join(path.resolve(opt.scene), 'tidy') : path.join(ROOT, 'build/tidy'), TIDYALL = opt.scene ? path.join(TIDY, 'all_rooms.json') : path.join(ROOT, 'build/tidy.json');
const LEVEL = opt.all ? 5 : opt.level !== undefined ? +opt.level : 2, LIMIT = opt.mm ? +opt.mm / 1000 : MM;
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), maybe = (f) => { try { return read(f); } catch { return null; } };
const store = (f, text) => { fs.mkdirSync(path.dirname(f), { recursive: true }); const t = `${f}.${process.pid}.tmp`; fs.writeFileSync(t, text); for (let i = 0; i < 20; i++) { try { fs.renameSync(t, f); return; } catch { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 100); } } fs.copyFileSync(t, f); fs.unlinkSync(t); };
const mm = (v) => (v * 1000).toFixed(1), pt = (p) => p.map((v) => v.toFixed(2)).join(' ');

// ------------------------------------------------------------------ what a material is
const MATS = maybe(path.join(ROOT, 'build/materials.json')) ?? {}, HARD = 0, SOFT = 1, LEAF = 2, CLEAR = 3, NONE = 4, WET = 5;
const kindOf = (name) => { const t = MATS[name]?.type; if (/shell_blocker|^collider$|shadow/.test(name)) return NONE; if (/(^|_)ice(_|$)/.test(name)) return WET; if (t === 'glass' || /glass|_clear$|_film$/.test(name)) return CLEAR; if (t === 'foliage' || /leaf|leaves|petal|grass|moss|hedge/.test(name)) return LEAF; if (t === 'water' || /water|soil|earth|sand|snow|(^|_)ice(_|$)/.test(name)) return WET; if (t === 'fabric' || /fabric|linen|knit|yarn|rug|felt|cotton|wool|velvet|jersey|towel|cushion|pillow|blanket|foam|leather|plush|bedding|duvet|carpet|terry/.test(name)) return SOFT; return HARD; };

// ------------------------------------------------------------------ a room as it was assembled
const turn = (q, v) => { const [x, y, z, w] = q, [a, b, c] = v, tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx]; };
const times = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
/** Parts of the house itself: they are built into each other on purpose. */
const HOUSE = /^(shell|open_|win_|door_|static$|stair|rail|baseboard|crown|L_|traces_|colliders$)/;

/**
 * Bytes of a room file, by the megabyte. The file is open only while it is being read: an assembly that wants to put the room there anew fails on a file
 * that somebody has open (the dining room and the study were lost that way on 26 Dec, this tool had them open for minutes).
 */
const BLOCKS = new Map(), PART = 1 << 20;
function fetchBytes(file, was, o, n, id) { const fd = fs.openSync(file, 'r'); try { const now = fs.fstatSync(fd); if (now.size !== was.size || now.mtimeMs !== was.mtimeMs) throw new Error(`${id} was assembled anew while it was searched: start again`); const b = new Uint8Array(n); fs.readSync(fd, b, 0, n, o); return b; } finally { fs.closeSync(fd); } }
function bytesOf(file, was, o, n, id) {
  if (n >= PART) return fetchBytes(file, was, o, n, id).buffer; const out = new Uint8Array(n);
  for (let at = 0; at < n;) { const k = Math.floor((o + at) / PART), key = `${file} ${k}`, from = o + at - k * PART; let b = BLOCKS.get(key); if (b) BLOCKS.delete(key); else b = fetchBytes(file, was, k * PART, Math.min(PART, was.size - k * PART), id); BLOCKS.set(key, b); if (BLOCKS.size > 40) BLOCKS.delete(BLOCKS.keys().next().value); const m = Math.min(n - at, b.length - from); if (m <= 0) throw new Error(`${id}: its two files do not belong together`); out.set(b.subarray(from, from + m), at); at += m; }
  return out.buffer;
}

export class Room {
  constructor(id, doc, bytes) {
    this.id = id; this.doc = doc; this.bin = bytes; this.things = []; this.by = new Map(); const N = doc.nodes; this.at = []; this.of = []; const names = [], parts = new Map();
    const thing = (key, o) => { let t = this.by.get(key); if (t) return t; t = { key, room: id, node: -1, asset: '', name: '', mass: 1000, mat: '', loose: false, hang: false, up: null, meshes: [], melted: [], house: HOUSE.test(key), hs: {}, ...o }; this.by.set(key, t); this.things.push(t); return t; };
    N.forEach((n, i) => {
      const p = n.parent !== undefined ? this.at[n.parent] : null, t = n.t ?? [0, 0, 0], q = n.q ?? [0, 0, 0, 1], s = n.s ?? [1, 1, 1];
      this.at[i] = p ? { t: turn(p.q, t.map((v, k) => v * p.s[k])).map((v, k) => v + p.t[k]), q: times(p.q, q), s: s.map((v, k) => v * p.s[k]) } : { t, q, s };
      const e = n.extras ?? {}; let hs = {}; try { hs = e.hs ? JSON.parse(e.hs) : {}; } catch { /* the assembly reports it */ }
      const up = n.parent !== undefined ? this.of[n.parent] : null, base = n.parent !== undefined ? names[n.parent] : ''; names[i] = e.id ?? base; if (/^col_/.test(n.name) && !e.id) { this.of[i] = up; return; }
      if (hs.prop) { let key = e.id ?? (base ? `${base}/${n.name}` : n.name); if (this.by.has(key) && this.by.get(key).node >= 0) { const c = (parts.get(key) ?? 1) + 1; parts.set(key, c); key = `${key}~${c}`; } const o = thing(key); Object.assign(o, { node: i, asset: e.asset ?? up?.asset ?? '', name: hs.name ?? n.name, mass: hs.mass ?? 1, mat: hs.mat ?? '', loose: true, hang: !!hs.hang || !!hs.tether, up, hs, house: false }); this.of[i] = o; } else if (up && !(e.id && up.key === 'static')) { this.of[i] = up; } else if (n.name === 'static' || n.name === 'colliders') this.of[i] = null; else { const o = thing(e.id ?? n.name); if (o.node < 0) Object.assign(o, { node: i, asset: e.asset ?? '', name: hs.name ?? n.name, mat: hs.mat ?? '', hs }); this.of[i] = o; }
      if (n.mesh === undefined) return; const M = doc.meshes[n.mesh]; if (M.prims.some((x) => x.from)) { M.prims.forEach((x, k) => { let from = 0; for (const [key, count] of x.from ?? [[n.name, x.idx.n / 3]]) { const o = thing(key); o.melted.push([i, k, from, count, n.name]); from += count; } }); return; } (this.of[i] ?? thing(n.name)).meshes.push(i);
    });
    for (const t of this.things) t.box = this.about(t);
  }
  static load(id) {
    const f = path.join(opt.scene ?? SCENE, `${id}.json`), bin = f.replace(/json$/, 'bin'), was = fs.statSync(bin), st = fs.statSync(f), doc = read(f); if (was.mtimeMs > st.mtimeMs + 3000) throw new Error(`${id} is being assembled just now: try again in a minute`);
    const r = new Room(id, doc, (o, n) => bytesOf(bin, was, o, n, id)); r.stamp = `${st.size} ${Math.round(st.mtimeMs)}`; return r;
  }
  close() { for (const k of BLOCKS.keys()) if (k.startsWith(`${path.join(opt.scene ?? SCENE, this.id)}.bin `)) BLOCKS.delete(k); }
  read(d) { const b = this.bin(d.o, d.n * d.w * 4); return d.t === 'u32' ? new Uint32Array(b) : new Float32Array(b); }
  /** Rough box from the boxes of the meshes, without reading them. lo and hi of a mesh are in Blender axes, its corners in three axes. */
  about(t) {
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], add = (i, l, h) => { const w = this.at[i]; for (let c = 0; c < 8; c++) { const v = turn(w.q, [(c & 1 ? h : l)[0] * w.s[0], (c & 2 ? h : l)[2] * w.s[1], -(c & 4 ? h : l)[1] * w.s[2]]), b = [v[0] + w.t[0], -(v[2] + w.t[2]), v[1] + w.t[1]]; for (let a = 0; a < 3; a++) { if (b[a] < lo[a]) lo[a] = b[a]; if (b[a] > hi[a]) hi[a] = b[a]; } } };
    for (const i of t.meshes) for (const p of this.doc.meshes[this.doc.nodes[i].mesh].prims) if (p.lo) add(i, p.lo, p.hi); for (const [i, k] of t.melted) { const p = this.doc.meshes[this.doc.nodes[i].mesh].prims[k]; if (p.lo) add(i, p.lo, p.hi); } return { lo, hi };
  }
  /** All triangles of a thing, in Blender axes. What only casts shadows does not count. */
  soup(t) {
    if (t.soup) return t.soup; const jobs = []; let n = 0; for (const i of t.meshes) for (const p of this.doc.meshes[this.doc.nodes[i].mesh].prims) { const k = kindOf(p.mat); if (k !== NONE) { jobs.push([i, p, 0, p.idx.n / 3, k]); n += p.idx.n / 3; } } for (const [i, k, from, count] of t.melted) { const p = this.doc.meshes[this.doc.nodes[i].mesh].prims[k], kind = kindOf(p.mat); if (kind !== NONE) { jobs.push([i, p, from, count, kind]); n += count; } }
    const P = new Float32Array(n * 9), M = new Uint8Array(n); let o = 0, m = 0; const mv = t.pose;
    for (const [i, p, from, count, kind] of jobs) {
      const w = this.at[i], X = turn(w.q, [w.s[0], 0, 0]), Y = turn(w.q, [0, w.s[1], 0]), Z = turn(w.q, [0, 0, w.s[2]]), key = p.pos.o; let V = this.kept?.key === key ? this.kept.V : null; if (!V) { V = this.read(p.pos); this.kept = { key, V }; } let I = this.keptI?.key === p.idx.o ? this.keptI.I : null; if (!I) { I = this.read(p.idx); this.keptI = { key: p.idx.o, I }; } const flip = w.s[0] * w.s[1] * w.s[2] < 0;
      for (let k = from * 3; k < (from + count) * 3; k += 3) { for (let c = 0; c < 3; c++) { const v = I[k + (flip && c ? 3 - c : c)] * 3, a = V[v], b = V[v + 1], d = V[v + 2], x = X[0] * a + Y[0] * b + Z[0] * d + w.t[0], y = -(X[2] * a + Y[2] * b + Z[2] * d + w.t[2]), z = X[1] * a + Y[1] * b + Z[1] * d + w.t[1]; if (mv) { P[o++] = mv.c * x - mv.s * y + mv.T[0]; P[o++] = mv.s * x + mv.c * y + mv.T[1]; P[o++] = z + mv.T[2]; } else { P[o++] = x; P[o++] = y; P[o++] = z; } } M[m++] = kind; }
    }
    t.soup = new Soup(P, M); let soft = 0, leaf = 0, clear = 0; for (const k of M) { if (k === SOFT) soft++; else if (k === LEAF) leaf++; else if (k === CLEAR) clear++; } t.soft = /fabric|foam/.test(t.mat) || soft > 0.6 * n; t.leaf = leaf > 0.5 * n; t.clear = clear > 0.7 * n; if (n) t.box = { lo: t.soup.lo, hi: t.soup.hi }; return t.soup;
  }
  origin(t) { if (t.node < 0) { const b = t.box; return [(b.lo[0] + b.hi[0]) / 2, (b.lo[1] + b.hi[1]) / 2, b.lo[2]]; } const p = this.at[t.node].t; return [p[0], -p[2], p[1]]; }
}

// ------------------------------------------------------------------ spec/moves
/** Turn about the vertical by deg around p, then by. {c, s, T, deg} with x' = R x + T. */
const poseOf = (p, by, deg) => { const a = (deg * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a); return { c, s, deg, T: [p[0] - (c * p[0] - s * p[1]) + by[0], p[1] - (s * p[0] + c * p[1]) + by[1], by[2]] }; };
const after = (a, b) => (b ? { c: b.c * a.c - b.s * a.s, s: b.s * a.c + b.c * a.s, deg: a.deg + b.deg, T: [b.c * a.T[0] - b.s * a.T[1] + b.T[0], b.s * a.T[0] + b.c * a.T[1] + b.T[1], a.T[2] + b.T[2]] } : a);
/** The numbers people wrote, and what rides along. Gives poses to the things of the room and says what is wrong. */
export function applyMoves(room, level) {
  const f = path.join(opt.spec ?? SPEC, `${room.id}.json`), say = [], out = { moves: 0, hidden: 0 }; room.say = say; room.moved = new Map(); if (!fs.existsSync(f)) return out; let d; try { d = read(f); } catch (e) { say.push(`spec/moves/${room.id}.json cannot be read, nothing of it counts: ${e.message}`); return out; }
  for (const k of Object.keys(d)) if (!['note', 'moves', 'hide'].includes(k)) say.push(`"${k}" means nothing here (note, moves, hide)`);
  const mem = path.join(OUT, `moves_${room.id}.json`), was = maybe(mem) ?? maybe(path.join(KEPT, `moves_${room.id}.json`)) ?? {}, now = {}, list = [];
  for (const [key, m] of Object.entries(d.moves ?? {})) {
    const t = room.by.get(key); if (!t) { say.push(`does not exist: ${key}`); continue; } const by = m.by ?? [0, 0, 0], deg = m.turn ?? 0; if (!Array.isArray(by) || by.length !== 3 || ![...by, deg].every(Number.isFinite)) { say.push(`${key}: "by" must be three numbers in metres, "turn" a number of degrees`); continue; }
    const at = room.origin(t).map((v) => +v.toFixed(5)), sign = `${by} ${deg}`, old = was[key]; now[key] = old?.sign === sign ? old : { sign, at }; if (Math.hypot(...at.map((v, k) => v - now[key].at[k])) > 0.0008) { say.push(`the layout has changed since, this entry does nothing any more, take it out: ${key}`); continue; }
    const far = Math.hypot(...by); if (t.house) say.push(`part of the house, cannot be moved: ${key}`); if (t.house) continue; if ((!t.loose && (t.meshes.length || t.melted.length)) || (t.loose && t.mass >= HEAVY)) { if (far > SHADOW + 1e-6 || (Math.abs(deg) > 3 && !t.loose)) say.push(`TOO FAR, its shadow is baked (${(far * 100).toFixed(1)} cm, ${deg} degrees; at most ${SHADOW * 100} cm, 3 degrees): ${key} belongs into the layout. It is moved all the same`); }
    list.push([t, by, deg, !!m.alone]);
  }
  // what stands on it goes along, and what stands on that
  const T = room.things.filter((t) => !t.gone), rides = (t) => { room.soup(t); return T.filter((o) => o !== t && o.loose && o.up !== t && o.box.lo[0] < t.box.hi[0] && o.box.hi[0] > t.box.lo[0] && o.box.lo[1] < t.box.hi[1] && o.box.hi[1] > t.box.lo[1] && o.box.lo[2] < t.box.hi[2] + 0.03 && o.box.hi[2] > t.box.lo[2] && holdsUp(room, t, o)); };
  const memo = path.join(OUT, `poses_${room.id}.json`), sig = `2 ${room.stamp} ${JSON.stringify(list.map(([t, ...x]) => [t.key, ...x]))}`, before = room.stamp && list.length ? maybe(memo) : null;
  if (before?.sig === sig) for (const [key, p] of before.poses) room.moved.set(room.by.get(key), p); else {
    const riders = new Map(), found = (t) => { let r = riders.get(t); if (!r) riders.set(t, (r = rides(t))); return r; }, own = new Map(list.map(([t, by, deg]) => [t, poseOf(room.origin(t), by, deg)])), total = new Map();
    for (const [t, , , alone] of list) { const seen = new Set([t]), go = (x) => { if (alone && x === t) return; for (const r of [...found(x), ...room.things.filter((o) => o.up === x)]) if (!seen.has(r)) { seen.add(r); go(r); } }; go(t); for (const x of seen) { const l = total.get(x) ?? []; l.push(t); total.set(x, l); } }
    for (const [t, l] of total) { let p = null; for (const k of l.filter((x) => x !== t)) p = after(own.get(k), p); if (own.has(t)) p = p ? after(own.get(t), p) : own.get(t); room.moved.set(t, p); }
    if (room.stamp && list.length) store(memo, JSON.stringify({ sig, poses: [...room.moved].map(([t, p]) => [t.key, p]) }));
  }
  for (const t of room.things) t.soup = null; for (const [t, p] of room.moved) { t.pose = p; const b = t.box, c = []; for (const x of [b.lo[0], b.hi[0]]) for (const y of [b.lo[1], b.hi[1]]) c.push([p.c * x - p.s * y + p.T[0], p.s * x + p.c * y + p.T[1]]); t.box = { lo: [Math.min(...c.map((v) => v[0])), Math.min(...c.map((v) => v[1])), b.lo[2] + p.T[2]], hi: [Math.max(...c.map((v) => v[0])), Math.max(...c.map((v) => v[1])), b.hi[2] + p.T[2]] }; out.moves++; }
  room.hidden = []; for (const key of d.hide ?? []) { const t = room.by.get(key); if (!t) { say.push(`does not exist: ${key} (hide)`); continue; } if (t.house) { say.push(`part of the house, cannot be hidden: ${key}`); continue; } if (!t.loose || t.mass >= HEAVY) say.push(`hidden, but its shadow stays until the next light calculation: ${key}`); t.gone = true; room.hidden.push(t); for (const o of room.things) if (o.up === t) o.gone = true; }
  room.written = now; if (level !== null) store(mem, JSON.stringify(now)); return out;
}
/** Does t hold o from below? Asked with the places of o that are low, as they were assembled. */
function holdsUp(room, t, o) { const A = room.soup(o), B = room.soup(t); if (!A.n || !B.n) return false; const low = feet(A, 7); let n = 0; for (const p of low) { const h = B.drop(p[0], p[1], p[2] + 0.012, 0.024); if (h) n++; } return n >= Math.max(1, low.length * 0.2); }

/** Boxes round the triangles of a melted thing in one mesh, so that the app finds them again, and the middles of the triangles of others that lie in these boxes all the same. In three axes. */
function boxesOf(room, [i, k, from, count, name], key) {
  let w, V, I; const tri = (q) => { const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], m = [0, 0, 0]; for (let c = 0; c < 3; c++) { const o = I[q + c] * 3, v = turn(w.q, [V[o] * w.s[0], V[o + 1] * w.s[1], V[o + 2] * w.s[2]]); for (let a = 0; a < 3; a++) { const x = v[a] + w.t[a]; if (x < b[a]) b[a] = x; if (x > b[a + 3]) b[a + 3] = x; m[a] += x / 3; } } b.push(m); return b; }, own = [], others = [], E = 0.002, but = [], mid = (t) => t[6];
  // the app looks at every list of triangles under this name: whatever is in them and not of this thing is of others
  room.doc.nodes.forEach((n, i2) => { if (n.name !== name || n.mesh === undefined) return; room.doc.meshes[n.mesh].prims.forEach((p, k2) => { w = room.at[i2]; V = room.read(p.pos); I = room.read(p.idx); let q = 0; for (const [id, many] of p.from ?? [['', p.idx.n / 3]]) { const mine = i2 === i && k2 === k && q === from; for (const end = q + many; q < end; q++) if (mine || id !== key) (mine ? own : others).push(tri(q * 3)); } }); }); void count;
  const around = (l) => l.reduce((b, t) => b.map((v, a) => (a < 3 ? Math.min(v, t[a]) : Math.max(v, t[a]))), [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]), within = (t, b) => b.every((v, a) => (a < 3 ? t[a] > v - E : t[a] < v + E)), touch = (t, b) => t[0] < b[3] + E && t[1] < b[4] + E && t[2] < b[5] + E && t[3] > b[0] - E && t[4] > b[1] - E && t[5] > b[2] - E, out = []; let took = 0;
  const split = (l, near, deep) => { const b = around(l), close = near.filter((t) => touch(t, b)), bad = close.filter((t) => within(t, b)); if (bad.length <= 2 || deep > 7 || l.length < 2) { out.push(...b.map((v) => +v.toFixed(4))); for (const t of bad) { but.push(...mid(t).map((v) => +v.toFixed(4))); if (l.some((o) => Math.hypot(...mid(o).map((v, a) => v - mid(t)[a])) < 0.002)) took++; } return; } const a = [0, 1, 2].reduce((m, x) => (b[x + 3] - b[x] > b[m + 3] - b[m] ? x : m), 0); l.sort((x, y) => x[a] + x[a + 3] - y[a] - y[a + 3]); const h = l.length >> 1; split(l.slice(0, h), close, deep + 1); split(l.slice(h), close, deep + 1); }; if (own.length) split(own, others, 0); return [out, took, but];
}
/** What the app gets for a room, in three axes: {hash, moves: [[id, [x, y, z] where it was, degrees, [tx, ty, tz]], ...], melted: {mesh: [[id, degrees, T, boxes, middles of triangles that are not of it], ...]}, hide: [[id, [x, y, z]], ...], cuts: {mesh: [[id, boxes, middles], ...]}} */
export function madeOf(room) {
  const r = (v) => +v.toFixed(5), three = (p) => [r(p[0]), r(p[2]), r(-p[1])], made = { hash: room.doc.hash, moves: [], hide: [] };
  for (const [t, p] of room.moved) { if (t.up && !t.melted.length && JSON.stringify(room.moved.get(t.up)) === JSON.stringify(p)) continue; if (t.node < 0) { room.say.push(`has no node of its own, the app cannot move it: ${t.key}`); continue; } made.moves.push([t.key, three(room.origin(t)), r(p.deg), three(p.T)]); for (const m of t.melted) { const [boxes, took, but] = boxesOf(room, m, t.key); if (took) room.say.push(`${took} triangles lie exactly on those of something else: ${t.key} (${m[4]})`); ((made.melted ??= {})[m[4]] ??= []).push([t.key, r(p.deg), three(p.T), boxes, ...(but.length ? [but] : [])]); } }
  for (const t of room.hidden ?? []) { if (t.node < 0) { room.say.push(`has no node of its own, the app cannot hide it: ${t.key}`); continue; } made.hide.push([t.key, three(room.origin(t))]); for (const m of t.melted) { const [boxes, took, but] = boxesOf(room, m, t.key); if (took) room.say.push(`${took} triangles lie exactly on those of something else: ${t.key} (${m[4]})`); ((made.cuts ??= {})[m[4]] ??= []).push([t.key, boxes, ...(but.length ? [but] : [])]); } }
  return made.moves.length || made.melted || made.hide.length ? made : null;
}
/** Which assembly of each room the app shows: {room: hash of its scene}. */
const shown = () => Object.fromEntries((maybe(path.join(ROOT, 'build/manifest.json'))?.rooms ?? []).map((r) => [r.id, r.v]));
/**
 * One room of build/moves.json anew, the others stay. Between an assembly and the moment the app shows it there are two rooms of one name: the file keeps
 * what was made for the one still on show (older), and the app takes the part that belongs to what it loads.
 */
function writeMoves(rooms) {
  const now = shown(), mark = (id) => path.join(OUT, `made_${id}.json`), was = (id) => path.join(OUT, `shown_${id}.json`);
  const put = (id, hash, made) => { const old = maybe(mark(id)); if (old?.hash && old.hash !== hash && old.hash === now[id]) store(was(id), JSON.stringify(old)); store(mark(id), JSON.stringify(made ?? { hash, moves: [], hide: [] })); };
  for (const [id, hash, made] of rooms) put(id, hash, made); const lock = `${FILE}.lock`, nap = (t) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, t);
  for (let i = 0; i < 300; i++) { try { fs.mkdirSync(lock); break; } catch { let age = 0; try { age = Date.now() - fs.statSync(lock).mtimeMs; } catch { /* just gone */ } if (age > 20000) { try { fs.rmdirSync(lock); } catch { /* somebody else did */ } } nap(100); } }
  // every room from what was made for it last, so that two who write at the same time lose nothing
  const old = maybe(FILE)?.rooms ?? {}, all = {}, older = {}; for (const id of roomsThere()) { if (!fs.existsSync(path.join(opt.spec ?? SPEC, `${id}.json`))) continue; const f = mark(id), made = fs.existsSync(f) ? maybe(f) : old[id], prior = maybe(was(id)); if (made) all[id] = made; if (made && prior && prior.hash !== made.hash && prior.hash === now[id]) older[id] = prior; }
  try { store(FILE, `${JSON.stringify({ about: 'made by cook/tools/clash.mjs from spec/moves, read by app/src/world/moves.js; places in three axes', rooms: all, ...(Object.keys(older).length ? { older } : {}) })}\n`); } finally { try { fs.rmdirSync(lock); } catch { /* gone */ } }
}

/** Rooms with a spec/moves whose part was made for an earlier assembly: [[id, hash, made], ...]. Whoever runs the tool after an assembly brings them up to date. */
function lateOnes(but) {
  const out = []; for (const id of roomsThere()) { if (but.includes(id) || !fs.existsSync(path.join(opt.spec ?? SPEC, `${id}.json`))) continue; const h = headOf(id)?.[2], made = maybe(path.join(OUT, `made_${id}.json`)); if (!h || made?.hash === h) continue; try { const r = open(id); out.push([id, r.doc.hash, madeOf(r)]); r.close(); console.log(`   ${id} was assembled since: its moves are made anew too`); for (const s of r.say) console.log(`      ${s}`); } catch (e) { console.log(`   ${id} cannot be read now, its moves stay as they are: ${e.message}`); } } return out;
}

// ------------------------------------------------------------------ places to ask at
/** The lowest places of the underside: a grid over the foot (corners alone miss the middle of a book) and low corners. */
function feet(S, cells = 14, deep = 0.005) {
  if (S.feet?.cells === cells && S.feet.deep === deep) return S.feet.list; const { lo, hi } = S, list = []; S.tree();
  for (let y = 0; y < cells; y++) for (let x = 0; x < cells; x++) { const px = lo[0] + ((x + 0.5) / cells) * (hi[0] - lo[0]), py = lo[1] + ((y + 0.5) / cells) * (hi[1] - lo[1]), h = S.first(px, py, lo[2] - 0.01, [0.00013, 0.00017, 1], deep + 0.01); if (h) list.push([px, py, lo[2] - 0.01 + h.t]); }
  S.area = list.length; let n = 0; const low = []; S.within([lo[0], lo[1], lo[2]], [hi[0], hi[1], lo[2] + deep], (i) => { for (let c = 0; c < 9; c += 3) if (S.P[i * 9 + c + 2] < lo[2] + deep * 0.6) low.push([S.P[i * 9 + c], S.P[i * 9 + c + 1], S.P[i * 9 + c + 2]]); }); const step = Math.max(1, Math.floor(low.length / 60)); for (let i = 0; i < low.length; i += step, n++) list.push(low[i]); S.feet = { cells, deep, list }; return list;
}
/** Corners of A in a box, and places in the big triangles that go through B. */
function samples(A, cut, lo, hi) {
  const out = []; let all = 0; A.within(lo, hi, () => { all++; }); const step = Math.max(1, Math.floor(all / 130)); let k = 0; const inBox = (p) => p[0] >= lo[0] && p[1] >= lo[1] && p[2] >= lo[2] && p[0] <= hi[0] && p[1] <= hi[1] && p[2] <= hi[2];
  A.within(lo, hi, (i) => { if (k++ % step) return; for (let c = 0; c < 9; c += 3) { const p = [A.P[i * 9 + c], A.P[i * 9 + c + 1], A.P[i * 9 + c + 2]]; if (inBox(p)) out.push(p); } });
  const each = Math.max(2, Math.floor(260 / cut.size)); let done = 0; const skip = Math.max(1, Math.floor(cut.size / 130)); k = 0;
  for (const [i, pts] of cut) { if (k++ % skip) continue; if (done++ > 140) break; const n = pts.length / 3; for (let c = 0; c < 9; c += 3) { const p = [A.P[i * 9 + c], A.P[i * 9 + c + 1], A.P[i * 9 + c + 2]]; if (inBox(p)) out.push(p); } for (let s = 0; s < Math.min(each, n * n); s++) { const a = ((s * 7) % n) * 3, b = ((s * 5 + (n >> 1) + Math.floor(s / n)) % n) * 3, f = 0.5 - 0.3 * ((s % 5) / 5); out.push([0, 1, 2].map((x) => pts[a + x] * f + pts[b + x] * (1 - f))); } }
  return out;
}

// ------------------------------------------------------------------ (a) inside each other
/** How deep A and B are in each other: {deep, at, n, spread, way: the shortest way out for A, soft} or null. */
export function depth(A, B, houseB = false, houseA = false, cabin = false) {
  if (!houseA && !houseB && A.n === B.n && [0, 1, 2].every((a) => Math.abs(A.lo[a] - B.lo[a]) < 2e-4 && Math.abs(A.hi[a] - B.hi[a]) < 2e-4)) { const s = A.hi.map((v, a) => v - A.lo[a]), at = [(A.lo[0] + A.hi[0]) / 2, (A.lo[1] + A.hi[1]) / 2, A.hi[2]]; return { deep: Math.min(...s), at, way: [0, 0, s[2]], n: 0, spread: Math.hypot(...s), whole: true, twin: true, places: [at], a: A.M?.[0] ?? 0, b: B.M?.[0] ?? 0 }; }      // twins
  const x = crossing(A, B), lo = [0, 1, 2].map((a) => Math.max(A.lo[a], B.lo[a]) - 0.0005), hi = [0, 1, 2].map((a) => Math.min(A.hi[a], B.hi[a]) + 0.0005); if (!x && (houseA || houseB)) return null; if (lo.some((v, a) => v > hi[a])) return null;
  if (!x) { const inside = (S, T) => { if (S.lo.some((v, a) => v < T.lo[a] - 0.0005) || S.hi.some((v, a) => v > T.hi[a] + 0.0005)) return false; const p = [S.P[0], S.P[1], S.P[2]], q = [S.P[(S.n - 1) * 9], S.P[(S.n - 1) * 9 + 1], S.P[(S.n - 1) * 9 + 2]]; const deepIn = (v) => { const c = T.closest(v, 1); return (!c || c.dot < 0) && T.holds(v); }; return deepIn(p) && deepIn(q); }; if (!inside(A, B) && !inside(B, A)) return null; }
  let best = null; const look = (S, cut, T, houseT, sign) => { for (const p of samples(S, cut, lo, hi)) { const c = T.closest(p, 0.6); if (!c || c.d <= (best?.deep ?? 0.0004)) continue; if (!(houseT ? T.behind(p, c) : T.holds(p) && (c.dot <= 0 || (!cabin && T.inside(p))))) continue; best = { deep: c.d, at: p, way: [c.x - p[0], c.y - p[1], c.z - p[2]].map((v) => v * sign) }; } };
  look(A, x?.a ?? new Map(), B, houseB, 1); look(B, x?.b ?? new Map(), A, houseA, -1);
  // faces in the same planes: every corner lies ON the other one. Ask in the middle of what both have
  if (!best && !houseA && !houseB && !cabin && lo.every((v, a) => hi[a] - v > LIMIT + 0.001)) for (const f of [0.5, 0.3, 0.7]) for (const g of [0.5, 0.25, 0.75]) { if (best) break; const p = [lo[0] + f * (hi[0] - lo[0]), lo[1] + g * (hi[1] - lo[1]), (lo[2] + hi[2]) / 2]; if (!B.holds(p) || !A.holds(p) || [A, B].some((S) => (S.closest(p)?.dot ?? 1) > 0)) continue; const w = hi.map((v, a) => v - lo[a]), a = w.indexOf(Math.min(...w)); best = { deep: w[a], at: p, way: [0, 1, 2].map((k) => (k === a ? (A.lo[a] + A.hi[a] < B.lo[a] + B.hi[a] ? -w[a] : w[a]) : 0)) }; }
  if (!best) return null;
  let lx = [1e9, 1e9, 1e9], hx = [-1e9, -1e9, -1e9]; if (x) for (let i = 0; i < x.points.length; i++) { const a = i % 3; if (x.points[i] < lx[a]) lx[a] = x.points[i]; if (x.points[i] > hx[a]) hx[a] = x.points[i]; } else { lx = lo; hx = hi; }
  const kinds = [0, 0, 0, 0, 0, 0], kb = [0, 0, 0, 0, 0, 0]; if (x) { for (const i of x.a.keys()) kinds[A.M?.[i] ?? 0]++; for (const j of x.b.keys()) kb[B.M?.[j] ?? 0]++; } const most = (k) => k.indexOf(Math.max(...k));
  const places = []; if (x) for (let i = 0, step = Math.max(1, Math.floor(x.points.length / 3 / 7)) * 3; i < x.points.length && places.length < 7; i += step) places.push([x.points[i], x.points[i + 1], x.points[i + 2]]); else places.push(best.at);
  return { ...best, n: x?.n ?? 0, spread: Math.hypot(...hx.map((v, a) => v - lx[a])), whole: !x, places, a: x ? most(kinds) : A.M?.[0] ?? 0, b: x ? most(kb) : B.M?.[0] ?? 0 };
}
/** How deep is still right for these two, in metres. */
function allowed(A, B, r) {
  const own = A.up === B || B.up === A; if (own && r.whole) return 1; if (own) return r.a === SOFT || r.b === SOFT || A.soft || B.soft ? 0.05 : 0.004; if (A.up && A.up === B.up && A.soft && B.soft) return 0.04; const a = A.soft ? SOFT : r.a, b = B.soft ? SOFT : r.b;
  if (GROUND.test(`${B.asset} ${B.key}`)) return 0.25; if (a === WET || b === WET) return 0.03;                                                     // a stem in the earth
  if (a === SOFT && b === SOFT) return 0.02; if (a === SOFT || b === SOFT) return r.way && Math.abs(r.way[2]) > 0.7 * r.deep ? 0.012 : 0.006; if (a === LEAF || b === LEAF) return 0.012;
  if (/food/.test(A.mat) && /food|ceramic|glass|wood|metal/.test(B.mat)) return 0.005; if (/food/.test(B.mat) && /food|ceramic|glass|wood|metal/.test(A.mat)) return 0.005; return LIMIT;
}
/** Made of pieces that need not touch: slats on cords, patches of a lawn, leaves. */
const LOOSE = /blind|lawn|litter|site_|homes\/|street/;
/** Closed all round, but one sits in it: only what is behind the nearest surface counts. */
const CABIN = /car_(suv|sedan)|_van$|truck/;
/** What one plants or drives something into. */
const GROUND = /\/lawn|green\/bed|litter/;
/** What holds by a point, a magnet or glue. */
const STUCK = /dart|push_?pin|magnet|sticker|decal|clip/;
/** Fixed things that are let into the wall, the floor or the furniture on purpose: a switch, a tap, a rod, a fitted cupboard. */
const FITTED = /outlet|switch|socket|sconce|lamp|light|pendant|chandelier|vent|grille|detector|thermostat|hook|rod|curtain|blind|shade|faucet|tap|sink|basin|toilet|tub|shower|drain|cabinet|counter|island|built_in|fireplace|hood|range|oven|dishwasher|fridge|microwave|mirror|picture|frame|shelf|shelves|rail|stair|door|window|gutter|downspout|pipe|column|beam|fence|post|gate|roof|chimney|porch|deck|terrace|patio|path|drive|curb|road|lawn|bed_|tree|hedge|bush|shrub|vanity|wardrobe|closet|panel|wainscot|tile|register|plug|charger|cord|cable|tv|hydrant|mailbox|meter|bracket|knocker|bell|sign|number/;

// ------------------------------------------------------------------ (b) in the air, (c) badly placed
function footing(t, near, soup, enough = false, deep = 0.005) {
  const S = soup(t), low = feet(S, 14, deep), G = []; let least = Infinity, on = null, at = null; const held = new Map(); near.sort((a, b) => b.box.hi[2] - a.box.hi[2]);
  for (const p of low) { let top = null, whose = null; for (const o of near) { if (top !== null && o.box.hi[2] <= top) break; if (p[0] < o.box.lo[0] || p[0] > o.box.hi[0] || p[1] < o.box.lo[1] || p[1] > o.box.hi[1] || o.box.lo[2] > p[2] + 0.012) continue; const h = soup(o).drop(p[0], p[1], p[2] + 0.012, top === null ? 3.5 : p[2] + 0.012 - top); if (h && (top === null || p[2] + 0.012 - h.t > top)) { top = p[2] + 0.012 - h.t; whose = o; } } const g = top === null ? Infinity : p[2] - top; G.push(g); if (g < least) { least = g; on = whose; at = p; } if (g <= LIMIT && whose) held.set(whose, (held.get(whose) ?? 0) + 1); if (enough && g <= LIMIT) break; }
  return { low, G, least, on, at, held };
}
/** Is the middle of the thing over the hull of the places that carry it? Distance outside of it, 0 when it is inside. */
function hullOf(points) { const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), half = (l) => { const h = []; for (const q of l) { while (h.length > 1 && cr(h[h.length - 2], h[h.length - 1], q) <= 0) h.pop(); h.push(q); } h.pop(); return h; }; return [...half(p), ...half(p.reverse())]; }
const areaOf = (H) => { let a = 0; for (let i = 0; i < H.length; i++) { const p = H[i], q = H[(i + 1) % H.length]; a += p[0] * q[1] - q[0] * p[1]; } return Math.abs(a) / 2; };
function outside(points, c, H = null) {
  if (points.length < 2) return points.length ? Math.hypot(points[0][0] - c[0], points[0][1] - c[1]) : Infinity; H ??= hullOf(points); let d = -Infinity, near = Infinity;
  for (let i = 0; i < H.length; i++) { const a = H[i], b = H[(i + 1) % H.length], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1e-9; d = Math.max(d, (dx * (a[1] - c[1]) - dy * (a[0] - c[0])) / l); const s = Math.max(0, Math.min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / (l * l))); near = Math.min(near, Math.hypot(a[0] + dx * s - c[0], a[1] + dy * s - c[1])); } return H.length > 2 && d <= 0 ? 0 : near;
}
const middle = (S) => { let A = 0, x = 0, y = 0; for (let i = 0; i < S.n; i++) { const o = i * 9, P = S.P, ax = P[o + 3] - P[o], ay = P[o + 4] - P[o + 1], az = P[o + 5] - P[o + 2], bx = P[o + 6] - P[o], by = P[o + 7] - P[o + 1], bz = P[o + 8] - P[o + 2], a = Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx); A += a; x += (a * (P[o] + P[o + 3] + P[o + 6])) / 3; y += (a * (P[o + 1] + P[o + 4] + P[o + 7])) / 3; } return [x / (A || 1), y / (A || 1)]; };
const tilt = (room, t) => { if (t.node < 0) return 0; const q = room.at[t.node].q, up = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].map((v) => Math.abs(turn(q, v)[1])); return (Math.acos(Math.min(1, Math.max(...up))) * 180) / Math.PI; };

/** The parts of a thing that hang together (nearer than 2 mm), biggest first: [{n, lo, hi, soup}]. Only for things that are not too large. */
function islands(S) {
  const n = S.n; if (n > 40000 || n < 2) return []; const at = new Map(), up = new Int32Array(n).map((_, i) => i), root = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < n; i++) for (let c = 0; c < 9; c += 3) { const k = (Math.round((S.P[i * 9 + c] - S.lo[0]) * 5000) * 131072 + Math.round((S.P[i * 9 + c + 1] - S.lo[1]) * 5000)) * 131072 + Math.round((S.P[i * 9 + c + 2] - S.lo[2]) * 5000), o = at.get(k); if (o === undefined) at.set(k, i); else up[root(i)] = root(o); }
  const sets = new Map(); for (let i = 0; i < n; i++) { const r = root(i); let l = sets.get(r); if (!l) sets.set(r, (l = [])); l.push(i); } if (sets.size > 400 || sets.size < 2) return [];
  let L = [...sets.values()].map((l) => { const P = new Float32Array(l.length * 9); l.forEach((i, k) => P.set(S.P.subarray(i * 9, i * 9 + 9), k * 9)); return new Soup(P, null); }); const N = L.length, g = L.map((_, i) => i), top = (i) => { while (g[i] !== i) i = g[i] = g[g[i]]; return i; };
  for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) { if (top(i) === top(j)) continue; const a = L[i], b = L[j]; if (a.lo.some((v, k) => v > b.hi[k] + 0.002) || b.lo.some((v, k) => v > a.hi[k] + 0.002)) continue; if (touching(a, b, 0.002, true) || a.holds([b.P[0], b.P[1], b.P[2]]) || b.holds([a.P[0], a.P[1], a.P[2]])) g[top(i)] = top(j); }
  const by = new Map(); L.forEach((s, i) => { const r = top(i); let l = by.get(r); if (!l) by.set(r, (l = [])); l.push(s); }); if (by.size < 2) return []; L = [...by.values()].map((l) => { const P = new Float32Array(l.reduce((m, s) => m + s.P.length, 0)); let o = 0; for (const s of l) { P.set(s.P, o); o += s.P.length; } return new Soup(P, null); }); return L.sort((a, b) => b.n - a.n);
}

// ------------------------------------------------------------------ how much one sees of a place
/** From how many of 28 places around (0.7 and 1.8 m away, eyes at 1.6 m above the floor there, and a bit above the thing itself) one looks at it freely, 0 to 1. */
function sight(P, T, soup, floor) {
  let n = 0, free = 0; const eyes = []; for (let k = 0; k < 14; k++) { const a = (k / 14) * 2 * Math.PI + 0.1; for (const d of [0.7, 1.8]) eyes.push([P[0] + Math.cos(a) * d, P[1] + Math.sin(a) * d, Math.max(floor + 1.55, P[2] + 0.12)]); }
  for (const e of eyes) { const v = [P[0] - e[0], P[1] - e[1], P[2] - e[2]], l = Math.hypot(...v), d = v.map((x) => x / l || 1e-6); let open = true; n++;
    for (const t of T) { const b = t.box; let t0 = 0, t1 = l; for (let a = 0; a < 3; a++) { const i = 1 / d[a], u = (b.lo[a] - e[a]) * i, w = (b.hi[a] - e[a]) * i; t0 = Math.max(t0, Math.min(u, w)); t1 = Math.min(t1, Math.max(u, w)); } if (t0 > t1) continue; const S = soup(t); let hit = false; S.ray(e[0], e[1], e[2], d[0], d[1], d[2], l - 0.01, (s, i) => { if (S.M?.[i] === CLEAR) return undefined; hit = true; return 0; }); if (hit) { open = false; break; } }
    if (open) free++; }
  return free / n;
}

// ------------------------------------------------------------------ one room, everything
export function examine(room, others, { level = 2, numbers = null, look = false } = {}) {
  const num = (t) => { if (!t.loose) return numbers?.fixed?.[t.key] ?? 0; return numbers?.things?.[t.key] ?? (t.key.includes('~') ? numbers?.things?.[t.key.split('~')[0]] : undefined) ?? 0; }, soup = (t) => t.home.soup(t);
  const mine = room.things.filter((t) => !t.gone && num(t) <= level); for (const t of mine) t.home = room; const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const t of mine) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], t.box.lo[a]); hi[a] = Math.max(hi[a], t.box.hi[a]); }
  const guests = []; for (const o of others) { const nr = o.numbers; for (const t of o.things) { if (t.gone || (t.loose ? (nr?.things?.[t.key] ?? 0) : (nr?.fixed?.[t.key] ?? 0)) > level) continue; if (t.box.lo.some((v, a) => v > hi[a] + 0.02) || t.box.hi.some((v, a) => v < lo[a] - 0.02)) continue; t.home = o; t.guest = true; guests.push(t); } }
  const solid = (t) => t.meshes.length || t.melted.length, M = mine.filter((t) => solid(t) && soup(t).n), G = guests.filter((t) => solid(t) && soup(t).n), T = [...M, ...G].filter((t) => !/^traces_/.test(t.key)), floor = room.floor;
  const meets = (a, b, e, down = 0) => !(a.box.lo[0] > b.box.hi[0] + e || a.box.lo[1] > b.box.hi[1] + e || a.box.lo[2] > b.box.hi[2] + e + down || a.box.hi[0] < b.box.lo[0] - e || a.box.hi[1] < b.box.lo[1] - e || a.box.hi[2] < b.box.lo[2] - e);
  const label = (t) => `${t.guest ? `${t.room}:` : ''}${t.key}`, info = (t) => ({ id: label(t), asset: t.asset, name: t.name, loose: t.loose, kg: t.loose ? t.mass : undefined }), res = { inside: [], built: [], air: [], side: [], stands: [], parts: [], fine: 0, T }; if (look) return res;
  const things = M.filter((t) => !/^traces_/.test(t.key)); T.sort((a, b) => a.box.lo[0] - b.box.lo[0]);
  // (a)
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
    const a = T[i], b = T[j]; if (b.box.lo[0] > a.box.hi[0]) break; if ((a.guest && b.guest) || (a.house && b.house) || !meets(a, b, -0.0005)) continue; if (!a.loose && !b.loose && ((a.leaf || GROUND.test(`${a.asset} ${a.key}`)) && (b.leaf || b.house || GROUND.test(`${b.asset} ${b.key}`)) || (a.house && GROUND.test(`${b.asset} ${b.key}`)))) continue; const [s, l] = a.house || (!b.house && (b.loose ? !a.loose || a.mass > b.mass : false)) ? [b, a] : [a, b]; if (s.key.split('/')[0] === l.key.split('/')[0] && s.up !== l && l.up !== s && !(s.loose && l.loose)) continue;      // shrubs grow into each other and out of the bed
    const r = depth(soup(s), soup(l), l.house, s.house, CABIN.test(l.asset) || CABIN.test(s.asset)); if (!r) continue; const may = allowed(s, l, r), good = r.deep <= may; if (r.deep <= LIMIT) continue; if (r.b === WET || GROUND.test(`${l.asset} ${l.key}`)) s.stuck = true; if (r.a === WET) l.stuck = true; const e = { mm: +(r.deep * 1000).toFixed(1), may: +(may * 1000).toFixed(1), at: r.at.map((v) => +v.toFixed(3)), a: info(s), b: info(l), spread: r.spread, places: r.places, whole: r.whole, by: r.way.map((v) => +(v * (1 + 0.0005 / r.deep)).toFixed(4)), s, l }; if (good) { res.fine++; if (opt.all) res.inside.push({ ...e, good }); continue; }
    if (!s.loose && !l.loose && (l.house || FITTED.test(`${s.key} ${s.asset}`) || FITTED.test(`${l.key} ${l.asset}`))) res.built.push(e); else res.inside.push(e);
  }
  // (b) and (c). bear: what each thing is held by; whoever is held only by what is not held itself hangs in the air with it
  const bear = new Map(), lying = new Set(), aloft = (t, S, f, extra) => ({ gap: f.least === Infinity ? null : +(f.least * 1000).toFixed(1), at: (f.at ?? [(S.lo[0] + S.hi[0]) / 2, (S.lo[1] + S.hi[1]) / 2, S.lo[2]]).map((v) => +v.toFixed(3)), a: info(t), b: f.on ? label(f.on) : null, touches: [], t, kg: t.loose ? t.mass : 1000, ...extra });
  /** The nearest of those that count, within 5 cm: [metres, who]. */
  const beside = (t, counts) => { let d = Infinity, who = null; for (const o of T) { if (o === t || !counts(o) || !meets(t, o, 0.05)) continue; for (const e of [0.001, 0.003, 0.006, 0.012, 0.025, 0.05]) { if (e >= d) break; if (touching(soup(t), soup(o), e, true)) { d = touching(soup(t), soup(o), e).d; who = o; break; } } } return [d, who]; }, far = ([d, who]) => (who ? `${mm(d)} mm to ${label(who)}` : 'nothing within 5 cm');
  for (const t of things) {
    if (t.house || t.leaf && !t.loose) continue; const S = soup(t), near = T.filter((o) => o !== t && o.up !== t && meets(t, o, 0.004, 3.5)); const f = footing(t, near, soup, !t.loose); const kg = t.loose ? t.mass : 1000;
    if (f.least <= LIMIT) {
      bear.set(t, [...f.held.keys()]); lying.add(t); if (!t.loose || t.hang || t.stuck || t.mass < 0.005) continue; const c = middle(S), size = Math.min(S.hi[0] - S.lo[0], S.hi[1] - S.lo[1]), tol = Math.max(0.004, 0.06 * size), foot = areaOf(hullOf(f.low)), bad = (l) => { const H = l.length > 1 ? hullOf(l) : null; return [outside(l, c, H), foot > 0.2 * (S.hi[0] - S.lo[0]) * (S.hi[1] - S.lo[1]) && foot > 2e-5 && H ? areaOf(H) / foot : 1]; };      // a ball has no foot
      let on = f.low.filter((_, i) => f.G[i] <= LIMIT), [out, share] = bad(on); if (out <= tol && share >= 0.33) continue;
      // what carries it may touch it higher up: a bowl in a bowl, a plate between the prongs of a rack
      for (const o of f.held.keys()) on = on.concat(contacts(S, soup(o), LIMIT)); [out, share] = bad(on); if (out <= tol && share >= 0.33) continue; if (t.soft && out <= Math.max(0.02, 0.2 * size)) continue; 
      // what was laid down at a slant leans on something, to a centimetre, or it sticks in something: a spoon in its crock, a knife in its block
      if (tilt(room, t) > 3) { const whole = Math.hypot(...S.hi.map((v, a) => v - S.lo[a])); if (f.at && [...f.held.keys()].some((o) => (o.loose || Math.hypot(...o.box.hi.map((v, a) => v - o.box.lo[a])) < 2.5 * whole) && o.box.hi[2] > S.lo[2] + 0.12 * (S.hi[2] - S.lo[2]) && f.at[0] > o.box.lo[0] && f.at[0] < o.box.hi[0] && f.at[1] > o.box.lo[1] && f.at[1] < o.box.hi[1])) continue; let wide = on; for (const o of near) if (meets(t, o, 0.012)) wide = wide.concat(contacts(S, soup(o), 0.012)); if (bad(wide)[0] <= 2 * tol) continue; }
      if (near.some((o) => !f.held.has(o) && meets(t, o, 0.003) && touching(S, soup(o), LIMIT, true))) continue; const entry = { at: f.at, a: info(t), b: [...f.held.keys()].map(label), t };
      if (out <= tol) { res.stands.push({ ...entry, what: `stands on ${Math.round(share * 100)} % of its foot`, weight: 0.33 - share }); continue; }
      // how far does it tip until it lies on something that keeps it?
      const g = footing(t, near, soup, false, Math.min(0.12, 0.6 * (S.hi[2] - S.lo[2]))), H = on.length > 1 ? hullOf(on) : null, lean = g.low.map((p, i) => { const d = outside(on, p, H); return d < 0.002 ? 0 : (Math.atan2(Math.max(0, g.G[i]), d) * 180) / Math.PI; }); let tips = null; for (const a of [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 22, 30]) { const l = [...on, ...g.low.filter((_, i) => lean[i] <= a)]; if (outside(l, c) <= tol) { tips = a; break; } }
      if (tips !== null && tips <= ([...f.held.keys()].every((o) => /lawn|gravel|bed|patio|drive/.test(o.key)) ? 4 : 2)) { res.fine++; continue; }
      res.stands.push({ ...entry, at: [c[0], c[1], S.lo[2]], what: `its middle is ${mm(out)} mm outside of what carries it, ${tips === null ? 'it falls over' : `it would tip by ${tips} degrees`}`, tips, weight: tips === null ? out + 0.1 : Math.min(out, tips / 100) }); continue;
    }
    const hold = []; for (const o of T) { if (o === t || o.up === t || !meets(t, o, LIMIT)) continue; const h = touching(S, soup(o), LIMIT); if (h) { hold.push([o, h]); if (h.up === 1 && (o.house || !o.loose)) break; } }      // a loose one below it is not the last word: it may hang on the same lid
    // a loose thing that lies on it does not hold it, and nothing loose holds a fixed one (the darts in their board)
    const holders = hold.filter(([o, h]) => o.house || !o.loose || h.up === 1 || (t.loose && (t.hang || o.box.lo[2] < h.p[2] - 0.005))), load = holders.length ? [] : hold.map(([o]) => o); bear.set(t, holders.map(([o]) => o)); if (load.length) hold.length = 0; if (hold.some(([, h]) => h.up === 1)) continue; const gap = f.least === Infinity ? null : f.least, own = t.up && hold.some(([o]) => o === t.up), entry = { gap: gap === null ? null : +(gap * 1000).toFixed(1), at: (f.at ?? [(S.lo[0] + S.hi[0]) / 2, (S.lo[1] + S.hi[1]) / 2, S.lo[2]]).map((v) => +v.toFixed(3)), a: info(t), b: f.on ? label(f.on) : null, touches: hold.map(([o, h]) => `${label(o)} (${h.up ? 'above' : 'side'})`), t, kg };
    if (!hold.length) {
      // held by something it goes through, deeper than its surface: the depth is in the list above
      const through = T.filter((o) => o !== t && !load.includes(o) && meets(t, o, 0) && (crossing(S, soup(o), 1) || (!o.house && soup(o).holds([S.P[0], S.P[1], S.P[2]])))); if (through.length) { bear.set(t, through); continue; } const by = beside(t, (o) => !load.includes(o)), [nearest] = by; entry.nearest = `${far(by)}${load.length ? `, it carries ${load.slice(0, 3).map(label).join(', ')}` : ''}`; entry.away = nearest; if ((t.hang && nearest < 0.02) || (!t.loose && nearest < 0.006)) { bear.delete(t); continue; } res.air.push(entry);
    } else if (t.loose && !t.hang && !own && !t.stuck && !(hold.length === 1 && outside(contacts(S, soup(hold[0][0]), LIMIT), middle(S)) < 0.004) && hold.length < 2 && !STUCK.test(`${t.asset} ${t.name}`)) res.side.push(entry); else res.fine++;      // two that hold it: a pile
  }
  // things that hold each other, but none of them reaches the house, the ground or a room next door
  const firm = new Set(T.filter((t) => !bear.has(t))), up = new Set(res.air.map((e) => e.t)), pass = () => { for (let more = true; more;) { more = false; for (const [t, l] of bear) if (!firm.has(t) && !up.has(t) && l.some((o) => firm.has(o))) { firm.add(t); more = true; } } }; pass(); for (const t of up) firm.delete(t);
  const loners = [...bear.keys()].filter((t) => !firm.has(t) && !up.has(t) && !(t.loose && lying.has(t))), gaps = new Map(); for (const t of loners) { const by = beside(t, (o) => firm.has(o)); gaps.set(t, by); if (!t.loose && by[0] < 0.006) { firm.add(t); pass(); } }
  for (const t of loners) { if (firm.has(t)) continue; const S = soup(t), l = bear.get(t), near = T.filter((o) => o !== t && firm.has(o) && meets(t, o, 0.004, 3.5)); res.air.push(aloft(t, S, footing(t, near, soup, false), { nearest: `${far(gaps.get(t))}; it holds only to ${l.slice(0, 3).map(label).join(', ')}, and that to nothing`, away: gaps.get(t)[0], group: true })); }
  // (d) parts of a thing that touch nothing: neither the rest of it nor anything else
  for (const t of things) {
    if (t.house || t.leaf || LOOSE.test(`${t.asset} ${t.key}`) || (t.loose && soup(t).n < 60)) continue; const least = /^ext/.test(t.room) ? 0.01 : LIMIT, L = islands(soup(t)); if (L.length < 2) continue; const main = L[0]; const held = (s) => { const b = { box: s }; return T.some((o) => o !== t && meets(b, o, 0.004) && (touching(s, soup(o), 0.004, true) || soup(o).holds([s.P[0], s.P[1], s.P[2]]))); };
    for (const s of L.slice(1)) { if (Math.hypot(...s.hi.map((v, a) => v - s.lo[a])) < 0.004) continue; if (held(s)) continue; let d = Infinity; for (const e of [0.003, 0.006, 0.012, 0.025, 0.05, 0.1]) { if (touching(s, main, e, true)) { d = touching(s, main, e).d; break; } } if (d < least) continue; res.parts.push({ mm: d === Infinity ? null : +(d * 1000).toFixed(1), size: s.hi.map((v, a) => Math.round((v - s.lo[a]) * 1000)), at: s.hi.map((v, a) => +((v + s.lo[a]) / 2).toFixed(3)), a: info(t), t, tris: s.n }); }
  }
  // how much one sees of it
  const eyesOf = (list, places, weight) => { for (const e of list) { const skip = [e.s, e.l, e.t].filter(Boolean); let best = 0; for (const p of places(e).slice(0, 5)) best = Math.max(best, sight(p, T.filter((o) => !o.clear && !o.house | true && !(skip.includes(o) && o.loose && soup(o).n < 1)), soup, floorAt(p))); e.seen = +best.toFixed(2); e.rank = (0.03 + best) * weight(e); } list.sort((a, b) => b.rank - a.rank); };
  const floorAt = (p) => (floor !== null ? floor : p[2] - 0.5);
  eyesOf(res.inside, (e) => [...e.places, e.at], (e) => Math.min(40, e.mm) * Math.sqrt(0.02 + e.spread)); eyesOf(res.built, (e) => [...e.places, e.at], (e) => Math.min(40, e.mm) * Math.sqrt(0.02 + e.spread));
  res.inside = res.inside.filter((e) => { if (e.good || e.seen > 0 || e.mm > 100 || (e.s.up !== e.l && e.l.up !== e.s) || !(e.s.soft || e.l.soft)) return true; res.fine++; return opt.all && (e.good = true); });      // the underside of a seat cushion in its own sofa
  const size = (t) => { const b = t.box; return Math.hypot(...b.hi.map((v, a) => v - b.lo[a])); }, top = (e) => { const b = e.t.box; return [[(b.lo[0] + b.hi[0]) / 2, (b.lo[1] + b.hi[1]) / 2, b.hi[2] + 0.003], e.at]; }; eyesOf(res.air, top, (e) => Math.sqrt(size(e.t)) * Math.min(60, e.gap ?? 60)); eyesOf(res.side, top, (e) => Math.sqrt(size(e.t)) * Math.min(60, e.gap ?? 60)); eyesOf(res.stands, top, (e) => size(e.t) * e.weight * 100); eyesOf(res.parts, (e) => [e.at], (e) => Math.min(60, e.mm ?? 60) * Math.sqrt(Math.hypot(...e.size) / 1000));
  return res;
}

// ------------------------------------------------------------------ pictures
const sharpOf = () => createRequire(path.join(ROOT, 'app/package.json'))('sharp');
/** A close look at one or two things from the front, the side, above and at a slant; where they go through each other is red. */
async function show(res, room, ids, file) {
  const soup = (t) => t.home.soup(t), A = res.T.find((t) => t.key === ids[0] || `${t.room}:${t.key}` === ids[0]), B = ids[1] ? res.T.find((t) => t.key === ids[1] || `${t.room}:${t.key}` === ids[1]) : null; if (!A || (ids[1] && !B)) { console.log(`not there: ${!A ? ids[0] : ids[1]}`); return; }
  const x = B ? crossing(soup(A), soup(B)) : null; let lo = [...A.box.lo], hi = [...A.box.hi]; if (x && Math.max(...hi.map((v, a) => v - lo[a])) > 0.5) { lo = [1e9, 1e9, 1e9]; hi = [-1e9, -1e9, -1e9]; x.points.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); }); }
  const c = lo.map((v, a) => (v + hi[a]) / 2), R = Math.max(0.03, Math.hypot(...hi.map((v, a) => v - lo[a])) * 0.62), W = 460, views = [['front', [0, 1, 0]], ['from the right', [-1, 0, 0]], ['above', [0, 0.02, -1]], ['slant', [-0.55, 0.62, -0.56]]], tiles = [], near = res.T.filter((t) => t.box.lo.every((v, a) => v < c[a] + R * 1.5) && t.box.hi.every((v, a) => v > c[a] - R * 1.5));
  for (const [name, dir] of views) {
    const l = Math.hypot(...dir), f = dir.map((v) => v / l), r = [f[1], -f[0], 0], rl = Math.hypot(...r), rr = r.map((v) => v / rl), u = [rr[1] * f[2] - rr[2] * f[1], rr[2] * f[0] - rr[0] * f[2], rr[0] * f[1] - rr[1] * f[0]], Z = new Float32Array(W * W).fill(1e9), pic = Buffer.alloc(W * W * 3, 32), k = W / (2 * R), start = Math.min(...[0, 1, 2, 3, 4, 5, 6, 7].map((q) => [0, 1, 2].reduce((d, a) => d + ((q >> a & 1 ? A.box.hi[a] : A.box.lo[a]) - c[a]) * f[a], 0))) - 0.01, big = B && Math.max(...B.box.hi.map((v, a) => v - B.box.lo[a])) > 2 * Math.max(...A.box.hi.map((v, a) => v - A.box.lo[a]));
    const to = (p) => { const d = [p[0] - c[0], p[1] - c[1], p[2] - c[2]]; return [W / 2 + (d[0] * rr[0] + d[1] * rr[1] + d[2] * rr[2]) * k, W / 2 - (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) * k, d[0] * f[0] + d[1] * f[1] + d[2] * f[2]]; };
    for (const t of near) { const S = soup(t), col = t === A ? [255, 165, 60] : t === B ? [90, 165, 255] : t.house ? [150, 150, 150] : [195, 195, 185]; S.within(c.map((v) => v - R * 1.45), c.map((v) => v + R * 1.45), (i) => {
      const o = i * 9, a = to(S.P.subarray(o, o + 3)), b = to(S.P.subarray(o + 3, o + 6)), d = to(S.P.subarray(o + 6, o + 9)), n = S.normal(i), facing = -(n[0] * f[0] + n[1] * f[1] + n[2] * f[2]); if (t.house && facing < 0) return; const det = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1]); if (Math.abs(det) < 1e-9) return; const tone = 0.35 + 0.65 * Math.abs(facing);
      for (let y = Math.max(0, Math.ceil(Math.min(a[1], b[1], d[1]) - 0.5)); y <= Math.min(W - 1, Math.max(a[1], b[1], d[1])); y++) for (let q = Math.max(0, Math.ceil(Math.min(a[0], b[0], d[0]) - 0.5)); q <= Math.min(W - 1, Math.max(a[0], b[0], d[0])); q++) { const px = q + 0.5 - a[0], py = y + 0.5 - a[1], s = (px * (d[1] - a[1]) - (d[0] - a[0]) * py) / det, v = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / det; if (s < 0 || v < 0 || s + v > 1) continue; const z = a[2] + s * (b[2] - a[2]) + v * (d[2] - a[2]); if (z < start && t !== A && (t !== B || big)) continue; if (z >= Z[y * W + q]) continue; Z[y * W + q] = z; for (let g = 0; g < 3; g++) pic[(y * W + q) * 3 + g] = col[g] * tone; }
    }); }
    if (x) for (let i = 0; i < x.points.length; i += 3) { const p = to([x.points[i], x.points[i + 1], x.points[i + 2]]), X = Math.round(p[0]), Y = Math.round(p[1]); for (let a = -1; a <= 0; a++) for (let b = -1; b <= 0; b++) if (X + a >= 0 && Y + b >= 0 && X + a < W && Y + b < W) { const o = ((Y + b) * W + X + a) * 3; pic[o] = 235; pic[o + 1] = 30; pic[o + 2] = 40; } }
    tiles.push([pic, name]);
  }
  const text = `<svg width="${W * 2 + 4}" height="${W * 2 + 30}" xmlns="http://www.w3.org/2000/svg"><style>text{font:13px sans-serif;fill:#fff;stroke:#000;stroke-width:2px;paint-order:stroke}</style>${tiles.map(([, n], i) => `<text x="${8 + (i % 2) * (W + 4)}" y="${18 + (i >> 1) * (W + 4)}">${n}</text>`).join('')}<text x="8" y="${W * 2 + 22}"><tspan style="fill:#ffa53c">${A.key}</tspan>${B ? `  <tspan style="fill:#5aa5ff">${B.key}</tspan>  <tspan style="fill:#eb1e28">through each other</tspan>` : ''}   ${(R * 200).toFixed(0)} cm wide, ${pt(c)}</text></svg>`;
  fs.mkdirSync(path.dirname(file), { recursive: true }); await sharpOf()({ create: { width: W * 2 + 4, height: W * 2 + 30, channels: 3, background: '#101010' } }).composite([...tiles.map(([p], i) => ({ input: p, raw: { width: W, height: W, channels: 3 }, left: (i % 2) * (W + 4), top: (i >> 1) * (W + 4) })), { input: Buffer.from(text), left: 0, top: 0 }]).png().toFile(file); console.log(path.relative(ROOT, file).replace(/\\/g, '/'));
}
/** The room from above with everything that was found. */
async function plan(res, room, file) {
  const soup = (t) => t.home.soup(t), b = room.doc.aabb, W = 1400, lo = [b[0][0], b[0][1]], hi = [b[1][0], b[1][1]], out = /^ext/.test(room.id), k = Math.min(W / (hi[0] - lo[0]), W / (hi[1] - lo[1])), w = Math.ceil((hi[0] - lo[0]) * k), h = Math.ceil((hi[1] - lo[1]) * k), top = out ? 1e9 : room.floor + 2.2, Z = new Float32Array(w * h).fill(-1e9), pic = Buffer.alloc(w * h * 3, 24);
  for (const t of res.T) { if (t.clear) continue; const S = soup(t); for (let i = 0; i < S.n; i++) { const o = i * 9, P = S.P; if (Math.max(P[o + 2], P[o + 5], P[o + 8]) > top) continue; const ax = (P[o] - lo[0]) * k, ay = (hi[1] - P[o + 1]) * k, bx = (P[o + 3] - lo[0]) * k, by = (hi[1] - P[o + 4]) * k, cx = (P[o + 6] - lo[0]) * k, cy = (hi[1] - P[o + 7]) * k, det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(det) < 1e-9) continue; const n = Math.abs(S.normal(i)[2]);
    for (let y = Math.max(0, Math.floor(Math.min(ay, by, cy))); y <= Math.min(h - 1, Math.max(ay, by, cy)); y++) for (let x = Math.max(0, Math.floor(Math.min(ax, bx, cx))); x <= Math.min(w - 1, Math.max(ax, bx, cx)); x++) { const px = x + 0.5 - ax, py = y + 0.5 - ay, u = (px * (cy - ay) - (cx - ax) * py) / det, v = ((bx - ax) * py - px * (by - ay)) / det; if (u < 0 || v < 0 || u + v > 1) continue; const z = P[o + 2] + u * (P[o + 5] - P[o + 2]) + v * (P[o + 8] - P[o + 2]), q = y * w + x; if (z <= Z[q]) continue; Z[q] = z; const g = (60 + 110 * n) * (0.5 + 0.5 * Math.min(1, Math.max(0, (z - (out ? -1 : room.floor)) / (out ? 4 : 2.2)))); pic[q * 3] = g; pic[q * 3 + 1] = g; pic[q * 3 + 2] = g * (t.loose ? 0.75 : 1); } } }
  const marks = []; const add = (l, colour, text) => l.forEach((e, i) => marks.push(`<circle cx="${((e.at[0] - lo[0]) * k).toFixed(0)}" cy="${((hi[1] - e.at[1]) * k).toFixed(0)}" r="${7 + 9 * (e.seen ?? 0)}" fill="none" stroke="${colour}" stroke-width="2"/><text x="${((e.at[0] - lo[0]) * k + 9).toFixed(0)}" y="${((hi[1] - e.at[1]) * k + 4).toFixed(0)}" fill="${colour}">${(i + 1)} ${text(e).replace(/[<&>]/g, '')}</text>`));
  add(res.inside.filter((e) => !e.good).slice(0, 60), '#ff5a4a', (e) => `${e.a.id}+${e.b.id} ${e.mm}`); add(res.air.slice(0, 40), '#46c8ff', (e) => `${e.a.id} ${e.gap ?? '?'} up`); add(res.side.slice(0, 30), '#8fe0a0', (e) => `${e.a.id} side`); add(res.stands.slice(0, 30), '#ffd24a', (e) => e.a.id); add(res.parts.slice(0, 30), '#e07aff', (e) => `${e.a.id} part`);
  const svg = `<svg width="${w}" height="${h + 26}" xmlns="http://www.w3.org/2000/svg"><style>text{font:10px sans-serif;stroke:#000;stroke-width:2.5px;paint-order:stroke}.t{font-size:13px;fill:#fff}</style>${marks.join('')}<text class="t" x="6" y="${h + 18}">${room.id}: red inside each other (mm), blue in the air (mm), green held at the side only, yellow stands badly, violet loose part. North is up.</text></svg>`;
  await sharpOf()({ create: { width: w, height: h + 26, channels: 3, background: '#101010' } }).composite([{ input: pic, raw: { width: w, height: h, channels: 3 }, left: 0, top: 0 }, { input: Buffer.from(svg), left: 0, top: 0 }]).png().toFile(file); console.log(path.relative(ROOT, file).replace(/\\/g, '/'));
}

// ------------------------------------------------------------------ made up cases
function box(w, d, h, at = [0, 0, 0], { deg = 0, tip = 0 } = {}) {             // a closed box, standing at `at`, turned about the vertical, tipped about x
  const c = [], q = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]], a = (deg * Math.PI) / 180, b = (tip * Math.PI) / 180; for (let i = 0; i < 8; i++) { let x = (i & 1 ? w : -w) / 2, y = (i & 2 ? d : -d) / 2, z = i & 4 ? h : 0; [y, z] = [y * Math.cos(b) - z * Math.sin(b), y * Math.sin(b) + z * Math.cos(b)]; [x, y] = [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)]; c.push([x + at[0], y + at[1], z + at[2]]); }
  return q.flatMap(([i, j, k, l]) => [c[i], c[j], c[k], c[i], c[k], c[l]]).flat();
}
/** A room made of boxes: things [key, triangles, hs or null for a fixed thing]. */
function madeUp(things) {
  const nodes = [], meshes = [], data = []; let o = 0; const put = (arr) => { const at = o; data.push(arr); o += arr.byteLength; return at; };
  for (const [key, tris, hs, asset, mat = 'paint', pose] of things) { const V = new Float32Array(tris.length); for (let i = 0; i < tris.length; i += 3) { V[i] = tris[i]; V[i + 1] = tris[i + 2]; V[i + 2] = -tris[i + 1]; } const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; tris.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); }); const I = new Uint32Array(tris.length / 3).map((_, i) => i); meshes.push({ name: key, prims: [{ mat, pos: { o: put(V), n: V.length / 3, w: 3, t: 'f32' }, idx: { o: put(I), n: I.length, w: 1, t: 'u32' }, lo, hi }] }); nodes.push({ name: key, mesh: meshes.length - 1, ...(pose ? { t: [pose.t[0], pose.t[2], -pose.t[1]], q: pose.q } : {}), extras: { id: key, asset: asset ?? '', ...(hs ? { hs: JSON.stringify({ prop: true, mass: 0.5, mat: 'wood', ...hs }) } : {}) } }); }
  const all = new Uint8Array(o); let k = 0; for (const a of data) { all.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength), k); k += a.byteLength; } const r = new Room('test', { nodes, meshes, aabb: [[-2, -2, -0.3], [2, 2, 3]], hash: 'test' }, (at, n) => all.slice(at, at + n).buffer); r.floor = 0; return r;
}
function test() {
  const floor = ['shell', [-2, -2, 0, 2, -2, 0, 2, 2, 0, -2, -2, 0, 2, 2, 0, -2, 2, 0], null], wall = ['shell_wall', [-2, 1.5, 0, 2, 1.5, 0, 2, 1.5, 3, -2, 1.5, 0, 2, 1.5, 3, -2, 1.5, 3], null], table = ['table', [...box(1, 0.6, 0.04, [0, 0, 0.7]), ...box(0.05, 0.05, 0.7, [-0.45, -0.25, 0]), ...box(0.05, 0.05, 0.7, [0.45, -0.25, 0]), ...box(0.05, 0.05, 0.7, [-0.45, 0.25, 0]), ...box(0.05, 0.05, 0.7, [0.45, 0.25, 0])], null, 'x/table'], T = 0.74, mug = (z, x = 0, y = 0) => box(0.08, 0.08, 0.1, [x, y, z]); let bad = 0;
  const run = (name, things, want, beside = null) => { const next = beside && madeUp(beside); if (next) next.id = 'next'; const r = examine(madeUp([floor, wall, table, ...things]), next ? [next] : []), got = {}; for (const k of ['inside', 'built', 'air', 'side', 'stands', 'parts']) if (r[k].length) got[k] = r[k].map((e) => [e.a.id, e.mm ?? e.gap]); let ok = Object.keys(got).sort().join() === Object.keys(want).sort().join(); for (const [k, v] of Object.entries(want)) { const g = got[k]?.[0]?.[1]; if (typeof v === 'number' && !(Math.abs(g - v) <= 0.35)) ok = false; if (typeof v === 'string' && !got[k]?.some(([id]) => id === v)) ok = false; if (v === 0 || (got[k]?.length ?? 0) > (typeof v === 'object' ? v[0] : 1)) ok = false; } if (!ok) bad++; console.log(`${ok ? 'ok   ' : 'WRONG'} ${name}: ${JSON.stringify(got)}${ok ? '' : `, expected ${JSON.stringify(want)}`}`); };
  run('a mug on the table', [['mug', mug(T), {}]], {}); run('0.5 mm above, as the layouts do it', [['mug', mug(T + 0.0005), {}]], {}); run('4 mm above', [['mug', mug(T + 0.004), {}]], { air: 4 }); run('sunk by 5 mm', [['mug', mug(T - 0.005), {}]], { inside: 5 }); run('sunk by 2 mm', [['mug', mug(T - 0.002), {}]], {});
  run('two mugs side by side, touching', [['a', mug(T), {}], ['b', mug(T, 0.0803), {}]], {}); run('two mugs 7 mm into each other', [['a', mug(T), {}], ['b', mug(T, 0.073), {}]], { inside: 7 }); run('one thing wholly inside a solid one', [['big', box(0.3, 0.3, 0.3, [0, 0, T]), { mass: 2 }], ['small', box(0.05, 0.05, 0.05, [0, 0, T + 0.1]), {}]], { inside: 'small' });
  run('a pole through the table top', [['pole', box(0.02, 0.02, 1.2, [0.2, 0.1, 0.0]), {}]], { inside: 20 }); run('a book leaning against a box', [['block', box(0.2, 0.2, 0.3, [0, 0.1 + 0.0005, T]), {}], ['book', box(0.15, 0.02, 0.25, [0, -0.0716, T + 0.0003], { tip: -15 }), {}]], {}); run('a coat on a hook of the wall', [['hook', box(0.02, 0.06, 0.02, [1, 1.472, 1.6]), null, 'x/hook'], ['coat', box(0.4, 0.03, 0.9, [1, 1.43, 0.72]), { hang: [0, 0, 0.9], mat: 'fabric' }]], {});
  run('a lamp in the middle of the air', [['lamp', box(0.2, 0.2, 0.2, [1, 0, 1.5]), null, 'x/lamp']], { air: 1500 }); run('a picture 20 mm off the wall', [['pic', box(0.5, 0.02, 0.4, [-1, 1.47, 1.4]), null, 'x/picture']], { air: 1400 }); run('a picture on the wall', [['pic', box(0.5, 0.02, 0.4, [-1, 1.4895, 1.4]), null, 'x/picture']], {}); run('a mug half over the edge', [['mug', mug(T, 0.53), {}]], { stands: 'mug' }); run('a plate on a small block', [['block', box(0.05, 0.05, 0.05, [0, 0, T]), {}], ['plate', box(0.3, 0.3, 0.01, [0, 0, T + 0.05]), {}]], { stands: 'plate' });
  run('a mug glued to the side of a box', [['block', box(0.1, 0.1, 0.3, [0, 0, T]), {}], ['mug', mug(T + 0.1, 0.09), {}]], { side: 'mug' }); run('a cushion pressed 15 mm into a soft seat', [['seat', box(0.8, 0.8, 0.4, [1.2, -1, 0]), null, 'x/seat', 'linen'], ['cushion', box(0.4, 0.4, 0.15, [1.2, -1, 0.385]), { mat: 'fabric' }, '', 'linen']], {}); run('a handle that floats 8 mm before its drawer', [['chest', [...box(0.5, 0.4, 0.5, [-1.2, -1, 0]), ...box(0.1, 0.01, 0.01, [-1.2, -1.213, 0.3])], null, 'x/chest']], { parts: 8 }); run('a box 6 cm into the wall', [['crate', box(0.4, 0.4, 0.4, [0.5, 1.36, 0]), {}]], { inside: 60 });
  const feet4 = (w, h, z, x = 0, tall = [0.02, 0.02, 0.02, 0.02]) => [...box(w, w, h, [x, 0, z + 0.02]), ...[[-1, -1], [1, -1], [1, 1], [-1, 1]].flatMap(([a, b], i) => box(0.004, 0.004, tall[i] + 0.0001, [x + a * w * 0.45, b * w * 0.45, z + 0.02 - tall[i]]))], tray = (w, z, x = 0, wall = 0.05) => [...box(w, w, 0.005, [x, 0, z]), ...box(w, 0.005, wall, [x, -w / 2, z]), ...box(w, 0.005, wall, [x, w / 2, z]), ...box(0.005, w, wall, [x - w / 2, 0, z]), ...box(0.005, w, wall, [x + w / 2, 0, z])], sheet = (y, n) => { const q = [[-0.06, y, T], [0.06, y, T], [0.06, y, T + 0.12], [-0.06, y, T + 0.12]]; return (n > 0 ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3]).flatMap((i) => q[i]); };
  run('a clock on four thin feet', [['clock', feet4(0.1, 0.1, T), {}]], {}); run('a clock with two feet too short by 12 mm', [['clock', feet4(0.1, 0.1, T, 0, [0.02, 0.008, 0.008, 0.02]), {}]], { stands: 'clock' }); run('a bowl held by the rim of a bowl', [['bowl_1', tray(0.12, T), {}], ['bowl_2', [...box(0.08, 0.08, 0.05, [0, 0, T + 0.02]), ...box(0.15, 0.15, 0.005, [0, 0, T + 0.0503])], {}]], {});
  run('a pot half over the edge of a shelf in its cupboard', [['cupboard', [...box(0.6, 0.3, 0.02, [0, 1.3, 1.5]), ...box(0.02, 0.4, 0.8, [-0.31, 1.299, 1.2]), ...box(0.02, 0.4, 0.8, [0.31, 1.299, 1.2])], null, 'x/cupboard'], ['pot', box(0.1, 0.1, 0.1, [0, 1.14, 1.52]), {}]], { stands: 'pot' });
  run('two cushions of a sofa 30 mm into each other', [['seat_a', box(0.6, 0.6, 0.15, [-0.285, 0, T]), { mat: 'fabric' }, '', 'linen'], ['seat_b', box(0.6, 0.6, 0.15, [0.285, 0, T]), { mat: 'fabric' }, '', 'linen']], { inside: 30 }); run('a ball held by two others', [['a', box(0.05, 0.05, 0.05, [-0.05, 0, T]), {}], ['b', box(0.05, 0.05, 0.05, [0.05, 0, T]), {}], ['c', box(0.0496, 0.05, 0.05, [0, 0, T + 0.02]), {}]], {});
  run('a stick 6 cm in the earth', [['pot', box(0.2, 0.2, 0.2, [0, 0, T]), {}, '', 'soil'], ['stick', box(0.006, 0.006, 0.4, [0.03, 0.03, T + 0.14]), {}]], { inside: 60 }); run('a stick 2 cm in the earth', [['pot', box(0.2, 0.2, 0.2, [0, 0, T]), {}, '', 'soil'], ['stick', box(0.006, 0.006, 0.4, [0.03, 0.03, T + 0.18]), {}]], {}); void sheet;
  const roof = ['shell_roof', [-2, -2, 2.7, 2, 2, 2.7, 2, -2, 2.7, -2, -2, 2.7, -2, 2, 2.7, 2, 2, 2.7], null];
  run('a shelf in the middle of the air with a mug on it', [['shelf', box(0.4, 0.2, 0.02, [1.2, -1, 1.2]), null, 'x/shelf'], ['mug', mug(1.2203, 1.2, -1), {}]], { air: 'shelf' });
  run('a loose tray in the air with two mugs on it', [['tray', box(0.4, 0.2, 0.02, [1.2, -1, 1.2]), {}], ['a', mug(1.2203, 1.1, -1), {}], ['b', mug(1.2203, 1.3, -1), {}]], { air: 'tray' });
  run('two fixed boards that only touch each other', [['one', box(0.4, 0.2, 0.02, [1.2, -1, 1.2]), null, 'x/shelf'], ['two', box(0.02, 0.2, 0.4, [1.4105, -1, 1.1]), null, 'x/shelf']], { air: [2] });
  run('a cabinet 4 mm before the wall with a dart in it', [['cabinet', box(0.4, 0.05, 0.4, [1, 1.471, 1.2]), null, 'x/cabinet'], ['dart', box(0.005, 0.1, 0.005, [1, 1.41, 1.4]), {}]], { inside: 'dart' }); run('a whiteboard 20 mm before the wall, its eraser on its ledge', [['board', [...box(0.6, 0.02, 0.4, [1, 1.47, 1.2]), ...box(0.6, 0.06, 0.01, [1, 1.45, 1.2]), ...box(0.6, 0.06, 0.01, [1, 1.45, 1.27])], null, 'x/board'], ['eraser', box(0.1, 0.03, 0.03, [1, 1.43, 1.2103]), {}]], { air: 'board' });
  run('a lamp on a loose rug', [['rug', box(1, 0.6, 0.01, [1.2, -1, 0.0003]), {}], ['lamp', box(0.2, 0.2, 1.2, [1.2, -1, 0.0106]), null, 'x/lamp']], {});
  run('a book tipped by 15 degrees that leans on nothing', [['book', box(0.15, 0.02, 0.25, [0, 0, T + 0.0029], { tip: -15 }), {}]], { stands: 'book' });
  run('two mugs at exactly the same place', [['a', mug(T), {}], ['b', mug(T), {}]], { inside: 'a' });
  run('two boxes of one size pushed half into each other', [['a', box(0.2, 0.1, 0.1, [0, 0, T]), {}], ['b', box(0.2, 0.1, 0.1, [0.1, 0, T]), {}]], { inside: 50 });
  const lean = (deg) => ({ q: [Math.sin((deg * Math.PI) / 360), 0, 0, Math.cos((deg * Math.PI) / 360)] }), flat = box(0.15, 0.02, 0.25), at15 = (y) => [0, y, T + 0.0029];
  run('a book turned by 15 degrees that leans on a box', [['block', box(0.2, 0.2, 0.3, [0, 0.1766, T]), {}], ['book', flat, {}, '', 'paint', { t: at15(0), ...lean(-15) }]], {}); run('the same with nothing to lean on', [['book', flat, {}, '', 'paint', { t: at15(0), ...lean(-15) }]], { stands: 'book' });
  run('a spoon at a slant in a cup', [['cup', tray(0.08, T, 0, 0.1), {}], ['spoon', box(0.01, 0.004, 0.2), {}, '', 'paint', { t: [0, -0.02, T + 0.0066], ...lean(-20) }]], {});
  run('a brush that leans in a mug without touching its bottom', [['mug', tray(0.08, T, 0, 0.1), {}], ['brush', box(0.01, 0.0004, 0.1), {}, '', 'paint', { t: [0, 0.0045, T + 0.02], ...lean(-25) }]], {});
  const crate = [...box(0.4, 0.3, 0.01, [1.2, 1, 0]), ...box(0.01, 0.3, 0.3, [1.005, 1, 0]), ...box(0.01, 0.3, 0.3, [1.395, 1, 0]), ...box(0.4, 0.01, 0.3, [1.2, 0.855, 0]), ...box(0.4, 0.01, 0.3, [1.2, 1.145, 0])], cover = [...box(0.46, 0.32, 0.01, [1.18, 1, 0.3001]), ...box(0.004, 0.32, 0.03, [1.408, 1, 0.2701])];
  run('a lid on its box, a star that hangs on the edge of the lid and comes first', [['bin', crate, {}], ['lid', cover, {}], ['star', box(0.024, 0.08, 0.05, [0.975, 1, 0.2502]), {}]], {});
  run('the same lid 10 mm over its box', [['star', box(0.024, 0.08, 0.05, [0.975, 1, 0.2602]), {}], ['bin', crate, {}], ['lid', cover.map((v, i) => (i % 3 === 2 ? v + 0.01 : v)), {}]], { air: [2] });
  run('a ball in a net of its table, between the strands', [['net', [...box(0.6, 0.6, 0.3, [1.2, -1, 0]), ...box(0.05, 0.004, 0.004, [1.2, -1, 0.3])], null, 'x/net'], ['ball', box(0.05, 0.05, 0.05, [1.2, -0.97, 0.3003]), {}]], {});
  run('a cushion with one edge on the table', [['cushion', box(0.4, 0.4, 0.12, [0.66, 0, T]), { mat: 'fabric' }, '', 'linen']], { stands: 'cushion' });
  run('a cushion on the edge of the table, most of it on', [['cushion', box(0.4, 0.4, 0.12, [0.4, 0, T]), { mat: 'fabric' }, '', 'linen']], {});
  run('a pendant on the ceiling', [roof, ['pendant', [...box(0.1, 0.1, 0.03, [1, 0, 2.6695]), ...box(0.004, 0.004, 0.8, [1, 0, 1.87]), ...box(0.2, 0.2, 0.2, [1, 0, 1.671])], null, 'x/pendant']], {});
  run('a picture that stands on the floor and leans on the wall', [['pic', box(0.5, 0.02, 0.6, [-1, 1.3447, 0.003], { tip: -14 }), {}]], {});
  run('a box 5 cm into the cupboard of the room next door', [['crate', box(0.4, 0.4, 0.4, [1.2, -1, 0.0003]), {}]], { inside: 50 }, [['cupboard', box(0.4, 0.4, 0.8, [1.55, -1, 0]), null, 'x/chest']]);
  run('a shelf that hangs on the wall of the room next door', [['shelf', box(0.4, 0.2, 0.02, [1.2, -1, 1.2]), null, 'x/shelf']], {}, [['shell_next', box(0.1, 2, 2.6, [1.4505, -1, 0]), null]]);
  { const r = madeUp([floor, table, ['tray', box(0.4, 0.3, 0.02, [0.1, 0.05, T + 0.0003]), {}], ['cup', mug(T + 0.0206, 0.2, 0.1), {}], ['far', mug(T + 0.0003, -0.4, -0.2), {}]]); let wrong = 0; for (const t of r.things) { const a = t.box, S = r.soup(t); if (Math.max(...[0, 1, 2].map((k) => Math.max(Math.abs(a.lo[k] - S.lo[k]), Math.abs(a.hi[k] - S.hi[k])))) > 1e-4) wrong++; t.soup = null; t.box = a; } if (wrong) bad++; console.log(`${wrong ? 'WRONG' : 'ok   '} the rough boxes hold the things: ${wrong} do not`);
    const dir = path.join(ROOT, 'build/t/clash/test'); fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(path.join(dir, 'test.json'), '{"moves": {"tray": {"by": [0.03, 0, 0]}}}'); const kept = opt.spec; opt.spec = dir; applyMoves(r, null); opt.spec = kept; const names = [...r.moved.keys()].map((t) => t.key).sort().join(); if (names !== 'cup,tray') bad++; console.log(`${names === 'cup,tray' ? 'ok   ' : 'WRONG'} a tray is moved, what stands on it goes along: ${names}`); }
  console.log(bad ? `${bad} WRONG` : 'all as they should be'); process.exitCode = bad ? 1 : 0;
}

// ------------------------------------------------------------------ command line
const roomsThere = () => fs.readdirSync(opt.scene ?? SCENE).filter((f) => /^[a-z]\w+\.json$/.test(f)).map((f) => f.slice(0, -5)).sort();
function open(id, moves = true) { const r = Room.load(id); r.floor = /^ext/.test(id) ? null : r.doc.aabb[0][2] + 0.3; r.numbers = maybe(path.join(TIDY, `${id}.json`)) ?? maybe(TIDYALL)?.rooms?.[id] ?? null; if (moves && !opt.raw) applyMoves(r, LEVEL); else { r.say = []; r.moved = new Map(); } return r; }
async function main() {
  if (opt.test) { test(); return; } const all = roomsThere();
  if (opt.moves && !wanted.length) { const done = []; for (const id of all) { if (!fs.existsSync(path.join(SPEC, `${id}.json`))) { done.push([id, headOf(id)?.[2], null]); continue; } const r = open(id), made = madeOf(r); r.close(); done.push([id, r.doc.hash, made]); console.log(`${id.padEnd(17)}${made ? `${made.moves.length} moved, ${made.hide.length} hidden` : 'nothing to do'}`); for (const s of r.say) console.log(`   ${s}`); } writeMoves(done); console.log('build/moves.json written, reload the page'); return; }
  if (opt.all && !wanted.length) { overview(all); return; }
  if (!wanted.length) { console.log(`Which room? ${all.join(' ')}\n   node cook/tools/clash.mjs <room> [--all] [--level 2] [--raw] [--top 40] [--id name] [--show id[,id]] [--plan]   or --moves, --test, --all. See spec/moves/README.md`); process.exitCode = 2; return; }
  for (const id of wanted) {
    if (!all.includes(id)) { console.log(`${id}: no such room. There are: ${all.join(' ')}`); process.exitCode = 2; continue; } const t0 = process.cpuUsage(), room = open(id); if (!opt.raw && !opt.dry) writeMoves([[id, room.doc.hash, madeOf(room)], ...lateOnes(wanted)]);
    const b = room.doc.aabb, others = []; for (const o of all) { if (o === id) continue; if (/^ext_street$/.test(o) && !/^ext/.test(id)) continue; const head = headOf(o); if (!head || head[0].some((v, a) => v > b[1][a] + 0.05) || head[1].some((v, a) => v < b[0][a] - 0.05)) continue; try { others.push(open(o)); } catch (e) { console.log(`   without the room next door: ${e.message}`); } }
    const r = examine(room, others, { level: LEVEL, numbers: room.numbers, look: !!opt.show }); if (opt.show) await show(r, room, opt.show.split(','), path.join(OUT, `${id}_${opt.show.replace(/[^\w,-]+/g, '_').replace(',', '+')}.png`)); if (opt.plan) await plan(r, room, path.join(OUT, `${id}.png`)); for (const o of [room, ...others]) o.close(); if (opt.show) continue; print(id, room, r);
    const cpu = process.cpuUsage(t0); console.log(`   ${((cpu.user + cpu.system) / 1e6).toFixed(1)} s of the processor, ${Math.round(process.memoryUsage().rss / 1e6)} MB`);
  }
}
/** All rooms in one table, from the last search of each. A room that was assembled, moved or tidied since then is marked: it has to be searched again (one after the other, a minute each). */
function overview(all) {
  const level = +(opt.level ?? 2), old = [], sum = {}, time = (f) => { try { return fs.statSync(f).mtimeMs; } catch { return 0; } }, tidy = maybe(TIDYALL)?.rooms ?? {}; console.log(`untidiness ${level}`); console.log('| room | inside each other (in sight) | in the air (in sight) | held at the side | stands badly | loose parts | searched |\n|---|---|---|---|---|---|---|');
  for (const id of all) {
    const f = path.join(OUT, foundName(id, level)), d = maybe(f); if (!d || d.level !== level) { old.push(id); console.log(`| ${id} | not searched yet |  |  |  |  |  |`); continue; } const l = { inside: d.inside.filter((e) => !e.good), air: d.air, side: d.side, stands: d.stands, parts: d.parts }, seen = (k) => l[k].filter((e) => e.seen > 0).length;
    const why = time(path.join(opt.scene ?? SCENE, `${id}.json`)) > time(f) ? 'assembled since' : time(path.join(SPEC, `${id}.json`)) > time(f) ? 'moves changed since' : d.tidy !== undefined && d.tidy !== tidySign(tidy[id]) ? 'tidied since' : ''; if (why) old.push(id);
    for (const k in l) { sum[k] = (sum[k] ?? 0) + l[k].length; sum[`${k}+`] = (sum[`${k}+`] ?? 0) + seen(k); } console.log(`| ${id} | ${l.inside.length} (${seen('inside')}) | ${l.air.length} (${seen('air')}) | ${l.side.length} | ${l.stands.length} | ${l.parts.length} | ${new Date(time(f)).toTimeString().slice(0, 5)}${why ? `, ${why}` : ''} |`);
  }
  console.log(`| all | ${sum.inside} (${sum['inside+']}) | ${sum.air} (${sum['air+']}) | ${sum.side} | ${sum.stands} | ${sum.parts} | |`); if (old.length) console.log(`\nto be searched again: ${old.join(' ')}`);
}
/** The file with what was found in a room: one for every untidiness, so that a search at 5 does not take the place of the one at 2. */
const foundName = (id, level) => `${id}${level === 2 ? '' : `.level${level}`}.found.json`;
/** Tells whether the tidiness list of a room is still the one that was used. */
const tidySign = (r) => { let h = 7; for (const c of JSON.stringify(r ?? null)) h = (h * 31 + c.charCodeAt(0)) | 0; return h; };
/** The box of a room and the hash of its scene, [lo, hi, hash], kept so that the neighbours need not be read for it. */
function headOf(id) { const f = path.join(OUT, 'boxes.json'), m = (headOf.m ??= maybe(f) ?? {}), st = fs.statSync(path.join(opt.scene ?? SCENE, `${id}.json`)), k = `${st.size} ${Math.round(st.mtimeMs)}`; if (m[id]?.k !== k || !m[id].h) { try { const d = read(path.join(opt.scene ?? SCENE, `${id}.json`)); m[id] = { k, b: d.aabb, h: d.hash }; store(f, JSON.stringify(m)); } catch { return null; } } return [...m[id].b, m[id].h]; }
function print(id, room, r) {
  const top = opt.all ? 1e9 : +(opt.top ?? 40), q = opt.id ? (e) => [e.a.id, e.b?.id ?? e.b].join(' ').includes(opt.id) : () => true, bad = r.inside.filter((e) => !e.good), who = (t) => `${t.id} (${t.asset || t.name}${t.loose ? `, ${t.kg} kg` : ', fixed'})`, move = (t, by) => (t.loose || Math.hypot(...by) < SHADOW ? `"${t.id}": {"by": [${by.join(', ')}]}` : 'layout');
  console.log(`${id}, untidiness ${LEVEL}: ${r.T.filter((t) => !t.guest && t.loose).length} loose and ${r.T.filter((t) => !t.guest && !t.loose).length} fixed things. INSIDE EACH OTHER ${bad.length} (${bad.filter((e) => e.seen > 0).length} in sight), IN THE AIR ${r.air.length} (${r.air.filter((e) => e.seen > 0).length}), held only at the side ${r.side.length}, stands badly ${r.stands.length}, loose parts ${r.parts.length}, let into house or furniture ${r.built.length}, right that way ${r.fine}`); for (const s of room.say) console.log(`   ${s}`);
  const part = (title, list, line) => { const l = list.filter(q); if (!l.length) return; console.log(`\n${title}`); l.slice(0, top).forEach((e, i) => console.log(`${String(i + 1).padStart(3)}  ${line(e)}`)); if (l.length > top) console.log(`     and ${l.length - top} more (--all, or --top ${l.length})`); };
  part('INSIDE EACH OTHER: mm deep | seen from 0..1 of the places around | x y z | what | the shortest way out for the first one', r.inside, (e) => `${String(e.mm).padStart(5)} mm${e.good ? ' (fine)' : ''} | ${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)} ${e.whole ? 'WHOLLY IN' : 'in'} ${who(e.b)} | ${move(e.a, e.by)}`);
  part('IN THE AIR, touches nothing: mm above what is below | seen | x y z of its lowest place | what | cure', r.air, (e) => `${String(e.gap ?? '?').padStart(6)} mm | ${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)} above ${e.b ?? 'nothing'}, nearest: ${e.nearest} | ${e.gap !== null && e.gap < 80 ? move(e.a, [0, 0, -(e.gap - 0.3) / 1000].map((v) => +v.toFixed(4))) : 'give it its hook, shelf or place, or hide it'}`);
  part('HELD ONLY AT THE SIDE (a magnet, a hook, tape may be right; a thing without one is not)', r.side, (e) => `${String(e.gap ?? '?').padStart(6)} mm | ${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)} above ${e.b ?? 'nothing'}, touches ${e.touches.slice(0, 3).join(', ')}`);
  part('STANDS BADLY', r.stands, (e) => `${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)} ${e.what}: ${e.b.slice(0, 3).join(', ')}`);
  part('PARTS THAT TOUCH NOTHING (a matter of the asset, or of what it should be fixed to): mm to the rest of it', r.parts, (e) => `${String(e.mm ?? '>100').padStart(5)} mm | ${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)}: a piece of ${e.size.join(' x ')} mm, ${e.tris} triangles`);
  part('LET INTO THE HOUSE OR EACH OTHER (fixed things, mostly on purpose: look only at what is in sight)', opt.all ? r.built : r.built.filter((e) => e.seen > 0).slice(0, 15), (e) => `${String(e.mm).padStart(5)} mm | ${e.seen.toFixed(2)} | ${pt(e.at)} | ${who(e.a)} in ${who(e.b)}`);
  const slim = (e) => { const { s, l, t, places, ...x } = e; void s; void l; void t; void places; return x; }; store(path.join(OUT, foundName(id, LEVEL)), JSON.stringify({ room: id, level: LEVEL, scene: room.doc.hash, tidy: tidySign(maybe(TIDYALL)?.rooms?.[id]), inside: r.inside.map(slim), built: r.built.map(slim), air: r.air.map(slim), side: r.side.map(slim), stands: r.stands.map(slim), parts: r.parts.map(slim) })); console.log(`\n   the whole list: ${path.relative(ROOT, path.join(OUT, foundName(id, LEVEL))).replaceAll("\\", "/")}`);
}
void WAYS;
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main().catch((e) => { console.log(`NOT DONE: ${e.message}`); process.exitCode = 3; });
