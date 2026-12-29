// CC0 scan downloader for the base materials (Lane A). Data only: nothing that is downloaded is ever run.
//   node tools/textures_fetch.mjs ph:<id>[:2k] acg:<Id>[:2K] hdri:<id>[:4k] ...   (3 at a time, skips what is on disk)
//   node tools/textures_fetch.mjs sheet <out.jpg> ph:<id> acg:<Id> ...           (contact sheet of the public thumbnails)
// Poly Haven  -> assets-src/polyhaven/<id>_2k/{col,nrm,rough,ao,disp,metal}.jpg   (own folders, other lanes use <id>/)
// ambientCG   -> assets-src/ambientcg/<Id>_2K/{col,nrm,rough,ao,disp,metal}.jpg
// HDRI        -> assets-src/hdri/<id>/<id>_<res>.hdr
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sharp = createRequire(path.join(ROOT, 'app', 'package.json'))('sharp');
const HEADERS = { 'User-Agent': 'asset-fetch/1.0' };
const CREDITS = path.join(ROOT, 'assets-src', 'CREDITS_A.md');
const PARALLEL = 3;

const okName = (s) => { if (!/^[\w-]+$/.test(s)) throw new Error('bad name ' + s); return s; };
async function get(url) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url, { headers: HEADERS, signal: AbortSignal.timeout(240000) });
      if (!r.ok) throw new Error(`${r.status} ${url}`);
      return Buffer.from(await r.arrayBuffer());
    } catch (e) {
      if (i >= 2) throw e;
      await new Promise((r) => setTimeout(r, 1500 * (i + 1)));
    }
  }
}
function credit(name, url) {
  const old = fs.existsSync(CREDITS) ? fs.readFileSync(CREDITS, 'utf8') : '# Credits, Lane A (all CC0 1.0)\n\n';
  if (!old.includes(url + ',')) fs.writeFileSync(CREDITS, `${old}- ${name}, ${url}, CC0 1.0\n`);
}
/** Write through a temporary name, so a crash never leaves half a file behind under the final name. */
function put(file, data) { fs.writeFileSync(file + '.tmp', data); fs.renameSync(file + '.tmp', file); }

async function polyhaven(id, res = '2k') {
  const dir = path.join(ROOT, 'assets-src', 'polyhaven', `${id}_${res}`);
  if (fs.existsSync(path.join(dir, 'done.txt'))) return 'have';
  const files = JSON.parse(await get(`https://api.polyhaven.com/files/${id}`));
  fs.mkdirSync(dir, { recursive: true });
  const map = { col: ['Diffuse', 'diff', 'Color'], nrm: ['nor_gl'], rough: ['Rough', 'rough'], ao: ['AO', 'ao'], metal: ['Metal'], disp: ['Displacement'] };
  const got = [];
  for (const [key, names] of Object.entries(map)) {
    const entry = files[names.find((n) => files[n])];
    const url = (entry?.[res] ?? entry?.['1k'])?.jpg?.url;
    if (!url) continue;
    put(path.join(dir, `${key}.jpg`), await get(url)); got.push(key);
  }
  if (!got.includes('col')) throw new Error('no colour map, keys: ' + Object.keys(files));
  fs.writeFileSync(path.join(dir, 'done.txt'), got.join(','));
  credit(`Poly Haven "${id}" (texture)`, `https://polyhaven.com/a/${id}`);
  return got.join(',');
}

