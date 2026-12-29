// Pictures and tables that are the same at every visit, worked out once with the very functions of the page and written into build/made: <name>.<hash>.bin (gzip) and index.json. The page takes them from there
// (src/world/made.js, made_worker.js) instead of standing still for them.
//   node app/made.mjs                 makes what does not fit any more (other numbers, other text of the function). To be run after every pack, and after a change of one of the functions
//   node app/made.mjs lawn,...        only these;   --all: also what fits;   --check: only say what does not fit (exit code 1)
// Nothing goes wrong when it is not run: what does not fit is computed by the page as before, beside it in a worker where that is possible.
import crypto from 'node:crypto'; import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
import { RECIPES, codeOf, digest, pack, unpack } from './src/world/made_worker.js';
import { layRoom, marksOf, packWear, pieceOf, putTogether } from './src/world/made_wear.js';

const HERE = import.meta.dirname, BUILD = path.resolve(HERE, '../build'), OUT = path.join(BUILD, 'made'), LIST = path.join(OUT, 'index.json'), KEEP = 2;
const source = (f) => fs.readFileSync(path.join(HERE, 'src', f), 'utf8');
/** What the functions get in the page. Read out of the room files as they lie in the build. */
const manifest = JSON.parse(fs.readFileSync(path.join(BUILD, 'manifest.json'), 'utf8'));
function nodesOf(room) { const b = fs.readFileSync(path.join(BUILD, manifest.rooms.find((r) => r.id === room).glb)), n = b.readUInt32LE(12); return JSON.parse(b.toString('utf8', 20, 20 + n)).nodes; }
const INPUT = {
  lawn: () => { const l = nodesOf('ext_yard').map((n) => n.extras?.hs).filter((h) => typeof h === 'string' && h.includes('"lawn"')).map((h) => JSON.parse(h)).filter((h) => h.behavior === 'lawn' && h.area); if (l.length !== 1) throw new Error(`${l.length} lawns in the yard`); return l[0]; },
};

const bufferOf = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), json = (f) => { try { return JSON.parse(fs.readFileSync(path.join(BUILD, f), 'utf8')); } catch { return null; } };
/** The rooms whose dust is worked out, with the key the page will ask with (frozen.js): {id: key}. */
async function roomKeys() { const { keyOf } = await import('./src/world/frozen.js'), { STANDARD } = await import('./src/world/tidy.js'), { isExterior } = await import('./src/world/plan.js'), moves = json('moves.json'), tidy = json('tidy.json'); return Object.fromEntries(manifest.rooms.filter((r) => !isExterior(r)).map((r) => [r.id, keyOf(r, moves, tidy, STANDARD)])); }
/** The field of the whole house: rooms that are the same as in the old file are taken from there, the others are laid out as the page does it (freeze.mjs) and computed. */
async function wear(old) {
  const keys = await roomKeys(), { createHouse } = await import('./freeze.mjs'), { roomWear, tidiness } = await import('./src/render/wear_field.js'), { assemble } = await import('./src/world/frozen_worker.js'), { default: TABLE } = await import('./src/render/wear.json', { with: { type: 'json' } });
  const H = await createHouse(); H.sys.axes = await import('./src/core/axes.js'); const W = H.sys.wear, f = W.field(), tidy = tidiness(H.sys), frozen = json('frozen/index.json')?.rooms ?? {}, out = [], say = [], failed = H.errors.length; if (old && (old.info.level !== H.tidy.level || String(old.info.n) !== String(f.n) || String(old.info.lo) !== String(f.lo))) old = null;
  for (const [id, key] of Object.entries(keys)) {
    const i = old?.info.rooms.findIndex((r) => r.id === id && r.key === key) ?? -1; if (i >= 0) { const r = layRoom(f, old, i); out.push({ ...r, piece: { cells: old.lists[`c${i}`], filled: old.lists[`k${i}`] }, list: marksOf(old, i) }); continue; }
    const e = frozen[id], room = e?.key === key ? H.thaw(id, assemble(bufferOf(zlib.gunzipSync(fs.readFileSync(path.join(BUILD, 'frozen', e.file)))), H.fileOf(id))) : (await H.live(id)).room, input = H.run(W.read(room)), list = []; if (!input) { H.remove(id); say.push(`${id}: not in the plan`); continue; }
    const r = H.run(roomWear(f, id, input, { amount: (TABLE.looks.marks ?? 1) * tidy.share('marks'), without: tidy.without, note: (m) => list.push(m) })); if (r.failed) throw r.failed; out.push({ id, key, box: r.box, piece: pieceOf(f, r.box, r.cells.known), list, marks: { count: r.marks.count, missed: r.marks.missed } }); say.push(`${id} ${list.length}`); H.remove(id);
  }
  if (H.errors.length > failed) throw new Error(`wear: ${JSON.stringify(H.errors.slice(failed, failed + 4))}`);
  const made = packWear(out, f, H.tidy.level), again = putTogether(made, { rooms: keys, level: H.tidy.level, lo: f.lo, n: f.n }); if (!again || Buffer.compare(again.lists.data, f.data) !== 0) throw new Error('wear: what is put together is not what was computed'); console.log(`  marks of the rooms worked out anew: ${say.join(', ') || 'none'}`); return made;
}

