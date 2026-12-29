// The first picture finished: build/instant/first-<hash>-<n>.bin, six pieces of one file, hold the rooms of `index.start`, the depths of the sun and the photographs exactly as the card wants them, not packed, side by side.
//   node app/first.mjs            after node app/instant.mjs (it writes index.json anew, without this file: then the page takes the small files as before). Says "nothing has changed" when all fits. 5 s
// Why not packed: the page and the server are on one machine, so 30 MB more or less on the way cost less than what stood there instead: three workers that have to begin (0.15 to 0.4 s) and 0.3 to 0.5 s of processor
// time for unzipping and adding up, which on a full machine became 1 to 5 s (28 Dec 04:45, build/t/fast_start/rd/wait_b.log, wait_c.log).
// Six pieces: the browser hands a file on in small portions from one of its processes to the next, and on a full machine every portion waits its turn. One file of 30 MB took 1.2 to 2.7 s that way
// (28 Dec 05:15, wait_d.log), pieces travel side by side. Six is what it asks one server for at a time.
// The file: "HF01", length of the head, head (JSON), then the numbers on addresses that divide by 16. Head: {parts: {<file>: value}}; in a value every typed array stands as {$: [kind, from, count]}. The page
// makes the very same objects of it that world/instant_worker.js gives (src/start/hands.js, whole), whatever that file puts into them later.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import crypto from 'node:crypto'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { room, sun, photos } from './src/world/instant_worker.js';

const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'build', 'instant'), PIECES = 6, sha = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 12), tagOf = (st) => `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`;      // tagOf as in start.mjs
/** The rooms in it: those of `index.start`, and the garden, which stands in the middle of the first picture behind the big door (without it the panes were white for the first seconds, build/t/fast_start/rd/g1_first.jpg). */
const MORE = ['ext_yard'];
export const roomsOf = (index) => [...(index.start ?? []), ...MORE.filter((id) => index.rooms?.[id] && !index.start?.includes(id))];
/** The files of the first picture: [entry, what it is]. */
export const listOf = (index) => [[index.sun, 'sun'], [index.photos, 'photos'], ...roomsOf(index).map((id) => [index.rooms[id], 'room'])].filter(([e]) => e?.file);
/** One word for the files as they lie there now, whatever their tags in the list say. */
export const stampOf = (index, dir = DIR) => sha(listOf(index).map(([e]) => `${e.file} ${tagOf(fs.statSync(path.join(dir, e.file)))}`).join());

export function pack(values) {
  const blocks = []; let at = 0; const put = (a) => { const from = at; blocks.push([from, Buffer.from(a.buffer, a.byteOffset, a.byteLength)]); at = Math.ceil((at + a.byteLength) / 16) * 16; return { $: [a.constructor.name, from, a.length] }; };
  const walk = (v) => (ArrayBuffer.isView(v) ? put(v) : Array.isArray(v) ? v.map(walk) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x)])) : v);
  let head = JSON.stringify({ parts: walk(values) }); while ((Buffer.byteLength(head) + 8) % 16) head += ' '; const h = Buffer.from(head, 'utf8'), out = Buffer.alloc(8 + h.length + at); out.write('HF01', 0, 'latin1'); out.writeUInt32LE(h.length, 4); h.copy(out, 8); for (const [from, b] of blocks) b.copy(out, 8 + h.length + from); return out;
}

export function make({ dir = DIR, log = console.log } = {}) {
  const f = path.join(dir, 'index.json'), text = fs.readFileSync(f, 'utf8'), index = JSON.parse(text), of = stampOf(index, dir), t0 = performance.now(); if (index.first?.of === of && index.first.files?.every((p) => fs.existsSync(path.join(dir, p.file)))) { log('nothing has changed'); return index.first; }
  const values = {}; for (const [e, kind] of listOf(index)) { const b = fs.readFileSync(path.join(dir, e.file)), u = b[0] === 0x1f && b[1] === 0x8b ? zlib.gunzipSync(b) : b, ab = u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength); values[e.file] = kind === 'sun' ? sun(ab, e.frames.map((x) => x.size)) : kind === 'photos' ? photos(ab) : room(ab); }
  const all = pack(values), name = sha(all), one = Math.ceil(all.length / PIECES), files = Array.from({ length: PIECES }, (_, i) => { const b = all.subarray(i * one, (i + 1) * one), file = `first-${name}-${i}.bin`, to = path.join(dir, file); if (!fs.existsSync(to)) { fs.writeFileSync(`${to}.tmp`, b); fs.renameSync(`${to}.tmp`, to); } return { file, tag: tagOf(fs.statSync(to)), bytes: b.length }; });
  if (stampOf(index, dir) !== of || fs.readFileSync(f, 'utf8') !== text) throw new Error('somebody makes the small house right now: once more afterwards');
  index.first = { files, bytes: all.length, of, rooms: roomsOf(index) }; fs.writeFileSync(`${f}.${process.pid}.tmp`, JSON.stringify(index)); fs.renameSync(`${f}.${process.pid}.tmp`, f);
  for (const x of fs.readdirSync(dir)) if (/^first-[\w-]+\.bin$/.test(x) && !files.some((p) => p.file === x)) try { fs.rmSync(path.join(dir, x)); } catch { /* somebody reads it */ }
  log(`first-${name}: ${(all.length / 1e6).toFixed(1)} MB out of ${listOf(index).length} files, ${Math.round(performance.now() - t0)} ms`); return index.first;
}
/** Is there a small house whose finished file is missing or old, and has nobody written on it for two minutes? Eight looks at the disk. */
export function stale(dir = DIR) { try { const f = path.join(dir, 'index.json'), index = JSON.parse(fs.readFileSync(f, 'utf8')), last = Math.max(fs.statSync(f).mtimeMs, ...listOf(index).map(([e]) => fs.statSync(path.join(dir, e.file)).mtimeMs)); return Date.now() - last > 120000 && !(index.first?.files && index.first.of === stampOf(index, dir)) || late(path.join(dir, '..')); } catch { return false; } }
/** Do the first real rooms as finished memory (ready.mjs, build/ready) belong to an older pack? A look at some dates, nothing is read in. Whoever asks for the small house (app/bundle.mjs) has both made anew. */
export function late(build = path.join(DIR, '..')) {
  try {
    const json = (f) => JSON.parse(fs.readFileSync(path.join(build, f), 'utf8')), at = (f) => fs.statSync(path.join(build, f)), tag = (st) => `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`; if (Date.now() - Math.max(...['manifest.json', 'frozen/index.json'].map((f) => at(f).mtimeMs)) < 120000) return false;
    let old = null; try { old = json('ready/index.json'); } catch { return true; } const M = json('manifest.json'), F = json('frozen/index.json').rooms; return Object.entries(old.rooms).some(([id, e]) => { const m = M.rooms.find((r) => r.id === id); return F[id]?.file !== e.frozen || [m.lightmaps?.sky, m.probes].some((p) => p && !(p in e.from) && !(`${p}.gz` in e.from)) || Object.entries(e.from).some(([p, t]) => { try { return tag(at(p)) !== t; } catch { return true; } }); });
  } catch { return false; }
}
if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) { await make(); if (late()) await (await import('./ready.mjs')).make(); }
