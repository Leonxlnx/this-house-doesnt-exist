// Works beside the page for distant.js: simpler shapes, packed into buffers that go to the card as they are, and pictures read from their files.
// What a shape looks like in its coarser sizes is looked up before it is made: in build/far/<room>.bin beside the rooms (cook/lanes/E/tools_draw_calls/shapes.mjs writes it), then in the browser's own
// store, where everything goes that had to be made. Both are found by the shape itself (distant_pack.js, nameOf), so nothing goes wrong when a room is packed again: what changed is made anew.
import { MeshoptSimplifier } from 'meshoptimizer/simplifier';
import { ZSTDDecoder } from 'three/examples/jsm/libs/zstddec.module.js';
import { buffers, join, nameOf, pack } from './distant_pack.js';
import { facts, reach, sizes, skip } from './pictures.js';

const HEAD = 65536, MOST = 30000; let zstd = null, ready = null;
const FAR = new URL('/build/far/', self.origin).href;      // with its origin: the start pack (app/start.mjs) makes workers out of blobs, and there '/build/far/' alone is no address: from 27 Dec 13:15 on nothing of it was found, and nobody said so
let said = false; const told = (e) => { if (!said) console.warn(`[distant] build/far: ${e?.message ?? e}. The coarser shapes are made here, that takes minutes`); said = true; };
/** Bytes from .. to of a file. Chrome cannot read some partial answers back from its cache when others ask for pieces of the same file (ERR_CACHE_READ_FAILURE, that also comes in the middle of an answer): then once more past the cache, and a last time a little later. */
async function part(url, from, to) {
  for (let turn = 0; ; turn++) try {
    const r = await fetch(url, { headers: { Range: `bytes=${from}-${to - 1}` }, cache: turn ? 'no-store' : 'default' }); if (!r.ok) throw Object.assign(new Error(`${url}: ${r.status}`), { told: r.status < 500 }); return { bytes: new Uint8Array(await r.arrayBuffer()), whole: r.status === 200 };
  } catch (e) { if (e.told || turn >= 2) throw e; if (turn) await new Promise((ok) => { setTimeout(ok, 1500); }); }
}
/** The sizes of a picture that are not larger than most, as blocks of the card, the largest first. smaller: the file holds larger ones. null: not a picture that can be cut. */
async function picture({ url, most }) {
  ready ??= (zstd = new ZSTDDecoder()).init(); await ready; let { bytes, whole } = await part(url, 0, HEAD); const f = facts(bytes); if (!f?.cut) return null; const k = skip(f, most), end = reach(f, k);
  if (!whole && end > bytes.length) { const b = await part(url, bytes.length, end); if (b.whole) bytes = b.bytes; else { const all = new Uint8Array(bytes.length + b.bytes.length); all.set(bytes); all.set(b.bytes, bytes.length); bytes = all; } }
  const mips = sizes(bytes, f, k, (b, n) => zstd.decode(b, n)).map(({ data, width, height }) => ({ data, width, height })); return { mips, smaller: k > 0 };
}

