// The small sizes (up to 256 pixels) of all pictures of the house in a few files, because opening the house asked for 600 pieces of 480 pictures, six at a time: on a full machine
// each of them waited 10 to 14 s in the row (27 Dec, cook/lanes/E/fast_start.md). Together they are only about 34 MB, and the first rooms need 20 of them.
//   node app/small.mjs            writes build/start/small.json and build/start/small-<hash>.bin. Works on the finished build, changes nothing else. The dev server does it by itself (start.mjs)
// small.json: {small, of, files: [name], pictures: {"tex/x.ktx2": [number of the file, from, bytes, bytes of the whole picture, tag of the picture]}}
// Every picture lies in one file only: that of the first room that shows it, in the order in which the rooms are loaded. The page (src/world/small.js) compares the tag with the one the
// server tells it for the picture as it is now, so a file of yesterday can never show an old picture: what does not fit is asked for alone, as before.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const SMALL = 256, FIRST = ['f1_foyer', 'f1_dining', 'f1_living', 'f1_study', 'f1_kitchen', 'ext_house', 'ext_yard', 'f2_hall'];
const MOST = 6 << 20;           // bytes of one file
const tagOf = (st) => `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`, big = (b, o) => Number(b.readBigUInt64LE(o));

/** Bytes from the start of a KTX2 file that hold all sizes up to `small`, as src/world/pictures.js works it out (skip, reach). The whole file when it may not be shortened. */
export function headOf(b, size, small = SMALL) {
  if (b.length < 104 || b.readUInt32LE(0) !== 0x58544bab) return size; const w = b.readUInt32LE(20), h = b.readUInt32LE(24), n = Math.max(1, b.readUInt32LE(40)), pack = b.readUInt32LE(44);
  if (b.length < 80 + 24 * n || b.readUInt32LE(12) === 0 || (pack !== 0 && pack !== 2) || b.readUInt32LE(28) !== 0 || b.readUInt32LE(36) !== 1) return size;
  let k = 0; while (k < n - 1 && Math.max(w >> k, h >> k) > small) k++; while (k > 0 && ((w >> k) % 4 || (h >> k) % 4 || (w >> k) < 4 || (h >> k) < 4)) k--;
  let end = 0; for (let i = k; i < n; i++) end = Math.max(end, big(b, 80 + 24 * i) + big(b, 88 + 24 * i)); return Math.min(end, size);
}
/** Names of the materials of a room: the first part of a .glb is its table of contents. */
async function materialsOf(file) {
  const f = await fs.promises.open(file, 'r'); try { const h = Buffer.alloc(20); await f.read(h, 0, 20, 0); if (h.readUInt32LE(0) !== 0x46546c67) return []; const j = Buffer.alloc(h.readUInt32LE(12)); await f.read(j, 0, j.length, 20); return (JSON.parse(j.toString('utf8')).materials ?? []).map((m) => (m.name ?? '').replace(/\.\d{3}$/, '')); } finally { await f.close(); }
}
const pathsOf = (v, out) => { if (typeof v === 'string') { if (/^tex\/.+\.ktx2$/.test(v)) out.add(v); } else if (v && typeof v === 'object') for (const x of Object.values(v)) pathsOf(x, out); return out; };
/** Replaces a file in one step. Windows refuses that while somebody reads the old one: a few tries. */
async function put(file, data) { const t = `${file}.${process.pid}.tmp`; await fs.promises.writeFile(t, data); for (let i = 0; ; i++) try { await fs.promises.rename(t, file); return; } catch (e) { if (i > 12) { await fs.promises.unlink(t).catch(() => {}); throw e; } await new Promise((r) => setTimeout(r, 250)); } }

/** The machine code of the physics beside the page: the browser translates it while the program is still on its way (index.html), and keeps it. The package has it as text inside a module only. */
async function code(dir) {
  try { const from = path.join(path.dirname(fileURLToPath(import.meta.url)), 'node_modules/@dimforge/rapier3d-compat/dist/rapier_wasm3d_bg.wasm'), to = path.join(dir, 'rapier.wasm'), [a, b] = await Promise.all([fs.promises.readFile(from), fs.promises.readFile(to).catch(() => null)]); if (!b?.equals(a)) await put(to, a); } catch { /* then the page takes the text */ }
}

/**
 * build: folder. Resolves {pictures, files, bytes, read}; read = pictures that had to be read, the others were taken over from the last time. {same: true}: the rooms and the materials are
 * those of the last time, nothing was done; force looks at every picture all the same. parallel: files that are open at the same time.
 */
