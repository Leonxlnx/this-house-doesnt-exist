// The rooms of the first real picture as finished memory: build/ready/<room>-<hash>-<n>.bin, pieces of at most 5 MB, NOT packed, and build/ready/index.json. The page (src/world/ready.js) takes them without a worker, without
// unzipping and without putting anything together: what frozen_worker.js makes of a room, its light map, its probes and the small sizes of its pictures lie there as the card wants them.
// And the finished physics of the whole house (build/rest/house.bin.gz, app/rest.mjs) the same way, 75 MB in pieces: one worker that fetched and unzipped it took 2 s on a half full machine and 24 s on a full one (28 Dec 09:55), and no door opens before it is there.
//   node app/ready.mjs            after app/freeze.mjs, app/small.mjs, app/rest.mjs or a pack. Says "nothing has changed" when all fits. A few seconds, reads only finished files, builds no room
// Why: on 28 Dec 07:50 (second visit, full machine) the first real room waited 2.5 s for the workers of the rooms to begin, 1.4 s for its numbers and 3.4 s for the worker of the pictures to begin: 7.3 s, of which 0.3 s were work.
// Nothing old can be shown: every source stands in the index with its tag (start.mjs), and a room with one other tag is taken the usual way (frozen.js, files.js), silently.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import crypto from 'node:crypto'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { assemble } from './src/world/frozen_worker.js';
import { facts, skip, shorten, flatten } from './src/world/pictures.js';

/** The room one stands in at the start first. The others are what stands beside it; the large ones (kitchen, garden) are cheaper with a worker: 60 and 90 MB would be on their way. */
export const ROOMS = ['f1_foyer', 'f1_dining', 'f1_living', 'f1_study'], VERSION = 2;
const BUILD = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'build'), PIECE = 5e6, SMALL = 256;
const sha = (b) => crypto.createHash('sha1').update(b).digest('hex').slice(0, 12), tagOf = (st) => `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`;      // tagOf as in start.mjs
const json = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), open = (f) => { const b = fs.readFileSync(f), u = b[0] === 0x1f && b[1] === 0x8b ? zlib.gunzipSync(b) : b; return u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength); };
const paths = (v, out) => { if (typeof v === 'string') { if (/^tex\/.+\.ktx2$/.test(v)) out.add(v); } else if (v && typeof v === 'object') for (const x of Object.values(v)) paths(x, out); return out; };

/** Files a room is made of here, as the page would ask for them, with their tags now. */
function sources(build, m, zip, frozen, also) { const packed = (p) => (zip?.[p] ? `${p}.gz` : p), l = [`frozen/${frozen.file}`, packed(m.glb), ...(m.lightmaps?.sky ? [packed(m.lightmaps.sky)] : []), ...(m.probes ? [packed(m.probes)] : []), ...also.map(packed)]; return Object.fromEntries(l.map((p) => [p, tagOf(fs.statSync(path.join(build, p)))])); }
function lists(build) { const M = json(path.join(build, 'manifest.json')); return { M, frozen: json(path.join(build, 'frozen', 'index.json')).rooms, defs: json(path.join(build, M.materials ?? 'materials.json')) }; }
/** One word for everything a file is made of. */
const stampOf = (e) => sha(JSON.stringify([VERSION, e]));
function wanted(build) {
  const { M, frozen, defs } = lists(build), seen = new Set(), out = []; for (const id of ROOMS) {
    const m = M.rooms.find((r) => r.id === id), f = frozen[id]; if (!m || !f) continue; const also = id === ROOMS[0] && /\.bc6$/i.test(M.sky?.large ?? '') ? [M.sky.large] : [], from = sources(build, m, M.zip, f, also), pics = [];      // also: the sky, without which there is no first picture (start/sky_at_once.js)
     const head = readHead(path.join(build, 'frozen', f.file));
    for (const n of head.names) for (const p of paths(defs[n], new Set())) if (!seen.has(p)) { seen.add(p); try { pics.push([p, tagOf(fs.statSync(path.join(build, p)))]); } catch { /* not there */ } } pics.sort((a, b) => (a[0] < b[0] ? -1 : 1));
    out.push({ id, m, f, from, also, pics, of: stampOf([from, pics, f.key]) });
  } return out;
}
function readHead(file) { const ab = open(file), h = new Uint32Array(ab, 0, 4); return JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 16, h[2]))); }

