// The files of build/instant beside the page: fetch, unzip, put the numbers together as the card wants them (app/instant.mjs says how they were taken apart). No imports, so it runs from any address,
// and the page can use the same functions when it has no worker (instant.js).
/** ArrayBuffer without gzip around it. The size stands in the last four bytes, so every piece goes straight to its place; not over a Blob, whose bytes take the way through another process of the browser. */
export async function unzip(b) {
  const h = new Uint8Array(b); if (!(h[0] === 0x1f && h[1] === 0x8b)) return b; const out = new Uint8Array(new DataView(b).getUint32(b.byteLength - 4, true)), z = new DecompressionStream('gzip'), w = z.writable.getWriter(), r = z.readable.getReader(); let at = 0; w.write(h).catch(() => {}); w.close().catch(() => {});      // what is wrong with the file is told by read()
  for (;;) { const { done, value } = await r.read(); if (done) break; out.set(value, at); at += value.length; } if (at !== out.length) throw new Error(`${at} bytes instead of ${out.length}`); return out.buffer;
}
/** u16 columns of n rows, low bytes and high bytes apart, differences to the row before -> rows. */
function rows(b, w) { const n = b.length / 2 / w, out = new Uint16Array(n * w); let o = 0; for (let c = 0; c < w; c++) { let last = 0; for (let i = 0, k = c; i < n; i++, k += w) { const z = b[o + i] | (b[o + n + i] << 8); last = (last + ((z >>> 1) ^ -(z & 1))) & 65535; out[k] = last; } o += n * 2; } return out; }
/** Blocks of w bytes whose bytes lie apart. */
function blocks(b, w) { const n = b.length / w, out = new Uint8Array(b.length); for (let c = 0; c < w; c++) for (let i = 0, k = c, o = c * n; i < n; i++, k += w) out[k] = b[o + i]; return out; }
/** A room: {min, span, solid, things, cut, corners, vertices, index, wide, table, pictures: [{size, layers, levels, data}], light: {w, h, data}}. */
export function room(ab) {
  const v = new DataView(ab), n = v.getUint32(4, true), all = new Uint8Array(ab); if (v.getUint32(0, true) !== 0x314e4948) throw new Error('not a file of app/instant.mjs'); const f = JSON.parse(new TextDecoder().decode(all.subarray(8, 8 + n))), P = f.parts, part = (k) => all.subarray(8 + n + P[k][0], 8 + n + P[k][0] + P[k][1]);
  const out = { min: f.min, span: f.span, solid: f.solid, things: f.things, cut: f.cut, pieces: f.pieces ?? null, corners: f.corners, vertices: rows(part('vertices'), 10), wide: P.index[3] === 4, index: rows(part('index'), P.index[3] / 2), table: new Float32Array(part('table').slice().buffer), materials: P.table[2], pictures: [], light: P.light ? { w: P.light[2], h: P.light[3], data: part('light').slice() } : null };
  for (const k of Object.keys(P)) if (/^t\d+$/.test(k)) out.pictures.push({ size: P[k][2], layers: P[k][3], levels: P[k][4], data: blocks(part(k), 8) }); return out;
}
/** The depths seen from the sun: one Uint16Array per picture. */
export function sun(ab, sizes) {
  const b = new Uint8Array(ab), out = []; let o = 0;
  for (const N of sizes) { const n = N * N, a = new Uint16Array(n); for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const z = b[o + i] | (b[o + n + i] << 8), l = x ? a[i - 1] : 0, u = y ? a[i - N] : 0, c = x && y ? a[i - N - 1] : 0; a[i] = l + u - c + ((z >>> 1) ^ -(z & 1)); } out.push(a); o += n * 2; } return out;
}
/** What the rooms mirror: one word a point (9995). */
export const photos = (ab) => new Uint32Array(blocks(new Uint8Array(ab), 4).buffer);
const lists = (r) => (r instanceof Uint32Array ? [r.buffer] : Array.isArray(r) ? r.map((a) => a.buffer) : [r.vertices.buffer, r.index.buffer, r.table.buffer, ...r.pictures.map((p) => p.data.buffer), ...(r.light ? [r.light.data.buffer] : [])]);
export async function fetched(url, kind, sizes) { const a = await fetch(url); if (!a.ok) throw new Error(`${url}: ${a.status}`); const b = await unzip(await a.arrayBuffer()); return kind === 'sun' ? sun(b, sizes) : kind === 'photos' ? photos(b) : room(b); }
if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) globalThis.onmessage = async ({ data: { nr, url, kind, sizes } }) => { try { const r = await fetched(url, kind, sizes); globalThis.postMessage({ nr, r }, lists(r)); } catch (e) { globalThis.postMessage({ nr, error: String(e?.message ?? e) }); } };
