// materials/*.json -> build/materials.json + build/tex/*.ktx2 (what the web app loads, see app/README.md).
//   node tools/textures.mjs                  everything that is new or changed (cached, can be stopped and started again)
//   node tools/textures.mjs --only a,liv_*   only the textures of these materials (materials.json still lists all names)
//   node tools/textures.mjs --list           what would be encoded, without doing it
//   node tools/textures.mjs --prune          also deletes textures nobody uses any more
//   node tools/textures.mjs --force          encodes again even if the file exists
//   node tools/textures.mjs --portable       files for any graphics card (UASTC, the browser converts them while loading) instead of BC7
//
// Rules: same reading of the JSON as blender/lib/mats.py ("extends" is a shallow merge, later files win).
//   maps.col, maps.emit   colour, sRGB (alpha is kept for type foliage and decal or "alpha": true)
//   maps.nrm              OpenGL normal map, linear
//   maps.ao, rough, metal packed into one texture: R = occlusion, G = roughness, B = metalness
//   The files are KTX2 with BC7 blocks: every desktop card reads them as they are, so a room loads without any conversion in the browser.
//   "res": 1024           longest side of col and nrm (orm gets half). Or {"col":2048,"nrm":1024,"orm":512}
//   Without "res": at most 2048 (orm 1024) and at most DENSITY pixels per metre of the tile.
// Flags for the app: roughMap false = the packed texture has no roughness, use the number; metalMap true = metalness is in B.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { acquire, ROOT } from './slots.mjs';

const sharp = createRequire(path.join(ROOT, 'app', 'package.json'))('sharp');
sharp.concurrency(2);
const KTX = path.join(ROOT, 'assets-src/ktx-software-4.4.2/pkg/bin/ktx.exe');
const OUT = path.join(ROOT, 'build', 'tex'), TMP = path.join(OUT, '_tmp'), TABLE = path.join(ROOT, 'build', 'materials.json');
const VERSION = 1;              // raise when the processing changes: everything is encoded again
const DENSITY = 3600;           // pixels per metre: a screen pixel at about 25 cm distance
const CAP = { col: 2048, nrm: 2048, emit: 1024, orm: 1024 };
const JOBS = 3, THREADS = 4;

const args = process.argv.slice(2), flag = (n) => args.includes(`--${n}`);
const only = args.includes('--only') ? (args[args.indexOf('--only') + 1] ?? '').split(',').filter(Boolean) : null;
const PORTABLE = flag('portable');
const wanted = (name) => !only || only.some((o) => (o.endsWith('*') ? name.startsWith(o.slice(0, -1)) : o === name));