export async function writeSmall(build, { log = () => {}, force = false, parallel = 6 } = {}) {
  const dir = path.join(build, 'start'), at = (p) => path.join(build, p), M = JSON.parse(await fs.promises.readFile(at('manifest.json'), 'utf8')), defs = JSON.parse(await fs.promises.readFile(at(M.materials ?? 'materials.json'), 'utf8')); await fs.promises.mkdir(dir, { recursive: true }); await code(dir);
  let old = null; try { old = JSON.parse(await fs.promises.readFile(path.join(dir, 'small.json'), 'utf8')); if (old.small !== SMALL) old = null; } catch { /* the first time */ }
  const marks = [tagOf(await fs.promises.stat(at(M.materials ?? 'materials.json')))]; for (const r of M.rooms) marks.push(r.glb, await fs.promises.stat(at(r.glb)).then(tagOf, () => '')); const of = crypto.createHash('sha1').update(marks.join()).digest('hex'); if (!force && old?.of === of) return { same: true };
  const rank = (id) => { const i = FIRST.indexOf(id); return i < 0 ? 99 : i; }, rooms = [...M.rooms].sort((a, b) => rank(a.id) - rank(b.id)), seen = new Set(), groups = [];
  for (const r of rooms) { const list = []; try { for (const n of await materialsOf(at(r.glb))) for (const p of pathsOf(defs[n], new Set())) if (!seen.has(p)) { seen.add(p); list.push(p); } } catch (e) { log(`${r.id}: ${e.message}`); } if (list.length) groups.push(list.sort()); }
  const had = new Map();
  const kept = async (p, tag) => { const e = old?.pictures[p]; if (!e || e[4] !== tag) return null; const name = old.files[e[0]]; if (!had.has(name)) had.set(name, fs.promises.readFile(path.join(dir, name)).catch(() => null)); const b = await had.get(name); return b && b.length >= e[1] + e[2] ? b.subarray(e[1], e[1] + e[2]) : null; };
  let read = 0; const got = new Map(), todo = groups.flat(); let i = 0;
  await Promise.all(Array.from({ length: parallel }, async () => {
    while (i < todo.length) {
      const p = todo[i++]; try {
        const f = await fs.promises.open(at(p), 'r'); try {
          const st = await f.stat(), tag = tagOf(st); let data = await kept(p, tag);
          if (!data) { read++; const first = Buffer.alloc(Math.min(st.size, 65536)); await f.read(first, 0, first.length, 0); const end = headOf(first, st.size); if (end <= first.length) data = first.subarray(0, end); else { data = Buffer.alloc(end); first.copy(data); await f.read(data, first.length, end - first.length, first.length); } }
          got.set(p, { data, tag, size: st.size });
        } finally { await f.close(); }
      } catch (e) { log(`${p}: ${e.message}`); }
    }
  }));
  const files = [], pictures = {}; let bytes = 0;
  const flush = async (part) => { if (!part.length) return; const body = Buffer.concat(part.map((p) => got.get(p).data)), name = `small-${crypto.createHash('sha1').update(body).digest('hex').slice(0, 16)}.bin`; let from = 0; for (const p of part) { const g = got.get(p); pictures[p] = [files.length, from, g.data.length, g.size, g.tag]; from += g.data.length; } files.push(name); bytes += body.length; if (!fs.existsSync(path.join(dir, name))) await put(path.join(dir, name), body); };
  for (const g of groups) { let part = [], n = 0; for (const p of g) { const x = got.get(p); if (!x) continue; if (n + x.data.length > MOST && part.length) { await flush(part); part = []; n = 0; } part.push(p); n += x.data.length; } await flush(part); }
  await put(path.join(dir, 'small.json'), JSON.stringify({ small: SMALL, of, files, pictures }));
  // the files of the time before the last one are not needed any more; those of the last time may still be wanted by a page that is just opening
  const keep = new Set([...files, ...(old?.files ?? [])]); for (const n of await fs.promises.readdir(dir)) if (/^small-\w+\.bin$/.test(n) && !keep.has(n)) await fs.promises.unlink(path.join(dir, n)).catch(() => {});
  return { pictures: got.size, files: files.length, bytes, read };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const t0 = Date.now(), r = await writeSmall(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'build'), { log: console.log, force: true }); console.log(`[small] ${r.pictures} pictures in ${r.files} files, ${(r.bytes / 1e6).toFixed(1)} MB, ${r.read} read anew, ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}
