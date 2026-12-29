// Numbers instead of taste: brightness, saturation, hue, contrast and black level of a render against its reference photo, region by region.
//
//   node tools/colorcheck.mjs cook/stills/r01/S05.png                    against the reference of shot S05
//   node tools/colorcheck.mjs R05 cook/stills/r01/S05.png                a certain reference (id or path) against a render
//   node tools/colorcheck.mjs --dir cook/stills/r01 [--shots S05,S06]    a whole folder in one run
//   node tools/colorcheck.mjs --measure R05                              only the numbers of one picture
// Options: --draw out.jpg (the picture(s) with the measured boxes: look at it once, a box may be hidden by furniture), --json,
//   --regions "wall:.1,.2,.05,.1;floor:.3,.8,.1,.1" (x,y,w,h as fractions, for both pictures), --regions-ref ..., --regions-render ...
//
// Known regions: cook/refs/target/regions.json. "R05": boxes on the photo. "S05": boxes on the render, or world points
// {"at":[x,y,z],"r":0.02} (Blender metres) that are projected with the camera of cook/shots.json, so they follow a moved camera.
// "HOUSE": targets of our own materials, used (marked *) when the photo shows another material, for example a darker floor.
//
// Y   = linear luminance of the shown picture, 0 to 100 (100 = display white)      L* = perceived lightness 0 to 100
// sat = HSV saturation of the mean colour in %     C* = Lab chroma     hue = Lab hue angle in degrees (oak 60 to 75, lawn 110 to 125, sky 255 to 285)
// stops = log2(Y window / Y wall): how much brighter the window is on the picture (not in the room: phones compress it)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { ROOT, sharp, parseArgs, loadShots, shotIdOf, findImage, refOfShot, rendersIn } from './compare.mjs';

const REGIONS = path.join(ROOT, 'cook', 'refs', 'target', 'regions.json');
const LIMIT = { L: 6, C: 5, hue: 12, ratio: 0.6 }; // larger differences are marked

// ---------------------------------------------------------------- colour
const LIN = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const encode = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
export const lightness = (Y) => 116 * f(Y) - 16;

/** Linear mean colour to the numbers of the table. */
function describe(r, g, b) {
  const Y = 0.2126 * r + 0.7152 * g + 0.0722 * b, X = 0.4124 * r + 0.3576 * g + 0.1805 * b, Z = 0.0193 * r + 0.1192 * g + 0.9505 * b;
  const fx = f(X / 0.9505), fy = f(Y), fz = f(Z / 1.089), A = 500 * (fx - fy), B = 200 * (fy - fz), rgb = [r, g, b].map((c) => Math.round(encode(c) * 255)), max = Math.max(...rgb);
  return { Y: Y * 100, L: 116 * fy - 16, C: Math.hypot(A, B), hue: ((Math.atan2(B, A) * 180) / Math.PI + 360) % 360, sat: max ? ((max - Math.min(...rgb)) / max) * 100 : 0, rgb };
}

async function pixels(file) {
  const { data, info } = await sharp(file).rotate().flatten({ background: '#000' }).toColourspace('srgb').resize({ width: 900, height: 900, fit: 'inside', withoutEnlargement: true }).raw().toBuffer({ resolveWithObject: true });
  if (info.channels !== 3) throw new Error(`${file}: expected 3 channels, got ${info.channels}`);
  return { data, w: info.width, h: info.height };
}

function region({ data, w, h }, [fx, fy, fw, fh]) {
  const x0 = Math.max(0, Math.min(w - 1, Math.floor(fx * w))), y0 = Math.max(0, Math.min(h - 1, Math.floor(fy * h)));
  const x1 = Math.min(w, Math.max(x0 + 1, Math.round((fx + fw) * w))), y1 = Math.min(h, Math.max(y0 + 1, Math.round((fy + fh) * h)));
  let r = 0, g = 0, b = 0, s = 0, s2 = 0; const n = (x1 - x0) * (y1 - y0);
  for (let y = y0; y < y1; y++) for (let x = x0, i = (y * w + x0) * 3; x < x1; x++, i += 3) {
    const R = LIN[data[i]], G = LIN[data[i + 1]], B = LIN[data[i + 2]], L = lightness(0.2126 * R + 0.7152 * G + 0.0722 * B);
    r += R; g += G; b += B; s += L; s2 += L * L;
  }
  return { ...describe(r / n, g / n, b / n), spread: Math.sqrt(Math.max(0, s2 / n - (s / n) ** 2)), n };
}