// ---------------------------------------------------------------- definitions
function definitions() {
  const raw = {}, dir = path.join(ROOT, 'materials');
  for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.json')).sort()) {
    try {
      for (const [k, v] of Object.entries(JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')))) if (v && typeof v === 'object' && !k.startsWith('_')) raw[k] = v;
    } catch (e) { problem(`materials/${f} cannot be read: ${e.message}`); }
  }
  const resolve = (k, depth = 0) => {
    if (!raw[k]) throw new Error(`"extends" names the unknown material "${k}"`);
    const { extends: base, ...d } = raw[k];
    return base && depth < 5 ? { ...resolve(base, depth + 1), ...d } : d;
  };
  const out = {};
  for (const k of Object.keys(raw)) { try { out[k] = resolve(k); } catch (e) { problem(`${k}: ${e.message}`); } }
  return out;
}

const problems = [];
function problem(text) { if (!problems.includes(text)) { problems.push(text); console.log('PROBLEM', text); } }

// ---------------------------------------------------------------- what has to be made
const stats = new Map();
function stat(rel) {
  if (!stats.has(rel)) {
    const p = path.isAbsolute(rel) ? rel : path.join(ROOT, rel);
    try { const s = fs.statSync(p); stats.set(rel, { path: p, id: `${rel}|${s.size}|${Math.round(s.mtimeMs)}` }); } catch { stats.set(rel, null); }
  }
  return stats.get(rel);
}

/** Nearest power of two (rounds up from a third of the way). */
const power = (n) => { const l = Math.log2(Math.max(4, n)), f = Math.floor(l); return 2 ** (l - f > 0.32 ? f + 1 : f); };
/** Longest side allowed for a role, from "res" or from the size of the tile. */
function limits(d, role) {
  const r = typeof d.res === 'object' ? d.res?.[role] : d.res && (role === 'orm' ? d.res / 2 : d.res);
  if (r) return [power(r), power(r)];
  const s = Array.isArray(d.size) ? d.size : [d.size ?? 1, d.size ?? 1], k = role === 'orm' ? DENSITY / 2 : DENSITY;
  return s.map((m) => power(Math.min(CAP[role], Math.max(64, m * k))));
}

/** Texture jobs of one material: {role, inputs, lim, alpha} -> the same key for the same pictures and settings, so materials share files. */
function plan(name, d) {
  const maps = d.maps ?? {}, src = {}, jobs = {};
  for (const k of ['col', 'emit', 'nrm', 'ao', 'rough', 'metal']) {
    if (!maps[k]) continue;
    const s = stat(maps[k]); if (s) src[k] = s; else problem(`${name}: missing picture ${maps[k]}`);
  }
  const add = (slot, role, inputs, extra = {}) => {
    const lim = limits(d, role), id = JSON.stringify([PORTABLE ? 'portable' : VERSION, role, Object.entries(inputs).map(([k, s]) => [k, s.id]), lim, extra]);
    const first = Object.keys(inputs)[0], base = Object.values(inputs)[0].path.split(/[\\/]/).slice(-2).join('_').replace(/\.\w+$/, '').replace(/[^\w-]+/g, '_').slice(-48);
    jobs[slot] = { role, inputs, lim, ...extra, file: `${base}${role === 'orm' && first !== 'rough' ? '_orm' : ''}_${createHash('sha1').update(id).digest('hex').slice(0, 10)}.ktx2` };
  };
  const alpha = d.type === 'foliage' || d.type === 'decal' || !!d.alpha;
  if (src.col) add('col', 'col', { col: src.col }, { alpha });
  if (src.emit) add('emit', 'emit', { emit: src.emit });
  if (src.nrm) add('nrm', 'nrm', { nrm: src.nrm });
  const orm = Object.fromEntries(['rough', 'ao', 'metal'].filter((k) => src[k]).map((k) => [k, src[k]]));
  if (Object.keys(orm).length) add('orm', 'orm', orm);
  return jobs;
}

/** The entry in build/materials.json. A texture that does not exist (yet) is left out, the app then shows the flat values. */
function entry(d, jobs) {
  const { maps, res, note, ...out } = d;
  for (const slot of ['col', 'nrm', 'orm', 'emit']) if (jobs[slot] && fs.existsSync(path.join(OUT, jobs[slot].file))) out[slot] = `tex/${jobs[slot].file}`;
  if (out.orm) {
    const i = jobs.orm.inputs;
    if (!i.rough) out.roughMap = false;
    if (i.metal) out.metalMap = true;
    if (!i.ao) out.aoStrength = 0;
  }
  return out;
}

/** Writes next to the file and swaps, so that a reader never sees half a file. Windows refuses the swap while somebody reads: try again. */
function save(file, text) {
  fs.writeFileSync(file + '.tmp', text);
  for (let i = 0; ; i++) { try { return fs.renameSync(file + '.tmp', file); } catch (e) { if (i > 40) throw e; Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 250); } }
}
function writeTable(defs, plans) {
  const t = {}; for (const [k, d] of Object.entries(defs)) t[k] = entry(d, plans[k]);
  save(TABLE, JSON.stringify(t, null, 1)); return t;
}

// ---------------------------------------------------------------- encoding

async function sizeFor(inputs, lim) {
  let w = 4, h = 4;
  for (const s of Object.values(inputs)) { const m = await sharp(s.path).metadata(); w = Math.max(w, m.width); h = Math.max(h, m.height); }
  // each axis has its own limit (a tile can be 1.2 x 2.4 m); about never larger than the picture (rounding to a power of two)
  return [Math.min(power(w), lim[0]), Math.min(power(h), lim[1])];
}