async function ambientcg(id, res = '2K') {
  const dir = path.join(ROOT, 'assets-src', 'ambientcg', `${id}_${res}`);
  if (fs.existsSync(path.join(dir, 'done.txt'))) return 'have';
  fs.mkdirSync(dir, { recursive: true });
  const zip = path.join(dir, 'dl.zip');
  fs.writeFileSync(zip, await get(`https://ambientcg.com/get?file=${id}_${res}-JPG.zip`));
  const map = { col: 'Color', nrm: 'NormalGL', rough: 'Roughness', ao: 'AmbientOcclusion', metal: 'Metalness', disp: 'Displacement' };
  const names = execFileSync((process.platform === 'win32' ? 'C:/Windows/System32/tar.exe' : 'bsdtar'), ['-tf', zip], { encoding: 'utf8' }).split(/\r?\n/);
  const got = [];
  for (const [key, n] of Object.entries(map)) {
    const entry = `${id}_${res}-JPG_${n}.jpg`;
    if (!names.includes(entry)) continue;
    put(path.join(dir, `${key}.jpg`), execFileSync((process.platform === 'win32' ? 'C:/Windows/System32/tar.exe' : 'bsdtar'), ['-xOf', zip, entry], { maxBuffer: 1 << 28 })); got.push(key);
  }
  fs.rmSync(zip);
  if (!got.includes('col')) throw new Error('no colour map, files: ' + names.join(' '));
  fs.writeFileSync(path.join(dir, 'done.txt'), got.join(','));
  credit(`ambientCG "${id}" (texture)`, `https://ambientcg.com/a/${id}`);
  return got.join(',');
}

async function hdri(id, res = '4k') {
  const dir = path.join(ROOT, 'assets-src', 'hdri', id), file = path.join(dir, `${id}_${res}.hdr`);
  if (fs.existsSync(file)) return 'have';
  const files = JSON.parse(await get(`https://api.polyhaven.com/files/${id}`));
  const url = files.hdri?.[res]?.hdr?.url;
  if (!url) throw new Error('no hdr at ' + res);
  fs.mkdirSync(dir, { recursive: true });
  put(file, await get(url));
  credit(`Poly Haven "${id}" (HDRI)`, `https://polyhaven.com/a/${id}`);
  return path.relative(ROOT, file);
}

async function sheet(out, items) {
  const S = 256, L = 26, cols = 7, rows = Math.ceil(items.length / cols), layers = [];
  await pool(items, async (item) => {
    const i = items.indexOf(item), [src, id] = item.split(':'); okName(id);
    try {
      let url;
      if (src === 'acg') {
        const j = JSON.parse(await get(`https://ambientcg.com/api/v2/full_json?id=${id}&include=imageData`));
        url = j.foundAssets?.[0]?.previewImage?.['256-JPG-242424'] ?? j.foundAssets?.[0]?.previewImage?.['256-PNG'];
      } else url = src === 'hdri' ? `https://cdn.polyhaven.com/asset_img/thumbs/${id}.png?width=512&height=256&format=png` : `https://cdn.polyhaven.com/asset_img/thumbs/${id}.png?width=256&height=256&format=png`;
      const im = await sharp(await get(url)).resize(S, S, { fit: 'contain', background: '#222' }).png().toBuffer();
      layers.push({ input: im, left: (i % cols) * S, top: Math.floor(i / cols) * (S + L) });
    } catch (e) { console.log(item, 'no thumbnail:', e.message); }
    const svg = `<svg width="${S}" height="${L}"><rect width="100%" height="100%" fill="#fff"/><text x="4" y="18" font-size="14" font-family="Segoe UI">${id}</text></svg>`;
    layers.push({ input: Buffer.from(svg), left: (i % cols) * S, top: Math.floor(i / cols) * (S + L) + S });
  });
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  await sharp({ create: { width: cols * S, height: rows * (S + L), channels: 3, background: '#222' } }).composite(layers).jpeg({ quality: 88 }).toFile(out);
  return out;
}

async function pool(items, fn) {
  let i = 0;
  await Promise.all(Array.from({ length: PARALLEL }, async () => { while (i < items.length) await fn(items[i++]); }));
}

const args = process.argv.slice(2);
if (!args.length) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(0, 6).join('\n')); process.exit(0); }
if (args[0] === 'sheet') console.log('wrote', await sheet(args[1], args.slice(2)));
else {
  let bad = 0;
  await pool(args, async (job) => {
    const [src, id, res] = job.split(':');
    try { console.log(job, await { ph: polyhaven, acg: ambientcg, hdri }[src](okName(id), res)); } catch (e) { bad++; console.log(job, 'FAILED', e.message); }
  });
  process.exitCode = bad ? 1 : 0;
}