const args = process.argv.slice(2), has = (k) => args.includes(`--${k}`), only = args.find((a) => !a.startsWith('--'))?.split(',') ?? null;
fs.mkdirSync(OUT, { recursive: true }); let index = { parts: {} }; try { index = JSON.parse(fs.readFileSync(LIST, 'utf8')); } catch { /* the first time */ }
let bad = 0, made = 0;
const read = (f) => unpack(bufferOf(zlib.gunzipSync(fs.readFileSync(path.join(OUT, f)))));
for (const [name, r] of Object.entries(RECIPES)) {
  if (only && !only.includes(name)) continue; const t0 = performance.now(), old = index.parts[name], input = name === 'wear' ? await roomKeys() : INPUT[name]?.() ?? null, key = { code: codeOf(r.code.map(source)), input: digest(JSON.stringify(input ?? null)) }, there = old && fs.existsSync(path.join(OUT, old.file));
  const fits = there && Array.isArray(old.code) && String(old.code) === String(key.code);
  if (fits && old.input === key.input && !has('all')) { console.log(`${name}: fits`); continue; }
  if (has('check')) { console.log(`${name}: does not fit (${!old ? 'never made' : !there ? 'its file is gone' : !fits ? `other text of ${r.code.filter((f, i) => old.code[i] !== key.code[i]).join(', ')}` : 'other numbers'})`); bad++; continue; }
  let out; try { out = pack(name === 'wear' ? await wear(fits && !has('all') ? read(old.file) : null) : await r.make(input)); } catch (e) { console.log(`${name}: ${e.stack ?? e}`); bad++; continue; }
  const bytes = zlib.gzipSync(out, { level: 9 }), file = `${name}.${crypto.createHash('sha1').update(out).digest('hex').slice(0, 10)}.bin`, to = path.join(OUT, file);
  if (!fs.existsSync(to)) { fs.writeFileSync(`${to}.tmp`, bytes); fs.renameSync(`${to}.tmp`, to); }
  index.parts[name] = { file, bytes: bytes.length, by: r.code, ...key, before: [...new Set([old?.file, ...(old?.before ?? [])])].filter((f) => f && f !== file).slice(0, KEEP) }; made++;
  fs.writeFileSync(`${LIST}.tmp`, JSON.stringify(index, null, 1)); fs.renameSync(`${LIST}.tmp`, LIST); console.log(`${name}: ${(out.length / 1024).toFixed(0)} KB, packed ${(bytes.length / 1024).toFixed(0)}, ${(performance.now() - t0).toFixed(0)} ms`);
}
// files nobody asks for any more: pages that are still loading keep the last ones
if (made) { const used = new Set(['index.json', ...Object.values(index.parts).flatMap((p) => [p.file, ...(p.before ?? [])])]); for (const f of fs.readdirSync(OUT)) if (/^[\w-]+\.[0-9a-f]{10}\.bin$/.test(f) && !used.has(f)) fs.unlinkSync(path.join(OUT, f)); }
process.exit(bad ? 1 : 0);
