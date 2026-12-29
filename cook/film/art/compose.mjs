// The real pictures on the walls: puts the works of build/t/film/art_*/cells/ into the picture sheets of the house, at the places where the self-drawn ones were (same cells, so no shape, no UV and no light
// changes). Starts from the old sheets in cook/snapshots/film_art/src/ every time, so it can be run again. Titles, sources and rights: assets-src/CREDITS_FILM.md.
//   node cook/film/art/compose.mjs            all sheets;   decor_art,dr_sheet: only these
// Visitors get sheets of 4096 (assets-src/generated/...), the film gets decor_art in 8192 (assets-src/generated/film/, build/materials_film.json, ?film=1: cook/film/art/film_table.mjs).
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const ROOT = path.resolve(import.meta.dirname, '../../..'), sharp = createRequire(path.join(ROOT, 'app/package.json'))('sharp'); sharp.cache(false);
const OLD = path.join(ROOT, 'cook/snapshots/film_art/src'), GEN = path.join(ROOT, 'assets-src/generated'), T = path.join(ROOT, 'build/t/film');
const G = 'art_ground', U = 'art_upper', L = 'art_loft_kids_study', R = 'art_read', cellFile = (dir, n) => path.join(T, dir, 'cells', `${n}.png`);
const inv = JSON.parse(fs.readFileSync(path.join(T, 'art_inventory/cells.json'), 'utf8')), office = JSON.parse(fs.readFileSync(path.join(GEN, 'office/atlas.json'), 'utf8')), garage = JSON.parse(fs.readFileSync(path.join(GEN, 'b_garage/atlas.json'), 'utf8')).cells;
const only = process.argv[2]?.split(',');