/** Typed arrays lie in pieces, one never crosses from one into the next; in the head stands {$: [kind, piece, from, count]}. Piece 0 begins with 'HR01', the length of the head, the head. */
function pack(value) {
  const parts = [[]], sizes = [0]; const put = (a) => { const n = Math.ceil(a.byteLength / 16) * 16; if (sizes.at(-1) && sizes.at(-1) + n > PIECE) { parts.push([]); sizes.push(0); } const k = parts.length - 1, from = sizes[k]; parts[k].push([from, Buffer.from(a.buffer, a.byteOffset, a.byteLength)]); sizes[k] += n; return { $: [a.constructor.name, k, from, a.length] }; };
  const walk = (v) => (v instanceof ArrayBuffer ? put(new Uint8Array(v)) : ArrayBuffer.isView(v) ? put(v) : Array.isArray(v) ? v.map(walk) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x)])) : v);
  let head = JSON.stringify(walk(value)); while ((Buffer.byteLength(head) + 8) % 16) head += ' '; const h = Buffer.from(head, 'utf8');
  return parts.map((l, k) => { const at = k ? 0 : 8 + h.length, b = Buffer.alloc(at + sizes[k]); if (!k) { b.write('HR01', 0, 'latin1'); b.writeUInt32LE(h.length, 4); h.copy(b, 8); } for (const [from, d] of l) d.copy(b, at + from); return b; });
}
/** The small sizes of a picture as pictures.js gives them to three.js: the same file, shorter and unpacked. head: the first bytes of the file as it is, for the sizes that come later. A picture that is small already lies there whole: seven
 *  of them, half a MB, came the usual way until 28 Dec, and the foyer waited for a file of 6 MB and a worker because of them (0.6 s, 6 s on a full machine). null: a picture of another kind. */
function small(file) {
  const b = new Uint8Array(fs.readFileSync(file)), f = facts(b); if (!f?.cut) return null; const k = skip(f, SMALL), s = shorten(b, f, k); return { head: b.slice(0, 80 + 24 * f.levels.length + 24), file: f.pack === 2 ? flatten(s, (x, n) => new Uint8Array(zlib.zstdDecompressSync(x, { maxOutputLength: n + 64 }))) : s };
}

/** The finished physics, not packed and in pieces, cut anywhere. from: the tag of the file it was unpacked from. null: there is none. */
function block(build, old, log) {
  const f = path.join(build, 'rest', 'house.bin.gz'), dir = path.join(build, 'ready'); let from; try { from = tagOf(fs.statSync(f)); } catch { return null; } const was = old?.house; if (was?.from === from && was.files.every((p) => fs.existsSync(path.join(dir, p.file)))) return was;
  const b = Buffer.from(open(f)), name = sha(b), files = []; for (let at = 0, i = 0; at < b.length; at += PIECE, i++) { const d = b.subarray(at, at + PIECE), n = `house-${name}-${i}.bin`, to = path.join(dir, n); if (!fs.existsSync(to)) { fs.writeFileSync(`${to}.tmp`, d); fs.renameSync(`${to}.tmp`, to); } files.push({ file: n, tag: tagOf(fs.statSync(to)), bytes: d.length }); }
  if (tagOf(fs.statSync(f)) !== from) throw new Error('somebody writes the physics right now: once more afterwards'); log(`the physics: ${(b.length / 1e6).toFixed(1)} MB in ${files.length} pieces`); return { from, files, bytes: b.length };
}