// ---------------------------------------------------------------- what was made before
const files = new Map(); let index = null;
/** The file of a room: name -> {lists, offs}. Head: length of the text, the text [{k, o, l: lengths, w: bytes of a number}], then the numbers, everything on whole fours. */
function beside(room) {
  let f = files.get(room); if (f) return f; index ??= fetch(`${FAR}index.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : {})).catch((e) => { told(e); return {}; });
  f = index.then(async (list) => {
    const e = list.rooms?.[room], out = new Map(); if (!e) return out; const r = await fetch(`${FAR}${e.file}?v=${e.tag}`); if (!r.ok) return out;
    let b = await r.arrayBuffer(); const h = new Uint8Array(b, 0, 2); if (h[0] === 0x1f && h[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    const n = new Uint32Array(b, 0, 1)[0]; let at = 4 + n; for (const x of JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n)))) { const lists = x.l.map((m) => { if (!m) return null; const a = x.w === 2 ? new Uint16Array(b, at, m) : new Uint32Array(b, at, m); at += Math.ceil(a.byteLength / 4) * 4; return a; }); out.set(x.k, { lists, offs: x.o }); }
    return out;
  }).catch((e) => { told(e); return new Map(); }); files.set(room, f); return f;
}
let base = null;
const store = () => (base ??= new Promise((ok) => {
  try { const q = indexedDB.open('house shapes', 1); q.onupgradeneeded = () => q.result.createObjectStore('shapes'); q.onerror = q.onblocked = () => ok(null); q.onsuccess = () => { const db = q.result; db.onversionchange = () => db.close(); const c = db.transaction('shapes').objectStore('shapes').count(); c.onsuccess = () => { if (c.result > MOST) db.transaction('shapes', 'readwrite').objectStore('shapes').clear(); ok(db); }; c.onerror = () => ok(db); }; } catch { ok(null); }
}));
/** Looks these names up in the browser's store and adds what is there. Which names it has is asked once: thousands of questions for what is not there took longer than making it. */
let has = null;
async function own(names, to) {
  if (!names.length) return; const db = await store(); if (!db) return; has ??= new Promise((ok) => { try { const q = db.transaction('shapes').objectStore('shapes').getAllKeys(); q.onsuccess = () => ok(new Set(q.result)); q.onerror = () => ok(new Set()); } catch { ok(new Set()); } }); const all = await has; names = names.filter((k) => all.has(k)); if (!names.length) return;
  await new Promise((ok) => { try { const t = db.transaction('shapes'), s = t.objectStore('shapes'); for (const k of names) { const q = s.get(k); q.onsuccess = () => { if (q.result?.lists) to.set(k, q.result); }; } t.oncomplete = t.onerror = t.onabort = () => ok(); } catch { ok(); } });
}
async function keep(room, fresh) { const db = await store(); if (!db || !fresh.size) return; try { const t = db.transaction('shapes', 'readwrite'), s = t.objectStore('shapes'); for (const [k, x] of fresh) s.put({ room, offs: x.offs, lists: x.lists.map((l) => l && (l.BYTES_PER_ELEMENT === 4 && l.every((v) => v < 65536) ? Uint16Array.from(l) : l)) }, k); } catch { /* full, or not allowed: made anew the next time */ } }

const used = new Map();      // room -> names that were asked for, for the tool that writes the files
async function shapes(job) {
  const t0 = performance.now(), known = new Map(), names = new Set(), file = await beside(job.room), fresh = new Map(); for (const p of job.parts) { const k = nameOf(job.shapes[p.g], p, job); if (k) names.add(k); }
  const missing = []; for (const k of names) { const x = file.get(k); if (x) known.set(k, x); else missing.push(k); } const beside_ = known.size; await own(missing, known); if (!used.has(job.room)) used.set(job.room, new Set()); for (const k of names) used.get(job.room).add(k);
  if (known.size < names.size) await MeshoptSimplifier.ready; const t1 = performance.now(), out = pack(MeshoptSimplifier, job, known, fresh); return { out, room: job.room, fresh, facts: { look: t1 - t0, pack: performance.now() - t1, beside: beside_, own: known.size - beside_, made: fresh.size } };
}
self.onmessage = async ({ data: { id, job } }) => {
  try {
    if (job.kind === 'picture') { const out = await picture(job); self.postMessage({ id, out }, out ? [...new Set(out.mips.map((m) => m.data.buffer))] : []); return; }
    if (job.kind === 'used') { self.postMessage({ id, out: [...used].map(([room, s]) => [room, [...s]]) }); return; }
    if (job.kind === 'join') { const out = join(job.list); self.postMessage({ id, out }, buffers(out)); return; }
    const r = await shapes(job); self.postMessage({ id, out: r.out, facts: r.facts }, r.out.flatMap(buffers)); await keep(r.room, r.fresh);
  } catch (e) { self.postMessage({ id, error: String(e?.message ?? e) }); }
};
