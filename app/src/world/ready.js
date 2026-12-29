// The rooms of the first real picture as finished memory (app/ready.mjs, build/ready): their numbers, light map, probes and the small sizes of their pictures lie in a few pieces side by side, not packed, and are only looked at
// where they lie. No worker, no unzipping. index.html asks for the pieces of the first room as soon as the picture of the small house stands (window.__ready).
//   room(id)       -> what frozen_worker.js makes of this room, or null: then it comes the usual way
//   bytes(path)    -> ArrayBuffer of a light map or of probes, or null       picture(path) -> {file, head} (pictures.js), or null
// A source with another tag than the one it was made from (app/start.mjs): null, silently. `?no=ready` leaves it out.
import { without } from '../render/config.js';

const KIND = { Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Int32Array, Float32Array, Float64Array };
export const VERSION = 2;
/** The value out of the pieces. Only the first one has a head. */
export function unfold(pieces) {
  const v = new DataView(pieces[0]); if (pieces[0].byteLength < 8 || v.getUint32(0, true) !== 0x31305248) throw new Error('not a file of app/ready.mjs'); const n = v.getUint32(4, true);
  const walk = (x) => { if (Array.isArray(x)) return x.map(walk); if (!x || typeof x !== 'object') return x; if (x.$) return new KIND[x.$[0]](pieces[x.$[1]], x.$[2] + (x.$[1] ? 0 : 8 + n), x.$[3]); const o = {}; for (const k of Object.keys(x)) o[k] = walk(x[k]); return o; };
  return walk(JSON.parse(new TextDecoder().decode(new Uint8Array(pieces[0], 8, n))));
}

/**
 * The finished physics of the house (build/rest/house.bin.gz) out of its pieces: Uint8Array, or null when there is none or it belongs to another file. For physics/image.js, catchMemory(). bytes: how long it has to be.
 * Its way through a worker of its own (fetch, unzip) was the longest wait of a start: 2 s on a half full machine, 24 s on a full one (28 Dec 09:55).
 */
export async function houseBlock(bytes, { early = globalThis.__ready, tags = globalThis.__start?.tags, base = '/build/ready/', get = globalThis.fetch.bind(globalThis) } = {}) {
  const j = await early?.index, e = j?.v === VERSION ? j.house : null; if (!e || e.bytes !== bytes || tags?.['rest/house.bin.gz'] !== e.from) return null; const all = new Uint8Array(bytes); let from = 0;
  await Promise.all(e.files.map(async (p) => { const at = from; from += p.bytes; const r = await get(`${base}${p.file}?v=${p.tag}`); if (!r.ok) throw new Error(`${p.file}: ${r.status}`); const b = await r.arrayBuffer(); if (b.byteLength !== p.bytes) throw new Error(`${p.file}: ${b.byteLength} bytes instead of ${p.bytes}`); all.set(new Uint8Array(b), at); })); return all;
}

export function createReady(sys, base = '/build/', { get = globalThis.fetch.bind(globalThis), early = globalThis.__ready ?? null, tags = () => globalThis.__start?.tags } = {}) {
  const on = !without(sys).has('ready') && !sys.shot && (!!early || !!globalThis.__readyWanted), open = new Map(), where = new Map(), S = { on, rooms: [], other: [], pictures: 0, bytes: 0, failed: [] }; let asked = null;
  const list = () => (asked ??= !on ? Promise.resolve(null) : Promise.resolve(early?.index ?? get(`${base}ready/index.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null))).then((j) => {
    if (j?.v !== VERSION) return null; for (const [id, e] of Object.entries(j.rooms)) { for (const p of e.pictures) where.set(p, id); for (const p of Object.keys(e.from)) if (!p.startsWith('rooms/') && !p.startsWith('frozen/')) where.set(p.replace(/\.gz$/, ''), id); } return j;
  }).catch(() => null));
  const own = (x) => x.buffer.slice(x.byteOffset, x.byteOffset + x.byteLength);
  async function fetched(id, e) {
    const parts = await Promise.all(e.files.map(async (p) => early?.files?.[p.file] ?? get(`${base}ready/${p.file}?v=${p.tag}`).then((r) => { if (!r.ok) throw new Error(`${p.file}: ${r.status}`); return r.arrayBuffer(); }))); parts.forEach((b, i) => { if (b?.byteLength !== e.files[i].bytes) throw new Error(`${e.files[i].file}: ${b?.byteLength} bytes instead of ${e.files[i].bytes}`); }); if (early?.files) for (const p of e.files) delete early.files[p.file];
    S.rooms.push(id); return unfold(parts);
  }
  /** Everything of a room, asked for once. */
  function whole(id) {
    let p = open.get(id); if (p) return p; p = list().then((j) => { const e = j?.rooms?.[id], T = tags(); if (!e || !T) return null; const bad = Object.entries(e.from).find(([f, t]) => T[f] !== t); if (bad) { S.other.push(`${id}: ${bad[0]}`); return null; } return fetched(id, e).then((v) => ({ e, v })); }).catch((x) => { S.failed.push(`${id}: ${x.message}`); return null; });
    open.set(id, p); return p;
  }
  return {
    on, stats: S, list,
    /** file: the name of the finished room in build/frozen that would be taken otherwise. Its memory belongs to whoever asked. */
    async room(id, file) { const o = on ? await whole(id) : null; if (!o || o.taken || o.e.frozen !== file) return null; o.taken = true; const { head, lists, stored, starts, memory, blocks } = o.v; o.v = { bytes: o.v.bytes, pictures: o.v.pictures }; return { head, lists, stored, starts, memory, blocks }; },
    async bytes(path) { if (!on) return null; await list(); const id = where.get(path); if (!id) return null; const o = await whole(id), b = o?.v.bytes?.[path]; if (!b) return null; delete o.v.bytes[path]; S.bytes++; return own(b); },
    async picture(path) { if (!on) return null; await list(); const id = where.get(path); if (!id) return null; const o = await whole(id), p = o?.v.pictures?.[path]; if (!p || tags()?.[path] !== p.tag) return null; S.pictures++; return { file: own(p.file), head: p.head }; },
    /** The house stands: what nobody has taken goes. */
    clear() { for (const p of open.values()) p.then((o) => { if (o) o.v = {}; }); },
  };
}