/** The whole picture: exposure, contrast, black level, clipping. */
function frame({ data, w, h }) {
  const hist = new Uint32Array(1001), n = w * h; let r = 0, g = 0, b = 0, white = 0, black = 0, chroma = 0;
  for (let i = 0; i < data.length; i += 3) {
    const R = data[i], G = data[i + 1], B = data[i + 2], lr = LIN[R], lg = LIN[G], lb = LIN[B];
    r += lr; g += lg; b += lb; hist[Math.round(lightness(0.2126 * lr + 0.7152 * lg + 0.0722 * lb) * 10)]++;
    if (R > 250 && G > 250 && B > 250) white++; if (R < 6 && G < 6 && B < 6) black++;
    const max = Math.max(R, G, B); chroma += max ? (max - Math.min(R, G, B)) / max : 0;
  }
  const at = (p) => { let c = 0; for (let i = 0; i <= 1000; i++) { c += hist[i]; if (c >= p * n) return i / 10; } return 100; };
  const mean = describe(r / n, g / n, b / n);
  return { Y: mean.Y, L: mean.L, C: mean.C, hue: mean.hue, sat: (chroma / n) * 100, p01: at(0.01), p05: at(0.05), p50: at(0.5), p95: at(0.95), p99: at(0.99), white: (white / n) * 100, black: (black / n) * 100 };
}

// ---------------------------------------------------------------- where to measure
export function parseRegions(text) {
  return Object.fromEntries(text.split(';').filter((s) => s.trim()).map((s) => {
    const [name, box] = s.split(':'), v = (box ?? '').split(',').map(Number);
    if (v.length !== 4 || v.some((x) => !Number.isFinite(x))) throw new Error(`region "${s}" needs name:x,y,w,h`);
    return [name.trim(), v];
  }));
}

/** World point (Blender metres) to picture fractions, or null when it is behind the camera or outside the picture. size = the real picture. */
export function project(shot, p, size = shot.res) {
  const sub = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0), unit = (a) => { const l = Math.hypot(...a); return a.map((x) => x / l); };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const fwd = unit(sub(shot.target, shot.pos)), right = unit(cross(fwd, [0, 0, 1])), up = cross(right, fwd), d = sub(p, shot.pos), depth = dot(d, fwd);
  if (depth < 0.05) return null;
  const [w, h] = size, k = Math.tan((shot.fov * Math.PI) / 360) / Math.max(w, h); // fov belongs to the longer side
  const x = 0.5 + dot(d, right) / depth / (2 * k * w), y = 0.5 - dot(d, up) / depth / (2 * k * h);
  return x > 0 && x < 1 && y > 0 && y < 1 ? [x, y] : null;
}

/** Boxes in fractions. World points are turned into boxes here; what lies outside the picture is left out. */
function boxes(table, shot, size = shot?.res) {
  const out = {};
  for (const [name, v] of Object.entries(table ?? {})) {
    if (Array.isArray(v)) { out[name] = v; continue; }
    const c = shot && project(shot, v.at, size); if (!c) continue;
    const [w, h] = size, rx = v.r ?? 0.015, ry = (rx * w) / h;
    if (c[0] - rx < 0 || c[0] + rx > 1 || c[1] - ry < 0 || c[1] + ry > 1) continue;
    out[name] = [c[0] - rx, c[1] - ry, 2 * rx, 2 * ry];
  }
  return out;
}

const known = () => (fs.existsSync(REGIONS) ? JSON.parse(fs.readFileSync(REGIONS, 'utf8')) : {});
const idOf = (file) => /^([RS]\d\d[a-z]?)(?![0-9a-z])/.exec(path.basename(file))?.[1] ?? null;

/** size = [width, height] of the render, needed when it was not made with the resolution of cook/shots.json. */
export function regionsFor(file, text, shotId, size) {
  if (text) return parseRegions(text);
  const id = shotId ?? idOf(file), table = known()[id] ?? {};
  return boxes(table, id?.startsWith('S') ? loadShots().find((s) => s.id === id) : null, size);
}

const sizeOf = async (file) => { const m = await sharp(file).metadata(); return [m.width, m.height]; };

/** Adds the targets of our own materials for regions the photo does not have. */
function withHouseTargets(ref, render) {
  for (const [name, t] of Object.entries(known().HOUSE ?? {})) if (render.regions[name] && !ref.regions[name]) ref.regions[name] = { ...t, house: true };
  return ref;
}

