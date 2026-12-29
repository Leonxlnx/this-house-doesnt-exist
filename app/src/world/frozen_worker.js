// A finished room (app/freeze.mjs), the half that needs no three.js: it runs beside the page. It fetches build/frozen/<room>.bin and the room file it was made from, unpacks both and
// puts the vertex and index memory of every batch together, so that the page only makes a few views. The other half: frozen.js. What is in the file: README of build/frozen is freeze.mjs.
//   file: 'HSFZ', version, bytes of the header, 0 (four numbers of 32 bits), header (JSON), then the lists it names, each at a multiple of 8.
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { inflate, unpackRoom } from './packed.js';

/** Count up when the form of the file changes, or when batches.js, crowd.js, records.js, moves.js, tidy.js or roomfile.js would lay a room out in another way: everything older is then not used. */
export const VERSION = 2;          // 1 was made without spec/moves (27 Dec, 20:25)
const MAGIC = 0x5a465348, ARRAYS = { f64: Float64Array, f32: Float32Array, i32: Int32Array, u32: Uint32Array, u16: Uint16Array, u8: Uint8Array }, TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
/** Numbers of a stream in `streams`: 0 it lies in the room file, 1 in the list `own`; first byte, count, numbers per corner, type (glTF code), normalized, bytes from one corner to the next. */
export const STREAM = 7;
/** Numbers of a shape in a batch in `parts`: shape, first corner, corners, first index, indices, number of the one member it belongs to + 2 (0: several). */
export const PART = 6;
export const NAMES = ['position', 'normal', 'uv', 'uv1'];

const round = (n) => Math.ceil(n / 8) * 8;
/** head: what goes along as JSON, lists: {name: typed array}. -> ArrayBuffer */
export function writeFrozen(head, lists) {
  const at = {}, kind = (a) => Object.keys(ARRAYS).find((k) => a instanceof ARRAYS[k]); let n = 0; for (const [k, a] of Object.entries(lists)) { at[k] = [kind(a), n, a.length]; n = round(n + a.byteLength); }
  const text = new TextEncoder().encode(JSON.stringify({ ...head, lists: at })), from = round(16 + text.length), out = new Uint8Array(from + n); new Uint32Array(out.buffer, 0, 4).set([MAGIC, VERSION, text.length, 0]); out.set(text, 16);
  for (const [k, a] of Object.entries(lists)) out.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength), from + at[k][1]); return out.buffer;
}
/** null when it is of another version. */
export function readFrozen(ab) {
  if (ab.byteLength < 16) return null; const h = new Uint32Array(ab, 0, 4); if (h[0] !== MAGIC || h[1] !== VERSION) return null; const head = JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 16, h[2]))), from = round(16 + h[2]), lists = {};
  for (const [k, [type, at, n]] of Object.entries(head.lists)) lists[k] = new ARRAYS[type](ab, from + at, n); return { head, lists };
}

/** The view of a stream. rest: also what lies between its rows. */
export function viewOf(streams, s, blocks, starts, own) {
  const o = s * STREAM, from = streams[o + 1], n = streams[o + 2], items = streams[o + 3], T = TYPES[streams[o + 4]], step = streams[o + 6], size = T.BYTES_PER_ELEMENT; let b = own.buffer, at = own.byteOffset + from;
  if (streams[o] === 0) { let lo = 0, hi = starts.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (starts[m] <= from) lo = m; else hi = m - 1; } const B = blocks[lo], view = ArrayBuffer.isView(B); b = view ? B.buffer : B; at = from - starts[lo] + (view ? B.byteOffset : 0); if (view) { const end = B.byteOffset + B.byteLength; return { array: new T(b, at, Math.floor(Math.min(n * step, end - at) / size)), n, items, step: step / size, normalized: streams[o + 5] === 1 }; } }      // a view: of a finished file (ready.js)
  return { array: new T(b, at, Math.floor(Math.min(n * step, b.byteLength - at) / size)), n, items, step: step / size, normalized: streams[o + 5] === 1 };
}

