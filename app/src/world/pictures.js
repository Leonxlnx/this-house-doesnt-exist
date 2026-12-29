// Pictures come in two steps, so that nobody waits for 280 MB: first the small sizes of every picture (up to 256 pixels, 13 MB for the first eight
// rooms), then, while one is already walking, the large ones, those of the room one stands in first. Our KTX2 files store the smallest size first, so
// step one is the beginning of the same file (a range request) and step two is the rest of it: nothing is loaded twice and there is no second set of
// files. A server that does not know ranges sends the whole file, then the picture is simply complete at once.
// The texture object stays the same all the time, also its copies in the materials: only what is on the card is exchanged. No shader changes.
// How large a picture gets is what one can see of it (since 27 Dec): the size is chosen that the card would look at anyway from the nearest place where the picture hangs (its tile in metres, the distance, the
// width of the canvas), so nothing looks different, but the ground floor needs a quarter of the 1270 MB that all its pictures have in full size. Before, they pushed each other out again and again: 514 times in
// nine minutes with 450 MB. Whoever walks up to a thing gets the next size before he is there (LEAD).
// All of it happens beside the page: a worker fetches and unpacks (pictures_worker.js), the card takes the rows in portions of a few hundred KB per picture (budget.js, send), and only when all of them are
// there do the materials change over. A graphics chip without memory of its own (Radeon 780M) takes it from the machine: the page keeps only the small sizes, and there is a limit for the large ones together (CARD).
// Beyond it, pictures nobody needs in that size give way, those of rooms far away first.
// Stills (sys.shot) and ?pictures=full load everything at once, as before. ?no=reach: always the full size, as before 27 Dec.
const HEAD = 65536;              // bytes of the first request: enough for the 256 pixels of two pictures out of three, the others need a second one of exactly the right length
const SMALL = 256, PARALLEL = 3, TRIES = 4, LOOK = 120;      // LOOK: ms between two looks at what is in sight now
const LEAD = 0.25, STRIDE = 0.6, CLOSE = 0.35, SHARPER = 1.35, TILE = 1.5;     // metres that one may come nearer before the next size is asked for, and seconds of walking; nearest distance that counts; room for the temporal pass that looks half a size sharper; metres of a picture that nobody says how large it is
const MOST = 4.5;                // so many times coarser at most (less): beyond that one would see it, and giving way does the rest
const LOOKS = 900;               // things looked at in one go
const FULL = 0.85;               // share of the limit that what is around may need. More: everything farther than an arm gets by with less, half a size at a time, instead of pushing each other out
const NONE = new Uint8Array(0);
const AGAIN = 1500;              // ms before a picture that did not arrive is asked for once more, then twice and three times as long
const MAPS = ['map', 'normalMap', 'roughnessMap', 'emissiveMap'];
const CARD = { low: 250, medium: 450, best: 450, high: 800 };     // MB of large pictures: 16 GB in the machine, half of it for the chip at most, and shadow maps, light maps, targets want their share

// ------------------------------------------------------------------ the file (KTX 2.0: 80 bytes of head, then 24 per size: place, length, length unpacked)
const big = (v, o) => v.getUint32(o, true) + v.getUint32(o + 4, true) * 4294967296;
/** What a file holds: {w, h, levels: [{at, length, raw}], cut: may it be shortened?}. Needs the first 80 + 24 x sizes bytes. */
export function facts(bytes) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength); if (v.byteLength < 104 || v.getUint32(0) !== 0xab4b5458) return null;
  const w = v.getUint32(20, true), h = v.getUint32(24, true), n = Math.max(1, v.getUint32(40, true)), pack = v.getUint32(44, true); if (v.byteLength < 80 + 24 * n) return null;
  const levels = Array.from({ length: n }, (_, i) => ({ at: big(v, 80 + 24 * i), length: big(v, 88 + 24 * i), raw: big(v, 96 + 24 * i) }));
  return { w, h, levels, pack, cut: v.getUint32(12, true) !== 0 && (pack === 0 || pack === 2) && v.getUint32(28, true) === 0 && v.getUint32(36, true) === 1 };     // blocks of the card, one plain picture
}
/** Number of large sizes to leave out so that no side is longer than most. Blocks are 4 x 4: the largest size that stays must be a multiple of 4. */
export function skip(f, most) { let k = 0; while (k < f.levels.length - 1 && Math.max(f.w >> k, f.h >> k) > most) k++; while (k > 0 && ((f.w >> k) % 4 || (f.h >> k) % 4 || (f.w >> k) < 4 || (f.h >> k) < 4)) k--; return k; }
/** Bytes from the start of the file that hold the sizes from k on. */
export const reach = (f, k) => f.levels.slice(k).reduce((m, l) => Math.max(m, l.at + l.length), 0);
/** The same file without its k largest sizes. bytes must hold reach(f, k). */
export function shorten(bytes, f, k) {
  const end = reach(f, k), out = bytes.slice(0, end), v = new DataView(out.buffer); if (!k) return out;
  v.setUint32(20, Math.max(1, f.w >> k), true); v.setUint32(24, Math.max(1, f.h >> k), true); v.setUint32(40, f.levels.length - k, true); out.copyWithin(80, 80 + 24 * k, 80 + 24 * f.levels.length); return out;
}
/** All sizes from k on, unpacked: what a CompressedTexture calls mipmaps. unzip(bytes, length) is only asked for packed files. */
export function sizes(bytes, f, k, unzip) {
  return f.levels.slice(k).map((l, i) => { const part = bytes.subarray(l.at, l.at + l.length), data = f.pack === 2 ? unzip(part, l.raw) : part.slice(); return { data, width: Math.max(1, f.w >> (k + i)), height: Math.max(1, f.h >> (k + i)), depth: 0 }; });
}