export async function measure(file, table) {
  const px = await pixels(file), out = { file, frame: frame(px), regions: {} };
  for (const [name, box] of Object.entries(table)) out.regions[name] = region(px, box);
  return out;
}

/** How many stops the region "window" is brighter than the region "wall" on the picture, null when one of them is missing. */
export function windowStops(m) {
  const w = m.regions.window, wall = m.regions.wall;
  return w && wall && wall.Y > 0.01 ? Math.log2(Math.max(w.Y, 0.01) / wall.Y) : null;
}

// ---------------------------------------------------------------- output
const pad = (v, n) => String(v).padStart(n), num = (v, n = 6, d = 0) => pad(Number.isFinite(v) ? v.toFixed(d) : '-', n);
const signed = (v, n = 6, d = 0) => pad(Number.isFinite(v) ? `${v > 0 ? '+' : ''}${v.toFixed(d)}` : '-', n);
const turn = (a, b) => ((b - a + 540) % 360) - 180;

function printOne(m) {
  const g = m.frame;
  console.log(`${path.relative(ROOT, m.file)}\n  picture: L* ${g.L.toFixed(0)}  median ${g.p50.toFixed(0)}  1%/5% ${g.p01.toFixed(1)}/${g.p05.toFixed(1)}  95%/99% ${g.p95.toFixed(0)}/${g.p99.toFixed(0)}  saturation ${g.sat.toFixed(0)}  white ${g.white.toFixed(1)}%  black ${g.black.toFixed(1)}%`);
  for (const [name, r] of Object.entries(m.regions)) console.log(`  ${name.padEnd(18)} Y ${num(r.Y, 5, 1)}  L* ${num(r.L, 3)}  sat ${num(r.sat, 3)}  C* ${num(r.C, 3)}  hue ${r.C < 2 ? '  -' : num(r.hue, 3)}  spread ${num(r.spread, 4, 1)}  rgb ${r.rgb.join(' ')}`);
  const s = windowStops(m); if (s !== null) console.log(`  window against wall: ${(2 ** s).toFixed(1)} times, ${s.toFixed(1)} stops`);
}

export function delta(ref, render) {
  const names = Object.keys(ref.regions).filter((n) => render.regions[n]), rows = names.map((n) => {
    const a = ref.regions[n], b = render.regions[n], dHue = Math.min(a.C, b.C) > 6 ? turn(a.hue, b.hue) : null;
    const d = { name: a.house ? `${n} *` : n, L: [a.L, b.L, b.L - a.L], sat: [a.sat, b.sat, b.sat - a.sat], C: [a.C, b.C, b.C - a.C], hue: dHue, spread: [a.spread, b.spread] };
    d.marks = [Math.abs(d.L[2]) > LIMIT.L && (d.L[2] > 0 ? 'too bright' : 'too dark'), Math.abs(d.C[2]) > LIMIT.C && (d.C[2] > 0 ? 'too colourful' : 'too grey'), dHue !== null && Math.abs(dHue) > LIMIT.hue && `hue ${signed(dHue, 0)}`].filter(Boolean);
    return d;
  });
  const sa = windowStops(ref), sb = windowStops(render);
  return { rows, stops: sa !== null && sb !== null ? [sa, sb, sb - sa] : null, onlyRef: Object.keys(ref.regions).filter((n) => !render.regions[n]) };
}

