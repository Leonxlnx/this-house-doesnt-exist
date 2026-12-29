// The picture sheets in the size a 4K camera needs, for the film only: ?film=1 in the address (tools/film.mjs serve --params film=1). Visitors never load them.
//   node cook/film/art/film_table.mjs          after compose.mjs and tools/textures.mjs. Encodes what is new (an 8192 sheet about 70 s, a 4096 one 5 to 10 s), writes build/materials_film.json: {material: {col: "tex/film/..."}}
// Old files stay for a day: a film page that is open fetches the large sizes of a sheet only when the camera comes near it, without them it would keep the small, blurred ones.
// The files lie in build/tex/film/, so tools/textures.mjs --prune does not see them. Same steps as tools/textures.mjs: UASTC, then BC7, zstd.
import fs from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto'; import { spawnSync } from 'node:child_process'; import { createRequire } from 'node:module';
import { acquire, ROOT } from '../../../tools/slots.mjs';
const sharp = createRequire(path.join(ROOT, 'app/package.json'))('sharp'), KTX = path.join(ROOT, 'assets-src/ktx-software-4.4.2/pkg/bin/ktx.exe'), OUT = path.join(ROOT, 'build/tex/film'), G = 'assets-src/generated/';
const SHEETS = { decor_art: [G + 'film/decor_art_col.jpg', 8192], decor_paper: [G + 'decor/paper_col.jpg', 4096], kid_print: [G + 'kid/print_col.jpg', 4096], dr_sheet: [G + 'd_dress_rest/col.png', 4096], office_atlas: [G + 'office/col.png', 4096], study_sleeves_a: [G + 'study/sleeves_a_col.jpg', 4096], study_sleeves_b: [G + 'study/sleeves_b_col.jpg', 4096] };
const run = (a) => { const r = spawnSync(KTX, a, { cwd: ROOT, windowsHide: true, encoding: 'utf8', maxBuffer: 1 << 26 }); if (r.status !== 0) throw new Error(`ktx ${a[0]}: ${(r.stderr || r.stdout || '').slice(0, 300)}`); };
fs.mkdirSync(OUT, { recursive: true }); const lock = await acquire('textures', 1, 'film_table.mjs'), table = {}, keep = new Set();
try {
  for (const [name, [src, size]] of Object.entries(SHEETS)) {
    const p = path.join(ROOT, src), s = fs.statSync(p), file = `${name}_${size}_${createHash('sha1').update(`1|${src}|${s.size}|${Math.round(s.mtimeMs)}|${size}`).digest('hex').slice(0, 10)}.ktx2`, to = path.join(OUT, file); keep.add(file); table[name] = { col: `tex/film/${file}` }; if (fs.existsSync(to)) continue;
    const t0 = Date.now(), png = `${to}.png`; await sharp(p, { limitInputPixels: false }).toColourspace('srgb').resize(size, size, { fit: 'fill', kernel: 'lanczos3' }).removeAlpha().png({ compressionLevel: 1 }).toFile(png);
    run(['create', '--format', 'R8G8B8_SRGB', '--assign-tf', 'srgb', '--assign-primaries', 'bt709', '--generate-mipmap', '--threads', '4', '--encode', 'uastc', '--uastc-quality', '1', png, `${to}.u`]); run(['transcode', '--target', 'bc7', '--zstd', '5', `${to}.u`, `${to}.part`]);
    fs.renameSync(`${to}.part`, to); for (const x of [png, `${to}.u`]) fs.rmSync(x, { force: true }); console.log(`${file} ${(fs.statSync(to).size / 1e6).toFixed(1)} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  const f = path.join(ROOT, 'build/materials_film.json'); fs.writeFileSync(`${f}.tmp`, JSON.stringify(table, null, 1)); fs.renameSync(`${f}.tmp`, f); for (const x of fs.readdirSync(OUT)) if (/\.ktx2$/.test(x) && !keep.has(x) && Date.now() - fs.statSync(path.join(OUT, x)).mtimeMs > 864e5) try { fs.rmSync(path.join(OUT, x)); } catch { /* somebody reads it */ }
  console.log(`${Object.keys(table).length} sheets in build/materials_film.json`);
} finally { lock.release(); }