/** Rectangle of a cell in pixels of the old sheet. */
const at = {
  decor: (sheet) => (n) => { const [u0, , , v1, w, h] = inv[sheet].cells[n]; return [Math.round(u0 * 2048 - 0.5), Math.round((1 - v1) * 2048 - 0.5), w, h]; },
  share: (sheet, S) => (n) => { const [u0, , , v1, w, h] = inv[sheet].cells[n]; return [Math.round(u0 * S), Math.round((1 - v1) * S), w, h]; },
  office: (n) => { const c = office[n]; return [c.x, c.y, c.w, c.h].map((x) => Math.round(x * 2048)); }, garage: (n) => { const c = garage[n]; return [c.x, c.y, c.w, c.h]; },
};
/** Places nobody used, for single frames that got a picture of their own (app/src/world/hung.js): [file, x, y, w, h in pixels of the old sheet, middle of the cut 0..1, turned: lies on its side]. */
const MORE = {
  decor_art: [['art_ground/src/watkins_cape_horn_columbia_river.jpg', 968, 4, 480, 640, 0.5, true], ['art_ground/cells/television_coast.png', 1364, 648, 336, 448, 0.42, true]],
  // large frames have 640 x 480 and 360 x 480, the small ones that stand on shelves and desks 340 x 255
  shm_print: [['art_ground/src/monet_waterloo_bridge_sunset.jpg', 8, 3344, 640, 480, 0.5], ['art_read/cells/lone_canoe.png', 656, 3344, 640, 480, 0.5, true], ['art_read/cells/jeep.png', 1304, 3344, 640, 480, 0.5], ['art_read/cells/sanderling.png', 1952, 3344, 640, 480, 0.5],
    ['art_read/cells/paddle.png', 2600, 3344, 360, 480, 0.5], ['art_read/cells/red_sail.png', 2968, 3344, 360, 480, 0.5, true], ['art_read/cells/sailboat.png', 3336, 3344, 360, 480, 0.5], ['art_read/cells/dog_days.png', 3704, 3344, 360, 480, 0.5, true],
    ['art_upper/src/photo_clouds_mirrored_lake.jpg', 8, 3832, 340, 255, 0.5], ['art_read/cells/bay.png', 356, 3832, 340, 255, 0.5], ['art_ground/src/unsplash_farm_dog_in_the_rain.jpg', 704, 3832, 340, 255, 0.5], ['art_ground/src/unsplash_dog_on_a_lake.jpg', 1052, 3832, 340, 255, 0.6],
    ['art_upper/src/photo_golden_retriever.jpg', 1400, 3832, 340, 255, 0.5, true], ['art_upper/src/photo_lake_pier.jpg', 1748, 3832, 340, 255, 0.8, true], ['art_upper/src/photo_wildflowers.jpg', 2096, 3832, 340, 255, 0.6, true], ['art_read/cells/swiftcurrent.png', 2444, 3832, 340, 255, 0.5, true]],
};
const S = {
  decor_art: { old: 'decor/art_col.jpg', out: 'decor/art_col.jpg', size: 4096, film: 'film/decor_art_col.jpg', filmSize: 8192, at: at.decor('decor_art'), gap: 2,
    cells: { [G]: ['boats', 'blocks', 'oakleaf', 'lemon', 'birch', 'mushroom', 'moth', 'lavender'], [U]: ['hollow', 'ridge', 'starlings', 'oneline', 'townmap', 'euca', 'moons', 'fern', 'poppy', 'shells'], [L]: ['tide', 'field', 'brush', 'dogkid', 'bridgekid'] } },
  decor_paper: { old: 'decor/paper_col.jpg', out: 'decor/paper_col.jpg', size: 4096, at: at.decor('decor_paper'), gap: 2, cells: { [U]: ['ph1', 'ph2', 'ph4', 'ph5', 'ph7', 'bk_cabins'], [R]: [['poster', 'yellowstone']] } },
  shm_print: { old: 'd_small_home/col.png', out: 'd_small_home/col.png', size: 4096, at: at.share('shm_print', 4096), gap: 4, cells: { [G]: ['photo1', 'photo2', 'photo3'], [R]: ['photo0', ['drawing0', 'mountains'], ['drawing1', 'freight_house'], ['drawing2', 'central_station']] } },
  kid_print: { old: 'kid/print_col.jpg', out: 'kid/print_col.jpg', size: 4096, at: at.share('kid_print', 2048), gap: 4,
    cells: { [L]: ['art_train', 'art_bug', 'art_dig', 'art_worm', 'bugpage', 'log', 'award', 'card_front', 'book_moon', 'book_machines', 'book_late', 'book_bugs', 'book_pelican', 'book_sticky', 'book_atlas', 'book_trains'], [R]: [['bridge', 'round_house']] } },
  dr_sheet: { old: 'd_dress_rest/col.png', out: 'd_dress_rest/col.png', size: 4096, at: at.share('dr_sheet', 2048), gap: 4, cells: { [U]: ['barn', 'heron'], [L]: ['dinosaurs'] } },
  office_atlas: { old: 'office/col.png', out: 'office/col.png', size: 4096, at: at.office, gap: 3, cells: { [L]: ['print', 'photo4', 'kid_bridge', 'invite', 'plan5k'] } },
  garage_atlas: { old: 'b_garage/atlas_col.png', out: 'b_garage/atlas_col.png', size: 4096, at: at.garage, gap: 4, cells: { [G]: [['calendar', 'shop_calendar'], ['schedule', 'garage_schedule']] } },
};
const save = async (img, file) => { fs.mkdirSync(path.dirname(file), { recursive: true }); const t = `${file}.new`; await (/\.png$/.test(file) ? img.png({ compressionLevel: 6 }) : img.jpeg({ quality: 97, chromaSubsampling: '4:4:4' })).toFile(t); fs.renameSync(t, file); const m = await sharp(file).metadata(); console.log(`  ${path.relative(ROOT, file)} ${m.width}x${m.height} ${(fs.statSync(file).size / 1e6).toFixed(1)} MB`); };
/** The work cut to the shape of its place (from the middle; more than one percent is reported), then to its size, sharpened a little like every print. Raw sRGB. */
async function work(file, w, h, fx = 0.5) {
  const m = await sharp(file).metadata(), want = w / h, has = m.width / m.height; let cw = m.width, ch = m.height; if (has > want) cw = Math.round(m.height * want); else ch = Math.round(m.width / want);
  if (Math.abs(has / want - 1) > 0.01) console.log(`    ${path.basename(file)}: ${m.width}x${m.height} is cut to ${cw}x${ch}`); if (m.width < w * 0.98) console.log(`    ${path.basename(file)}: only ${m.width} px for ${w}`);
  const small = w < cw * 0.75; let s = sharp(file).removeAlpha().toColourspace('srgb').extract({ left: Math.round(Math.max(0, Math.min(m.width - cw, fx * m.width - cw / 2))), top: Math.floor((m.height - ch) / 2), width: cw, height: ch }).resize(w, h, { fit: 'fill', kernel: 'lanczos3' }); if (small) s = s.sharpen({ sigma: 0.6, m1: 0.4, m2: 1.2 });
  return s.png({ compressionLevel: 1 }).toBuffer();
}
/** A picture with its edge rows carried on outwards by g pixels, so that the smaller sizes on the card do not take colour from the neighbour. */
const wide = (buf, g) => sharp(buf).extend({ top: g, bottom: g, left: g, right: g, extendWith: 'copy' }).png({ compressionLevel: 1 }).toBuffer();