/** Vertex and index memory of every batch: [{names, arrays: [typed array], items: [n], normalized: [bool], index}]. */
function fill(head, L, blocks, starts) {
  const seen = new Map(), view = (s) => { let v = seen.get(s); if (!v) seen.set(s, (v = viewOf(L.streams, s, blocks, starts, L.own))); return v; };
  return head.batches.map((b) => {
    const first = L.parts[b.parts[0] * PART], names = [], arrays = [], items = [], normalized = [], streams = [];
    NAMES.forEach((name, k) => { const s = L.shapes[first * 5 + k]; if (s < 0) return; const v = view(s); names.push(name); streams.push(k); items.push(v.items); normalized.push(v.normalized); arrays.push(new v.array.constructor(b.verts * v.items)); });
    const indexed = L.shapes[first * 5 + 4] >= 0, index = indexed ? new (b.verts > 65535 ? Uint32Array : Uint16Array)(b.idx) : null, member = b.runs ? new Float32Array(b.verts) : null;
    for (let p = b.parts[0]; p < b.parts[1]; p++) {
      const o = p * PART, g = L.parts[o], v0 = L.parts[o + 1], vn = L.parts[o + 2], i0 = L.parts[o + 3], own = L.parts[o + 5]; if (member && own) member.fill(own, v0, v0 + vn);
      streams.forEach((k, j) => {
        const v = view(L.shapes[g * 5 + k]), w = v.items, src = v.array, step = v.step, to = arrays[j]; if (step === w) { to.set(src.subarray(0, vn * w), v0 * w); return; }
        for (let c = 0; c < w; c++) for (let i = 0, t = v0 * w + c, q = c; i < vn; i++, t += w, q += step) to[t] = src[q];
      });
      if (index) { const src = view(L.shapes[g * 5 + 4]).array, n = L.parts[o + 4]; for (let i = 0; i < n; i++) index[i0 + i] = src[i] + v0; if (b.room) index.fill(v0, i0 + n, i0 + b.room[p - b.parts[0]]); }
    }
    for (let i = 0, at = b.more[1]; i < b.more[0].length; i += 2) { const [to, n] = [b.more[0][i], b.more[0][i + 1]]; index.set(L.coarse.subarray(at, at + n), to); at += n; }      // the coarser sizes (crowd.js), as they lie in the buffer
    if (member) { names.push('hsMember'); arrays.push(member); items.push(1); normalized.push(false); }
    return { names, arrays, items, normalized, index };
  });
}
/** frozen: the file, room: the .glb, both without gzip. -> {head, lists, blocks, starts, stored, memory} or null when they do not belong together. MeshoptDecoder has to be ready. */
export function assemble(frozen, room) {
  const f = readFrozen(frozen); if (!f || (f.head.bytes ?? room.byteLength) !== room.byteLength) return null; const parts = unpackRoom(room, MeshoptDecoder); if (!parts || parts.acc.length !== f.head.acc) return null;
  return { head: f.head, lists: f.lists, blocks: parts.blocks, starts: parts.starts, stored: parts.stored, memory: fill(f.head, f.lists, parts.blocks, parts.starts) };
}
export const handOver = (r) => [...new Set([...r.blocks, r.starts.buffer, r.lists.streams.buffer, ...r.memory.flatMap((m) => [...m.arrays.map((a) => a.buffer), ...(m.index ? [m.index.buffer] : [])])])];

const get = async (url) => { const r = await fetch(url, { cache: /[?&]v=/.test(url) ? 'default' : 'no-cache' }); if (!r.ok) throw new Error(`${url}: ${r.status}`); return inflate(await r.arrayBuffer()); };
/** Both files and all of the work above. */
export async function fetchFrozen({ frozen, room }) { const [a, b] = await Promise.all([get(frozen), get(room), MeshoptDecoder.ready]); return assemble(a, b); }
if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) {
  globalThis.onmessage = async ({ data }) => { try { const r = await fetchFrozen(data); if (r) globalThis.postMessage({ id: data.id, r }, handOver(r)); else globalThis.postMessage({ id: data.id, error: 'does not fit' }); } catch (e) { globalThis.postMessage({ id: data.id, error: String(e?.message ?? e) }); } };
  globalThis.postMessage({ ready: true });
}
