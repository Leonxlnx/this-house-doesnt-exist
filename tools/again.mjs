// Runs a job in the open Blender worker until it has ended by itself: starts a worker when there is none, and starts the job again when the
// worker left in the middle (time limit, crash). For long bakes, which go on where they stopped.
// The worker may stay open for 5.5 hours: every new one loads the 21 rooms again (10 to 48 minutes on the full machine, three times in the night of 26 Dec).
// usage: node tools/again.mjs script.py [-- args]
import { spawn } from 'node:child_process';
import path from 'node:path';
import { stopIfPaused } from './paused.mjs';
import { ROOT } from './slots.mjs';

const argv = process.argv.slice(2), run = (args, o = { stdio: 'inherit' }) => spawn(process.execPath, args, { cwd: ROOT, windowsHide: true, ...o });
if (!argv.length) { console.error('usage: node tools/again.mjs script.py [-- args]'); process.exit(2); }
stopIfPaused('again.mjs');
let worker = null;
for (let tries = 0; tries < 40; tries++) {
  const code = await new Promise((ok) => run([path.join(ROOT, 'tools', 'job.mjs'), ...argv]).on('exit', (c) => ok(c ?? 1)));
  if (code !== 3) { if (worker) console.log('[again] the worker stays open for 20 idle minutes (node tools/job.mjs quit ends it)'); process.exit(code); }
  // code 3: no worker, or it left
  if (!worker) { worker = run([path.join(ROOT, 'tools', 'bl.mjs'), '--long', '--timeout', '20000', 'blender/scene/worker.py', '--', '--idle', '20'], { stdio: 'ignore', detached: true }); worker.on('exit', () => { worker = null; }); worker.unref(); }
  await new Promise((r) => setTimeout(r, 15000));
}