/** Colour under transparent pixels = colour of the nearest leaf or print, otherwise mipmaps get dark edges. */
function bleed(px, w, h) {
  const levels = []; let cur = { w, h, d: new Float32Array(w * h * 4) };
  for (let i = 0; i < w * h; i++) { const a = px[i * 4 + 3] / 255; for (let c = 0; c < 3; c++) cur.d[i * 4 + c] = px[i * 4 + c] * a; cur.d[i * 4 + 3] = a; }
  while (cur.w > 1 || cur.h > 1) {
    levels.push(cur); const nw = Math.max(1, cur.w >> 1), nh = Math.max(1, cur.h >> 1), d = new Float32Array(nw * nh * 4);
    for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) for (let c = 0; c < 4; c++) {
      let s = 0; for (let k = 0; k < 4; k++) s += cur.d[(Math.min(cur.h - 1, y * 2 + (k >> 1)) * cur.w + Math.min(cur.w - 1, x * 2 + (k & 1))) * 4 + c];
      d[(y * nw + x) * 4 + c] = s;
    }
    for (let i = 0; i < nw * nh; i++) { const a = d[i * 4 + 3]; if (a > 1) for (let c = 0; c < 4; c++) d[i * 4 + c] /= a; }
    cur = { w: nw, h: nh, d };
  }
  for (let l = levels.length - 1; l >= 0; l--) {
    const f = levels[l], up = cur;
    for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) {
      const i = (y * f.w + x) * 4, j = (Math.min(up.h - 1, y >> 1) * up.w + Math.min(up.w - 1, x >> 1)) * 4, a = Math.min(1, f.d[i + 3]);
      for (let c = 0; c < 4; c++) f.d[i + c] += (1 - a) * up.d[j + c];
    }
    cur = f;
  }
  for (let i = 0; i < w * h; i++) if (px[i * 4 + 3] < 250) { const a = Math.max(cur.d[i * 4 + 3], 1e-4); for (let c = 0; c < 3; c++) px[i * 4 + c] = Math.max(0, Math.min(255, cur.d[i * 4 + c] / a)); }
}

/** Resized picture as raw 8-bit pixels. */
const pixels = (file, w, h, ch) => {
  const s = sharp(file).toColourspace('srgb').resize(w, h, { fit: 'fill', kernel: 'lanczos3' });
  return (ch === 4 ? s.ensureAlpha() : s.removeAlpha()).raw().toBuffer();
};

async function encode(job) {
  const [w, h] = await sizeFor(job.inputs, job.lim), png = path.join(TMP, job.file.replace('.ktx2', '.png')), part = path.join(TMP, job.file);
  let data, ch = 3;
  if (job.role === 'orm') {
    const read = (k) => (job.inputs[k] ? pixels(job.inputs[k].path, w, h, 3) : null), [ao, rough, metal] = await Promise.all([read('ao'), read('rough'), read('metal')]);
    const grey = !ao && !metal; data = Buffer.alloc(w * h * 3);            // three equal channels compress best
    for (let i = 0; i < w * h; i++) {
      const r = rough ? rough[i * 3] : 255;
      data[i * 3] = grey ? r : ao ? ao[i * 3] : 255; data[i * 3 + 1] = r; data[i * 3 + 2] = grey ? r : metal ? metal[i * 3] : 0;
    }
  } else {
    const file = Object.values(job.inputs)[0].path; ch = job.alpha && (await sharp(file).metadata()).hasAlpha ? 4 : 3;
    data = await pixels(file, w, h, ch);
    if (ch === 4) bleed(data, w, h);
    if (job.role === 'nrm') for (let i = 0; i < w * h * 3; i += 3) {
      const x = data[i] / 127.5 - 1, y = data[i + 1] / 127.5 - 1, z = Math.max(0.05, data[i + 2] / 127.5 - 1), l = 127.5 / Math.hypot(x, y, z);
      data[i] = Math.round(x * l + 127.5); data[i + 1] = Math.round(y * l + 127.5); data[i + 2] = Math.round(z * l + 127.5);
    }
  }
  await sharp(data, { raw: { width: w, height: h, channels: ch } }).png({ compressionLevel: 1 }).toFile(png);
  const color = job.role === 'col' || job.role === 'emit';
  const make = ['create', '--format', `${ch === 4 ? 'R8G8B8A8' : 'R8G8B8'}_${color ? 'SRGB' : 'UNORM'}`, '--assign-tf', color ? 'srgb' : 'linear', '--assign-primaries', color ? 'bt709' : 'none', '--generate-mipmap', '--threads', String(THREADS), '--encode', 'uastc', '--uastc-quality', '1'];
  if (PORTABLE) await run(KTX, [...make, '--zstd', '5', png, part]);
  else { await run(KTX, [...make, png, part + '.u']); await run(KTX, ['transcode', '--target', 'bc7', '--zstd', '5', part + '.u', part]); fs.rmSync(part + '.u', { force: true }); }
  fs.renameSync(part, path.join(OUT, job.file)); fs.rmSync(png, { force: true });
}

