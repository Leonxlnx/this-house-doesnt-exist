// One command from sources to what the app loads. Every stage skips what has not changed, so it can be stopped and started at any time.
//
//   node tools/build.mjs [--rooms f1_kitchen,f1_foyer | all] [--draft | --final] [--no-bake] [--stages assemble,textures,pack,bake] [--fresh] [--force]
//
// --draft (default)  every light map gets 64 samples
// --final            128 samples (--spp 256 and more when the machine has time). Samples add up: a later run with more goes on where the last one stopped
// --lm 1024,2048     atlas sizes to choose from: the smallest one that keeps 70 % of the wanted density
// Uses the open Blender of blender/scene/worker.py. The bake starts one when there is none (tools/again.mjs) and leaves it open for 20 idle minutes.
// Stages: assemble (Blender), textures (tools/textures.mjs), pack (node), bake (Blender, long slot, one room after the other), pack again (manifest with the light).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pack, ROOT } from '../blender/scene/pack.mjs';
import { stopIfPaused } from './paused.mjs';

const argv = process.argv.slice(2), has = (f) => argv.includes(f), val = (f, d = null) => { const i = argv.indexOf(f); return i >= 0 ? argv[i + 1] : d; };
if (has('--help')) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').slice(0, 8).join('\n')); process.exit(0); }
stopIfPaused('build.mjs');
const final = has('--final'), rooms = val('--rooms', 'all'), stages = val('--stages', has('--no-bake') ? 'assemble,textures,pack' : 'assemble,textures,pack,bake').split(',');
const lm = val('--lm', '1024,2048'), spp = val('--spp', final ? '128' : '64');

const node = (args) => new Promise((ok) => { const p = spawn(process.execPath, args, { cwd: ROOT, stdio: 'inherit', windowsHide: true }); p.on('exit', (c) => ok(c ?? 1)); });
/** In the open Blender if there is one (exit code 3: there is none, or it left), else in a new one. */
async function run(opts, script, args) {
  const code = await node([path.join(ROOT, 'tools', 'job.mjs'), script, '--', ...args]); return code === 3 ? node([path.join(ROOT, 'tools', 'bl.mjs'), ...opts, script, '--', ...args]) : code;
}
const t0 = Date.now(), say = (s) => console.log(`[build ${((Date.now() - t0) / 60000).toFixed(1)} min] ${s}`);
const list = () => (rooms === 'all' ? fs.readdirSync(path.join(ROOT, 'build', 'scene')).filter((f) => f.endsWith('.bake.npz')).map((f) => f.slice(0, -9)) : rooms.split(','));

if (stages.includes('assemble')) {
  say(`assemble ${rooms}`); const code = await run(['--timeout', '3600'], 'blender/scene/assemble.py', ['--rooms', rooms, '--lm', lm, '--least', '0.7', ...(has('--fresh') ? ['--fresh'] : []), ...(has('--force') ? ['--force'] : [])]);
  if (code) { say(`assemble failed (${code})`); process.exit(1); }
}
if (stages.includes('textures')) { say('textures'); if (await node([path.join(ROOT, 'tools', 'textures.mjs')])) say('textures.mjs reported a problem, going on'); }
if (stages.includes('pack')) await pack({ rooms: rooms === 'all' ? null : rooms.split(','), log: say });
if (stages.includes('bake')) {
  // daylight of all rooms first, then the lamps, each time the most visible rooms first. A crash costs only the map that was being made
  const first = ['f1_kitchen', 'f1_dining', 'f1_living', 'f1_foyer'], ids = list().sort((a, b) => (first.indexOf(a) + 1 || 99) - (first.indexOf(b) + 1 || 99)), step = 4;
  for (const groups of has('--force') ? ['auto'] : ['sky', 'main', 'auto']) for (let i = 0; i < ids.length; i += step) {
    const part = ids.slice(i, i + step).join(','); say(`bake ${part}, lights: ${groups}`);
    const code = await node([path.join(ROOT, 'tools', 'again.mjs'), 'blender/scene/bake.py', '--', '--rooms', part, '--groups', groups, '--spp', spp, ...(has('--force') ? ['--force'] : [])]);
    if (code) say(`bake of ${part} ended with ${code}, going on`); await pack({ rooms: [], log: say });
  }
}
say('done');
