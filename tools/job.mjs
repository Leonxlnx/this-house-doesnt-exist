// Runs a Blender script in the worker that is already open (blender/scene/worker.py), and prints its output.
// usage: node tools/job.mjs script.py [-- args]        exit code as from the script; 3 when no worker is running
//        node tools/job.mjs stop | quit         ends the running job | the worker
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './slots.mjs';
import { stopIfPaused } from './paused.mjs';
if (!['stop', 'quit'].includes(process.argv[2])) stopIfPaused('job.mjs');

const dir = path.join(ROOT, 'build', 'jobs'), argv = process.argv.slice(2), i = argv.indexOf('--'), script = argv[0], args = i >= 0 ? argv.slice(i + 1) : [];
if (script === 'stop') { const r = fs.readdirSync(dir).filter((f) => f.endsWith('.running')).sort().pop(); if (r) fs.writeFileSync(path.join(dir, r.replace(/running$/, 'stop')), ''); console.log(r ? `[job] asked ${r} to stop` : '[job] nothing is running'); process.exit(0); }
if (!script) { console.error('usage: node tools/job.mjs script.py [-- args]'); process.exit(2); }
const alive = () => { try { process.kill(+fs.readFileSync(path.join(dir, 'worker.alive'), 'utf8'), 0); return true; } catch (e) { return e.code === 'EPERM'; } };
if (!alive()) { console.error('[job] no worker is open (start one: node tools/bl.mjs --long --timeout 7000 blender/scene/worker.py)'); process.exit(3); }
const run = path.join(dir, `${Date.now()}-${process.pid}`); fs.writeFileSync(`${run}.tmp`, JSON.stringify({ script: path.resolve(ROOT, script), args })); fs.renameSync(`${run}.tmp`, `${run}.job`);
let pos = 0;
const drain = () => { try { const b = fs.readFileSync(`${run}.log`); if (b.length > pos) { process.stdout.write(b.subarray(pos)); pos = b.length; } } catch {} };
for (;;) {
  await new Promise((r) => setTimeout(r, 400)); drain();
  if (fs.existsSync(`${run}.done`)) { drain(); const d = JSON.parse(fs.readFileSync(`${run}.done`, 'utf8')); console.log(`[job] ${path.basename(script)} ended with ${d.code} after ${d.seconds} s`); for (const e of ['.done', '.old']) { try { fs.unlinkSync(run + e); } catch {} } process.exit(d.code); }
  if (!alive()) { console.error('[job] the worker is gone'); process.exit(3); }
}