export async function make({ build = BUILD, log = console.log } = {}) {
  const dir = path.join(build, 'ready'), file = path.join(dir, 'index.json'), t0 = performance.now(); await MeshoptDecoder.ready; fs.mkdirSync(dir, { recursive: true }); let old = null; try { old = json(file); if (old.v !== VERSION) old = null; } catch { /* the first time */ }
  const rooms = {}; let made = 0; for (const x of wanted(build)) {
    const was = old?.rooms[x.id]; if (was?.of === x.of && was.files.every((p) => fs.existsSync(path.join(dir, p.file)))) { rooms[x.id] = was; continue; }
    const { M } = lists(build), at = (p) => path.join(build, M.zip?.[p] ? `${p}.gz` : p), r = assemble(open(path.join(build, 'frozen', x.f.file)), open(at(x.m.glb))); if (!r) { log(`${x.id}: does not fit together, left out`); continue; }
    const pictures = {}; for (const [p, tag] of x.pics) { const s = small(path.join(build, p)); if (s) pictures[p] = { tag, ...s }; }
    const bytes = {}; for (const p of [x.m.lightmaps?.sky, x.m.probes, ...x.also]) if (p) bytes[p] = open(at(p));      // what files.bytes() gives for them
    // what the page asks for first lies in front: the lists, the batches, the light; the corners of the single things and the pictures behind
    const b = pack({ head: r.head, lists: r.lists, stored: r.stored, starts: r.starts, bytes, memory: r.memory, blocks: r.blocks, pictures }), name = sha(Buffer.concat(b)), files = b.map((d, i) => { const n = `${x.id}-${name}-${i}.bin`, to = path.join(dir, n); if (!fs.existsSync(to)) { fs.writeFileSync(`${to}.tmp`, d); fs.renameSync(`${to}.tmp`, to); } return { file: n, tag: tagOf(fs.statSync(to)), bytes: d.length }; });
    rooms[x.id] = { of: x.of, key: x.f.key, frozen: x.f.file, from: x.from, pictures: Object.keys(pictures), files, bytes: b.reduce((s, d) => s + d.length, 0) }; made++;
    log(`${x.id}: ${(rooms[x.id].bytes / 1e6).toFixed(1)} MB in ${files.length} pieces, batches ${(r.memory.reduce((s, q) => s + q.arrays.reduce((t, a) => t + a.byteLength, 0) + (q.index?.byteLength ?? 0), 0) / 1e6).toFixed(1)}, corners ${(r.blocks.reduce((s, q) => s + q.byteLength, 0) / 1e6).toFixed(1)}, ${Object.keys(pictures).length} pictures ${(Object.values(pictures).reduce((s, q) => s + q.file.byteLength, 0) / 1e6).toFixed(1)}`);
  }
  const house = block(build, old, log); if (house !== old?.house) made++;
  if (!made && old && Object.keys(old.rooms).join() === Object.keys(rooms).join()) { log('nothing has changed'); return old; }
  if (wanted(build).some((x) => rooms[x.id] && rooms[x.id].of !== x.of)) throw new Error('somebody writes the rooms right now: once more afterwards');
  const index = { v: VERSION, home: ROOMS[0], made: new Date().toISOString(), rooms, house }, tmp = `${file}.${process.pid}.tmp`; fs.writeFileSync(tmp, JSON.stringify(index)); fs.renameSync(tmp, file);
  const keep = new Set([...Object.values(rooms), ...Object.values(old?.rooms ?? {}), ...[house, old?.house].filter(Boolean)].flatMap((r) => r.files.map((p) => p.file))); for (const x of fs.readdirSync(dir)) if (/^[a-z0-9_]+-[0-9a-f]{12}-\d+\.bin$/.test(x) && !keep.has(x)) try { fs.rmSync(path.join(dir, x)); } catch { /* somebody reads it */ }      // those of the last time may still be wanted by a page that is just opening
  log(`${made} rooms made, ${Math.round(performance.now() - t0)} ms`); return index;
}
/** Is something of it missing or old, and has nobody written on its sources for two minutes? */
export function stale(build = BUILD) { try { const l = wanted(build); let last = 0; for (const x of l) for (const p of Object.keys(x.from)) last = Math.max(last, fs.statSync(path.join(build, p)).mtimeMs); last = Math.max(last, ...['manifest.json', 'frozen/index.json', 'materials.json'].map((p) => fs.statSync(path.join(build, p)).mtimeMs)); if (Date.now() - last < 120000) return false; let old = null; try { old = json(path.join(build, 'ready', 'index.json')); } catch { return true; } let rest = null; try { const st = fs.statSync(path.join(build, 'rest', 'house.bin.gz')); if (Date.now() - st.mtimeMs < 120000) return false; rest = tagOf(st); } catch { /* there is none */ } return old.v !== VERSION || (old.house?.from ?? null) !== rest || l.some((x) => old.rooms[x.id]?.of !== x.of); } catch { return false; } }
if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) await make();