const run = (exe, a) => new Promise((ok, bad) => {
  const p = spawn(exe, a, { cwd: ROOT, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] }); let text = '';
  for (const s of [p.stdout, p.stderr]) s.on('data', (b) => { text += b; });
  p.on('error', bad); p.on('close', (code) => (code === 0 ? ok(text) : bad(new Error(`${path.basename(exe)} ended with ${code}: ${text.trim().slice(0, 400)}`))));
});

// ---------------------------------------------------------------- main
const t0 = Date.now(), secs = () => `${((Date.now() - t0) / 1000).toFixed(0)} s`;
if (!fs.existsSync(KTX)) { console.error(`${KTX} is missing: unpack the official KTX-Software 4.4.2 release from github.com/KhronosGroup/KTX-Software there`); process.exit(2); }
const lock = flag('list') ? null : await acquire('textures', 1, 'textures.mjs');        // before reading: a run that had to wait sees the newest files
const defs = definitions(), plans = Object.fromEntries(Object.entries(defs).map(([k, d]) => [k, plan(k, d)]));
const all = new Map(), todo = new Map();
for (const [name, jobs] of Object.entries(plans)) for (const j of Object.values(jobs)) {
  all.set(j.file, j);
  if (wanted(name) && (flag('force') || !fs.existsSync(path.join(OUT, j.file)))) todo.set(j.file, { ...j, for: name });
}
console.log(`${Object.keys(defs).length} materials, ${all.size} textures, ${todo.size} to encode`);
if (flag('list')) { for (const j of todo.values()) console.log(`  ${j.role} ${j.file} for ${j.for}`); process.exit(problems.length ? 1 : 0); }

fs.rmSync(TMP, { recursive: true, force: true }); fs.mkdirSync(TMP, { recursive: true });
writeTable(defs, plans);                                   // usable at once with everything that exists already
const queue = [...todo.values()]; let done = 0, lastSave = Date.now();
await Promise.all(Array.from({ length: JOBS }, async () => {
  for (let j; (j = queue.shift());) {
    if (!flag('force') && fs.existsSync(path.join(OUT, j.file))) { done++; continue; }           // another run was faster
    try { await encode(j); } catch (e) { problem(`${j.for}: ${j.role}: ${e.message}`); }
    done++;
    if (done % 10 === 0 || !queue.length) console.log(`  ${done}/${todo.size} ${j.file} (${secs()})`);
    if (Date.now() - lastSave > 20000) { lastSave = Date.now(); writeTable(defs, plans); }
  }
}));
const table = writeTable(defs, plans);
if (flag('prune')) for (const f of fs.readdirSync(OUT)) if (/_[0-9a-f]{10}\.ktx2$/.test(f) && !all.has(f)) fs.rmSync(path.join(OUT, f), { force: true });
fs.rmSync(TMP, { recursive: true, force: true });
/** Size in pixels and bytes, from the KTX2 header. */
const head = (f) => { const p = path.join(OUT, f), b = Buffer.alloc(28), d = fs.openSync(p, 'r'); fs.readSync(d, b, 0, 28, 0); fs.closeSync(d); return { w: b.readUInt32LE(20), h: b.readUInt32LE(24), bytes: fs.statSync(p).size }; };
const made = [...all.keys()].filter((f) => fs.existsSync(path.join(OUT, f))).map(head), sum = (fn) => (made.reduce((t, i) => t + fn(i), 0) / 1e6).toFixed(0);
console.log(`${Object.keys(table).length} materials in build/materials.json, ${made.length} of ${all.size} textures, ${sum((i) => i.bytes)} MB on disk, about ${sum((i) => i.w * i.h * 4 / 3)} MB on the GPU if all are loaded, ${secs()}`);
lock.release();
if (problems.length) { console.log(`${problems.length} problems, see above`); process.exitCode = 1; }
