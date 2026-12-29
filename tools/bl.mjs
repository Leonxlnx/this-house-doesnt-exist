// Run a Blender script through the shared queue.
// usage: node tools/bl.mjs [--threads 4] [--long] [--cold] [--timeout 600] script.py [file.blend] [-- args for the script]
// Preview jobs go to a Blender that is already open (tools/pool.mjs), which saves the 1 to 5 minutes of a start. Every job still begins in a factory-fresh file.
// --long uses the single "bake" slot (more threads). --cold starts an own Blender (also used by itself when the open one crashes).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { acquire, ROOT } from './slots.mjs';
import { stopIfPaused } from './paused.mjs';
stopIfPaused('bl.mjs');

const BLENDER = process.env.BLENDER || 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe';
const argv = process.argv.slice(2);
let threads = 0, long = false, cold = !!process.env.BL_COLD, timeout = 0, script = null, blend = null, rest = [];
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--') { rest = argv.slice(i + 1); break; }
  if (a === '--threads') threads = +argv[++i];
  else if (a === '--long') long = true;
  else if (a === '--cold') cold = true;
  else if (a === '--timeout') timeout = +argv[++i];
  else if (a.endsWith('.blend')) blend = a;
  else script = a;
}
if (!script) { console.error('usage: node tools/bl.mjs script.py [-- args]'); process.exit(2); }
timeout ||= long ? 5400 : 600;
const noise = /^(Fra:|Saved:|Time:|\s*$|.*\| (Sample|Rendering|Updating|Loading|Initializing|Synchronizing|Building|Finished|Denois|Waiting|Reading|Compositing)|Read prefs|Blender \d|Blender quit|.*INFO.*glTF)/;
let left = '';
const pump = (d) => {
  left += d.toString();
  const lines = left.split(/\r?\n/); left = lines.pop();
  for (const l of lines) if (!noise.test(l)) console.log(l);
};
const flush = () => { if (left && !noise.test(left)) console.log(left); left = ''; };
const name = path.basename(script);

async function warm() {
  const dir = path.join(ROOT, 'build', 'jobs_prev'), lock = path.join(ROOT, 'build', 'locks', 'pool.0.lock'); fs.mkdirSync(dir, { recursive: true });
  const poolAlive = () => { try { process.kill(JSON.parse(fs.readFileSync(lock, 'utf8')).pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
  const run = path.join(dir, `${Date.now()}-${process.pid}`), t0 = Date.now(); let begun = 0, told = 0, tried = 0, pos = 0;
  const tidy = () => { for (const e of ['.job', '.done', '.log']) { try { fs.unlinkSync(run + e); } catch {} } };
  fs.writeFileSync(run + '.tmp', JSON.stringify({ script: path.resolve(script), args: rest, timeout, client: process.pid })); fs.renameSync(run + '.tmp', run + '.job');
  const drain = () => { try { const b = fs.readFileSync(run + '.log'); if (b.length > pos) { pump(b.subarray(pos)); pos = b.length; } } catch {} };
  for (;;) {
    if (!poolAlive() && !fs.existsSync(run + '.done')) {
      if (tried >= 3) { tidy(); return null; }
      if (!tried || Date.now() - told > 20000) { tried++; told = Date.now(); spawn(process.execPath, [path.join(ROOT, 'tools', 'pool.mjs')], { cwd: ROOT, detached: true, stdio: 'ignore', windowsHide: true }).unref(); }
    }
    await new Promise((r) => setTimeout(r, 400));
    if (!begun && !fs.existsSync(run + '.job')) begun = Date.now();
    if (!begun && Date.now() - t0 > (tried + 1) * 60000 && Date.now() - told > 60000) { told = Date.now(); console.error(`[blender] waiting for a free worker, ${Math.round((Date.now() - t0) / 1000)} s`); }
    drain();
    if (fs.existsSync(run + '.done')) {
      drain(); flush(); let d; try { d = JSON.parse(fs.readFileSync(run + '.done', 'utf8')); } catch { continue; }
      tidy();
      if (d.lost) { console.error('[bl] the open Blender crashed in this job, trying once with an own one'); return null; }
      if (d.code === 124) console.error(`[bl] timeout after ${timeout} s`);
      console.log(`[bl] ${name} exit ${d.code} in ${d.seconds} s (waited ${(((begun || Date.now()) - t0) / 1000).toFixed(0)} s)`);
      return d.code;
    }
  }
}

if (!long && !cold && !blend && !threads) { const code = await warm(); if (code !== null) process.exit(code); }

const slots = +(process.env.BL_SLOTS || 2); // 2 x 4 threads, leaves room for other work
const big = cold && timeout > 5000;      // the assembly of the rooms has a place of its own: on 28 Dec it stood 8 minutes behind the two preview workers, which never give theirs back while somebody has work for them
const lock = await acquire(long ? 'bake' : big ? 'assembly' : 'blender', long || big ? 1 : slots, name + ' ' + rest.join(' '));
threads ||= long ? 6 : 4;
const env = { ...process.env, PYTHONPATH: path.join(ROOT, 'blender', 'lib') + path.delimiter + path.join(ROOT, 'blender'), HOUSE_ROOT: ROOT, HOUSE_THREADS: String(threads), PYTHONUNBUFFERED: '1' };
const args = ['-b', ...(blend ? [blend] : []), '--factory-startup', '--python-use-system-env', '-noaudio', '-t', String(threads), '--python-exit-code', '1', '-P', path.resolve(script), '--', ...rest];
const t0 = Date.now();
const p = spawn(BLENDER, args, { cwd: ROOT, env, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
// normal priority: below-normal gets starved completely while other work saturates this machine
p.stdout.on('data', pump); p.stderr.on('data', pump);
const killer = setTimeout(() => { console.error(`[bl] timeout after ${timeout} s`); p.kill(); }, timeout * 1000);
p.on('exit', (code) => {
  clearTimeout(killer); flush();
  console.log(`[bl] ${name} exit ${code} in ${((Date.now() - t0) / 1000).toFixed(1)} s (waited ${lock.waited.toFixed(0)} s)`);
  lock.release();
  process.exit(code ?? 1);
});
