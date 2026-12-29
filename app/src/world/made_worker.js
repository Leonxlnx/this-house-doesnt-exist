// The half of made.js that runs beside the page: fetches what app/made.mjs has worked out (build/made/index.json, one packed file per picture or table), and works it out itself when the file does not fit.
// A file fits when it was made from the same numbers (input) and the same text of the function (code). The text is asked for at the dev server, as it lies in the tree: what the page runs is minified, there nothing can be
// compared. Where no sources are served (a finished build) the list is right by itself. So whoever changes a function sees the change at the next reload, only a second later, and app/made.mjs makes the file anew.
//   a file: 'HSMD', bytes of the header, header (JSON: info and where the lists lie), then the lists, each at a multiple of 8; all of it in gzip
import { makeLawn } from './made_lawn.js';
import { putTogether } from './made_wear.js';
import { digest, inputOf } from './made_digest.js';
export { digest, inputOf };

const MAGIC = 0x444d5348, ARRAYS = { f64: Float64Array, f32: Float32Array, i32: Int32Array, u32: Uint32Array, i16: Int16Array, u16: Uint16Array, i8: Int8Array, u8: Uint8Array }, round = (n) => Math.ceil(n / 8) * 8;
/** A picture of fx/paint.js: only its name goes in. */
const painted = (name) => ({ make: async () => ({ info: {}, lists: { data: (await import('../fx/paint.js')).PAINT[name]() } }), code: ['fx/paint.js'] });
/** What can be made: the function (numbers in, {info, lists} out) and the files its text lies in, from app/src. fit: the file is right for several numbers and says itself what of it (null: nothing); without `make` the page has to do it. */
export const RECIPES = {
  lawn: { make: makeLawn, code: ['world/made_lawn.js'] },
  wear: { fit: async (...a) => (await import('./made_wear.js')).putTogether(...a), code: ['render/wear_field.js', 'render/wear_marks.js', 'render/wear.json'] },
  noise3: painted('noise3'), bubbles: painted('bubbles'), terry: painted('terry'), weave: painted('weave'), atlas: painted('atlas'),
};

/** The number of every source: line ends do not count. */
export const codeOf = (texts) => texts.map((t) => (t === null ? null : digest(t.replace(/\r/g, ''))));

export function pack({ info, lists }) {
  const at = {}; let n = 0; for (const [k, a] of Object.entries(lists)) { at[k] = [Object.keys(ARRAYS).find((t) => a instanceof ARRAYS[t]), n, a.length]; n = round(n + a.byteLength); }
  const text = new TextEncoder().encode(JSON.stringify({ info, lists: at })), from = round(8 + text.length), out = new Uint8Array(from + n); new Uint32Array(out.buffer, 0, 2).set([MAGIC, text.length]); out.set(text, 8);
  for (const [k, a] of Object.entries(lists)) out.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength), from + at[k][1]); return out;
}
export function unpack(buffer) {
  const h = new Uint32Array(buffer, 0, 2); if (h[0] !== MAGIC) throw new Error('not a file of made.mjs'); const { info, lists: at } = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 8, h[1]))), from = round(8 + h[1]), lists = {};
  for (const [k, [type, o, n]] of Object.entries(at)) lists[k] = new ARRAYS[type](buffer, from + o, n); return { info, lists };
}

const files = new Map(), codes = new Map(); let index = null, base = '/build/', sources = '/src/';
const list = () => (index ??= fetch(`${base}made/index.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => j?.parts ?? {}).catch(() => ({})));
/** The text of a source as it lies in the tree, or null when nobody serves it. */
const text = (f) => fetch(`${sources}${f}?raw`, { cache: 'no-cache' }).then(async (r) => { if (!r.ok) return null; const t = await r.text(), m = /^\s*export default ("(?:[^"\\]|\\.)*")/.exec(t); return m ? JSON.parse(m[1]) : /^\s*[{[]/.test(t) ? t : null; }).catch(() => null);          // a .json comes as it is
const current = (e) => { const k = e.by.join(); let p = codes.get(k); if (!p) codes.set(k, (p = Promise.all(e.by.map(text)).then(codeOf))); return p.then((c) => c.every((x, i) => x === null || x === e.code[i])); };
const open = async (r) => { if (!r.ok) throw new Error(`${r.url}: ${r.status}`); return unpack(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); };
/** The file of this name, when it is there and was made with the functions of today. Asked for once. */
function file(name) {
  let p = files.get(name); if (!p) files.set(name, (p = list().then(async (l) => { const e = l[name]; if (!e) return null; const [ok, r] = await Promise.all([current(e), fetch(`${base}made/${e.file}`, { cache: 'force-cache' }).then(open)]); return ok ? { ...r, input: e.input } : null; }).catch(() => null))); return p;
}
const asked = new Set();          // somebody waits for it already: it goes to him and not ahead (what is sent is gone from here)
async function give({ name, input }) {
  asked.add(name); const f = await file(name), R = RECIPES[name]; files.delete(name); if (f) { if (!R.fit) { if (f.input === inputOf(input)) return { info: f.info, lists: f.lists, from: 'file' }; } else { const r = await R.fit(f, input); if (r) return { ...r, from: 'file' }; } }
  return R.make ? { ...(await R.make(input)), from: 'worker' } : null;
}
/** Ordered ahead: a file that is right for one set of numbers goes to the page at once, so whoever takes it there has it without waiting. r = null: nothing to give (the page then knows that this worker has nothing left to do). */
async function early(name) { const f = await file(name); if (asked.has(name)) return; if (!f || RECIPES[name].fit) { globalThis.postMessage({ early: name, r: null }); return; } files.delete(name); globalThis.postMessage({ early: name, r: f }, buffersOf(f.lists)); }
const buffersOf = (lists) => [...new Set(Object.values(lists).map((a) => a.buffer))];
if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) globalThis.onmessage = async ({ data }) => {
  if (data.base) { base = data.base; sources = data.sources; return; } if (data.ahead) { early(data.ahead); return; }
  try { const r = await give(data); globalThis.postMessage({ id: data.id, r }, r ? buffersOf(r.lists) : []); } catch (e) { globalThis.postMessage({ id: data.id, error: String(e?.message ?? e) }); }
};