async function sheet(name, d, size, out) {
  const m = await sharp(path.join(OLD, d.old)).metadata(), k = size / m.width, layers = []; if (!Number.isInteger(k)) throw new Error(`${name}: ${size} is not a multiple of ${m.width}`);
  for (const [dir, list] of Object.entries(d.cells)) for (const c of list) {
    const [n, f] = Array.isArray(c) ? c : [c, c], [x, y, w, h] = d.at(n), g = d.gap * k, W = w * k, H = h * k; let left = x * k - g, top = y * k - g, img = await wide(await work(cellFile(dir, f), W, H), g);
    const cut = { left: Math.max(0, -left), top: Math.max(0, -top) }; if (cut.left || cut.top) { img = await sharp(img).extract({ ...cut, width: W + 2 * g - cut.left, height: H + 2 * g - cut.top }).png({ compressionLevel: 1 }).toBuffer(); left += cut.left; top += cut.top; }
    layers.push({ input: img, left, top });
  }
  for (const [f, x, y, w, h, fx, turned] of MORE[name] ?? []) {
    const g = d.gap * k, W = w * k, H = h * k; let img = await work(path.join(T, f), turned ? H : W, turned ? W : H, fx); if (turned) img = await sharp(img).rotate(90).png({ compressionLevel: 1 }).toBuffer(); img = await wide(img, g); layers.push({ input: img, left: x * k - g, top: y * k - g });
  }
  const base = k === 1 ? sharp(path.join(OLD, d.old)).removeAlpha() : sharp(await sharp(path.join(OLD, d.old)).removeAlpha().resize(size, size, { fit: 'fill', kernel: 'lanczos3' }).png({ compressionLevel: 1 }).toBuffer(), { limitInputPixels: false });
  await save(base.composite(layers), path.join(GEN, out)); console.log(`  ${layers.length} works in ${name}`);
}

/** Relief of an oil painting from the painting itself: only what is as fine as a brush stroke, soft. The old maps held the strokes of the drawn pictures. Green up as in OpenGL. */
async function relief(buf, w, h, strength) {
  const g = async (sigma) => (await sharp(buf).resize(w, h, { fit: 'fill' }).greyscale().blur(sigma).raw().toBuffer({ resolveWithObject: false })), [a, b] = [await g(0.7), await g(6)], H = new Float32Array(w * h), ch = a.length / (w * h), out = Buffer.alloc(w * h * 3);
  for (let i = 0; i < w * h; i++) H[i] = Math.max(-0.12, Math.min(0.12, (a[i * ch] - b[i * ch]) / 255)); const p = (x, y) => H[Math.min(h - 1, Math.max(0, y)) * w + Math.min(w - 1, Math.max(0, x))];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const dx = (p(x + 1, y) - p(x - 1, y)) * strength, dy = (p(x, y + 1) - p(x, y - 1)) * strength, l = Math.hypot(dx, dy, 1), i = (y * w + x) * 3; out[i] = Math.round(127.5 - (dx / l) * 127.5); out[i + 1] = Math.round(127.5 + (dy / l) * 127.5); out[i + 2] = Math.round(127.5 + 127.5 / l); }
  return sharp(out, { raw: { width: w, height: h, channels: 3 } });
}

const want = (n) => !only || only.includes(n);
for (const [name, d] of Object.entries(S)) { if (!want(name)) continue; console.log(name); await sheet(name, d, d.size, d.out); if (d.film) await sheet(name, d, d.filmSize, d.film); }