function printDelta(ref, render) {
  const d = delta(ref, render), a = ref.frame, b = render.frame, line = (name, k, digits = 0) => `  ${name.padEnd(18)} ${num(a[k], 6, digits)} ${num(b[k], 6, digits)} ${signed(b[k] - a[k], 7, digits)}`;
  console.log(`\n${path.relative(ROOT, render.file)}  against  ${path.relative(ROOT, ref.file)}`);
  console.log(`  whole picture         ref render   delta\n${[line('mean L*', 'L'), line('median L*', 'p50'), line('darkest 1% L*', 'p01', 1), line('darkest 5% L*', 'p05', 1), line('brightest 5% L*', 'p95'), line('mean saturation', 'sat'), line('white pixels %', 'white', 1), line('black pixels %', 'black', 1)].join('\n')}`);
  if (d.rows.length) console.log(`  region               L* ref  L* rnd   delta   C* ref  C* rnd   delta    sat delta`);
  for (const r of d.rows) console.log(`  ${r.name.padEnd(18)} ${num(r.L[0], 8)} ${num(r.L[1], 7)} ${signed(r.L[2], 7)} ${num(r.C[0], 8)} ${num(r.C[1], 7)} ${signed(r.C[2], 7)} ${signed(r.sat[2], 12)}   ${r.marks.join(', ')}`);
  if (d.rows.some((r) => r.name.endsWith('*'))) console.log('  * our own material: the target comes from cook/SHOTS.md, not from this photo');
  if (d.stops) console.log(`  window over wall: reference ${d.stops[0].toFixed(1)} stops, render ${d.stops[1].toFixed(1)}${Math.abs(d.stops[2]) > LIMIT.ratio ? (d.stops[2] > 0 ? '   window too bright or room too dark' : '   window too dark or room too bright') : ''}`);
  if (!d.rows.length) console.log('  no common regions: add them to cook/refs/target/regions.json or pass --regions');
  else if (d.onlyRef.length) console.log(`  not measured on the render: ${d.onlyRef.join(', ')}`);
}

/** The pictures side by side with the measured boxes. */
async function draw(items, out) {
  const H = 700, cells = await Promise.all(items.map(async ({ file, table }) => {
    const { data, info } = await sharp(file).rotate().flatten({ background: '#000' }).resize({ height: H }).png({ compressionLevel: 1 }).toBuffer({ resolveWithObject: true }), w = info.width;
    const marks = Object.entries(table).map(([n, [x, y, bw, bh]]) => `<rect x="${x * w}" y="${y * H}" width="${bw * w}" height="${bh * H}" fill="none" stroke="#f0f" stroke-width="1.6"/><text x="${x * w + 2}" y="${Math.max(11, y * H - 3)}">${n.replace(/[<&]/g, '')}</text>`);
    return { w, img: await sharp(data).composite([{ input: Buffer.from(`<svg width="${w}" height="${H}"><g font-family="Arial" font-size="12" fill="#f0f">${marks.join('')}</g></svg>`) }]).png({ compressionLevel: 1 }).toBuffer() };
  }));
  let x = 0; const comps = cells.map((c) => { const o = { input: c.img, left: x, top: 0 }; x += c.w + 6; return o; });
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await sharp({ create: { width: x - 6, height: H, channels: 3, background: '#000' } }).composite(comps).jpeg({ quality: 90 }).toFile(out);
  console.log(`boxes: ${path.relative(ROOT, out)}`);
}

async function main() {
  const a = parseArgs(process.argv.slice(2), ['json', 'help']);
  if (a.help || (!a.dir && !a.measure && !a._.length)) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); return; }
  const tRef = a['regions-ref'] ?? a.regions, tRender = a['regions-render'] ?? a.regions;
  if (a.measure) {
    const file = findImage(a.measure), table = regionsFor(file, tRef, null, await sizeOf(file)), m = await measure(file, table);
    if (a.json) console.log(JSON.stringify(m)); else printOne(m);
    if (a.draw) await draw([{ file, table }], path.resolve(ROOT, a.draw)); return;
  }
  let jobs;
  if (a.dir) jobs = rendersIn(a.dir, a.shots).map(({ id, file }) => ({ ref: refOfShot(id), render: file, id }));
  else {
    const [first, second] = a._, render = findImage(second ?? first), id = shotIdOf(render);
    if (!second && !id) throw new Error('one picture only works when its name starts with a shot id (S05.png), or use --measure');
    jobs = [{ ref: second ? first : refOfShot(id), render, id }];
  }
  const all = [];
  for (const j of jobs) {
    const refFile = findImage(j.ref), sides = [{ file: refFile, table: regionsFor(refFile, tRef) }, { file: j.render, table: regionsFor(j.render, tRender, j.id, await sizeOf(j.render)) }];
    const [ref, render] = await Promise.all(sides.map((s) => measure(s.file, s.table))); withHouseTargets(ref, render);
    if (a.json) all.push({ shot: j.id, ref, render, delta: delta(ref, render) }); else printDelta(ref, render);
    if (a.draw) await draw(sides, path.resolve(ROOT, a.dir ? path.join(a.draw, `${j.id}.jpg`) : a.draw));
  }
  if (a.json) console.log(JSON.stringify(all));
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) main().catch((e) => { console.error(`[colorcheck] ${e.message}`); process.exitCode = 1; });
