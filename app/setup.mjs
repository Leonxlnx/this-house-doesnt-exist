// Runs before `npm run dev`. The repository holds the packed files of the house; what can be worked out from them in a moment is made here instead of being downloaded:
//   build/rooms/*.glb        unpacked copies of the rooms (the page takes the packed ones, the tools read these)
//   build/start/small*       the small sizes of all pictures in a few files (small.mjs)
//   build/instant/first-*    the light house of the first second as finished memory (first.mjs)
//   build/ready/*            the first real rooms and the physics as finished memory (ready.mjs)
//   build/start/app/*        the program of the page, bundled and minified (bundle.mjs)
// The first run takes a minute or two, every later one sees that nothing has changed.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const BUILD = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'build'), t0 = performance.now(), say = (t) => console.log(`[house] ${t}`);
if (!fs.existsSync(path.join(BUILD, 'manifest.json'))) { console.error('[house] build/manifest.json is missing: the clone is not complete.'); process.exit(1); }
const rooms = path.join(BUILD, 'rooms'), packed = fs.readdirSync(rooms).filter((f) => f.endsWith('.glb.gz') && !fs.existsSync(path.join(rooms, f.slice(0, -3))));
if (packed.length) { say(`unpacking ${packed.length} rooms`); for (const f of packed) { const to = path.join(rooms, f.slice(0, -3)); fs.writeFileSync(`${to}.tmp`, zlib.gunzipSync(fs.readFileSync(path.join(rooms, f)))); fs.renameSync(`${to}.tmp`, to); } }
const light = path.join(BUILD, 'instant', 'index.json'), base = path.join(BUILD, 'instant', 'index.base.json'); if (!fs.existsSync(light)) fs.copyFileSync(base, light);          // first.mjs writes into index.json, the one of the repository stays as it is
const quiet = (name) => (t) => { if (!/nothing has changed/.test(t)) say(`${name}: ${t}`); };
const steps = [
  ['pictures', async (log) => { const { writeSmall } = await import('./small.mjs'), r = await writeSmall(BUILD, { log }); if (!r.same) log(`${r.pictures} in ${r.files} files`); }],
  ['first second', async (log) => (await import('./first.mjs')).make({ log })],
  ['first rooms', async (log) => (await import('./ready.mjs')).make({ log })],
  ['program', async (log) => (await import('./bundle.mjs')).bundle({ log })],
];
// each of them only makes the start quicker: the house opens without them too
for (const [name, run] of steps) try { await run(quiet(name)); } catch (e) { say(`${name}: ${e.message} (the house works without it, the start is slower)`); }
say(`ready after ${((performance.now() - t0) / 1000).toFixed(1)} s`);
