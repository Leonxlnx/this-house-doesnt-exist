// Reference photo on the left, render on the right, same height, no text: the picture critics judge.
//
//   node tools/compare.mjs R05 cook/stills/r01/S05.png [out.jpg]         ids (R05, R05b) or file paths, out defaults to <render>_cmp.jpg
//   node tools/compare.mjs cook/stills/r01/S05.png [out.jpg]             the reference of a shot is found by the file name S05*
//   node tools/compare.mjs --dir cook/stills/r01 [--shots S05,S06]       every S??.png in a folder, written to <dir>/cmp/
// Options: --height 900 (never enlarges more than the smaller picture allows), --gap 6, --stack (one above the other, for wide pictures),
//   --crop x,y,w,h (fractions of the picture, both sides), --crop-ref ..., --crop-render ... (a detail of one side), --out file or folder
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const sharp = createRequire(path.join(ROOT, 'app', 'package.json'))('sharp');
const TARGET = path.join(ROOT, 'cook', 'refs', 'target');

/** Command line to { _: [plain arguments], name: value }. Flags have no value. */
export function parseArgs(argv, flags = []) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    if (!argv[i].startsWith('--')) { o._.push(argv[i]); continue; }
    const name = argv[i].slice(2);
    if (flags.includes(name)) { o[name] = true; continue; }
    if (i + 1 >= argv.length) throw new Error(`--${name} needs a value`);
    o[name] = argv[++i];
  }
  return o;
}

export function loadShots() {
  const doc = JSON.parse(fs.readFileSync(path.join(ROOT, 'cook', 'shots.json'), 'utf8')), list = doc.shots ?? doc;
  return Array.isArray(list) ? list : Object.entries(list).map(([id, s]) => ({ id, ...s }));
}

/** S05, S05.png, S05_night.png -> "S05" */
export const shotIdOf = (file) => /^(S\d\d)(?!\d)/.exec(path.basename(file))?.[1] ?? null;

/** An id (R05, R05b) or a path, relative to the project or absolute. */
const lookUp = (name) => [path.resolve(ROOT, name), path.join(TARGET, `${name}.jpg`), path.join(TARGET, 'cand', `${name}.jpg`)].find((f) => fs.existsSync(f) && fs.statSync(f).isFile());
export function findImage(name) {
  const file = lookUp(name);
  if (!file) throw new Error(`no picture "${name}"`);
  return file;
}

export function refOfShot(id) {
  const shot = loadShots().find((s) => s.id === id);
  if (!shot?.ref) throw new Error(`no reference for shot "${id}" in cook/shots.json`);
  return shot.ref;
}

/** The renders of a folder that belong to shots: [{ id, file }], optionally only some ids. */
export function rendersIn(dir, only) {
  const want = only ? new Set(only.split(',').map((s) => s.trim())) : null, full = path.resolve(ROOT, dir);
  const list = fs.readdirSync(full).filter((f) => /^S\d\d\.(png|jpe?g|webp)$/i.test(f)).map((f) => ({ id: shotIdOf(f), file: path.join(full, f) }));
  const found = list.filter((x) => !want || want.has(x.id));
  if (!found.length) throw new Error(`no S??.png in ${full}`);
  return found;
}

const fractions = (text, option) => {
  if (!text) return null;
  const v = text.split(',').map(Number);
  if (v.length !== 4 || v.some((x) => !(x >= 0 && x <= 1)) || !(v[2] > 0 && v[3] > 0)) throw new Error(`--${option} needs x,y,w,h as fractions from 0 to 1`);
  return v;
};

/** The upright picture without alpha, cut to the crop. */
async function load(file, crop) {
  const { data, info } = await sharp(file).rotate().flatten({ background: '#000' }).toColourspace('srgb').raw().toBuffer({ resolveWithObject: true });
  const raw = { raw: { width: info.width, height: info.height, channels: info.channels } };
  if (!crop) return { data, raw, width: info.width, height: info.height };
  const left = Math.min(info.width - 1, Math.round(crop[0] * info.width)), top = Math.min(info.height - 1, Math.round(crop[1] * info.height));
  const width = Math.max(1, Math.min(info.width - left, Math.round(crop[2] * info.width))), height = Math.max(1, Math.min(info.height - top, Math.round(crop[3] * info.height)));
  return { data: await sharp(data, raw).extract({ left, top, width, height }).raw().toBuffer(), raw: { raw: { width, height, channels: info.channels } }, width, height };
}

export async function compare(refFile, renderFile, out, { height = 900, gap = 6, stack = false, cropRef = null, cropRender = null } = {}) {
  const sides = await Promise.all([load(refFile, cropRef), load(renderFile, cropRender)]);
  // the same scale rule for both: a small picture may be enlarged up to 1.5 times, more would only show blur
  const along = stack ? 'width' : 'height', across = stack ? 'height' : 'width';
  const size = Math.round(Math.min(stack ? height * 1.5 : height, ...sides.map((s) => s[along] * 1.5)));
  const parts = await Promise.all(sides.map((s) => sharp(s.data, s.raw).resize({ [along]: size, kernel: 'lanczos3' }).png({ compressionLevel: 1 }).toBuffer({ resolveWithObject: true })));
  const total = parts[0].info[across] + gap + parts[1].info[across], second = parts[0].info[across] + gap;
  const canvas = { create: { width: stack ? size : total, height: stack ? total : size, channels: 3, background: '#000' } };
  if (!/\.(png|jpe?g)$/i.test(out)) throw new Error(`the output needs .jpg or .png: ${out}`);
  const picture = sharp(canvas).composite([{ input: parts[0].data, left: 0, top: 0 }, { input: parts[1].data, left: stack ? 0 : second, top: stack ? second : 0 }]);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await (/\.png$/i.test(out) ? picture.png() : picture.jpeg({ quality: 93, chromaSubsampling: '4:4:4' })).toFile(out);
  return { out, width: canvas.create.width, height: canvas.create.height };
}

async function main() {
  const a = parseArgs(process.argv.slice(2), ['stack', 'help']);
  if (a.help || (!a.dir && !a._.length)) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); return; }
  const both = fractions(a.crop, 'crop');
  const options = { height: +(a.height ?? 900), gap: +(a.gap ?? 6), stack: !!a.stack, cropRef: fractions(a['crop-ref'], 'crop-ref') ?? both, cropRender: fractions(a['crop-render'], 'crop-render') ?? both };
  if (!(options.height > 0) || !(options.gap >= 0)) throw new Error('--height and --gap need numbers');
  let jobs;
  if (a.dir) {
    const folder = path.resolve(ROOT, a.out ?? path.join(a.dir, 'cmp'));
    jobs = rendersIn(a.dir, a.shots).map(({ id, file }) => ({ ref: refOfShot(id), render: file, out: path.join(folder, `${id}.jpg`) }));
  } else {
    const [first, second, third] = a._, single = !second || (!third && shotIdOf(first) && !lookUp(second)); // render + out
    const render = findImage(single ? first : second), id = shotIdOf(render);
    if (single && !id) throw new Error('one picture only works when its name starts with a shot id (S05.png)');
    jobs = [{ ref: single ? refOfShot(id) : first, render, out: path.resolve(ROOT, a.out ?? (single ? second : third) ?? render.replace(/\.\w+$/, '_cmp.jpg')) }];
  }
  for (const j of jobs) { const r = await compare(findImage(j.ref), j.render, j.out, options); console.log(`${path.relative(ROOT, r.out)}  ${r.width}x${r.height}`); }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) main().catch((e) => { console.error(`[compare] ${e.message}`); process.exitCode = 1; });