/** Is it a packed file with blocks as the card takes them? three.js unpacks those on the page (Basis files, without a format of the card, it gives to workers of its own). */
export const packed = (b) => { const v = new DataView(b.buffer, b.byteOffset, b.byteLength); return v.byteLength > 104 && v.getUint32(0) === 0xab4b5458 && v.getUint32(12, true) !== 0 && v.getUint32(44, true) === 2; };
/** The same file, unpacked: any number of layers and sizes. The page only has to read its head then. */
export function flatten(bytes, unzip) {
  const { levels } = facts(bytes), front = Math.min(...levels.map((l) => l.at)); let size = front; const at = levels.map((l) => { const p = (size + 15) & ~15; size = p + l.raw; return p; }), out = new Uint8Array(size), v = new DataView(out.buffer), put = (o, n) => { v.setUint32(o, n % 4294967296, true); v.setUint32(o + 4, Math.floor(n / 4294967296), true); };
  out.set(bytes.subarray(0, front)); v.setUint32(44, 0, true); levels.forEach((l, i) => { out.set(unzip(bytes.subarray(l.at, l.at + l.length), l.raw), at[i]); put(80 + 24 * i, at[i]); put(88 + 24 * i, l.raw); }); return out;
}

// ------------------------------------------------------------------ over the wire
/** Bytes from..to-1 of a file. {bytes, whole}: whole = the server sent all of it, or there is no more. */
export async function part(get, url, from, to) {
  const r = await get(url, { headers: { Range: `bytes=${from}-${to - 1}` } }); if (r.status === 200) return { bytes: new Uint8Array(await r.arrayBuffer()), whole: true, from: 0 }; if (r.status !== 206) throw new Error(`${url}: ${r.status}`);
  const total = +(/\/(\d+)$/.exec(r.headers.get('Content-Range') ?? '')?.[1] ?? Infinity), bytes = new Uint8Array(await r.arrayBuffer()); return { bytes, whole: from === 0 && bytes.length >= total, from };
}
export const join = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };

/** The size from which on the sides are multiples of 4: blocks of the card. */
const fit = (f, k) => { while (k > 0 && ((f.w >> k) % 4 || (f.h >> k) % 4 || (f.w >> k) < 4 || (f.h >> k) < 4)) k--; return k; };