if (want('decor_nrm')) {        // the relief of the drawn strokes goes away; the two oils that hang without glass get their own
  console.log('decor_nrm'); const d = S.decor_art, flat = (w, h) => sharp({ create: { width: w, height: h, channels: 3, background: { r: 128, g: 128, b: 255 } } }).png().toBuffer(), layers = [];
  for (const [dir, list] of Object.entries(d.cells)) for (const n of list) { const [x, y, w, h] = d.at(n), left = Math.max(0, x - 2), top = Math.max(0, y - 2); layers.push({ input: await flat(w + 2 + x - left, h + 2 + y - top), left, top }); if (n === 'tide' || n === 'field') layers.push({ input: await (await relief(cellFile(dir, n), w, h, 1.6)).png().toBuffer(), left: x, top: y }); }
  for (const [, x, y, w, h] of MORE.decor_art) layers.push({ input: await flat(w + 4, h + 4), left: x - 2, top: y - 2 });
  await save(sharp(path.join(OLD, 'decor/art_nrm.jpg')).composite(layers), path.join(GEN, 'decor/art_nrm.jpg'));
}
if (want('shm_rough')) {        // photographs are matt prints behind the glass of their frame: 168 of 255. They were 56, and a window in them broke into white specks
  console.log('shm_rough'); const layers = []; for (const [, x, y, w, h] of [...MORE.shm_print, [0, 8, 8, 600, 800], [0, 624, 8, 600, 800], [0, 1240, 8, 800, 600], [0, 2056, 8, 800, 600]]) layers.push({ input: await sharp({ create: { width: w / 2 + 8, height: Math.ceil(h / 2) + 8, channels: 3, background: { r: 168, g: 168, b: 168 } } }).png().toBuffer(), left: x / 2 - 4, top: y / 2 - 4 });
  await save(sharp(path.join(OLD, 'd_small_home/rough.png')).composite(layers), path.join(GEN, 'd_small_home/rough.png'));
}
if (want('office_rough')) {     // the photograph on the desk: 51 of 255, the same white specks as above
  console.log('office_rough'); const f = path.join(OLD, 'office/rough.png'), m = await sharp(f).metadata(), c = office.photo4, r = (v) => Math.round(v * m.width);
  await save(sharp(f).composite([{ input: await sharp({ create: { width: r(c.w), height: r(c.h), channels: 3, background: { r: 168, g: 168, b: 168 } } }).png().toBuffer(), left: r(c.x), top: r(c.y) }]), path.join(GEN, 'office/rough.png'));
}
if (want('singles')) {
  console.log('singles'); const one = async (dir, n, out, w, h) => save(sharp(await work(cellFile(dir, n), w, h)), path.join(GEN, out));
  await one(G, 'liv_art_field', 'living/art_field_col.jpg', 3072, 2048); await one(G, 'liv_art_abstract', 'living/art_abstract_col.jpg', 2304, 3072); await one(G, 'liv_art_abstract_bed', 'living/art_bed_col.jpg', 3200, 1848);
  await one(G, 'study_print_lake', 'study/print_lake.jpg', 3072, 2048); await one(G, 'study_print_poster', 'study/print_poster.jpg', 2048, 3072); await one(G, 'liv_photo_1', 'living/photo_1.jpg', 1200, 1600); await one(G, 'liv_photo_2', 'living/photo_2.jpg', 1200, 1600);
  for (const [n, w, h, s] of [['art_field', 2048, 1365, 1.4], ['art_abstract', 1536, 2048, 1.1], ['art_bed', 2048, 1183, 1.1]]) await save(await relief(path.join(GEN, `living/${n}_col.jpg`), w, h, s), path.join(GEN, `living/${n}_nrm.jpg`));
}
// the front of the records (bottom left of a) has Mount Fuji: the bridge at sunset was almost white there and hangs in the bedroom too
if (want('sleeves')) {          // four covers in one square each; the wear of the ring lies in the relief and the gloss and stays
  console.log('sleeves'); for (const [f, list] of [['a', [['record_front', 0, 0], ['record_a_top_right', 1, 0], ['record_b_top_right', 0, 1]]], ['b', [['record_a_bottom_left', 1, 0], ['record_b_bottom_right', 1, 1]]]]) {
    const old = path.join(OLD, `study/sleeves_${f}_col.jpg`), base = await sharp(old).resize(4096, 4096, { kernel: 'lanczos3' }).png({ compressionLevel: 1 }).toBuffer(), layers = []; for (const [n, x, y] of list) layers.push({ input: await work(cellFile(G, n), 2048, 2048), left: x * 2048, top: y * 2048 });
    await save(sharp(base).composite(layers), path.join(GEN, `study/sleeves_${f}_col.jpg`));
  }
}
if (want('loft')) { console.log('loft'); for (const [n, out] of [['loft_arc_side', 'arcade_side'], ['loft_arc_side_l', 'arcade_side_l'], ['loft_arc_marquee', 'arcade_marquee'], ['loft_arc_front', 'arcade_front']]) await save(sharp(cellFile(L, n)).toColourspace('srgb'), path.join(GEN, `loft/${out}.png`)); }
if (want('board')) { console.log('board'); await save(sharp(await work(cellFile(L, 'office_board'), 1650 * 2, 2400)), path.join(GEN, 'office/board.png')); }