/** Hooks into the texture loader of the world. Call it at the end of world.init(), before the first room is loaded. get, unpack(bytes, k): for tests, otherwise a worker does both. */
export function createPictures(sys, { get = null, unpack = null, flat = null, small = SMALL, tree = '/build/tex/', card = null } = {}) {
  const W = sys.world, ktx = W.textures.ktx2(); if (!ktx || typeof ktx.parse !== 'function' || sys.shot || sys.params?.get('pictures') === 'full') return null;      // no parse(): the loader of test/join, which only knows whole files
  const whole = ktx.loadAsync.bind(ktx), parse = (b) => new Promise((ok, no) => { ktx.parse(b, ok, no); }), all = [], bySource = new WeakMap(), byName = new Map(), fetchPart = get ?? ((u, o) => fetch(u, o)), beside = get || unpack ? null : inWorker(true), reachOff = (sys.params?.get('no') ?? '').split(',').includes('reach');
  // everything that this loader reads is unpacked by the worker (light maps are files of another kind and do not come this way); if that fails the page does it as before
  const plain = ktx.parse.bind(ktx), beside_ = flat ?? (beside ? (b) => beside({ flat: b }).then((x) => x.file) : null); if (beside_) ktx.parse = (buffer, done, no) => { if (!packed(new Uint8Array(buffer))) plain(buffer, done, no); else beside_(buffer).then((b) => { S.beside++; plain(b.buffer, done, no); }, () => plain(buffer, done, no)); };
  let going = 0, open = false, looks = 0, less = 1, stale = true;
  const S = { beside: 0, small: 0, large: 0, first: 0, later: 0, failed: 0, empty: 0, card: 0, given: 0, needed: 0, waiting: () => { let n = going; for (const e of all) if (!e.busy && e.tries < TRIES && want(e) < e.at) n++; return n; } };
  const least = () => (sys.quality === 'low' ? 1024 : Infinity), limit = () => (card ?? CARD[sys.quality] ?? CARD.high) * 1048576, name = (e) => e.url.slice(e.url.indexOf(tree) + tree.length - 4), bytesOf = (e, k) => e.f.levels.slice(k).reduce((s, l) => s + l.raw, 0);

  ktx.loadAsync = async (url, onProgress) => {
    if (!url.includes(tree)) return whole(url, onProgress);
    const own_ = await W.ready?.picture(url.slice(url.indexOf(tree) + tree.length - 4).replace(/\?.*$/, '')); if (own_) { const f = facts(own_.head); if (f?.cut) { const k = skip(f, small), t = await new Promise((ok, no) => { plain(own_.file, ok, no); }); return k ? keep(url, t, f, k, NONE) : t; } }      // unpacked already, no worker (ready.js)
    let a, f; try { a = await part(fetchPart, url, 0, HEAD); f = facts(a.bytes); } catch (e) { sys.report?.('picture', e); return whole(url, onProgress); }
    S.first += a.bytes.length; const own = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
    if (!f?.cut) return a.whole ? parse(own(a.bytes)) : whole(url, onProgress);
    const k = a.whole ? 0 : skip(f, small), end = reach(f, k); if (!a.whole && end > a.bytes.length) { const b = await part(fetchPart, url, a.bytes.length, end); S.first += b.bytes.length; a = b.from === 0 ? b : { bytes: join(a.bytes, b.bytes), whole: false }; if (b.from === 0) return parse(own(b.bytes)); }
    const t = await parse(own(k ? shorten(a.bytes, f, k) : a.bytes)); if (!k) return t; return keep(url, t, f, k, a.bytes);
  };
  /** From now on it gets the size that shows. head: the first bytes of the file, as far as they are here. */
  function keep(url, t, f, k, head) {
    // at: the size on the card now (0 is the largest), k: the small one, near: metres to the nearest thing that wears it, rank: how soon somebody sees it, tile: metres of the picture
    const e = { url, t, f, k, at: k, head, small: t.mipmaps, copies: [], rooms: new Set(), order: all.length, tries: 0, size: 0, seen: 0, sent: undefined, busy: false, carrier: null, near: undefined, goal: -1, rank: 9, d: Infinity, r: 9, tile: 0, later: 0 };
    const follow = (x) => { const clone = x.clone; x.clone = function () { const c = clone.call(this); if (e.sent !== undefined) c.anisotropy = e.sent; e.copies.push(c); follow(c); return c; }; }; follow(t);       // copies of copies too. Another filter would mean another copy on the card, and the page has no data for it any more
    bySource.set(t.source, e); all.push(e); S.small++; next(); return t;
  }

  // ---------------------------------------------------------------- how large, and who first
  /** The size that shows in the picture: with a finer one the card would not look at the finest rows at all. Without knowing where things stand it is the full one. by: so many times coarser. */
  function shows(e, by = less) {
    const most = skip(e.f, least()); if (e.near === undefined && can()) return e.k; if (e.near === null && !reachOff && e.away >= 3) return e.away >= 4.5 ? e.k : Math.min(e.k, fit(e.f, most + 1)); if (reachOff || e.near === null || e.near === undefined) return Math.min(most, e.k); if (e.near === Infinity) return e.k;
    const wide = (sys.canvas?.width || 1920) / 2 / Math.tan(((sys.view?.fov ?? 76) * Math.PI) / 360), d = Math.max(CLOSE, e.near - LEAD - STRIDE * Math.min(2, sys.budget?.way?.speed ?? 0)), need = ((wide / d) * SHARPER) / (d > 0.5 ? by : 1), has = Math.min(e.f.w, e.f.h) / (e.tile || TILE); return Math.min(e.k, fit(e.f, Math.max(most, Math.min(e.k, Math.floor(Math.log2(Math.max(1, has / need)))))));
  }
  /** The same, worked out once a round (measure) and when nothing is known. */
  const want = (e) => (e.near === undefined || e.goal < 0 ? shows(e) : e.goal);
  /** No room has it: the room is not built yet, or it belongs to something that is in no room at all. It gets what the others leave. */
  const loose = (e) => e.near === null && e.away === undefined;
  const can = () => !reachOff && !!(sys.budget?.near && W.plan && sys.camera?.position && W.records?.byRoom);
  /** Smaller comes first: the room one stands in, rooms in sight, where one is going, outdoors, then the rest. */
  function rank(e) {
    if (e.near !== null && e.near !== undefined) return e.rank; const v = W.visibility, B = sys.budget; let r = 9; for (const id of e.rooms) r = Math.min(r, B?.near && W.plan ? B.near(id) : id === v.cameraRoom ? 0 : v.visibleRooms?.has(id) ? 1 : v.exteriorRooms?.has(id) && v.visibleOutside !== false ? 2 : 3); return e.rooms.size ? r : 4;
  }
  function next() {
    while (open && going < PARALLEL) {
      let best = null, least_ = Infinity, goal = 0; const now = performance.now(); for (const e of all) {
        if (e.busy || e.later > now) continue; const k = want(e), must = e.at < Math.min(e.k, skip(e.f, least())); if (k >= e.at && !must) continue; const r = rank(e); if (r >= 3 && !must && S.card + bytesOf(e, k) - e.size > limit()) continue;          // what is out of sight may only take free room: if it pushed others out, two rooms out of sight would load each other away for ever
        const q = r * 1e6 - (e.at - k) * 2e5 + e.order; if (q < least_) { least_ = q; best = e; goal = k; }
      }
      if (!best) return; const more = bytesOf(best, goal) - best.size; if (S.card + more > limit()) makeRoom(more, best); change(best, goal);          // what is in sight gets sharp anyway
    }
  }
  /** Pictures that are finer than anybody can see give way, those out of sight first, the longest unseen before the others. In sight they get the size that shows, elsewhere the small one. */
  function makeRoom(more, but) {
    const list = all.filter((e) => e !== but && !e.busy && e.at < e.k && (rank(e) >= 3 || want(e) > e.at)).sort((a, b) => (rank(b) >= 3 ? 1 : 0) - (rank(a) >= 3 ? 1 : 0) || a.seen - b.seen); let free = limit() - S.card - more;
    for (const e of list) { if (free >= 0) break; const k = rank(e) >= 3 ? e.k : want(e); free += e.size - (k < e.k ? bytesOf(e, k) : 0); S.given++; change(e, k); }
  }
  /** Another size of the same picture: fetched and unpacked beside the page, sent in rows, then all copies change over at once. */
  function change(e, k) {
    const size = k < e.k ? bytesOf(e, k) : 0, old = e.size; e.busy = true; S.card += size - old; e.size = size; going++;
    grow(e, k).then(() => { e.tries = 0; }, (x) => { S.card += old - size; e.size = old; if (++e.tries < TRIES) { e.later = performance.now() + AGAIN * e.tries; const t = setTimeout(next, AGAIN * e.tries + 5); t.unref?.(); } else { e.later = Infinity; S.failed++; if (!x.empty) sys.report?.(`picture ${e.url}`, x); } }).finally(() => { e.busy = false; going--; next(); });
  }
  async function grow(e, k) {
    let mips = e.small; if (k < e.k) {
      const have = e.head.length, to = reach(e.f, k); if (beside) { const r = await beside({ url: new URL(e.url, location.href).href, head: e.head, from: have, to, k }); S.later += r.got; mips = r.mips; }
      else { const b = await part(fetchPart, e.url, have, to); S.later += b.bytes.length; mips = await (unpack ?? page)(b.from === 0 ? b.bytes : join(e.head, b.bytes), k); }
      // a size without bytes never goes to the card: it would be black there (27 Dec: 392 of them, floors and counters). The small sizes stay, it is asked for again, and it is reported once
      if (mips.some((m) => !(m.data?.byteLength > 0))) { const x = Object.assign(new Error(`came without its large sizes: ${e.url}`), { empty: true }); if (!S.empty++) sys.report?.('pictures', x); throw x; }
    }
    const c = carrier(e, mips), B = sys.budget; if (B?.send) { try { await B.send(c, { name: 'picture', rank: () => rank(e) + (B.lacks ? 1.5 : 0) }); } catch (x) { c.dispose(); throw x; } } else await W.work.run((function* () { sys.renderer?.initTexture?.(c); yield; })());
    swap(e, c, mips, k); if (k < e.k) { S.large++; for (const m of mips) m.data = null; } W.textures.count?.(name(e), k < e.k ? e.size : e.small.reduce((s, m) => s + m.data.byteLength, 0));          // on the card now and never sent again
  }
  /** A texture nobody wears: it holds the new sizes while they go up. Same filters as the copies, so that all of them find what it has brought to the card. */
  function carrier(e, mips) {
    const c = Object.getPrototypeOf(e.t).clone.call(e.t); c.source = new e.t.source.constructor({ width: mips[0].width, height: mips[0].height }); c.mipmaps = mips; c.anisotropy = W.textures.sharp ?? c.anisotropy; c.needsUpdate = true; return c;
  }
  /** Other sizes for the same texture and its copies. dispose first: three finds the old picture on the card by its old source. */
  function swap(e, c, mips, k) {
    const source = c.source; bySource.set(source, e); if (sys.renderer?.initTexture) { e.sent = c.anisotropy; Object.defineProperty(source, 'needsUpdate', { set() {}, configurable: true }); }
    for (const x of [e.t, ...e.copies]) { x.dispose(); x.anisotropy = c.anisotropy; x.source = source; x.mipmaps = mips.slice(); x.needsUpdate = true; } e.carrier?.dispose(); e.carrier = c; e.at = k; if (k < e.k) e.seen = performance.now();
  }

  // ---------------------------------------------------------------- where the pictures hang
  const wears = (id, m) => { for (const q of MAPS) { const e = m?.[q] && bySource.get(m[q].source); if (!e) continue; e.rooms.add(id); const h = m.userData?.hs; if (!h?.name) continue; let l = byName.get(h.name); if (!l) byName.set(h.name, (l = { list: [], d: Infinity, r: 9 })); if (!l.list.includes(e)) { l.list.push(e); const s = h.def?.size, t = Array.isArray(s) ? Math.max(s[0], s[1]) : s; e.tile = Math.max(e.tile, t > 0 ? t : TILE); } } };
  W.onRoom(function* (room) { const all = new Set(); room.group.traverse((n) => { if (!n.isMesh) return; if (Array.isArray(n.material)) for (const m of n.material) all.add(m); else all.add(n.material); }); yield; let i = 0; for (const m of all) { wears(room.id, m); if (++i % 60 === 0) yield; } });
  /** Things that were carried into this room or appeared in it: their pictures belong here now. The room one stands in only. */
  const met = new WeakSet(); function visitors() { const id = W.visibility.cameraRoom, list = W.records?.byRoom?.get(id); if (list) for (const r of list) { const m = r.material; if (!m || (r.name && met.has(m))) continue; if (typeof m === 'object') met.add(m); wears(id, m); } }
  /** Goes through the things of the rooms around, a few thousand at a time, and notes for every picture how near the nearest one is. One round takes about a second. */
  let round = null; function measure() {
    if (!can() || !byName.size) return; const B = sys.budget, p = sys.camera.position, by = W.records.byRoom;
    if (!round) { round = { rooms: [...by.keys()].filter((id) => B.near(id) < 4.5).sort((a, b) => B.near(a) - B.near(b)), i: 0, at: 0 }; for (const l of byName.values()) { l.d = Infinity; l.r = 9; } }
    let n = 0; while (round.i < round.rooms.length) {
      const id = round.rooms[round.i], list = by.get(id), ball = list?.ball, r = B.near(id); if (!ball) { round.i++; round.at = 0; continue; }
      for (; round.at < list.length; round.at++) { if (++n > LOOKS) return; const l = byName.get(list[round.at].name); if (!l) continue; const k = round.at * 4; const x = ball[k] - p.x, y = ball[k + 1] - p.y, z = ball[k + 2] - p.z, ball_ = ball[k + 3]; let d = Math.max(0, Math.sqrt(x * x + y * y + z * z) - ball_); if (d < l.d) { if (ball_ > 0.7) { n += 8; d = boxed(list[round.at], d); } if (d < l.d) l.d = d; } if (r < l.r) l.r = r; }
      round.i++; round.at = 0;
    }
    round = null; for (const e of all) { e.d = Infinity; e.r = 9; } for (const l of byName.values()) for (const e of l.list) { if (l.d < e.d) e.d = l.d; if (l.r < e.r) e.r = l.r; } const now = performance.now();
    for (const e of all) { if (!e.tile) { e.near = null; e.away = undefined; for (const id of e.rooms) { const r = B.near(id); if (!(e.away <= r)) e.away = r; } continue; } e.near = e.d; e.rank = e.r; if (e.r < 3) e.seen = now; } let sum = 0; for (let l = 1; l < MOST; l *= Math.SQRT2) { less = l; sum = 0; for (const e of all) { if (loose(e)) continue; e.goal = shows(e, less); if (e.goal < e.k) sum += bytesOf(e, e.goal); } if (sum <= FULL * limit()) break; }
    for (const e of all) { if (!loose(e)) continue; const k = shows(e), b = k < e.k ? bytesOf(e, k) : 0; if (sum + b <= FULL * limit()) { e.goal = k; sum += b; } else e.goal = e.k; }
    S.needed = Math.round(sum / 1048576); S.less = +less.toFixed(1); stale = true;
  }
  /** The nearest point of a large thing: the box of its shape instead of the ball around it. A wall of cabinets is ten metres long, and one always stands inside its ball. */
  const _i = { m: null, p: null }; function boxed(r, d) {
    const g = r.mesh?.geometry, b = g?.boundingBox; if (!b || !r.mesh.matrixWorld) return d; _i.m ??= r.mesh.matrixWorld.clone(); _i.p ??= sys.camera.position.clone(); _i.m.copy(r.mesh.matrixWorld).invert(); return b.distanceToPoint(_i.p.copy(sys.camera.position).applyMatrix4(_i.m));
  }
  sys.events.on('quality', () => { for (const e of all) e.goal = -1; stale = true; next(); });       // from low to better and back: another size
  const look = () => { if (++looks % 8 === 0) visitors(); const t = performance.now(); measure(); if (stale || !can()) { stale = false; next(); } sys.budget?.spend?.('which pictures', performance.now() - t); }, start = () => { if (open) return; open = true; next(); const t = setInterval(look, LOOK); t.unref?.(); };
  sys.events.on('load', (l) => { if (l.loaded >= l.total) start(); }); sys.events.on('loaded', start);
  /** For distant.js. small: the sizes of a picture up to 256 across as blocks of the card, the largest first, or null. keyOf: the same for all copies of a picture, whatever size is on the card. */
  const small256 = (t) => { const e = bySource.get(t.source); if (e) return e.small; const m = t.mipmaps; if (!m?.length) return null; let k = 0; while (k < m.length - 1 && Math.max(m[k].width, m[k].height) > SMALL) k++; return m[k].data ? m.slice(k) : null; };
  return { stats: S, start, look, small: small256, keyOf: (t) => bySource.get(t.source) ?? t.source, /** For tests and lists: every picture with the size it has and the one it should have. */ list: () => all.map((e) => ({ name: name(e), w: e.f.w, h: e.f.h, at: e.at, want: want(e), near: e.near, rank: rank(e), tile: e.tile, mb: e.size / 1048576 })) };
}

/** Fetching and unpacking 5 MB beside the page (pictures_worker.js). Resolves with {mips, got}. */
/** at once: it begins right now. On a full machine it took 3.4 s from the first question until it was there, and the first room waited for it (28 Dec 07:50). */
function inWorker(atOnce = false) {
  let w = null, n = 0; const open = new Map(), hire = () => { w = new Worker(new URL('./pictures_worker.js', import.meta.url), { type: 'module' }); w.onmessage = ({ data }) => { const j = open.get(data.id); open.delete(data.id); if (!j) return; if (data.error) j.no(new Error(data.error)); else j.ok(data); }; w.onerror = (e) => { w?.terminate?.(); w = null; for (const j of open.values()) j.no(new Error(e.message ?? 'the worker for pictures has gone')); open.clear(); }; }; if (atOnce) try { hire(); } catch { w = null; }
  return (job) => new Promise((ok, no) => {
    if (!w) hire(); open.set(++n, { ok, no }); w.postMessage({ id: n, ...job });
  });
}
const page = () => { throw new Error('unpack is missing'); };
